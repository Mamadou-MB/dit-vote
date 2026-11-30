from django.contrib import messages
from django.shortcuts import redirect, render

from apps.campagnes.selectors import candidatures_votables
from apps.comptes.decorators import role_requis
from apps.elections.models import InscriptionElectorale
from apps.elections.selectors import get_election_active
from apps.elections.services import phase, prochaine_echeance

from .services import VoteError, enregistrer_bulletin


@role_requis("etudiant")
def bulletin(request):
    e = get_election_active()
    cands = candidatures_votables(e) if e else []
    if request.method == "POST":
        choix = request.POST.get("choix", "")
        try:
            cand = None
            if choix != "blanc":
                cand = cands.filter(pk=int(choix)).first() if choix.isdigit() else None
                if not cand:
                    raise VoteError("Choix invalide.")
            enregistrer_bulletin(request.user, e, cand)
            return redirect("vote:merci")
        except VoteError as exc:
            messages.error(request, str(exc))
    ins = InscriptionElectorale.objects.filter(election=e, electeur=request.user).first() if e else None
    return render(request, "vote/bulletin.html", {"candidatures": cands, "election": e, "inscrit": ins,
                                                  "phase": phase(e) if e else None,
                                                  "echeance": prochaine_echeance(e) if e else None})


@role_requis("etudiant")
def merci(request):
    return render(request, "vote/merci.html")
