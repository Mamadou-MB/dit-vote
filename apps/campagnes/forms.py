from django import forms
from django.core.validators import FileExtensionValidator

from config.forms import StyleMixin

from .models import Candidature, Programme

TAILLE_MAX_LOGO = 2 * 1024 * 1024
RESUME_MIN, AXE_TITRE_MIN, AXE_MESURE_MIN, AXES_MIN, AXES_MAX = 200, 3, 30, 3, 8


class LogoForm(StyleMixin, forms.ModelForm):
    logo = forms.ImageField(label="Logo ou symbole de la liste", required=False,
                            validators=[FileExtensionValidator(["png", "jpg", "jpeg", "webp"])],
                            help_text="Formats PNG, JPG ou WEBP, 2 Mo maximum. Idéalement un carré d’au moins 400 x 400 pixels.")
    slogan = forms.CharField(label="Devise de la liste", max_length=120, required=False)

    class Meta:
        model = Candidature
        fields = ("logo", "slogan")

    def clean_logo(self):
        f = self.cleaned_data.get("logo")
        if f and hasattr(f, "size") and f.size > TAILLE_MAX_LOGO:
            raise forms.ValidationError("Le fichier dépasse 2 Mo.")
        return f


class ProgrammeForm(StyleMixin, forms.ModelForm):
    class Meta:
        model = Programme
        fields = ("resume", "axes", "document")
        labels = {"resume": "Présentation de la liste", "axes": "Engagements concrets", "document": "Programme complet (PDF, facultatif)"}
        widgets = {"resume": forms.Textarea(attrs={"rows": 6}), "axes": forms.Textarea(attrs={"rows": 8})}
        help_texts = {
            "resume": f"Présentez votre équipe, vos priorités et la façon dont vous rendrez compte (au moins {RESUME_MIN} caractères).",
            "axes": ("Un engagement par ligne, sous la forme « Titre : mesure concrète, avec un chiffre ou une échéance ». "
                     f"Exemple : Salle de révision : ouvrir une salle calme jusqu’à 21 heures pendant les examens. "
                     f"Minimum {AXES_MIN} engagements."),
        }

    def clean_resume(self):
        r = self.cleaned_data["resume"].strip()
        if len(r) < RESUME_MIN:
            raise forms.ValidationError(f"La présentation est trop courte ({len(r)} caractères sur {RESUME_MIN} minimum).")
        return r

    def clean_axes(self):
        lignes = [l.strip() for l in self.cleaned_data["axes"].splitlines() if l.strip()]
        if not AXES_MIN <= len(lignes) <= AXES_MAX:
            raise forms.ValidationError(f"Indiquez entre {AXES_MIN} et {AXES_MAX} engagements (un par ligne).")
        for i, l in enumerate(lignes, 1):
            titre, sep, mesure = l.partition(":")
            if not sep or len(titre.strip()) < AXE_TITRE_MIN:
                raise forms.ValidationError(f"Engagement {i} : écrivez-le sous la forme « Titre : mesure concrète ».")
            if len(mesure.strip()) < AXE_MESURE_MIN:
                raise forms.ValidationError(f"Engagement {i} : la mesure est trop vague ({AXE_MESURE_MIN} caractères minimum). Précisez une action, un chiffre ou une échéance.")
        return "\n".join(lignes)
