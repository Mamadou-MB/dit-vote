from datetime import timedelta

from django.utils import timezone

from apps.elections.models import Election


def election(**delta):
    """Élection de test : par défaut le vote est ouvert."""
    n = timezone.now()
    d = dict(campagne_debut=-3, campagne_fin=-2, vote_debut=-1, vote_fin=1)
    d.update(delta)
    return Election.objects.create(nom="Test", **{k: n + timedelta(days=v) for k, v in d.items()})
