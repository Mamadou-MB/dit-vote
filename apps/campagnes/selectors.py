from .models import Candidature, Programme


def candidatures_votables(election):
    """Listes dont le programme est validé et dont le directeur a un compte approuvé."""
    return (Candidature.objects.filter(election=election, programme__statut="valide", directeur__statut="approuve")
            .select_related("programme", "directeur"))


def programmes_en_attente(election):
    return Programme.objects.filter(candidature__election=election, statut="attente")
