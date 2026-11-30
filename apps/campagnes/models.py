from django.conf import settings
from django.db import models

from apps.elections.models import Election


class Candidature(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE, related_name="candidatures")
    nom = models.CharField("nom de la liste", max_length=80)
    directeur = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     limit_choices_to={"role": "directeur"})
    logo = models.ImageField("logo / symbole", upload_to="logos/", blank=True)
    slogan = models.CharField("devise", max_length=120, blank=True)

    def __str__(self):
        return self.nom


class Programme(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "brouillon", "Brouillon"
        ATTENTE = "attente", "En attente de validation"
        VALIDE = "valide", "Validé"
        REJETE = "rejete", "Rejeté"

    candidature = models.OneToOneField(Candidature, on_delete=models.CASCADE, related_name="programme")
    resume = models.TextField(blank=True)
    axes = models.TextField("axes (un par ligne)", blank=True)
    document = models.FileField(upload_to="programmes/", blank=True)
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.BROUILLON)
    motif_rejet = models.TextField(blank=True)

    @property
    def liste_axes(self):
        return [a for a in self.axes.splitlines() if a.strip()]

    @property
    def axes_detail(self):
        """Chaque axe est écrit « Titre : mesure concrète »."""
        out = []
        for a in self.liste_axes:
            titre, sep, mesure = a.partition(":")
            out.append({"titre": titre.strip(), "mesure": mesure.strip()} if sep else {"titre": "", "mesure": a.strip()})
        return out
