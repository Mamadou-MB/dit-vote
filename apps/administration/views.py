import csv

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.campagnes.models import Candidature, Programme
from apps.campagnes.selectors import programmes_en_attente
from apps.campagnes.services import creer_candidat, rejeter_programme, valider_programme
from apps.comptes.constantes import FILIERES
from apps.comptes.decorators import admin_requis
from apps.comptes.forms import CandidatAdminForm, CompteAdminForm
from apps.comptes.importation import importer_electeurs
from apps.comptes.models import CustomUser
from apps.comptes.services import approuver, creer_etudiant, refuser, reinitialiser_mot_de_passe
from apps.elections.forms import ElectionForm
from apps.elections.models import Election, InscriptionElectorale, JournalAudit
from apps.elections.selectors import get_election_active
from apps.elections.services import LIBELLES, etapes, inscrire_electeurs, journaliser, prochaine_echeance
from apps.resultats.services import suivi
from apps.vote.models import Bulletin

from .forms import ImportForm


def _identifiants(request, titre, user, mdp, retour):
    return render(request, "administration/identifiants.html", {"titre": titre, "compte": user, "mdp": mdp, "retour": retour})


def _page(request, qs, n=25):
    return Paginator(qs, n).get_page(request.GET.get("page"))


@admin_requis
def tableau(request):
    e = get_election_active()
    ctx = {"election": e, "comptes": {
        "etudiant": CustomUser.objects.filter(role="etudiant", statut="approuve").count(),
        "directeur": CustomUser.objects.filter(role="directeur", statut="approuve").count(),
        "admin": CustomUser.objects.filter(role="admin").count()},
        "journal": JournalAudit.objects.select_related("acteur")[:6]}
    if e:
        s = suivi(e, request.user)
        ctx.update(s=s, phase=s["phase"], phase_label=LIBELLES[s["phase"]], etapes=etapes(e), echeance=prochaine_echeance(e),
                   prog_attente=programmes_en_attente(e).count(), nb_candidats=Candidature.objects.filter(election=e).count())
    return render(request, "administration/tableau.html", ctx)


# ---------- Demandes d'inscription ----------
@admin_requis
def demandes(request):
    vue = "refusees" if request.GET.get("vue") == "refusees" else "attente"
    qs = (CustomUser.objects.filter(statut="refuse" if vue == "refusees" else "en_attente")
          .select_related("candidature").order_by("date_joined"))
    return render(request, "administration/demandes.html", {"page": _page(request, qs), "vue": vue})


@admin_requis
@require_POST
def demande_approuver(request, pk):
    u = get_object_or_404(CustomUser, pk=pk, statut__in=["en_attente", "refuse"])
    approuver(u, request.user, get_election_active())
    messages.success(request, f"Le compte de {u.nom_complet} est approuvé.")
    return redirect(request.POST.get("retour") or "adm:demandes")


@admin_requis
@require_POST
def demande_refuser(request, pk):
    u = get_object_or_404(CustomUser, pk=pk, statut="en_attente")
    refuser(u, request.user, request.POST.get("motif", "").strip())
    messages.success(request, f"La demande de {u.nom_complet} est refusée.")
    return redirect("adm:demandes")


@admin_requis
@require_POST
def demandes_etudiants_approuver(request):
    e = get_election_active()
    n = 0
    for u in CustomUser.objects.filter(statut="en_attente", role="etudiant"):
        approuver(u, request.user, e)
        n += 1
    messages.success(request, f"{n} compte(s) étudiant(s) approuvé(s) et inscrit(s) sur la liste électorale.")
    return redirect("adm:demandes")


# ---------- Candidats ----------
@admin_requis
def candidats(request):
    e = get_election_active()
    qs = Candidature.objects.filter(election=e).select_related("directeur", "programme").order_by("nom") if e else []
    return render(request, "administration/candidats.html", {"candidatures": qs, "election": e})


@admin_requis
def candidat_nouveau(request):
    e = get_election_active()
    if not e:
        messages.error(request, "Créez d’abord l’élection.")
        return redirect("adm:election")
    form = CandidatAdminForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user, cand, mdp = creer_candidat(request.user, e, matricule=d["matricule"], first_name=d["first_name"],
                                         last_name=d["last_name"], email=d["email"], nom_liste=d["nom_liste"])
        return _identifiants(request, f"Candidat créé : liste « {cand.nom} »", user, mdp, "adm:candidats")
    return render(request, "administration/compte_form.html", {"form": form, "titre": "Nouveau candidat", "retour": "adm:candidats",
                  "sous_titre": "Crée le compte du directeur de campagne et sa liste. Il complétera lui-même le logo et le programme.",
                  "bouton": "Créer le candidat"})


@admin_requis
def candidat_detail(request, pk):
    c = get_object_or_404(Candidature.objects.select_related("directeur", "programme"), pk=pk)
    return render(request, "administration/candidat_detail.html", {"c": c})


@admin_requis
@require_POST
def programme_decision(request, pk):
    prog = get_object_or_404(Programme, pk=pk)
    if prog.statut != "attente":
        messages.warning(request, "Ce programme n’est pas en attente de validation.")
    elif request.POST.get("action") == "valider":
        valider_programme(prog, request.user)
        messages.success(request, f"Programme de la liste « {prog.candidature.nom} » validé.")
    elif request.POST.get("action") == "rejeter":
        motif = request.POST.get("motif", "").strip()
        if not motif:
            messages.error(request, "Indiquez un motif de rejet pour que le candidat puisse corriger son programme.")
            return redirect("adm:candidat_detail", pk=prog.candidature_id)
        rejeter_programme(prog, request.user, motif)
        messages.success(request, f"Programme de la liste « {prog.candidature.nom} » rejeté.")
    return redirect("adm:candidat_detail", pk=prog.candidature_id)


# ---------- Électeurs ----------
@admin_requis
def electeurs(request):
    e = get_election_active()
    qs = CustomUser.objects.filter(role="etudiant")
    if e:
        qs = qs.annotate(inscrit=Exists(InscriptionElectorale.objects.filter(election=e, electeur=OuterRef("pk"))),
                         a_vote=Exists(InscriptionElectorale.objects.filter(election=e, electeur=OuterRef("pk"), a_voter=True)))
    q, compte, vote, filiere = (request.GET.get(k, "").strip() for k in ("q", "compte", "vote", "filiere"))
    if q:
        qs = qs.filter(Q(matricule__icontains=q) | Q(last_name__icontains=q) | Q(first_name__icontains=q))
    if compte in ("approuve", "en_attente", "refuse"):
        qs = qs.filter(statut=compte)
    if filiere:
        qs = qs.filter(filiere=filiere)
    if e and vote in ("oui", "non"):
        qs = qs.filter(a_vote=(vote == "oui"))
    sans_inscription = (CustomUser.objects.filter(role="etudiant", statut="approuve", is_active=True)
                        .exclude(inscriptions__election=e).count() if e else 0)
    return render(request, "administration/electeurs.html", {
        "page": _page(request, qs.order_by("last_name", "matricule")), "election": e, "q": q, "compte": compte, "vote": vote,
        "filiere": filiere, "filieres": FILIERES, "sans_inscription": sans_inscription})


@admin_requis
def electeur_nouveau(request):
    form = CompteAdminForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        user, mdp = creer_etudiant(request.user, get_election_active(), matricule=d["matricule"], first_name=d["first_name"],
                                   last_name=d["last_name"], email=d["email"], filiere=d["filiere"])
        return _identifiants(request, "Étudiant créé et inscrit sur la liste électorale", user, mdp, "adm:electeurs")
    return render(request, "administration/compte_form.html", {"form": form, "titre": "Nouvel électeur", "retour": "adm:electeurs",
                  "sous_titre": "Crée un compte étudiant approuvé et l’inscrit à l’élection en cours.", "bouton": "Créer l’électeur", "lien_import": True})


@admin_requis
def electeurs_import(request):
    form = ImportForm(request.POST or None, request.FILES or None)
    rapport = None
    if request.method == "POST" and form.is_valid():
        simulation = form.cleaned_data["simulation"]
        try:
            rapport = importer_electeurs(form.cleaned_data["fichier"].read(), request.user, get_election_active(), simulation)
        except ValidationError as exc:
            form.add_error("fichier", exc)
        else:
            if not simulation and rapport["identifiants"]:
                request.session["identifiants_import"] = rapport["identifiants"]
    return render(request, "administration/import.html", {"form": form, "rapport": rapport})


@admin_requis
def import_identifiants(request):
    lignes = request.session.pop("identifiants_import", None)
    if not lignes:
        messages.warning(request, "Ce fichier n’est plus disponible : il n’est proposé qu’une fois, juste après l’import.")
        return redirect("adm:electeurs_import")
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="identifiants-electeurs.csv"'
    resp.write("\ufeff")
    w = csv.writer(resp, delimiter=";")
    w.writerow(["matricule", "nom", "prenom", "mot_de_passe_temporaire"])
    w.writerows(lignes)
    return resp


@admin_requis
def import_modele(request):
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="modele-import-electeurs.csv"'
    resp.write("\ufeffmatricule;nom;prenom;email;filiere\nE2601;Diallo;Aminata;aminata.diallo@exemple.sn;Licence Informatique Big Data\n")
    return resp


@admin_requis
@require_POST
def electeurs_inscrire(request):
    e = get_election_active()
    qs = CustomUser.objects.filter(role="etudiant", statut="approuve", is_active=True).exclude(inscriptions__election=e)
    messages.success(request, f"{inscrire_electeurs(e, qs, request.user)} étudiant(s) inscrit(s) sur la liste électorale." if e else "Aucune élection.")
    return redirect("adm:electeurs")


@admin_requis
@require_POST
def reinitialiser(request, pk):
    u = get_object_or_404(CustomUser, pk=pk, role__in=["directeur", "etudiant"])
    retour = "adm:candidats" if u.role == "directeur" else "adm:electeurs"
    return _identifiants(request, "Mot de passe réinitialisé", u, reinitialiser_mot_de_passe(request.user, u), retour)


@admin_requis
@require_POST
def activation(request, pk):
    u = get_object_or_404(CustomUser, pk=pk, role__in=["directeur", "etudiant"])
    u.is_active = not u.is_active
    u.save(update_fields=["is_active"])
    journaliser(request.user, "compte_active" if u.is_active else "compte_desactive", u.username)
    messages.success(request, f"Compte {'réactivé' if u.is_active else 'désactivé'} : {u.nom_complet}.")
    return redirect("adm:candidats" if u.role == "directeur" else "adm:electeurs")


# ---------- Élection ----------
@admin_requis
def election(request, nouvelle=False):
    e = None if nouvelle else get_election_active()
    verrou = bool(e and Bulletin.objects.filter(election=e).exists())
    form = ElectionForm(request.POST or None, instance=e)
    if verrou:
        for f in form.fields.values():
            f.disabled = True
    if request.method == "POST" and not verrou and form.is_valid():
        obj = form.save()
        journaliser(request.user, "election_enregistree", obj.nom)
        messages.success(request, "Le calendrier de l’élection est enregistré.")
        return redirect("adm:tableau")
    return render(request, "administration/election_form.html", {"form": form, "election": e, "verrou": verrou, "nouvelle": nouvelle or e is None})


# ---------- Résultats, export, journal ----------
@admin_requis
def resultats(request):
    e = get_election_active()
    ctx = {"election": e}
    if e:
        s = suivi(e, request.user)
        ctx.update(s=s, phase_label=LIBELLES[s["phase"]], echeance=prochaine_echeance(e))
    return render(request, "administration/resultats.html", ctx)


@admin_requis
def export_resultats(request):
    e = get_election_active()
    if not e:
        return redirect("adm:resultats")
    s = suivi(e, request.user)
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="resultats-{e.pk}.csv"'
    resp.write("\ufeff")
    w = csv.writer(resp, delimiter=";")
    w.writerow([e.nom, "RESULTATS OFFICIELS" if s["phase"] == "clos" else "APERCU PROVISOIRE - NON PUBLIC"])
    w.writerow(["Inscrits", s["inscrits"]]); w.writerow(["Votants", s["votants"]]); w.writerow(["Participation (%)", s["taux"]]); w.writerow([])
    w.writerow(["Liste", "Voix", "Pourcentage des bulletins (%)"])
    for l in s["lignes"]:
        w.writerow([l["nom"], l["n"], l["pct"]])
    w.writerow([]); w.writerow(["Filiere", "Inscrits", "Votants", "Participation (%)"])
    for f in s["par_filiere"]:
        w.writerow([f["nom"], f["inscrits"], f["votants"], f["taux"]])
    journaliser(request.user, "export_resultats", "officiel" if s["phase"] == "clos" else "provisoire")
    return resp


@admin_requis
def proces_verbal(request):
    e = get_election_active()
    if not e:
        return redirect("adm:resultats")
    return render(request, "administration/proces_verbal.html", {"election": e, "s": suivi(e, request.user)})


@admin_requis
def journal(request):
    q = request.GET.get("q", "").strip()
    qs = JournalAudit.objects.select_related("acteur")
    if q:
        qs = qs.filter(Q(action__icontains=q) | Q(detail__icontains=q) | Q(acteur__username__icontains=q))
    return render(request, "administration/journal.html", {"page": _page(request, qs, 30), "q": q})
