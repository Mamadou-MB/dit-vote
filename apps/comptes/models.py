from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrateur"
        DIRECTEUR = "directeur", "Candidat (directeur de campagne)"
        ETUDIANT = "etudiant", "Étudiant"

    class Statut(models.TextChoices):
        EN_ATTENTE = "en_attente", "En attente de validation"
        APPROUVE = "approuve", "Approuvé"
        REFUSE = "refuse", "Refusé"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.ETUDIANT)
    matricule = models.CharField(max_length=20, unique=True, null=True, blank=True)
    filiere = models.CharField("filière", max_length=80, blank=True)
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.APPROUVE)
    motif_refus = models.TextField(blank=True)
    mdp_temporaire = models.BooleanField("mot de passe temporaire", default=False)

    @property
    def nom_complet(self):
        return self.get_full_name() or self.username
