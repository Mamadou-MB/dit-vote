from django.utils import timezone

from .models import InscriptionElectorale, JournalAudit

LIBELLES = {"avant": "Bientôt", "campagne": "Campagne en cours", "attente": "Validation des programmes",
            "vote": "Vote ouvert", "clos": "Scrutin clos"}


def phase(election, now=None):
    now = now or timezone.now()
    if now < election.campagne_debut:
        return "avant"
    if now <= election.campagne_fin:
        return "campagne"
    if now < election.vote_debut:
        return "attente"
    if now <= election.vote_fin:
        return "vote"
    return "clos"


def journaliser(acteur, action, detail=""):
    JournalAudit.objects.create(acteur=acteur, action=action, detail=detail)


def inscrire_electeurs(election, electeurs, acteur):
    existants = set(InscriptionElectorale.objects.filter(election=election).values_list("electeur_id", flat=True))
    neufs = [InscriptionElectorale(election=election, electeur=u) for u in electeurs
             if u.role == "etudiant" and u.pk not in existants]
    InscriptionElectorale.objects.bulk_create(neufs)
    journaliser(acteur, "inscription_electeurs", f"{len(neufs)} inscrits à {election}")
    return len(neufs)


ORDRE = ["campagne", "attente", "vote", "clos"]
ETAPES = [("campagne", "Campagne", "Présentation des programmes"),
          ("attente", "Validation", "Contrôle des programmes"),
          ("vote", "Vote", "Scrutin ouvert"),
          ("clos", "Résultats", "Proclamation")]


def etapes(election, now=None):
    """Frise des phases : chaque étape est terminée (done), en cours (current) ou à venir (todo)."""
    p = phase(election, now)
    idx = ORDRE.index(p) if p in ORDRE else -1
    debuts = {"campagne": election.campagne_debut, "attente": election.campagne_fin,
              "vote": election.vote_debut, "clos": election.vote_fin}
    return [{"cle": c, "n": i + 1, "libelle": lib, "sous": sous, "debut": debuts[c],
             "etat": "done" if i < idx else "current" if i == idx else "todo"}
            for i, (c, lib, sous) in enumerate(ETAPES)]


def prochaine_echeance(election, now=None):
    """(libellé, date) de la prochaine transition de phase, ou None si le scrutin est clos."""
    p = phase(election, now)
    return {"avant": ("Ouverture de la campagne", election.campagne_debut),
            "campagne": ("Fin de la campagne", election.campagne_fin),
            "attente": ("Ouverture du vote", election.vote_debut),
            "vote": ("Clôture du vote", election.vote_fin)}.get(p)
