.PHONY: setup data demo-data train eval test lint run-api run-ui frontend-test frontend-build up down

setup:
	pip install -r requirements-dev.txt
	pip install -e .

data:
	python -m opspilot.data_gen.make_dataset --n 300 --seed 42 --out data/generated

demo-data:
	python scripts/make_demo_data.py

train:
	python -m opspilot.prediction.train --history data/generated/history.csv --out models

eval:
	python -m opspilot.evaluation.run_all

test:
	pytest

lint:
	ruff check .

run-api:
	uvicorn opspilot.api.main:app --host 0.0.0.0 --port 8000

run-ui:
	cd frontend && npm run dev

frontend-test:
	cd frontend && npm run test

frontend-build:
	cd frontend && npm run build

up:
	docker compose up --build

down:
	docker compose down
