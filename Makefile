.PHONY: help install dev-install test coverage lint format clean run docker-build docker-up docker-down

help:
	@echo "Sales Intelligence Agent - Makefile Commands"
	@echo ""
	@echo "Development:"
	@echo "  make install       - Install production dependencies"
	@echo "  make dev-install   - Install development dependencies"
	@echo "  make run           - Run the application locally"
	@echo ""
	@echo "Testing:"
	@echo "  make test          - Run all tests"
	@echo "  make coverage      - Run tests with coverage report"
	@echo ""
	@echo "Code Quality:"
	@echo "  make lint          - Run linters (flake8, mypy)"
	@echo "  make format        - Format code (black, isort)"
	@echo ""
	@echo "Docker:"
	@echo "  make docker-build  - Build Docker image"
	@echo "  make docker-up     - Start Docker containers"
	@echo "  make docker-down   - Stop Docker containers"
	@echo ""
	@echo "Cleanup:"
	@echo "  make clean         - Remove temporary files"

install:
	pip install -r requirements.txt

dev-install:
	pip install -r requirements.txt
	pip install pytest pytest-asyncio pytest-cov black flake8 mypy isort

test:
	pytest tests/ -v

coverage:
	pytest tests/ --cov=src --cov-report=html --cov-report=term

lint:
	flake8 src/ tests/ --max-line-length=120 --ignore=E203,W503
	mypy src/ --ignore-missing-imports

format:
	black src/ tests/ examples/
	isort src/ tests/ examples/

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	find . -type d -name "htmlcov" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete

run:
	uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

run-prod:
	uvicorn src.main:app --host 0.0.0.0 --port 8000 --workers 4

docker-build:
	docker build -t sales-intelligence-agent:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f api

init-db:
	python -c "from src.database import init_database; init_database()"

train-models:
	python -c "from src.lead_scorer import LeadScorer; LeadScorer()"
	python -c "from src.pipeline_forecaster import PipelineForecaster; PipelineForecaster()"
	python -c "from src.churn_predictor import ChurnPredictor; ChurnPredictor()"

example:
	python examples/example_usage.py
