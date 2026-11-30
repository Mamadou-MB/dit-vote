from django import forms

from config.forms import StyleMixin


class ImportForm(StyleMixin, forms.Form):
    fichier = forms.FileField(label="Fichier CSV des étudiants")
    simulation = forms.BooleanField(label="Simulation : vérifier le fichier sans rien enregistrer", required=False, initial=True)

    def clean_fichier(self):
        f = self.cleaned_data["fichier"]
        if f.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Le fichier dépasse 5 Mo.")
        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError("Le fichier doit être au format CSV.")
        return f
