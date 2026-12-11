SHELL := /bin/bash
.SHELLFLAGS := -e -o pipefail -c

# -----------------------------------------------------------------------------
# Display Formatting and Colors
# -----------------------------------------------------------------------------
BLUE := $(shell printf "\033[1;34m")
GREEN := $(shell printf "\033[1;32m")
RED := $(shell printf "\033[1;31m")
YELLOW := $(shell printf "\033[1;33m")
NC := $(shell printf "\033[0m")
INFO := $(shell printf "$(BLUE)ℹ$(NC)")
OK := $(shell printf "$(GREEN)✓$(NC)")
WARN := $(shell printf "$(YELLOW)⚠$(NC)")
ERROR := $(shell printf "$(RED)✖$(NC)")

# =============================================================================
# Configuration and Environment Variables
# =============================================================================
.DEFAULT_GOAL:=help
.ONESHELL:
.EXPORT_ALL_VARIABLES:
MAKEFLAGS += --no-print-directory

BUILD_DIR             =dist
BASE_DIR              =$(shell pwd)

# If uv.toml exists, assume we need to force public PyPI for pip (used by pre-commit)
ifneq (,$(wildcard uv.toml))
export PIP_INDEX_URL=https://pypi.org/simple
endif

ifndef VERBOSE
.SILENT:
endif


REPO_INFO ?= $(shell git config --get remote.origin.url)
COMMIT_SHA ?= git-$(shell git rev-parse --short HEAD)

# =============================================================================
# Help and Documentation
# =============================================================================

.PHONY: help
help:                                               ## Display this help text for Makefile
	@awk 'BEGIN {FS = ":.*##"; printf "\nUsage:\n  make \033[36m<target>\033[0m\n"} /^[a-zA-Z0-9_-]+:.*?##/ { printf "  \033[36m%-15s\033[0m %s\n", $$1, $$2 } /^##@/ { printf "\n\033[1m%s\033[0m\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

# =============================================================================
# Developer Utils
# =============================================================================
.PHONY: install-uv
install-uv:                                         ## Install latest version of uv
	@echo "${INFO} Installing uv..."
	@curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null 2>&1
	@echo "${OK} UV installed successfully"

.PHONY: install
install: destroy clean                              ## Install the project, dependencies, and pre-commit
	@echo "${INFO} Starting fresh installation..."
	@./tools/setup-local-env.sh
	@uv python pin 3.12 >/dev/null 2>&1
	@uv venv >/dev/null 2>&1
	@uv sync --dev
	@echo "${OK} Installation complete! 🎉"

.PHONY: upgrade
upgrade:                                            ## Upgrade all dependencies to latest stable versions
	@echo "${INFO} Updating all dependencies... 🔄"
	@uv lock --upgrade
	@echo "${OK} Dependencies updated 🔄"
	@uv run pre-commit autoupdate
	@echo "${OK} Updated Pre-commit hooks 🔄"


.PHONY: clean
clean:                                              ## Cleanup temporary build artifacts
	@echo "${INFO} Cleaning working directory... 🧹"
	@rm -rf .pytest_cache .ruff_cache .hypothesis build/ dist/ .eggs/ .coverage coverage.xml coverage.json htmlcov/ .pytest_cache tests/.pytest_cache tests/**/.pytest_cache .mypy_cache .unasyncd_cache/ .auto_pytabs_cache node_modules >/dev/null 2>&1
	@find . -name '*.egg-info' -exec rm -rf {} + >/dev/null 2>&1
	@find . -type f -name '*.egg' -exec rm -f {} + >/dev/null 2>&1
	@find . -name '*.pyc' -exec rm -f {} + >/dev/null 2>&1
	@find . -name '*.pyo' -exec rm -f {} + >/dev/null 2>&1
	@find . -name '*~' -exec rm -f {} + >/dev/null 2>&1
	@find . -name '__pycache__' -exec rm -rf {} + >/dev/null 2>&1
	@find . -name '.ipynb_checkpoints' -exec rm -rf {} + >/dev/null 2>&1
	@echo "${OK} Working directory cleaned"

deep-clean: clean destroy                           ## Clean everything up
	@uv cache clean
	@echo "=> UV Cache cleaned successfully"

.PHONY: destroy
destroy:                                            ## Destroy the virtual environment
	@echo "${INFO} Destroying virtual environment... 🗑️"
	@uv run pre-commit clean >/dev/null 2>&1 || true
	@rm -rf .venv
	@echo "${OK} Virtual environment destroyed 🗑️"


.PHONY: stage-collectors
stage-collectors:                                   ## Stage DMA collector release files locally (version=X.Y.Z)
	@if [ -z "$(version)" ]; then echo "${ERROR} Usage: make stage-collectors version=X.Y.Z"; exit 1; fi
	@rm -rf $(BUILD_DIR)/staged
	@uv run python tools/publish_dma_collectors.py --version $(version) --commit $$(git rev-parse HEAD) --staged-dir $(BUILD_DIR)/staged --manifest-path $(BUILD_DIR)/publishing-manifest.json --dry-run

###############
# docs        #
###############
.PHONY: docs-serve
docs-serve:                                         ## Serve documentation locally
	@uv run sphinx-autobuild docs/ docs/_build/html

.PHONY: docs-build
docs-build:                                         ## Generate HTML documentation
	@uv run sphinx-build -b html docs/ docs/_build/html -W --keep-going


# =============================================================================
# Tests, Linting, Coverage
# =============================================================================
.PHONY: lint
lint:                                               ## Run pre-commit hooks; includes ruff linting, codespell
	@echo "=> Running pre-commit process"
	@uv run pre-commit run --all-files
	@echo "=> Pre-commit complete"

.PHONY: test
test:                                               ## Run the tests
	@echo "=> Running test cases"
	@uv run pytest -n 2 --dist loadgroup --cov
	@echo "=> Tests complete"

.PHONY: test-unit
test-unit:                                          ## Run unit tests only (no containers)
	@echo "=> Running unit tests"
	@uv run pytest tests/unit -n 0 --no-cov
	@echo "=> Unit tests complete"

.PHONY: test-all-pythons
test-all-pythons:                                   ## Run the tests against all Python versions
	@echo "=> Running test cases for Python 3.10-3.13"
	@for version in 3.10 3.11 3.12 3.13; do \
		echo "=> Testing with Python $$version"; \
		uv run --python $$version pytest -n 2 --dist loadgroup --cov; \
	done
	@echo "=> Tests complete"
