from django.db.models import Count, Q

from apps.campagnes.selectors import candidatures_votables
from apps.elections.models import InscriptionElectorale
from apps.elections.services import phase
from apps.vote.models import Bulletin


class ResultatsIndisponibles(Exception):
    pass


def _pct(n, total):
    return round(100 * n / total, 1) if total else 0


def _lignes(election):
    total = Bulletin.objects.filter(election=election).count()
    lignes = [{"cle": str(c.pk), "nom": c.nom, "n": c.n}
              for c in candidatures_votables(election).annotate(n=Count("bulletins")).order_by("-n", "nom")]
    lignes.append({"cle": "blanc", "nom": "Votes blancs", "blanc": True,
                   "n": Bulletin.objects.filter(election=election, candidature__isnull=True).count()})
    for l in lignes:
        l["pct"] = _pct(l["n"], total)
    return lignes, total


def calculer_resultats(election):
    """Résultats officiels : uniquement après la clôture du scrutin."""
    if phase(election) != "clos":
        raise ResultatsIndisponibles("Les résultats seront publiés à la clôture du scrutin.")
    lignes, total = _lignes(election)
    inscrits = InscriptionElectorale.objects.filter(election=election)
    part = _pct(inscrits.filter(a_voter=True).count(), inscrits.count())
    return {"lignes": lignes, "total": total, "participation": part}


def suivi(election, user=None):
    """Tableau de bord du scrutin. Participation : visible par tous.
    Résultats par liste : publics à la clôture, aperçu confidentiel pour l'administrateur avant."""
    p = phase(election)
    ins = InscriptionElectorale.objects.filter(election=election)
    inscrits = ins.count()
    votants = ins.filter(a_voter=True).count()
    par_filiere = []
    for r in (ins.values("electeur__filiere")
              .annotate(n=Count("id"), v=Count("id", filter=Q(a_voter=True))).order_by("electeur__filiere")):
        par_filiere.append({"nom": r["electeur__filiere"] or "Non renseignée", "inscrits": r["n"],
                            "votants": r["v"], "taux": _pct(r["v"], r["n"])})
    est_admin = getattr(user, "role", None) == "admin"
    visible = p == "clos" or est_admin
    data = {"phase": p, "inscrits": inscrits, "votants": votants, "abstention": inscrits - votants,
            "taux": _pct(votants, inscrits), "par_filiere": par_filiere, "visible": visible,
            "apercu": visible and p != "clos", "lignes": [], "total": 0, "gagnant": None, "gagnant_nom": "", "egalite": False}
    if visible:
        data["lignes"], data["total"] = _lignes(election)
        if p == "clos":
            cands = [l for l in data["lignes"] if not l.get("blanc")]
            if cands and cands[0]["n"] > 0:
                if len(cands) > 1 and cands[1]["n"] == cands[0]["n"]:
                    data["egalite"] = True
                else:
                    data["gagnant"] = cands[0]["cle"]
                    data["gagnant_nom"] = cands[0]["nom"]
    return data
