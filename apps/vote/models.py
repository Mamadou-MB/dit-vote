import uuid

from django.db import models

from apps.campagnes.models import Candidature
from apps.elections.models import Election


class Bulletin(models.Model):
    """Anonyme par conception : AUCUN lien vers l’électeur, AUCUN horodatage."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    election = models.ForeignKey(Election, on_delete=models.PROTECT)
    candidature = models.ForeignKey(Candidature, null=True, blank=True, on_delete=models.PROTECT,
                                    related_name="bulletins")  # NULL = vote blanc
