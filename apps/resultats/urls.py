from django.urls import path

from . import views

app_name = "resultats"
urlpatterns = [path("", views.index, name="index"), path("donnees/", views.donnees, name="donnees")]
