#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -f .env ]; then cp .env.example .env; fi
if [ ! -d .venv ]; then python3 -m venv .venv; fi
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations accounts core packages bookings portfolio contracts
python manage.py migrate
python manage.py seed_studio_platform
python manage.py check
echo ""
echo "White-label studio setup is ready."
echo "If you have not created an admin yet, stop with Control+C later and run: python manage.py createsuperuser"
echo "Website:          http://127.0.0.1:8000/"
echo "Business Manager: http://127.0.0.1:8000/management/"
echo "Customize Site:   http://127.0.0.1:8000/management/customize-website/"
echo "Technical Admin:  http://127.0.0.1:8000/secure-admin/"
python manage.py runserver
