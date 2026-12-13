#!/bin/sh
# web: apply migrations, then serve with Gunicorn. worker: emails, jobs and housekeeping.
set -e
case "$1" in
  web)
    python manage.py migrate --noinput
    python manage.py createcachetable
    exec gunicorn config.wsgi:application \
      --bind 0.0.0.0:8000 \
      --workers "${WEB_WORKERS:-3}" \
      --timeout 60 \
      --max-requests 2000 --max-requests-jitter 200 \
      --access-logfile - --error-logfile -
    ;;
  worker)
    exec python manage.py run_worker
    ;;
  *)
    exec "$@"
    ;;
esac
