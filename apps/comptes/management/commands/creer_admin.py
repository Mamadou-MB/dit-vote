from getpass import getpass

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.comptes.models import CustomUser


class Command(BaseCommand):
    help = "Crée (ou met à jour) un compte administrateur. À utiliser pour le premier compte après déploiement."

    def add_arguments(self, parser):
        parser.add_argument("identifiant")
        parser.add_argument("--prenom", default="")
        parser.add_argument("--nom", default="")
        parser.add_argument("--email", default="")
        parser.add_argument("--password", default=None, help="Déconseillé : sera visible dans l'historique du terminal.")

    def handle(self, *a, identifiant, prenom, nom, email, password, **k):
        mdp = password or getpass("Mot de passe : ")
        if not password and mdp != getpass("Confirmer : "):
            raise CommandError("Les mots de passe ne correspondent pas.")
        try:
            validate_password(mdp)
        except ValidationError as e:
            raise CommandError(" ".join(e.messages))
        u, _ = CustomUser.objects.get_or_create(username=identifiant.upper())
        u.role, u.statut, u.is_active, u.is_staff, u.is_superuser = "admin", "approuve", True, True, True
        u.first_name, u.last_name, u.email, u.mdp_temporaire = prenom, nom, email, False
        u.set_password(mdp)
        u.save()
        self.stdout.write(self.style.SUCCESS(f"Administrateur {u.username} prêt."))
