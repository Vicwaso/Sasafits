#!/bin/sh
set -eu
cd /app
python manage.py prepare_cloudflare
exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 2 --timeout 60
