# DIT Vote — Élections du BDE · Dakar Institute of Technology

Application web de vote en ligne avec **deux interfaces séparées** :

| Interface | Adresse | Qui y accède |
|---|---|---|
| **Administration** | `/administration/` | Administrateurs uniquement |
| **Utilisateur** | `/` | Étudiants, candidats **et** administrateurs |

Un étudiant ou un candidat qui tente d'ouvrir `/administration/` reçoit « Accès refusé ». Un administrateur arrive sur l'administration après connexion et peut ouvrir l'interface utilisateur à tout moment (« Voir l'espace utilisateur »).

## Installation (Windows, PowerShell)
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements/development.txt
npm install
npm run build:css
python manage.py migrate
python manage.py runserver        # http://127.0.0.1:8000
```
Mac / Linux : activer l'environnement avec `source .venv/bin/activate`.

## Démarrer avec des données réelles (sans démonstration)
```powershell
python manage.py creer_admin MON-IDENTIFIANT --prenom Prénom --nom Nom --email moi@dit.sn
```
Connectez-vous ensuite sur `/connexion/`, puis dans l'administration :
1. **Calendrier de l'élection** : nom et dates des quatre phases.
2. **Candidats** : créer les candidats (ou les laisser s'inscrire eux-mêmes).
3. **Électeurs** : importer la liste officielle (CSV) ou laisser les étudiants créer leur compte.

## Démarrer avec la démonstration
```powershell
python manage.py migrate
python manage.py seed_demo --phase vote --simuler 14
```
| Rôle | Identifiant | Mot de passe |
|---|---|---|
| Administrateur | `ADMIN` | `Admin-BDE-2026!` |
| Candidats | `D001`, `D002`, `D003` | `Demo-BDE-2026!` |
| Étudiants | `E2401` à `E2424` | `Demo-BDE-2026!` |
| Demandes en attente (à approuver) | `E2501`, `E2502` | `Demo-BDE-2026!` |

Phases de démonstration :
```powershell
python manage.py seed_demo --phase campagne                  # dépôt des programmes
python manage.py seed_demo --phase vote --reset-votes        # vote ouvert, compteurs à zéro
python manage.py seed_demo --phase vote --simuler 14         # + 14 votes simulés
python manage.py seed_demo --phase clos --simuler 20         # scrutin clos, résultats publiés
```
`seed_demo` refuse de s'exécuter hors mode développement (sauf `--force`) : ne l'utilisez jamais en production.

## Fonctionnement
**Comptes**
- Un étudiant ou un candidat crée son compte sur `/inscription/`. Le compte est *en attente* : il ne peut ni voter, ni consulter les candidats, ni voir les résultats.
- L'administrateur approuve ou refuse (avec motif) dans **Demandes d'inscription**. À l'approbation, un étudiant est inscrit automatiquement sur la liste électorale.
- Les comptes créés par l'administrateur (ou importés) reçoivent un mot de passe temporaire aléatoire, affiché une seule fois, à changer à la première connexion.

**Candidats**
- Chaque liste a un **logo ou symbole** (PNG, JPG ou WEBP, 2 Mo maximum) et une devise, modifiables jusqu'à l'ouverture du vote.
- Le programme doit être **concret** : présentation d'au moins 200 caractères et 3 à 8 engagements écrits « Titre : mesure concrète » (au moins 30 caractères de mesure, avec une action, un chiffre ou une échéance). Le formulaire refuse tout programme plus vague.
- L'administrateur valide ou rejette (motif obligatoire) ; seuls les programmes validés sont publiés et votables.

**Vote et résultats**
- Un bulletin par étudiant inscrit, anonyme (aucun lien électeur / bulletin, aucun horodatage), avec confirmation avant envoi.
- Le suivi de la participation est public et s'actualise en direct. Le décompte par liste n'est public qu'à la clôture ; avant, seul l'administrateur voit un aperçu confidentiel.
- L'administration propose l'export CSV et un procès-verbal imprimable.

## Identité visuelle
Couleurs : sarcelle (dominante), blanc, bleu marine. Tout est dans `static/css/theme.css`. Pour la version compilée, reporter les mêmes valeurs en tête de `scss/custom.scss` puis relancer `npm run build:css`.

## Déploiement (liste de contrôle)
1. `pip install -r requirements/production.txt` et `DJANGO_SETTINGS_MODULE=config.settings.production`.
2. Variables d'environnement : `DJANGO_SECRET_KEY` (longue, aléatoire), `ALLOWED_HOSTS` (ex. `vote.dit.sn`), `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (base **PostgreSQL**).
3. `python manage.py migrate`, `python manage.py collectstatic`, puis `python manage.py creer_admin ...`.
4. Servir l'application avec `gunicorn config.wsgi` derrière HTTPS (nginx, Caddy…). Servir aussi le dossier `media/` (logos et programmes PDF) par le serveur web, ou configurer un stockage S3 (`AWS_STORAGE_BUCKET_NAME`).
5. `python manage.py check --deploy` ne doit plus signaler d'avertissement.
6. **Sauvegardes** : sauvegarde quotidienne de la base PostgreSQL (`pg_dump`) et du dossier `media/`, testée par une restauration, avant l'ouverture du vote.
7. Ne jamais lancer `seed_demo` en production.

## Tests
```powershell
python manage.py test
```
