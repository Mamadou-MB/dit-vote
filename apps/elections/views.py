from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from apps.campagnes.models import Candidature
from apps.campagnes.selectors import candidatures_votables

from .models import InscriptionElectorale
from .selectors import get_election_active
from .services import LIBELLES, etapes, phase, prochaine_echeance


@login_required
def accueil(request):
    e = get_election_active()
    ctx = {"election": e}
    if e:
        p = phase(e)
        ins = InscriptionElectorale.objects.filter(election=e)
        inscrits, votants = ins.count(), ins.filter(a_voter=True).count()
        ctx.update(phase=p, phase_label=LIBELLES[p], etapes=etapes(e), echeance=prochaine_echeance(e),
                   candidatures=candidatures_votables(e), inscrits=inscrits, votants=votants,
                   taux=round(100 * votants / inscrits, 1) if inscrits else 0,
                   inscrit=ins.filter(electeur=request.user).first())
        if request.user.role == "directeur":
            ctx["ma_candidature"] = Candidature.objects.filter(election=e, directeur=request.user).select_related("programme").first()
    return render(request, "elections/accueil.html", ctx)
