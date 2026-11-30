from django.conf import settings

from apps.comptes.models import CustomUser


def sass(request):
    ctx = {"sass_built": (settings.BASE_DIR / "static/css/custom.css").exists(), "plateforme": "DIT Vote",
           "institution": "Dakar Institute of Technology"}
    u = getattr(request, "user", None)
    if u is not None and u.is_authenticated and u.role == "admin" and request.path.startswith("/administration/"):
        ctx["nb_demandes"] = CustomUser.objects.filter(statut="en_attente").count()
    return ctx
