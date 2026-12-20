# Imagen única para Railway (u otra plataforma con contenedores): Django sirve la API y el frontend
# compilado en el mismo dominio, como exigen las cookies de sesión.

# 1) Frontend: compila React con Vite
FROM node:22-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2) Backend: Django + gunicorn
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    FRONTEND_DIST=/app/frontend_dist CACHE_DIR=/app/.cache
RUN apt-get update \
    && apt-get install -y --no-install-recommends default-libmysqlclient-dev build-essential pkg-config \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements.lock backend/requirements-mysql.txt ./
RUN pip install --no-cache-dir -r requirements.lock -r requirements-mysql.txt
COPY backend/ ./
COPY --from=frontend /app/frontend/dist /app/frontend_dist
RUN useradd --create-home kotoduo && mkdir -p /app/.cache && chown kotoduo /app/.cache
USER kotoduo

# Al arrancar: aplica migraciones, carga etapas/áreas/roles (seed no crea usuarios en producción),
# crea el primer administrador (crear_admin) si se definieron DJANGO_SUPERUSER_USERNAME y DJANGO_SUPERUSER_PASSWORD,
# carga datos ficticios (cargar_demo) solo si se definió DEMO_PASSWORD,
# y levanta gunicorn en el puerto que asigna la plataforma.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py seed && python manage.py crear_admin && python manage.py cargar_demo && exec gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 3 --timeout 30 --access-logfile -"]
