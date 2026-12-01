PY ?= python3
.DEFAULT_GOAL := help
.PHONY: help install dev data train evaluate app test lint security privacy check changelog clean

help: ## Show this help
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*## "}; {printf "  %-11s %s\n", $$1, $$2}'

install: ## Install the pinned requirements
	$(PY) -m pip install -r requirements.txt

dev: ## Install the requirements plus the test and lint tools
	$(PY) -m pip install -r requirements.txt -r requirements-dev.txt

data: ## Process data/raw into data/processed
	$(PY) -m src.data_processing

train: ## Train the models and write models/, data/train and data/test
	$(PY) -m src.training

evaluate: ## Score the models on data/test
	$(PY) -m src.evaluation

app: ## Run the Streamlit demo
	$(PY) -m streamlit run app-streamlit/app.py

test: ## Run the tests with coverage
	$(PY) -m pytest --cov=src

lint: ## Run ruff
	$(PY) -m ruff check .

security: ## Run bandit (medium severity and above)
	$(PY) -m bandit -q -r src app-streamlit scripts examples -ll

privacy: ## Fail if machine paths reach git or a private folder is tracked
	$(PY) scripts/check_private.py

check: lint security privacy test ## Everything the CI runs

changelog: ## Regenerate CHANGELOG.md from the commit messages
	$(PY) scripts/make_changelog.py

clean: ## Remove test and lint caches
	rm -rf .pytest_cache .ruff_cache .coverage
