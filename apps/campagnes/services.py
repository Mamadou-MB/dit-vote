from apps.elections.services import journaliser, phase


class ProgrammeVerrouille(Exception):
    pass


def soumettre_programme(programme, acteur):
    """Soumission/modification : uniquement pendant la période de campagne."""
    if phase(programme.candidature.election) != "campagne":
        raise ProgrammeVerrouille("Le programme n’est modifiable que pendant la campagne.")
    programme.statut = "attente"
    programme.motif_rejet = ""
    programme.save()
    journaliser(acteur, "programme_soumis", programme.candidature.nom)


def valider_programme(programme, acteur):
    programme.statut = "valide"
    programme.save(update_fields=["statut"])
    journaliser(acteur, "programme_valide", programme.candidature.nom)


def rejeter_programme(programme, acteur, motif=""):
    programme.statut = "rejete"
    programme.motif_rejet = motif
    programme.save(update_fields=["statut", "motif_rejet"])
    journaliser(acteur, "programme_rejete", programme.candidature.nom)


def creer_candidat(acteur, election, *, matricule, first_name, last_name, email, nom_liste):
    """Crée en une opération : le compte du directeur de campagne, sa liste et un programme vide."""
    from django.db import transaction

    from apps.comptes.models import CustomUser
    from apps.comptes.services import mot_de_passe_temporaire

    from .models import Candidature, Programme

    mdp = mot_de_passe_temporaire()
    with transaction.atomic():
        user = CustomUser.objects.create_user(username=matricule, password=mdp, email=email, first_name=first_name,
                                              last_name=last_name, role="directeur", matricule=matricule,
                                              mdp_temporaire=True)
        cand = Candidature.objects.create(election=election, directeur=user, nom=nom_liste)
        Programme.objects.create(candidature=cand)
        journaliser(acteur, "candidat_cree", f"{nom_liste} ({matricule})")
    return user, cand, mdp
