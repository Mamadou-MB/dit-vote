from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse
from django.urls import include, path

def robots_txt(request):
    return HttpResponse("User-agent: *\nAllow: /\nDisallow: /administration/\n", content_type="text/plain")


urlpatterns = [
    path("robots.txt", robots_txt),
    path(settings.ADMIN_URL, include("apps.administration.urls")),
    path("", include("apps.comptes.urls")),
    path("", include("apps.elections.urls")),
    path("campagnes/", include("apps.campagnes.urls")),
    path("vote/", include("apps.vote.urls")),
    path("resultats/", include("apps.resultats.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
