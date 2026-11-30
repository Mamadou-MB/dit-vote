from django.urls import path

from . import views

app_name = "vote"
urlpatterns = [path("", views.bulletin, name="bulletin"), path("merci/", views.merci, name="merci")]
