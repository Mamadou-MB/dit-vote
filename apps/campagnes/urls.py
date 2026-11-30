from django.urls import path

from . import views

app_name = "campagnes"
urlpatterns = [
    path("", views.liste, name="liste"),
    path("ma-liste/", views.ma_liste, name="ma_liste"),
    path("<int:pk>/", views.detail, name="detail"),
]
