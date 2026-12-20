.PHONY: install dev test lint samples run

install:
	pip install -r requirements.txt

dev:
	pip install -r requirements-dev.txt

samples:
	python scripts/generate_samples.py

test:
	pytest -q

lint:
	ruff check src tests app.py

run:
	python app.py
