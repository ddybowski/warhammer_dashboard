#!/bin/sh
set -e

echo ">> Migracje bazy danych"
python manage.py migrate --noinput

echo ">> Bucket na zdjęcia (S3/MinIO)"
python manage.py ensure_bucket

if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  if python manage.py shell -c "from django.contrib.auth import get_user_model as U; import sys; sys.exit(0 if U().objects.filter(username='$DJANGO_SUPERUSER_USERNAME').exists() else 1)" 2>/dev/null; then
    echo ">> Konto admina '$DJANGO_SUPERUSER_USERNAME' już istnieje"
  else
    python manage.py createsuperuser --noinput && echo ">> Utworzono konto admina: $DJANGO_SUPERUSER_USERNAME"
  fi
fi

if [ "$DJANGO_DEBUG" = "true" ] || [ "$DJANGO_DEBUG" = "1" ]; then
  echo ">> Dane deweloperskie (konto tester@example.com)"
  python manage.py seed_dev || echo "seed_dev nie powiódł się"

  if [ "$DEBUGPY" = "1" ]; then
    echo ">> Start z debugpy (port 5678) – bez auto-reload"
    exec python -m debugpy --listen 0.0.0.0:5678 manage.py runserver 0.0.0.0:8000 --noreload
  fi
  exec python manage.py runserver 0.0.0.0:8000
fi

python manage.py collectstatic --noinput
exec python -m gunicorn config.wsgi:application --bind 0.0.0.0:8000
