# Everything runs inside .venv, never the system Python.
PY ?= python3.13
VENV := .venv
BIN := $(VENV)/bin
IMAGE ?= $(notdir $(CURDIR)):local

.PHONY: venv install run test lint fmt image image-run lock clean

venv:
	test -d $(VENV) || $(PY) -m venv $(VENV)
	$(BIN)/pip install --upgrade pip

install: venv
	$(BIN)/pip install -r requirements.txt
	$(BIN)/pip install -e '.[dev]'

run:
	$(BIN)/uvicorn app.main:app --reload --host 127.0.0.1 --port 8080

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .
	$(BIN)/mypy

fmt:
	$(BIN)/ruff format .
	$(BIN)/ruff check --fix .

test: lint
	$(BIN)/pytest --cov --cov-report=term-missing

image:
	docker build --build-arg APP_VERSION=local -t $(IMAGE) .

image-run: image
	docker run --rm -p 8080:8080 --env-file $(or $(wildcard .env),/dev/null) $(IMAGE)

# Re-pin runtime dependencies after changing [project.dependencies] in pyproject.toml.
lock:
	rm -rf .venv-lock && $(PY) -m venv .venv-lock
	.venv-lock/bin/pip install --upgrade pip
	.venv-lock/bin/pip install .
	.venv-lock/bin/pip freeze --exclude-editable | grep -v ' @ file://' > requirements.txt
	rm -rf .venv-lock build src/*.egg-info

clean:
	rm -rf $(VENV) .mypy_cache .pytest_cache .ruff_cache .coverage htmlcov
