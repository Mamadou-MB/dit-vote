from django.db import transaction

from apps.elections.models import InscriptionElectorale
from apps.elections.services import phase

from .models import Bulletin


class VoteError(Exception):
    pass


@transaction.atomic
def enregistrer_bulletin(electeur, election, candidature=None):
    if phase(election) != "vote":
        raise VoteError("Le vote n’est pas ouvert.")
    ins = InscriptionElectorale.objects.select_for_update().filter(election=election, electeur=electeur).first()
    if ins is None:
        raise VoteError("Vous n’êtes pas inscrit sur la liste électorale.")
    if ins.a_voter:
        raise VoteError("Vous avez déjà voté.")
    if candidature and candidature.programme.statut != "valide":
        raise VoteError("Liste non éligible.")
    Bulletin.objects.create(election=election, candidature=candidature)
    ins.a_voter = True
    ins.save(update_fields=["a_voter"])
