.PHONY: help setup install install-dev clean test test-cov lint format type-check run migrate migrate-create db-init dev all-checks

# Default target
.DEFAULT_GOAL := help

# Variables
PYTHON := python3
VENV := venv
BIN := $(VENV)/bin
PIP := $(BIN)/pip
PYTEST := $(BIN)/pytest
BLACK := $(BIN)/black
FLAKE8 := $(BIN)/flake8
MYPY := $(BIN)/mypy
ISORT := $(BIN)/isort
UVICORN := $(BIN)/uvicorn
ALEMBIC := $(BIN)/alembic

# Source directories
SRC_DIR := src
TEST_DIR := tests
SCRIPTS_DIR := scripts

help: ## Show this help message
	@echo "West Side - Team Expense Splitter"
	@echo "=================================="
	@echo ""
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Initial project setup (create venv, install dependencies)
	@echo "Creating virtual environment..."
	$(PYTHON) -m venv $(VENV)
	@echo "Upgrading pip, setuptools, and wheel..."
	$(PIP) install --upgrade pip setuptools wheel
	@echo "Installing dependencies..."
	$(MAKE) install
	$(MAKE) install-dev
	@echo "Installing project in editable mode..."
	$(PIP) install -e .
	@echo "Creating .env file from template..."
	@if [ ! -f .env ]; then cp .env.example .env; echo ".env file created"; else echo ".env already exists, skipping"; fi
	@echo "Creating necessary directories..."
	@mkdir -p $(SRC_DIR)/models $(SRC_DIR)/routes $(SRC_DIR)/services $(SRC_DIR)/schemas
	@mkdir -p $(TEST_DIR)/unit $(TEST_DIR)/integration
	@mkdir -p $(SCRIPTS_DIR)
	@echo ""
	@echo "Setup complete! Activate the virtual environment with:"
	@echo "  source $(VENV)/bin/activate"

install: ## Install production dependencies
	$(PIP) install -r requirements.txt

install-dev: ## Install development dependencies
	$(PIP) install -r requirements-dev.txt

clean: ## Remove generated files and caches
	@echo "Cleaning up..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name ".coverage" -delete
	rm -rf htmlcov/
	rm -rf dist/
	rm -rf build/
	@echo "Cleanup complete!"

test: ## Run all tests
	$(PYTEST) $(TEST_DIR) -v

test-cov: ## Run tests with coverage report
	$(PYTEST) $(TEST_DIR) -v --cov=$(SRC_DIR) --cov-report=html --cov-report=term-missing

test-unit: ## Run unit tests only
	$(PYTEST) $(TEST_DIR)/unit -v

test-integration: ## Run integration tests only
	$(PYTEST) $(TEST_DIR)/integration -v

test-watch: ## Run tests in watch mode
	$(PYTEST) $(TEST_DIR) -v --looponfail

lint: ## Run all linters (flake8, black check, isort check)
	@echo "Running flake8..."
	$(FLAKE8) $(SRC_DIR) $(TEST_DIR)
	@echo "Checking code formatting with black..."
	$(BLACK) --check $(SRC_DIR) $(TEST_DIR)
	@echo "Checking import sorting with isort..."
	$(ISORT) --check-only $(SRC_DIR) $(TEST_DIR)
	@echo "All linting checks passed!"

format: ## Auto-format code with black and isort
	@echo "Formatting code with black..."
	$(BLACK) $(SRC_DIR) $(TEST_DIR) $(SCRIPTS_DIR)
	@echo "Sorting imports with isort..."
	$(ISORT) $(SRC_DIR) $(TEST_DIR) $(SCRIPTS_DIR)
	@echo "Formatting complete!"

type-check: ## Run mypy type checking
	$(MYPY) $(SRC_DIR)

all-checks: format lint type-check test ## Run all quality checks (format, lint, type-check, test)
	@echo ""
	@echo "All checks passed! ✓"

run: ## Run the development server
	$(UVICORN) src.main:app --reload --host 0.0.0.0 --port 8000

run-prod: ## Run the production server
	$(UVICORN) src.main:app --host 0.0.0.0 --port 8000 --workers 4

db-init: ## Initialize the database
	$(PYTHON) $(SCRIPTS_DIR)/init_db.py

migrate: ## Run database migrations
	$(ALEMBIC) upgrade head

migrate-create: ## Create a new migration (use MESSAGE="description")
	@if [ -z "$(MESSAGE)" ]; then \
		echo "Error: MESSAGE is required. Usage: make migrate-create MESSAGE=\"your migration description\""; \
		exit 1; \
	fi
	$(ALEMBIC) revision --autogenerate -m "$(MESSAGE)"

migrate-downgrade: ## Downgrade database by one revision
	$(ALEMBIC) downgrade -1

migrate-history: ## Show migration history
	$(ALEMBIC) history

dev: ## Start development environment (migrate + run)
	$(MAKE) migrate
	$(MAKE) run

shell: ## Start Python shell with app context
	$(PYTHON) -i -c "from src.main import app; from src.database import get_db; from src.models import *"

freeze: ## Update requirements.txt with current dependencies
	$(PIP) freeze > requirements.txt

check-deps: ## Check for outdated dependencies
	$(PIP) list --outdated

upgrade-deps: ## Upgrade all dependencies (use with caution)
	$(PIP) install --upgrade -r requirements.txt -r requirements-dev.txt

venv-clean: ## Remove virtual environment
	rm -rf $(VENV)
	@echo "Virtual environment removed. Run 'make setup' to recreate."

docker-build: ## Build Docker image
	docker build -t west-side:latest .

docker-run: ## Run Docker container
	docker run -p 8000:8000 --env-file .env west-side:latest

docker-compose-up: ## Start services with docker-compose
	docker-compose up -d

docker-compose-down: ## Stop services with docker-compose
	docker-compose down

docker-compose-logs: ## View docker-compose logs
	docker-compose logs -f

ci: clean install install-dev all-checks ## Run CI pipeline locally
	@echo ""
	@echo "CI pipeline completed successfully! ✓"

.PHONY: help setup install install-dev clean test test-cov test-unit test-integration test-watch \
        lint format type-check all-checks run run-prod db-init migrate migrate-create \
        migrate-downgrade migrate-history dev shell freeze check-deps upgrade-deps \
        venv-clean docker-build docker-run docker-compose-up docker-compose-down \
        docker-compose-logs ci