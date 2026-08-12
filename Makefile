install:
	python -m pip install -r requirements.txt

migrations:
	python manage.py makemigrations accounts core packages bookings portfolio contracts

migrate:
	python manage.py migrate

seed:
	python manage.py seed_studio_platform

run:
	python manage.py runserver

test:
	python manage.py test

check:
	python manage.py check --deploy
