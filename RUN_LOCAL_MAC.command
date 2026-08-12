#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
if [ ! -d .venv ]; then echo "Run INSTALL_AND_RUN_MAC.command first."; read -r; exit 1; fi
source .venv/bin/activate
python manage.py runserver
