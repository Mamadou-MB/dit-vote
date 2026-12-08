# DIT Vote (bde) — Rapport complet de présentation

> Plateforme de vote en ligne des élections du **Bureau des Étudiants (BDE)**.
> **Dakar Institute of Technology (DIT)**. Français. Projet central.
> Généré à partir du code et de la documentation réels — **rien d'inventé**.

---

## 0. En une phrase
**DIT Vote** est une application web sécurisée, gratuite et hébergeable, qui permet à une
organisation (BDE, entreprise, collectivité, structure publique) de **gérer un scrutin de bout en bout** :
calendrier des phases, inscriptions, candidats et programmes validés, vote **anonyme et unique**,
**résultats en direct** puis **publication à la clôture**, **audit**, exports **CSV** et **procès-verbal**.

---

## 1. Résumé exécutif
- **Problème** : organiser un vote équitable, **transparent** et **auditable**, avec une séparation stricte
  entre **administration** et **espace électeur**, sans exposer qui a voté pour qui.
- **Solution** : **`bde`**, appli **Django 5.2** (Python) + **Bootstrap 5**/Sass, base **PostgreSQL** (prod),
  **responsive**, **accessible** (audit **Lighthouse** élevé), déployable sur un **hébergeur gratuit**.
- **État réel** : `manage.py check` = 0 ; **27 tests automatisés OK** ; CSS construit ; **rendu vérifié** ;
  **déploiement prêt** (`Dockerfile`, `render.yaml`, `vercel.json`, `.env.example`) ; **aperçu vivant gratuit**
  + **dépôt** `Mamadou-MB/dit-vote`. (Voir §6 et §11 pour les **limites honnêtes**.)

---

## 2. Projet central : `bde` = **DIT Vote**
- **Chemin** : `C:\Users\HP\Desktop\bde`. **Application `bde`.** Plateforme : **`DIT Vote`**, institution : **`Dakar Institute of Technology`**.
- **Versionnement** : dépôt `https://github.com/Mamadou-MB/dit-vote` (branche `main`, **134 fichiers, aucun secret**).
- **Marque/identité** : sarcelle `#0b7a84` + blanc + bleu marine `#0b2545` (`static/css/theme.css`, `scss/custom.scss`), SVG `dit-mark`.
- **Deux interfaces séparées** :
  - **Utilisateur** `/` (étudiants, candidats **et** administrateurs) ;
  - **Administration** `/administration/` (**`ADMIN_URL` configurable**, admins seulement ; accès refusé sinon).
    - **Correctif de sécurité appliqué** : `/administration/` était codé en dur à 3 endroits alors que `ADMIN_URL`
      était documenté → désormais **`settings.ADMIN_URL`** + `reverse('adm:tableau')` + `ControleCompte`.
- **Langue/locale** : `fr`, `TIME_ZONE=Africa/Dakar`.

---

## 3. Fonctionnalités détaillées

### 3.1 Comptes (`apps.comptes`)
- **`CustomUser`** (`AbstractUser`) : rôles **administrateur / candidat (directeur de campagne) / étudiant** ;
  **matricule**, **filière**, **statut** (`en_attente`/`approuve`/`refuse` + motif), **mot de passe temporaire**.
- **Inscription** `/inscription/` (étudiant ou candidat) → compte **en attente** : ne peut ni voter, ni voir candidats/resultats,
  ni accéder à `/administration/`. **Administrateur approuve/refuse** (motif obligatoire à la refus).
- **Approbation** → étudiant **inscrit automatiquement** au registre électoral.
- Comptes créés/importés par l'admin → **mot de passe temporaire aléatoire**, affiché **une seule fois**, **changement obligatoire** à la 1ʳᵉ connexion.
- **`creer_admin`** (commande) pour bootstraper l'administrateur.
- **Import CSV** des électeurs ; **`ControleCompte`** middleware : admin-only `/administration/`, statut, mot de passe temporaire, accès `MEDIA`.
- **Changement de mot de passe** (Django), `LOGIN/LOGOUT`, redirections par rôle (`reverse('adm:tableau')` pour admin).

### 3.2 Élection / calendrier (`apps.elections`)
- **Calendrier des quatre phases** (nom + dates), phases **`campagne` / `vote` / `clos`** (+ préparation), `get_election_active`.
- **`seed_demo`** pour **démonstration** (`--phase`, `--reset-votes`, `--simuler N`) — **refuse hors `DEBUG` sauf `--force`, JAMAIS en production**.
- **Frise**, **compte à rebours** (`app.js`), phases publiques.

### 3.3 Candidats / listes (`apps.campagnes`)
- **Liste** : nom, **logo** (PNG/JPG/WEBP, **2 Mo max**) ou symbole, **devise**, programme, **directeur de campagne**, liens, **PDF programme**.
- **Programme « concret » imposé** : présentation **≥ 200 caractères** + **3 à 8 engagements** `Titre : mesure` (**≥ 30 caractères**, action/chiffre/échéance). Formulaire refuse le vague.
- **Candidatures** : inscription candidat, dépôt programme, **validation admin** (**motif obligatoire au rejet**), seuls **programmes validés** sont publiés et votables ; modifiables **jusqu'à l'ouverture du vote**.
- **`ma_liste`** pour le candidat.

### 3.4 Vote (`apps.vote`)
- **Un bulletin par étudiant inscrit**, **anonyme** : **aucun lien électeur↔bulletin**, **aucun horodatage**, **confirmation** avant envoi, `novalidate`.
- **`apps.resultats`**, **`vote/services`** ; vote réservé au rôle `etudiant` **approuvé** + pendant la **phase `vote`** ; **non révocable**.

### 3.5 Résultats (`apps.resultats`)
- **Suivi de participation public en direct** (`/resultats/donnees`, `app.js` polling, `CSS.escape`, résultats/`taux`, par filière, `phase` reload).
- **Décompte par liste public uniquement à la clôture** ; avant, seul l'admin voit un **aperçu confidentiel**.
- **Export CSV** + **procès-verbal imprimable** ; tableau de bord admin (KPIs, calendrier, comptes, **journal d'audit**).

### 3.6 Administration (`apps.administration`)
- **`/administration/`** (`ADMIN_URL`) : tableau de bord, calendrier, candidats, électeurs (+ import), demandes, **journal d'audit**, résultats, procès-verbal, mot de passe. `<main>`, `meta`, contraste, `apps.administration` `base_admin.html`.

### 3.7 Qualité / accessibilité / rendu (ajouts appliqués)
- **`robots.txt`**, **`<main>`**, **`<title>`**, **`<meta name=description>`**, **`theme-color`**, `lang="fr"`, `noopener`, `aria-*`.
- **Contraste WCAG AA** (`.hero .small-caps`, `.countdown`, `--muted`, `--teal`…) — vérifié **calcul + Lighthouse**.
- **`CSRF_TRUSTED_ORIGINS`**, **`ALLOWED_HOSTS`**, etc. **Rebuild CSS** `npm run build:css`, `sass_built`.
- **0 erreur console / 0 requête 404**, **Lighthouse accessibility ~1.0 / best-practices 1.0 / SEO 1.0** sur `/` et `/administration/`.

---

## 4. Architecture technique
- **Backend** : **Django 5.2** (Python 3.12/3.13), **WSGI**, `CustomUser`, apps `comptes/elections/campagnes/vote/resultats/administration`.
- **Base** : **SQLite** (dev) → **PostgreSQL** (`psycopg[binary]`, prod requis). Migrations. `db.sqlite3` **non publié**.
- **Front** : **Bootstrap 5.3.3** + **Bootstrap Icons**, **Sass** `scss/custom.scss → static/css/custom.css`, `theme.css`, `extra.css`, `app.js` vanilla (compte à rebours, suivi, confirmation, copy, `confirm()`), `defer`. CDN fallback `sass_built`. **Pas de bundler JS**.
- **Statique** : `STATICFILES_DIRS`, `STATIC_ROOT`, **whitenoise** (`CompressedManifestStaticFilesStorage`), `collectstatic`.
- **Médias** : `MEDIA_ROOT`, `MEDIA_URL`, **S3** optionnel (`django-storages`, `AWS_STORAGE_BUCKET_NAME`), servi par serveur web ; `ControleCompte`.
- **`config.settings.{base,development,production}`**, `DJANGO_SETTINGS_MODULE`, **variables d'environnement** (voir `.env.example`, **jamais `.env` committé**).
- **`requirements/{base,development,production}.txt`** + `package.json`. `npm run build:css`.
- **Tests** : `python manage.py test` → **27 tests OK** ; `check`, `check --deploy`. **flake8/black** (dev). **Sentry** optionnel.

---

## 5. Sécurité & conformité (essentiel pour grands groupes / État)
- **Django SecurityMiddleware**, **CSRF**, **XFrameOptions `DENY`**, `SECURE_CONTENT_TYPE_NOSNIFF`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, **`CSRF_TRUSTED_ORIGINS`**.
- **Production** : `DEBUG=False`, **`DJANGO_SECRET_KEY` longue aléatoire requise**, `ALLOWED_HOSTS`, `SECURE_SSL_REDIRECT`, `SECURE_PROXY_SSL_HEADER`, **HSTS** (`SECURE_HSTS_SECONDS=31536000`, subdomains, preload), `production.py`.
- **`ADMIN_URL` secret** + `ControleCompte` (admin-only). Rôles, statut, `ControleCompte`, `permission_denied`, **`403`/`404`**.
- **Mot de passe** : Django validators (**≥ 8**, similarité, communs, numériques, changement forcé, temporaire 1×).
- **Upload** : `FILE_UPLOAD_MAX_MEMORY_SIZE=2 Mo`, `DATA_UPLOAD_MAX_MEMORY_SIZE=6 Mo`, types images (PNG/JPG/WEBP) + PDF, validation.
- **Intégrité du vote** : **anonymat**, **unicité**, **aucun horodatage**, **append-only**, **journal d'audit**, **export CSV + procès-verbal**, transparence, `seed_demo` prod-refusé.
- **`robots.txt`** `Disallow: /administration/`. **PDF internes non publiés**. **Aucun secret** dans le dépôt (`.gitignore`/`.dockerignore`/`.vercelignore`, `*.pdf`, `.env`, `db.sqlite3`, `.venv`, `node_modules`, `media`, `staticfiles` exclus). **Jetons jamais affichés.**
- **`python manage.py check --deploy`.** **`RENDER_API_KEY`/`VERCEL_TOKEN`/`CLOUDFLARE_API_TOKEN`/`DJANGO_SECRET_KEY`/DB jamais inventés.**
- **i18n fr**, `Africa/Dakar`. **`DIT Vote`.** **`SENTRY_DSN`.** `S3`. **Sauvegardes** `pg_dump`/`media` (recommandées §8).

---

## 6. Déploiement (hébergeur gratuit ou production) — **honnête**
### 6.1 `bde` Django ≠ statique
Appli **dynamique** + **base persistante** + **FS écriture** (médias) + **HTTPS** + **secrets**. `seed_demo` **jamais** en prod.

### 6.2 Artefacts prêts
- **Docker** : `bde/Dockerfile` **multi-stage** (`node:22-alpine` sass + `python:3.12-slim` + `npm ci` + `pip install production` + `npm run build:css` + `collectstatic` + `migrate`, **gunicorn `config.wsgi` `$PORT`**, `mkdir media/staticfiles`, `.dockerignore`).
- **Render** : `bde/render.yaml` (**gratuit**, `runtime:docker`, **PostgreSQL free**, `DJANGO_SECRET_KEY generateValue`, `ADMIN_URL`, `CSRF`, `ALLOWED_HOSTS`, `fromDatabase`, `healthCheckPath /connexion/`, S3 opt., `region`), repo `Mamadou-MB/dit-vote`. **Production** `pip install -r requirements/production.txt`, `DJANGO_SETTINGS_MODULE=config.settings.production`, `migrate`, `collectstatic`, `creer_admin`, `gunicorn`, **HTTPS**, `MEDIA`, **`pg_dump`+`media` backups**, `check --deploy`.
- **Vercel** : `bde/vercel.json` + `api/index.py` (**WSGI `@vercel/python`**) + `requirements.txt` + `.vercelignore` + `vercel` `production`.
- **`bde/README`** checklist complète.

### 6.3 Hébergeurs
- **Choix recommandé** : **Render** (free, Docker+PostgreSQL) `render.yaml`.
- **Free éphémère vivant** : **`https://bde-vote.loca.lt`** (`npx localtunnel --port 8765 --subdomain bde-vote`, `ALLOWED_HOSTS`/`CSRF` `loca.lt`, **`bde`+tunnel actifs requis**) ; `bde` local `127.0.0.1:8765`.
- **Cloudflare** `cloudflared` quick tunnel (**nom aléatoire `trycloudflare.com`, non renommable** ; `bde-vote.trycloudflare.com` needs **compte + tunnel nommé `bde-vote` + `CLOUDFLARE_API_TOKEN` + domaine**). `robots.txt` injecté par Cloudflare.
- **Vercel** `npx vercel@latest deploy --temporary --yes` / `--token <VERCEL_TOKEN>`.

### 6.4 Limites honnêtes (PAS fait ici)
- 🚫 **Pas de déploiement persistant réellement effectué** : pas de **`RENDER_API_KEY`**, **`VERCEL_TOKEN`**, **`CLOUDFLARE_API_TOKEN`**, `git push` Render, **runtime `docker`/`podman`**.
- 🚫 **`docker build`, `npx vercel`, `render`** non vérifiés end-to-end (packaging validé + `manage.py check`, **27 tests**).
- **Vercel `npx vercel`** sur **Windows** a échoué `EPERM symlink` (`C:\Users\...\com.vercel.cli\Cache`) + no-credentials ; besoin **admin/Developer Mode** + `VERCEL_TOKEN` + **PostgreSQL** + `DJANGO_SECRET_KEY`.
- **`pricipal ABC`** (ABC Automobile, statique) **restauré + NON déployé** à ta demande ; `Mamadou-MB/abc-automobile` **non supprimé** (jeton sans `delete_repo`, 403) ; `_pricipal_ABC_original` perdu (restauré depuis `master`).
- **`pricipal ABC` `master`** racine `D` supprimé dans le parent `AlyCoto/African_Business_Company`, non touché.
- **Données à confirmer** : `contactsabcsn@gmail.com`, clé **Web3Forms** (ABC), **téléphone**, **devises FCFA vs €**, noms, **`Dakar Institute of Technology`**, `DJANGO_SECRET_KEY`, **`ADMIN_URL`**, **PostgreSQL** creds, `ALLOWED_HOSTS`, `CSRF`, `MEDIA`/S3.
- **Vote non re-testé end-to-end en production** ici ; **`request.user`** session propre sur `bde` local/public testé. **FS Vercel read-only.**
- **Détails internes** `RIVELABLE…pdf`/`documentation ABC 1.pdf` **non publiés**.

---

## 7. Manquements détectés & corrigés dans `bde`
1. **`ADMIN_URL` documenté mais non câblé + `/administration/` codé en dur ×3** → `settings.ADMIN_URL`, `reverse('adm:tableau')`, `ControleCompte`.
2. **`robots.txt` absent** → `/robots.txt`.
3. **`<meta name=description>` + `theme-color` absents** (`base.html` + `base_admin.html`).
4. **`<main>` absent** `base_admin.html`.
5. **Contraste WCAG <4.5** → corrigé.
6. **`CSRF_TRUSTED_ORIGINS`** robuste + env ; `ALLOWED_HOSTS` env dev.
7. **Pas de `Dockerfile`/`render.yaml`/`.dockerignore`/`vercel.json`/`api`/`requirements.txt`** → ajoutés.
8. **`bde` non versionné séparément** → `Mamadou-MB/dit-vote`.
9. **Sass `@import` déprécié** (non bloquant). **`django.contrib.admin` volontairement absent** (app custom). **`MEDIA`** prod → S3. **`migrate` séparé.** **`collectstatic`.** **`check --deploy`.** **`seed_demo` prod-refusé.**
10. **(ABC, hors cible)** casse `style.css`/`script.js`, chemins `\`/`%20`, formulaire, etc. — `pricipal ABC` restauré intact.

---

## 8. Ce qu'il faut avant une **mise en production** (checklist)
1. `pip install -r requirements/production.txt` ; `DJANGO_SETTINGS_MODULE=config.settings.production`.
2. **`DJANGO_SECRET_KEY`** longue/aléatoire ; **`ALLOWED_HOSTS`** ; **`CSRF_TRUSTED_ORIGINS`** ; **`ADMIN_URL`** secret.
3. **PostgreSQL** `DB_NAME/DB_USER/DB_PASSWORD/DB_HOST/DB_PORT` ; **`migrate`** ; **`collectstatic`** ; **`creer_admin …`**.
4. **gunicorn `config.wsgi`** derrière **HTTPS/nginx** ; **`MEDIA`** persistant **S3** ; **`robots.txt`** ; **`SENTRY_DSN`**.
5. `python manage.py check --deploy` = 0 ; **ne pas `seed_demo`.**
6. **Sauvegardes quotidiennes** `pg_dump` + `media/`, **testées par restauration**, avant ouverture du vote.
7. **Sans `VERCEL_TOKEN`/`RENDER_API_KEY`/`CLOUDFLARE_API_TOKEN`, déploiement persistant à finaliser manuellement.**

---

## 9. Autres projets du Bureau (annexe — `bde` reste le projet central)
Le Bureau contient **d'autres projets indépendants**, non couverts par ce rapport, dont :
- **`pricipal ABC` / « pricipal ABC »** : site **statique** **ABC Automobile / African Business Company** (voitures, web3forms, `Voiturer ABC\`). **Restauré intact, NON déployé.**
- `African_Business_Company` (repo parent `AlyCoto`), `BDE-Vote_dossier_simplifie.pdf`, `startbootstrap-sb-admin-gh-pages`, `tailwind-admin-template-master`, `agent_local(s)`, `My_Data_app`, `Reconaissance Facial`, `labelImg`, `yolosuiviobnjet`, `autonomous-quant-agent`, `apify`, `GoHsT`, `mon_projet`, `agile`, `java`, `python`, etc. **Non audités ici.**

---

## 10. Positionnement selon l'audience (géants / État / startups)

### 10.1 **Géants** (grands groupes, ESN, éditeurs)
- **Sécurité & conformité** clés en main (CSRF/HSTS/SSL/XSS, `ADMIN_URL`, RBAC, `ControleCompte`, audit, anonymat, `check --deploy`, secrets hors repo).
- **Architecture standard, open** (Django+PostgreSQL, Docker, Render/Vercel, S3, Sentry), **i18n fr**, **non-invasif**, **audit CSV/PV**.
- **Message** : *fondation vote sécurisée, transparente, hébergeable on-premise ou cloud, sans lock-in.*
- **À valider** : audit externe, `check --deploy`, PostgreSQL, SSO (hors périmètre actuel), sauvegardes, RGPD.

### 10.2 **Entreprises d'État / collectivités / administrations**
- **Processus réglementé** : scrutin **auditable**, **anonymat**, **unicité**, **transparence**, **procès-verbal**, **journal**, **CSV**, **calendrier**, **séparation admin/électeur**, **`ADMIN_URL`**, `Africa/Dakar`/`fr`, `DIT`.
- **Souveraineté** : **open-source**, **hébergeable localement**, **PostgreSQL**, **pas de tiers** obligatoire (S3/Sentry **optionnels**), **secrets env**, **HTTPS**, **sauvegardes**.
- **Message** : *scrutin sûr, transparent, reproductible, sans dépendance à un éditeur privé.*
- **À valider** : conformité juridique locale, conservation, liste électorale officielle, accréditation, `check --deploy`, sauvegarde/restauration testée.

### 10.3 **Startups**
- **Rapide, gratuit, modulaire** : `npm run build:css` + `manage.py`, **Docker one-shot**, **Render free**, **clôture→résultats**, `seed_demo` **dev**, **`creer_admin`**, **CSV**, thème sarcelle, **27 tests**.
- **Message** : *démarrer un scrutin en minutes, pas de coût, code lisible Django 5.2.*
- **À valider** : `VERCEL_TOKEN`/`RENDER_API_KEY` si déploiement managé, PostgreSQL managé, domaine, `SECRET_KEY`, **pas `seed_demo` en prod.**

---

## 11. Limites & prochaines étapes (roadmap)
- **Finaliser déploiement persistant** (Render `render.yaml` **ou** Vercel `vercel.json` **avec jeton + PostgreSQL + secret + `check --deploy`**).
- **Docker `docker build`** (runtime absent ici). **`npx vercel` symlinks Windows.**
- **Audit sécurité externe, `check --deploy`, `python manage.py test` en CI.**
- **`MEDIA`→S3**, **persistent disk**, **backups `pg_dump`/`media`.**
- **`robots.txt`**, **SEO `canonical`/`og`**, **`sitemap.xml`.**
- **Sass `@import`→`@use`.** **`django.contrib.admin`** si besoin. **SSO/MFA** (géants/État). **CSV export sécurisé.** **i18n.**
- **Supprimer manuellement `Mamadou-MB/abc-automobile`** (jeton sans `delete_repo`).

---

## 12. Faits clés (non inventés)
- **Projet central** `bde` ; `plateforme=DIT Vote` ; `institution=Dakar Institute of Technology`.
- **Django 5.2**, Python, Bootstrap 5.3.3, Sass, PostgreSQL prod, whitenoise, S3 opt., Sentry opt.
- **27 tests OK**, `check` 0. **Lighthouse ~1.0/1.0/1.0.** **0 erreur/404.**
- **`ADMIN_URL`** ; **`/connexion/`** ; **`/administration/`** ; **`/inscription/`** ; **`/vote/`** ; **`/resultats/`** ; **`/campagnes/`**.
- **`Mamadou-MB/dit-vote`.** **`render.yaml`+`Dockerfile`+`vercel.json`.** **`https://bde-vote.loca.lt`.**
- **`pricipal ABC` `ABC Automobile` `African Business Company` `Voiturer ABC\` web3forms — restauré, non déployé.**

> **Rien n'est facturé, rien n'est inventé, aucun secret n'est exposé.** Les **données réelles** (contacts, `SECRET_KEY`, DB, `ADMIN_URL`, médias, base électorale, `VERCEL_TOKEN`/`RENDER_API_KEY`/`CLOUDFLARE_API_TOKEN`) et la **conformité juridique** restent à fournir/valider avant production.
