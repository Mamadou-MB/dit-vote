from django.test import TestCase
from django.urls import reverse

from apps.campagnes.models import Candidature, Programme
from apps.comptes.models import CustomUser
from apps.elections.models import InscriptionElectorale
from apps.elections.tests.helpers import election
from apps.resultats.services import ResultatsIndisponibles, calculer_resultats, suivi
from apps.vote.models import Bulletin


class SuiviTests(TestCase):
    def setUp(self):
        self.e = election()  # vote en cours
        self.admin = CustomUser.objects.create_superuser("ADMIN", "a@a.sn", "x", role="admin")
        self.etu = CustomUser.objects.create_user("E1", password="x", role="etudiant", filiere="IA")
        d = CustomUser.objects.create_user("D", role="directeur")
        self.c = Candidature.objects.create(election=self.e, nom="Nova", directeur=d)
        Programme.objects.create(candidature=self.c, statut="valide")
        InscriptionElectorale.objects.create(election=self.e, electeur=self.etu, a_voter=True)
        Bulletin.objects.create(election=self.e, candidature=self.c)

    def test_participation_publique_resultats_prives_avant_cloture(self):
        s = suivi(self.e, self.etu)
        self.assertEqual((s["inscrits"], s["votants"], s["taux"]), (1, 1, 100))
        self.assertFalse(s["visible"])
        self.assertEqual(s["lignes"], [])
        self.assertEqual(s["par_filiere"][0]["nom"], "IA")
        a = suivi(self.e, self.admin)
        self.assertTrue(a["visible"] and a["apercu"])
        self.assertEqual(a["lignes"][0]["n"], 1)
        with self.assertRaises(ResultatsIndisponibles):
            calculer_resultats(self.e)

    def test_publication_a_la_cloture(self):
        from datetime import timedelta
        from django.utils import timezone
        self.e.vote_fin = timezone.now() - timedelta(minutes=1)
        self.e.save()
        s = suivi(self.e, self.etu)
        self.assertTrue(s["visible"] and not s["apercu"])
        self.assertEqual(s["gagnant_nom"], "Nova")
        self.assertEqual(calculer_resultats(self.e)["total"], 1)

    def test_pages_et_api(self):
        self.client.force_login(self.etu)
        self.assertEqual(self.client.get(reverse("resultats:index")).status_code, 200)
        data = self.client.get(reverse("resultats:donnees")).json()
        self.assertEqual(data["lignes"], [])  # pas de fuite des résultats vers un étudiant
        self.client.logout()
        self.assertEqual(self.client.get(reverse("resultats:donnees")).status_code, 302)
