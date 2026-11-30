from django.contrib import messages
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy

from apps.elections.selectors import get_election_active
from apps.elections.services import phase

from .forms import InscriptionForm
from .services import enregistrer_demande


class ConnexionView(LoginView):
    """Chaque rôle arrive sur sa page : l'administrateur sur l'administration, les autres sur l'accueil."""
    redirect_authenticated_user = True

    def get_redirect_url(self):
        url = super().get_redirect_url()
        return "" if url == "/" else url

    def get_default_redirect_url(self):
        u = self.request.user
        return reverse("adm:tableau") if u.is_authenticated and u.role == "admin" else reverse_lazy("accueil")


class ChangementMotDePasse(PasswordChangeView):
    success_url = reverse_lazy("mot_de_passe_ok")

    def form_valid(self, form):
        r = super().form_valid(form)
        if self.request.user.mdp_temporaire:
            self.request.user.mdp_temporaire = False
            self.request.user.save(update_fields=["mdp_temporaire"])
        return r


def inscription(request):
    if request.user.is_authenticated:
        return redirect("accueil")
    election = get_election_active()
    form = InscriptionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        if d["type_compte"] == "candidat" and (not election or phase(election) in ("vote", "clos")):
            form.add_error("type_compte", "Les candidatures ne sont pas ouvertes actuellement.")
        else:
            enregistrer_demande(election, matricule=d["matricule"], first_name=d["first_name"], last_name=d["last_name"],
                                email=d["email"], filiere=d["filiere"], password=d["password1"],
                                type_compte=d["type_compte"], nom_liste=d["nom_liste"].strip())
            messages.success(request, "Votre demande est enregistrée. Votre compte sera utilisable dès qu’un administrateur l’aura approuvé.")
            return redirect("login")
    return render(request, "comptes/inscription.html", {"form": form})
