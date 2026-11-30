from django.urls import path

from . import views as v

app_name = "adm"
urlpatterns = [
    path("", v.tableau, name="tableau"),
    path("demandes/", v.demandes, name="demandes"),
    path("demandes/approuver-etudiants/", v.demandes_etudiants_approuver, name="demandes_etudiants_approuver"),
    path("demandes/<int:pk>/approuver/", v.demande_approuver, name="demande_approuver"),
    path("demandes/<int:pk>/refuser/", v.demande_refuser, name="demande_refuser"),
    path("candidats/", v.candidats, name="candidats"),
    path("candidats/nouveau/", v.candidat_nouveau, name="candidat_nouveau"),
    path("candidats/<int:pk>/", v.candidat_detail, name="candidat_detail"),
    path("programmes/<int:pk>/decision/", v.programme_decision, name="programme_decision"),
    path("electeurs/", v.electeurs, name="electeurs"),
    path("electeurs/nouveau/", v.electeur_nouveau, name="electeur_nouveau"),
    path("electeurs/inscrire/", v.electeurs_inscrire, name="electeurs_inscrire"),
    path("electeurs/import/", v.electeurs_import, name="electeurs_import"),
    path("electeurs/import/identifiants.csv", v.import_identifiants, name="import_identifiants"),
    path("electeurs/import/modele.csv", v.import_modele, name="import_modele"),
    path("comptes/<int:pk>/reinitialiser/", v.reinitialiser, name="reinitialiser"),
    path("comptes/<int:pk>/activation/", v.activation, name="activation"),
    path("election/", v.election, name="election"),
    path("election/nouvelle/", v.election, {"nouvelle": True}, name="election_nouvelle"),
    path("resultats/", v.resultats, name="resultats"),
    path("resultats/export.csv", v.export_resultats, name="export_resultats"),
    path("resultats/proces-verbal/", v.proces_verbal, name="proces_verbal"),
    path("journal/", v.journal, name="journal"),
]
