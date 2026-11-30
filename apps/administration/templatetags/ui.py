from django import template

register = template.Library()

ACTIONS = {
    "demande_inscription": "Demande d’inscription", "compte_approuve": "Compte approuvé", "compte_refuse": "Compte refusé",
    "candidat_cree": "Candidat créé", "etudiant_cree": "Étudiant créé", "import_electeurs": "Import d’électeurs",
    "mot_de_passe_reinitialise": "Mot de passe réinitialisé", "compte_active": "Compte réactivé",
    "compte_desactive": "Compte désactivé", "programme_soumis": "Programme soumis", "programme_valide": "Programme validé",
    "programme_rejete": "Programme rejeté", "logo_modifie": "Logo modifié", "election_enregistree": "Élection enregistrée",
    "export_resultats": "Export des résultats", "vote": "Vote enregistré", "inscription_electeurs": "Inscription sur la liste électorale",
}


@register.filter
def action_label(code):
    return ACTIONS.get(code, str(code).replace("_", " ").capitalize())


@register.simple_tag(takes_context=True)
def page_url(context, numero):
    q = context["request"].GET.copy()
    q["page"] = numero
    return "?" + q.urlencode()
