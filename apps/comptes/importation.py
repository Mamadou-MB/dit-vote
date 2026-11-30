"""Import CSV de la liste électorale (colonnes : matricule, nom, prenom, email, filiere)."""
import csv
import io
import unicodedata

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from apps.elections.services import inscrire_electeurs, journaliser

from .models import CustomUser
from .services import matricule_disponible, mot_de_passe_temporaire

ALIAS = {
    "matricule": "matricule", "nom": "last_name", "last_name": "last_name", "lastname": "last_name",
    "prenom": "first_name", "first_name": "first_name", "firstname": "first_name",
    "email": "email", "mail": "email", "courriel": "email", "e-mail": "email",
    "filiere": "filiere", "formation": "filiere",
}
MAX_LIGNES = 5000


def _norm(s):
    s = unicodedata.normalize("NFD", (s or "").strip().lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def _decoder(contenu):
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return contenu.decode(enc)
        except UnicodeDecodeError:
            continue
    raise ValidationError("Encodage du fichier non reconnu (utilisez UTF-8).")


def importer_electeurs(contenu, acteur, election, simulation=True):
    texte = _decoder(contenu)
    premiere = texte.splitlines()[0] if texte.strip() else ""
    delim = max(";,\t", key=premiere.count)
    lecteur = csv.reader(io.StringIO(texte), delimiter=delim)
    try:
        entetes = [ALIAS.get(_norm(h)) for h in next(lecteur)]
    except StopIteration:
        raise ValidationError("Le fichier est vide.")
    manquantes = {"matricule", "last_name", "first_name"} - set(entetes)
    if manquantes:
        raise ValidationError("Colonnes obligatoires absentes : matricule, nom, prenom.")
    rapport = {"crees": [], "ignores": [], "erreurs": [], "identifiants": [], "simulation": simulation}
    vus = set()
    with transaction.atomic():
        nouveaux = []
        for n, ligne in enumerate(lecteur, start=2):
            if not any(c.strip() for c in ligne):
                continue
            if n - 1 > MAX_LIGNES:
                rapport["erreurs"].append((n, f"Limite de {MAX_LIGNES} lignes dépassée."))
                break
            d = {k: (ligne[i].strip() if i < len(ligne) else "") for i, k in enumerate(entetes) if k}
            m = d.get("matricule", "").upper()
            if not m or not d.get("last_name") or not d.get("first_name"):
                rapport["erreurs"].append((n, "Matricule, nom et prénom sont obligatoires."))
                continue
            if d.get("email"):
                try:
                    validate_email(d["email"])
                except ValidationError:
                    rapport["erreurs"].append((n, f"Adresse e-mail invalide : {d['email']}"))
                    continue
            if m in vus or not matricule_disponible(m):
                rapport["ignores"].append((n, m))
                continue
            vus.add(m)
            mdp = mot_de_passe_temporaire()
            rapport["crees"].append((n, m, f"{d['last_name']} {d['first_name']}"))
            rapport["identifiants"].append((m, d["last_name"], d["first_name"], mdp))
            if not simulation:
                nouveaux.append(CustomUser.objects.create_user(
                    username=m, password=mdp, email=d.get("email", ""), first_name=d["first_name"],
                    last_name=d["last_name"], role="etudiant", matricule=m, filiere=d.get("filiere", ""),
                    mdp_temporaire=True))
        if not simulation:
            if election and nouveaux:
                inscrire_electeurs(election, nouveaux, acteur)
            journaliser(acteur, "import_electeurs", f"{len(nouveaux)} créés, {len(rapport['ignores'])} ignorés")
    return rapport
