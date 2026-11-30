from django import forms

from config.forms import StyleMixin

from .models import Election

FORMAT = "%Y-%m-%dT%H:%M"


class ElectionForm(StyleMixin, forms.ModelForm):
    class Meta:
        model = Election
        fields = ("nom", "campagne_debut", "campagne_fin", "vote_debut", "vote_fin")
        labels = {"nom": "Nom de l’élection", "campagne_debut": "Début de la campagne", "campagne_fin": "Fin de la campagne",
                  "vote_debut": "Ouverture du vote", "vote_fin": "Clôture du vote"}
        widgets = {f: forms.DateTimeInput(attrs={"type": "datetime-local"}, format=FORMAT)
                   for f in ("campagne_debut", "campagne_fin", "vote_debut", "vote_fin")}

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        for f in ("campagne_debut", "campagne_fin", "vote_debut", "vote_fin"):
            self.fields[f].input_formats = [FORMAT, "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]
