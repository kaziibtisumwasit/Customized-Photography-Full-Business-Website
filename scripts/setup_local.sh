#!/usr/bin/env bash
set -euo pipefail
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py makemigrations accounts core packages bookings portfolio contracts
python manage.py migrate
python manage.py seed_studio_platform
echo "Now run: python manage.py createsuperuser"
echo "Then:    python manage.py runserver"
