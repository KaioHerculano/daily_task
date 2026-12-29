MIN_COVERAGE = 80

.PHONY: help
help:
	@echo "-----------------------------------------------------"
	@echo " Daily Task - Comandos do Projeto"
	@echo "-----------------------------------------------------"
	@echo "    make install         - Instala as dependencias com Poetry"
	@echo "    make migrate         - Aplica as migrations"
	@echo "    make migrations      - Gera novas migrations"
	@echo "    make run             - Inicia o servidor Django local"
	@echo "    make test            - Roda os testes"
	@echo "    make test-coverage   - Roda os testes e gera relatorio de cobertura"
	@echo "    make lint            - Verifica estilo com Flake8, Black e Isort"
	@echo "    make format          - Formata o codigo com Black, Isort e Flake8"
	@echo "    make docs-serve      - Inicia servidor local da documentacao MkDocs"
	@echo "    make docs-build      - Gera e valida a documentacao MkDocs (--strict)"

.PHONY: install
install:
	@python -m pip show poetry >/dev/null 2>&1 || python -m pip install poetry
	@poetry install

.PHONY: migrate
migrate:
	@poetry run python manage.py migrate

.PHONY: migrations
migrations:
	@poetry run python manage.py makemigrations

.PHONY: run
run:
	@poetry run python manage.py runserver

.PHONY: test
test:
	@poetry run python manage.py test

.PHONY: test-coverage
test-coverage:
	@echo "Running tests and generating coverage reports - minimum $(MIN_COVERAGE)%"
	@poetry run coverage run manage.py test
	@poetry run coverage report -m --fail-under=$(MIN_COVERAGE)

.PHONY: lint
lint:
	@poetry run flake8
	@poetry run black --check .
	@poetry run isort --check-only --profile black .

.PHONY: format
format:
	@poetry run black .
	@poetry run isort --profile black .
	@poetry run flake8

.PHONY: docs-serve
docs-serve:
	@poetry run mkdocs serve

.PHONY: docs-build
docs-build:
	@poetry run mkdocs build --strict
