from django.contrib.auth import views as auth
from django.urls import path

from . import views

urlpatterns = [
    path("connexion/", views.ConnexionView.as_view(), name="login"),
    path("deconnexion/", auth.LogoutView.as_view(), name="logout"),
    path("inscription/", views.inscription, name="inscription"),
    path("mot-de-passe/", views.ChangementMotDePasse.as_view(), name="mot_de_passe"),
    path("mot-de-passe/ok/", auth.PasswordChangeDoneView.as_view(), name="mot_de_passe_ok"),
]
