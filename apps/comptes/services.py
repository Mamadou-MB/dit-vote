import secrets

from django.db import transaction

from apps.elections.services import inscrire_electeurs, journaliser

from .models import CustomUser

_ALPHABET = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sans 0/O/1/l/I


def mot_de_passe_temporaire(longueur=10):
    return "".join(secrets.choice(_ALPHABET) for _ in range(longueur))


def matricule_disponible(matricule):
    m = (matricule or "").strip()
    return not (CustomUser.objects.filter(username__iexact=m).exists()
                or CustomUser.objects.filter(matricule__iexact=m).exists())


@transaction.atomic
def creer_etudiant(acteur, election, *, matricule, first_name, last_name, email="", filiere=""):
    """Création par l'administrateur : compte approuvé, mot de passe temporaire à changer."""
    mdp = mot_de_passe_temporaire()
    user = CustomUser.objects.create_user(username=matricule, password=mdp, email=email, first_name=first_name,
                                          last_name=last_name, role="etudiant", matricule=matricule,
                                          filiere=filiere, mdp_temporaire=True)
    journaliser(acteur, "etudiant_cree", matricule)
    if election:
        inscrire_electeurs(election, [user], acteur)
    return user, mdp


def reinitialiser_mot_de_passe(acteur, user):
    mdp = mot_de_passe_temporaire()
    user.set_password(mdp)
    user.mdp_temporaire = True
    user.save(update_fields=["password", "mdp_temporaire"])
    journaliser(acteur, "mot_de_passe_reinitialise", user.username)
    return mdp


@transaction.atomic
def enregistrer_demande(election, *, matricule, first_name, last_name, email, filiere, password, type_compte, nom_liste=""):
    """Auto-inscription : le compte est créé « en attente » et ne sert à rien tant que l'administrateur ne l'a pas approuvé."""
    from apps.campagnes.models import Candidature, Programme

    role = "directeur" if type_compte == "candidat" else "etudiant"
    user = CustomUser.objects.create_user(username=matricule, password=password, email=email, first_name=first_name,
                                          last_name=last_name, role=role, matricule=matricule, filiere=filiere,
                                          statut="en_attente")
    if role == "directeur":
        cand = Candidature.objects.create(election=election, directeur=user, nom=nom_liste)
        Programme.objects.create(candidature=cand)
    journaliser(user, "demande_inscription", f"{role} {matricule}")
    return user


@transaction.atomic
def approuver(user, acteur, election):
    user.statut = "approuve"
    user.motif_refus = ""
    user.save(update_fields=["statut", "motif_refus"])
    if user.role == "etudiant" and election:
        inscrire_electeurs(election, [user], acteur)
    journaliser(acteur, "compte_approuve", user.username)


def refuser(user, acteur, motif=""):
    user.statut = "refuse"
    user.motif_refus = motif
    user.save(update_fields=["statut", "motif_refus"])
    journaliser(acteur, "compte_refuse", user.username)
