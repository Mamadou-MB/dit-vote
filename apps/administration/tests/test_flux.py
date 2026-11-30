import io
import shutil
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from apps.campagnes.forms import ProgrammeForm
from apps.campagnes.models import Candidature, Programme
from apps.comptes.models import CustomUser
from apps.elections.management.commands.seed_demo import LISTES
from apps.elections.models import InscriptionElectorale
from apps.elections.tests.helpers import election

MEDIA = tempfile.mkdtemp()
INSCRIPTION = dict(first_name="Awa", last_name="Diop", matricule="e500", email="a@d.sn", filiere="Master Finance Digitale",
                   type_compte="etudiant", nom_liste="", password1="Tr3s-S3cret!x", password2="Tr3s-S3cret!x")


def png(taille=(400, 400)):
    b = io.BytesIO()
    Image.new("RGB", taille, (11, 122, 132)).save(b, "PNG")
    return SimpleUploadedFile("logo.png", b.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=MEDIA)
class Base(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA, ignore_errors=True)

    def setUp(self):
        self.e = election()
        self.admin = CustomUser.objects.create_user("ADMIN", password="x", role="admin", is_staff=True, is_superuser=True)
        self.etu = CustomUser.objects.create_user("E1", password="x", role="etudiant", matricule="E1")
        self.dir = CustomUser.objects.create_user("D1", password="x", role="directeur", matricule="D1")
        self.cand = Candidature.objects.create(election=self.e, directeur=self.dir, nom="Avenir")
        self.prog = Programme.objects.create(candidature=self.cand)


class SeparationDesInterfaces(Base):
    def test_seul_ladmin_entre_dans_ladministration(self):
        for u in (self.etu, self.dir):
            self.client.force_login(u)
            for name in ("adm:tableau", "adm:demandes", "adm:candidats", "adm:electeurs", "adm:election", "adm:journal"):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403, (u.role, name))
        self.client.force_login(self.admin)
        for name in ("adm:tableau", "adm:demandes", "adm:candidats", "adm:electeurs", "adm:election", "adm:journal", "adm:resultats"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_ladmin_voit_aussi_linterface_utilisateur(self):
        self.client.force_login(self.admin)
        for name in ("accueil", "campagnes:liste", "resultats:index"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_connexion_redirige_selon_le_role(self):
        r = self.client.post(reverse("login"), {"username": "ADMIN", "password": "x"})
        self.assertRedirects(r, "/administration/", fetch_redirect_response=False)
        self.client.logout()
        r = self.client.post(reverse("login"), {"username": "E1", "password": "x"})
        self.assertRedirects(r, reverse("accueil"), fetch_redirect_response=False)

    def test_pas_de_trace_du_framework_dans_les_pages(self):
        self.client.force_login(self.admin)
        for url in ("/", "/administration/", "/campagnes/", "/resultats/"):
            html = self.client.get(url).content.decode().lower()
            self.assertNotIn("django", html, url)
            self.assertNotIn("jazzmin", html, url)


class InscriptionEtApprobation(Base):
    def test_etudiant_en_attente_puis_approuve(self):
        r = self.client.post(reverse("inscription"), INSCRIPTION)
        self.assertRedirects(r, reverse("login"), fetch_redirect_response=False)
        u = CustomUser.objects.get(username="E500")
        self.assertEqual((u.role, u.statut), ("etudiant", "en_attente"))
        self.client.force_login(u)
        r = self.client.get(reverse("vote:bulletin"))
        self.assertContains(r, "en attente de validation")
        self.assertContains(self.client.get(reverse("resultats:index")), "en attente de validation")
        self.assertFalse(InscriptionElectorale.objects.filter(electeur=u).exists())
        # l'administrateur approuve : le compte devient opérationnel
        self.client.force_login(self.admin)
        self.client.post(reverse("adm:demande_approuver", args=[u.pk]))
        u.refresh_from_db()
        self.assertEqual(u.statut, "approuve")
        self.assertTrue(InscriptionElectorale.objects.filter(electeur=u, election=self.e).exists())
        self.client.force_login(u)
        self.assertContains(self.client.get(reverse("vote:bulletin")), "Confirmer mon vote")

    def test_demande_refusee(self):
        self.client.post(reverse("inscription"), INSCRIPTION)
        u = CustomUser.objects.get(username="E500")
        self.client.force_login(self.admin)
        self.client.post(reverse("adm:demande_refuser", args=[u.pk]), {"motif": "Non inscrit au DIT"})
        self.client.force_login(u)
        r = self.client.get(reverse("accueil"))
        self.assertContains(r, "pas été acceptée")
        self.assertContains(r, "Non inscrit au DIT")

    def test_candidat_cree_sa_liste_mais_nest_pas_votable(self):
        from datetime import timedelta
        from django.utils import timezone
        n = timezone.now()  # les candidatures ne sont ouvertes qu'avant le vote : on remet l'élection en campagne
        self.e.campagne_debut, self.e.campagne_fin = n - timedelta(days=1), n + timedelta(days=1)
        self.e.vote_debut, self.e.vote_fin = n + timedelta(days=2), n + timedelta(days=3)
        self.e.save()
        d = dict(INSCRIPTION, matricule="d500", type_compte="candidat", nom_liste="Horizon")
        self.client.post(reverse("inscription"), d)
        u = CustomUser.objects.get(username="D500")
        c = Candidature.objects.get(directeur=u)
        self.assertEqual((u.role, u.statut, c.nom, c.programme.statut), ("directeur", "en_attente", "Horizon", "brouillon"))
        from apps.campagnes.selectors import candidatures_votables
        c.programme.statut = "valide"; c.programme.save()
        self.assertNotIn(c, candidatures_votables(self.e))  # compte non approuvé
        u.statut = "approuve"; u.save()
        self.assertIn(c, candidatures_votables(self.e))

    def test_candidature_fermee_pendant_le_vote(self):
        d = dict(INSCRIPTION, matricule="d501", type_compte="candidat", nom_liste="Tardive")
        r = self.client.post(reverse("inscription"), d)  # l'élection de test est en phase de vote
        self.assertContains(r, "candidatures ne sont pas ouvertes")
        self.assertFalse(CustomUser.objects.filter(username="D501").exists())

    def test_matricule_et_mot_de_passe_valides(self):
        r = self.client.post(reverse("inscription"), dict(INSCRIPTION, matricule="e1"))
        self.assertContains(r, "déjà utilisé")
        r = self.client.post(reverse("inscription"), dict(INSCRIPTION, password1="12345678", password2="12345678"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(CustomUser.objects.filter(username="E500").exists())


class MotDePasseTemporaire(Base):
    def test_changement_obligatoire(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("adm:electeur_nouveau"), dict(first_name="M", last_name="B", matricule="e77", filiere="Master Finance Digitale"))
        u = CustomUser.objects.get(username="E77")
        self.assertTrue(u.mdp_temporaire)
        u.set_password("Temp-pass-1"); u.save()  # le vrai mot de passe temporaire n'est affiché qu'une fois
        self.client.force_login(u)
        self.assertRedirects(self.client.get(reverse("accueil")), reverse("mot_de_passe"), fetch_redirect_response=False)
        r = self.client.post(reverse("mot_de_passe"), {"old_password": "Temp-pass-1", "new_password1": "Nouveau-mdp-2026", "new_password2": "Nouveau-mdp-2026"})
        u.refresh_from_db()
        self.assertFalse(u.mdp_temporaire)
        self.assertEqual(self.client.get(reverse("accueil")).status_code, 200)


class LogoEtProgramme(Base):
    def test_logo_accepte_puis_affiche(self):
        e = election(campagne_debut=-1, campagne_fin=1, vote_debut=2, vote_fin=3)  # nouvelle élection : campagne en cours
        c = Candidature.objects.create(election=e, directeur=CustomUser.objects.create_user("D9", role="directeur", password="x"), nom="Nova")
        self.client.force_login(c.directeur)
        r = self.client.post(reverse("campagnes:ma_liste"), {"action": "identite", "slogan": "Pour tous", "logo": png()})
        self.assertEqual(r.status_code, 302)
        c.refresh_from_db()
        self.assertTrue(c.logo.name.startswith("logos/"))
        self.assertContains(self.client.get(reverse("campagnes:ma_liste")), c.logo.url)

    def test_logo_invalide_refuse(self):
        e = election(campagne_debut=-1, campagne_fin=1, vote_debut=2, vote_fin=3)
        c = Candidature.objects.create(election=e, directeur=CustomUser.objects.create_user("D9", role="directeur", password="x"), nom="Nova")
        self.client.force_login(c.directeur)
        faux = SimpleUploadedFile("logo.png", b"pas une image", content_type="image/png")
        self.assertEqual(self.client.post(reverse("campagnes:ma_liste"), {"action": "identite", "logo": faux}).status_code, 200)
        svg = SimpleUploadedFile("logo.svg", b"<svg onload=alert(1)/>", content_type="image/svg+xml")
        self.assertEqual(self.client.post(reverse("campagnes:ma_liste"), {"action": "identite", "logo": svg}).status_code, 200)
        c.refresh_from_db()
        self.assertFalse(c.logo)

    def test_logo_verrouille_pendant_le_vote(self):
        self.client.force_login(self.dir)  # phase de vote
        self.client.post(reverse("campagnes:ma_liste"), {"action": "identite", "logo": png()})
        self.cand.refresh_from_db()
        self.assertFalse(self.cand.logo)

    def test_exigences_du_programme(self):
        bon = {"resume": "x" * 200, "axes": "\n".join(["Titre un : une mesure concrète avec une échéance précise."] * 3)}
        self.assertTrue(ProgrammeForm(bon).is_valid())
        self.assertFalse(ProgrammeForm(dict(bon, resume="trop court")).is_valid())
        self.assertFalse(ProgrammeForm(dict(bon, axes="Un seul : engagement assez long pour passer le seuil minimal.")).is_valid())
        self.assertFalse(ProgrammeForm(dict(bon, axes="Sans titre\nDeux : mesure assez longue pour passer le seuil minimal\nTrois : mesure assez longue pour passer le seuil minimal")).is_valid())
        self.assertFalse(ProgrammeForm(dict(bon, axes="A : court\nB : court\nC : court")).is_valid())

    def test_programmes_de_demonstration_respectent_les_exigences(self):
        for l in LISTES:
            f = ProgrammeForm({"resume": l["resume"], "axes": "\n".join(l["axes"])})
            self.assertTrue(f.is_valid(), (l["nom"], f.errors))


class ImportElecteurs(Base):
    CSV = ("matricule;nom;prenom;email;filiere\nE601;Fall;Aminata;a@f.sn;Master Finance Digitale\n"
           "E602;Ba;Ibra;;Licence Informatique Big Data\nE1;Doublon;Existant;;\n;SansMatricule;X;;\nE603;Sy;Awa;pas-un-email;\n")

    def importer(self, simulation):
        self.client.force_login(self.admin)
        f = SimpleUploadedFile("liste.csv", self.CSV.encode("utf-8"), content_type="text/csv")
        data = {"fichier": f}
        if simulation:
            data["simulation"] = "on"
        return self.client.post(reverse("adm:electeurs_import"), data)

    def test_simulation_nenregistre_rien(self):
        r = self.importer(True)
        self.assertEqual(len(r.context["rapport"]["crees"]), 2)
        self.assertFalse(CustomUser.objects.filter(username="E601").exists())

    def test_import_reel(self):
        r = self.importer(False)
        rap = r.context["rapport"]
        self.assertEqual((len(rap["crees"]), len(rap["ignores"]), len(rap["erreurs"])), (2, 1, 2))
        u = CustomUser.objects.get(username="E601")
        self.assertTrue(u.mdp_temporaire and u.statut == "approuve")
        self.assertTrue(InscriptionElectorale.objects.filter(electeur=u, election=self.e).exists())
        # fichier des identifiants : une seule fois
        ok = self.client.get(reverse("adm:import_identifiants"))
        self.assertEqual(ok.status_code, 200)
        self.assertIn("E601", ok.content.decode())
        self.assertEqual(self.client.get(reverse("adm:import_identifiants")).status_code, 302)

    def test_fichier_sans_colonnes(self):
        self.client.force_login(self.admin)
        f = SimpleUploadedFile("x.csv", b"a;b\n1;2\n", content_type="text/csv")
        self.assertContains(self.client.post(reverse("adm:electeurs_import"), {"fichier": f}), "Colonnes obligatoires")


class AdministrationActions(Base):
    def test_creation_candidat(self):
        self.client.force_login(self.admin)
        r = self.client.post(reverse("adm:candidat_nouveau"), dict(first_name="Awa", last_name="Diop", matricule="d010", email="", nom_liste="Aurora"))
        self.assertEqual(r.status_code, 200)
        u = CustomUser.objects.get(username="D010")
        self.assertTrue(u.mdp_temporaire and Candidature.objects.filter(directeur=u, nom="Aurora").exists())

    def test_validation_et_rejet_exigent_un_motif(self):
        self.prog.statut = "attente"; self.prog.save()
        self.client.force_login(self.admin)
        self.client.post(reverse("adm:programme_decision", args=[self.prog.pk]), {"action": "rejeter", "motif": ""})
        self.prog.refresh_from_db()
        self.assertEqual(self.prog.statut, "attente")
        self.client.post(reverse("adm:programme_decision", args=[self.prog.pk]), {"action": "valider"})
        self.prog.refresh_from_db()
        self.assertEqual(self.prog.statut, "valide")

    def test_calendrier_valide_et_verrouille(self):
        from apps.vote.models import Bulletin
        self.client.force_login(self.admin)
        r = self.client.post(reverse("adm:election"), {"nom": "X", "campagne_debut": "2026-01-10T08:00", "campagne_fin": "2026-01-05T08:00",
                                                       "vote_debut": "2026-01-12T08:00", "vote_fin": "2026-01-13T08:00"})
        self.assertEqual(r.status_code, 200)  # incohérent : refusé
        Bulletin.objects.create(election=self.e)
        self.assertContains(self.client.get(reverse("adm:election")), "ne peut plus être modifié")

    def test_desactivation_bloque_la_connexion(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("adm:activation", args=[self.etu.pk]))
        self.client.logout()
        self.assertFalse(self.client.login(username="E1", password="x"))

    def test_seed_demo_reserve_au_developpement(self):
        with override_settings(DEBUG=False):
            with self.assertRaises(CommandError):
                call_command("seed_demo")
