#!/bin/sh
set -eu

mkdir -p "${MEDIA_ROOT:-/app/media}" "${STATIC_ROOT:-/app/staticfiles}"

if [ -n "${DATABASE_URL:-}" ]; then
  echo "Waiting for PostgreSQL..."
  until python -c 'import django; django.setup(); from django.db import connection; connection.ensure_connection()' >/dev/null 2>&1; do
    sleep 1
  done
fi

echo "Applying database migrations..."
python backend/manage.py migrate --noinput

echo "Collecting static assets..."
python backend/manage.py collectstatic --noinput

echo "Seeding fictional demo data..."
python backend/manage.py seed_demo

echo "Starting local Loagma Hiring Desk at http://0.0.0.0:8000"
exec python backend/manage.py runserver 0.0.0.0:8000 --noreload
