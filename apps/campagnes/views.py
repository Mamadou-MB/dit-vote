from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from apps.comptes.decorators import role_requis
from apps.elections.selectors import get_election_active
from apps.elections.services import journaliser, phase

from .forms import LogoForm, ProgrammeForm
from .models import Candidature, Programme
from .selectors import candidatures_votables
from .services import ProgrammeVerrouille, soumettre_programme


@login_required
def liste(request):
    e = get_election_active()
    return render(request, "campagnes/liste.html", {"candidatures": candidatures_votables(e) if e else [], "election": e})


@login_required
def detail(request, pk):
    c = get_object_or_404(Candidature.objects.select_related("programme", "directeur"), pk=pk)
    visible = c.programme.statut == "valide" and c.directeur.statut == "approuve"
    if not visible and request.user.role != "admin" and c.directeur_id != request.user.pk:
        return redirect("campagnes:liste")
    return render(request, "campagnes/detail.html", {"c": c, "apercu": not visible})


@role_requis("directeur")
def ma_liste(request):
    e = get_election_active()
    cand = get_object_or_404(Candidature, directeur=request.user, election=e) if e else None
    if cand is None:
        return render(request, "campagnes/ma_liste.html", {"cand": None})
    prog, _ = Programme.objects.get_or_create(candidature=cand)
    p = phase(e)
    action = request.POST.get("action")
    logo_form = LogoForm(request.POST if action == "identite" else None, request.FILES if action == "identite" else None, instance=cand)
    prog_form = ProgrammeForm(request.POST if action == "programme" else None, request.FILES if action == "programme" else None, instance=prog)
    if request.method == "POST":
        if action == "identite" and p in ("vote", "clos"):
            messages.error(request, "L’identité visuelle ne peut plus être modifiée une fois le vote ouvert.")
        elif action == "identite" and logo_form.is_valid():
            logo_form.save()
            journaliser(request.user, "logo_modifie", cand.nom)
            messages.success(request, "Identité visuelle enregistrée.")
            return redirect("campagnes:ma_liste")
        elif action == "programme" and prog_form.is_valid():
            try:
                soumettre_programme(prog_form.save(commit=False), request.user)
                messages.success(request, "Programme envoyé à l’administration pour validation.")
                return redirect("campagnes:ma_liste")
            except ProgrammeVerrouille as exc:
                messages.error(request, str(exc))
    return render(request, "campagnes/ma_liste.html", {"cand": cand, "prog": prog, "phase": p, "logo_form": logo_form,
                                                       "prog_form": prog_form})
