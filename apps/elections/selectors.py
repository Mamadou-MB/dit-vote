from .models import Election


def get_election_active():
    return Election.objects.order_by("-vote_debut").first()
