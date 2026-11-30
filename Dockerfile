# syntax=docker/dockerfile:1
# ---------------------------------------------------------
# DIT Vote (bde) – Django 5.2 + sass/bootstrap -> image production
#   docker build -t dit-vote .
#   docker run -p 8000:8000 --env-file .env dit-vote
# Production attend : DJANGO_SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS,
#   DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT (PostgreSQL), PORT.
# ---------------------------------------------------------

# ---- Stage 1 : assets front (sass -> static/css/custom.css) ----
FROM node:22-alpine AS frontend
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY scss ./scss
COPY static ./static
RUN npm run build:css

# ---- Stage 2 : application Django ----
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=config.settings.production \
    PORT=8000
WORKDIR /app

COPY requirements ./requirements
RUN pip install --no-cache-dir -r requirements/production.txt

COPY . .
COPY --from=frontend /app/static/css/custom.css /app/static/css/custom.css
COPY --from=frontend /app/static/css/custom.css.map /app/static/css/custom.css.map

RUN mkdir -p /app/media /app/staticfiles

EXPOSE 8000
# migrate + collectstatic au démarrage, puis gunicorn (PAS seed_demo en prod)
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && gunicorn config.wsgi --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 60"]
