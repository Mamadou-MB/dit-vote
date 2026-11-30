from datetime import timedelta

from django.test import TestCase
from django.utils import timezone

from apps.campagnes.models import Candidature, Programme
from apps.comptes.models import CustomUser
from apps.elections.models import Election, InscriptionElectorale
from apps.vote.models import Bulletin
from apps.vote.services import VoteError, enregistrer_bulletin


class VoteTests(TestCase):
    def setUp(self):
        n = timezone.now()
        self.e = Election.objects.create(nom="T", campagne_debut=n - timedelta(days=3), campagne_fin=n - timedelta(days=2),
                                         vote_debut=n - timedelta(days=1), vote_fin=n + timedelta(days=1))
        d = CustomUser.objects.create_user("D", role="directeur")
        self.c = Candidature.objects.create(election=self.e, nom="X", directeur=d)
        Programme.objects.create(candidature=self.c, statut="valide")
        self.u = CustomUser.objects.create_user("E1", role="etudiant")
        InscriptionElectorale.objects.create(election=self.e, electeur=self.u)

    def test_vote_unique_et_anonyme(self):
        enregistrer_bulletin(self.u, self.e, self.c)
        with self.assertRaises(VoteError):
            enregistrer_bulletin(self.u, self.e, self.c)
        self.assertEqual(Bulletin.objects.count(), 1)
        self.assertNotIn("electeur", [f.name for f in Bulletin._meta.get_fields()])
