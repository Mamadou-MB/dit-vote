from django.conf import settings
from django.shortcuts import redirect, render
from django.views.defaults import permission_denied

LIBRES = ("/connexion/", "/deconnexion/", "/inscription/")


class ControleCompte:
    """Trois règles, appliquées à chaque requête d'un utilisateur connecté :
    1. l'espace /administration/ est réservé au rôle administrateur ;
    2. un compte en attente ou refusé n'accède à rien d'autre qu'à sa page d'état ;
    3. un mot de passe temporaire doit être changé avant toute autre action."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        u = request.user
        if u.is_authenticated:
            chemin = request.path
            if chemin.startswith("/" + settings.ADMIN_URL) and u.role != "admin":
                return permission_denied(request, None)
            if chemin.startswith("/" + settings.MEDIA_URL):
                return self.get_response(request)
            if u.statut != "approuve" and chemin not in LIBRES:
                return render(request, "comptes/statut.html", {"compte": u})
            if u.mdp_temporaire and chemin not in LIBRES + ("/mot-de-passe/",):
                return redirect("mot_de_passe")
        return self.get_response(request)
