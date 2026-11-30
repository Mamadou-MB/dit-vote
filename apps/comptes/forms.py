from django import forms
from django.contrib.auth.password_validation import validate_password

from config.forms import StyleMixin

from .constantes import FILIERES
from .services import matricule_disponible

CHOIX_FILIERE = [("", "Choisir…")] + [(f, f) for f in FILIERES]


class CompteBaseForm(StyleMixin, forms.Form):
    first_name = forms.CharField(label="Prénom", max_length=150)
    last_name = forms.CharField(label="Nom", max_length=150)
    matricule = forms.CharField(label="Matricule (sert d’identifiant)", max_length=20)
    email = forms.EmailField(label="Adresse e-mail", required=False)

    def clean_matricule(self):
        m = self.cleaned_data["matricule"].strip().upper()
        if not matricule_disponible(m):
            raise forms.ValidationError("Ce matricule est déjà utilisé.")
        return m


class InscriptionForm(CompteBaseForm):
    TYPES = [("etudiant", "Étudiant : je souhaite voter"), ("candidat", "Candidat : je dirige une liste")]
    type_compte = forms.ChoiceField(label="Type de compte", choices=TYPES, widget=forms.RadioSelect, initial="etudiant")
    filiere = forms.ChoiceField(label="Filière", choices=CHOIX_FILIERE)
    nom_liste = forms.CharField(label="Nom de la liste (candidats uniquement)", max_length=80, required=False)
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    password2 = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.fields["email"].required = True

    def clean(self):
        d = super().clean()
        if d.get("type_compte") == "candidat" and not d.get("nom_liste", "").strip():
            self.add_error("nom_liste", "Indiquez le nom de votre liste.")
        if d.get("password1") and d["password1"] != d.get("password2"):
            self.add_error("password2", "Les deux mots de passe ne correspondent pas.")
        elif d.get("password1"):
            try:
                validate_password(d["password1"])
            except forms.ValidationError as e:
                self.add_error("password1", e)
        return d


class CompteAdminForm(CompteBaseForm):
    """Création d'un compte par l'administrateur."""
    filiere = forms.ChoiceField(label="Filière", choices=CHOIX_FILIERE, required=False)


class CandidatAdminForm(CompteBaseForm):
    nom_liste = forms.CharField(label="Nom de la liste", max_length=80)
