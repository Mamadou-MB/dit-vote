import random
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.campagnes.models import Candidature, Programme
from apps.comptes.constantes import FILIERES
from apps.comptes.models import CustomUser
from apps.elections.models import Election, InscriptionElectorale
from apps.elections.services import inscrire_electeurs
from apps.vote.models import Bulletin

# Programmes de démonstration : ils respectent les exigences imposées aux vrais candidats
# (présentation d'au moins 200 caractères, au moins 3 engagements « Titre : mesure concrète »).
LISTES = [
    {"nom": "Avenir DIT", "slogan": "Préparer chaque étudiant à son premier emploi", "directeur": ("Awa", "Diop"),
     "resume": ("Notre liste veut rapprocher le DIT du monde professionnel. Nous nous engageons à organiser des rencontres "
                "régulières avec les entreprises, à faciliter l’accès aux stages et à renforcer les compétences pratiques "
                "des étudiants grâce à des ateliers animés par des professionnels. Chaque engagement est assorti d’une "
                "échéance et d’un bilan public présenté à la fin de chaque semestre."),
     "axes": ["Forum des métiers : organiser deux forums par an avec au moins quinze entreprises partenaires, le premier avant la fin du premier semestre.",
              "Banque de stages : créer une plateforme partagée des offres de stage, mise à jour chaque semaine avec l’administration du DIT.",
              "Ateliers CV et entretien : proposer un atelier par mois animé par un professionnel, avec simulation d’entretien pour trente étudiants à chaque session.",
              "Mentorat par les anciens : associer chaque étudiant de dernière année à un ancien du DIT pour un accompagnement de six mois.",
              "Bilan semestriel : publier un compte rendu chiffré de nos actions et de l’utilisation du budget du BDE à la fin de chaque semestre."]},
    {"nom": "Campus Connecté", "slogan": "Un campus qui fonctionne, pour tous", "directeur": ("Moussa", "Ndiaye"),
     "resume": ("Notre priorité est le quotidien des étudiants : connexion internet, espaces de travail et services sur le "
                "campus. Nous proposons des mesures simples, chiffrées et vérifiables, en lien direct avec la direction du "
                "DIT, afin que chaque étudiant puisse travailler et se restaurer dans de bonnes conditions toute l’année."),
     "axes": ["Wi-Fi fiable : demander à la direction un audit du réseau dans le premier mois et obtenir une couverture complète des salles de cours avant la fin du premier semestre.",
              "Salle de révision : ouvrir une salle de travail calme accessible jusqu’à 21 heures en période d’examens, avec des prises électriques pour tous les postes.",
              "Restauration abordable : négocier un menu étudiant à prix réduit auprès des restaurants proches du campus et afficher les tarifs chaque semaine.",
              "Boîte à suggestions numérique : mettre en place un formulaire en ligne et répondre à chaque demande sous sept jours.",
              "Matériel en prêt : constituer un stock de vingt chargeurs et adaptateurs en prêt gratuit au local du BDE."]},
    {"nom": "Solidarité et Vie Étudiante", "slogan": "Ensemble, chaque étudiant compte", "directeur": ("Fatou", "Sow"),
     "resume": ("Notre projet place la solidarité et la vie de campus au centre du mandat. Nous voulons que personne ne soit "
                "laissé de côté : accueil des nouveaux, entraide financière ponctuelle, activités culturelles et sportives "
                "régulières, ouvertes à toutes les filières et à tous les niveaux, avec un calendrier publié dès le début de l’année."),
     "axes": ["Accueil des nouveaux : organiser une semaine d’intégration avec le parrainage de chaque nouvel étudiant par un étudiant de deuxième année.",
              "Fonds d’entraide : créer un fonds alimenté par une partie des cotisations pour aider les étudiants en difficulté, géré par une commission de trois membres selon des règles publiées.",
              "Tournois sportifs : organiser un tournoi inter-filières par trimestre, avec au moins quatre disciplines dont le football et le basket.",
              "Soirées culturelles : programmer une soirée culturelle par mois mettant en valeur les talents des étudiants et leurs pays d’origine.",
              "Transparence du BDE : publier chaque mois les dépenses et les recettes du BDE sur la plateforme."]},
]
PRENOMS = ["Aminata", "Ibrahima", "Mariama", "Cheikh", "Khadija", "Ousmane", "Aïssatou", "Pape", "Nabou", "Abdou", "Coumba", "Modou"]
NOMS = ["Fall", "Diallo", "Ba", "Sarr", "Gueye", "Faye", "Seck", "Mbaye", "Thiam", "Cissé", "Kane", "Diouf"]


class Command(BaseCommand):
    help = ("DÉMONSTRATION UNIQUEMENT : crée des comptes et des programmes d'exemple. "
            "--phase campagne|vote|clos règle le calendrier ; --simuler N ajoute N votes.")

    def add_arguments(self, parser):
        parser.add_argument("--phase", choices=["campagne", "vote", "clos"], default=None)
        parser.add_argument("--reset-votes", action="store_true", help="Efface tous les bulletins.")
        parser.add_argument("--simuler", type=int, default=0, metavar="N")
        parser.add_argument("--force", action="store_true", help="Autorise l'exécution hors mode développement.")

    @transaction.atomic
    def handle(self, *a, phase=None, reset_votes=False, simuler=0, force=False, **k):
        if not settings.DEBUG and not force:
            raise CommandError("seed_demo est réservé à la démonstration (mode développement). Ajoutez --force pour passer outre.")
        now = timezone.now()
        e, _ = Election.objects.get_or_create(nom="Élection du BDE 2026", defaults=dict(
            campagne_debut=now - timedelta(days=1), campagne_fin=now + timedelta(days=1),
            vote_debut=now + timedelta(days=2), vote_fin=now + timedelta(days=4)))
        admin, _ = CustomUser.objects.get_or_create(username="ADMIN", defaults=dict(
            role="admin", is_staff=True, is_superuser=True, first_name="Administrateur", last_name="DIT"))
        admin.set_password("Admin-BDE-2026!")
        admin.save()
        for i, d in enumerate(LISTES, 1):
            u, _ = CustomUser.objects.get_or_create(username=f"D00{i}", defaults=dict(
                role="directeur", matricule=f"D00{i}", first_name=d["directeur"][0], last_name=d["directeur"][1]))
            u.set_password("Demo-BDE-2026!")
            u.statut, u.mdp_temporaire = "approuve", False
            u.save()
            c, _ = Candidature.objects.get_or_create(election=e, directeur=u, defaults={"nom": d["nom"]})
            c.nom, c.slogan = d["nom"], d["slogan"]
            c.save()
            Programme.objects.update_or_create(candidature=c, defaults=dict(
                resume=d["resume"], axes="\n".join(d["axes"]), statut="valide" if i != 3 else "attente"))
        for i in range(1, 25):
            m = f"E24{i:02d}"
            u, new = CustomUser.objects.get_or_create(username=m, defaults=dict(
                role="etudiant", matricule=m, first_name=PRENOMS[(i - 1) % 12], last_name=NOMS[(i * 5) % 12]))
            if new:
                u.set_password("Demo-BDE-2026!")
            u.filiere = FILIERES[(i - 1) % 4]
            u.statut, u.mdp_temporaire = "approuve", False
            u.save()
        for m, pr, nm in (("E2501", "Mamadou", "Barry"), ("E2502", "Rokhaya", "Camara")):  # demandes à approuver
            u, new = CustomUser.objects.get_or_create(username=m, defaults=dict(
                role="etudiant", matricule=m, first_name=pr, last_name=nm, statut="en_attente", filiere=FILIERES[1]))
            if new:
                u.set_password("Demo-BDE-2026!")
                u.save()
        inscrire_electeurs(e, CustomUser.objects.filter(role="etudiant", statut="approuve"), None)
        if phase:
            if phase == "campagne":
                e.campagne_debut, e.campagne_fin = now - timedelta(days=2), now + timedelta(days=1)
                e.vote_debut, e.vote_fin = now + timedelta(days=2), now + timedelta(days=4)
            elif phase == "vote":
                e.campagne_debut, e.campagne_fin = now - timedelta(days=4), now - timedelta(days=1)
                e.vote_debut, e.vote_fin = now - timedelta(hours=1), now + timedelta(days=2)
                Programme.objects.filter(candidature__election=e).update(statut="valide")
            else:
                e.campagne_debut, e.campagne_fin = now - timedelta(days=8), now - timedelta(days=5)
                e.vote_debut, e.vote_fin = now - timedelta(days=4), now - timedelta(hours=1)
                Programme.objects.filter(candidature__election=e).update(statut="valide")
            e.save()
        if reset_votes or (phase and simuler):
            Bulletin.objects.filter(election=e).delete()
            InscriptionElectorale.objects.filter(election=e).update(a_voter=False)
        if simuler:
            cands = list(Candidature.objects.filter(election=e, programme__statut="valide"))
            if not cands:
                self.stdout.write("Aucune liste validée : simulation ignorée.")
            else:
                ins = list(InscriptionElectorale.objects.filter(election=e, a_voter=False).order_by("?")[:simuler])
                for x in ins:
                    Bulletin.objects.create(election=e, candidature=random.choices(cands + [None], weights=[5, 3, 2][:len(cands)] + [1])[0])
                    x.a_voter = True
                    x.save(update_fields=["a_voter"])
                self.stdout.write(f"{len(ins)} votes simulés.")
        self.stdout.write("OK. ADMIN / Admin-BDE-2026! ; D001..D003 et E2401..E2424 / Demo-BDE-2026!")
