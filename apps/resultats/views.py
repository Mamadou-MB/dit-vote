from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render

from apps.elections.selectors import get_election_active
from apps.elections.services import LIBELLES, etapes, prochaine_echeance

from .services import suivi


@login_required
def index(request):
    e = get_election_active()
    ctx = {"election": e}
    if e:
        s = suivi(e, request.user)
        ctx.update(s=s, phase_label=LIBELLES[s["phase"]], etapes=etapes(e), echeance=prochaine_echeance(e))
    return render(request, "resultats/resultats.html", ctx)


@login_required
def donnees(request):
    e = get_election_active()
    if not e:
        return JsonResponse({"erreur": "Aucune élection."}, status=404)
    return JsonResponse(suivi(e, request.user))
