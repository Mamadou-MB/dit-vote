from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Election(models.Model):
    nom = models.CharField(max_length=120)
    campagne_debut = models.DateTimeField()
    campagne_fin = models.DateTimeField()
    vote_debut = models.DateTimeField()
    vote_fin = models.DateTimeField()

    def clean(self):
        if not (self.campagne_debut < self.campagne_fin <= self.vote_debut < self.vote_fin):
            raise ValidationError("Dates incohérentes : campagne puis vote, dans cet ordre.")

    def __str__(self):
        return self.nom


class InscriptionElectorale(models.Model):
    election = models.ForeignKey(Election, on_delete=models.CASCADE)
    electeur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="inscriptions")
    a_voter = models.BooleanField(default=False)

    class Meta:
        unique_together = ("election", "electeur")


class JournalAudit(models.Model):
    date = models.DateTimeField(auto_now_add=True)
    acteur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=80)
    detail = models.TextField(blank=True)

    class Meta:
        ordering = ["-date"]
