# One-command shortcuts. `make` alone lists them.
.PHONY: help setup run test lint check smoke video skills

help:
	@echo "make setup   install everything (Python 3.12 + deps + Streamlit skills)"
	@echo "make run     run the app at http://localhost:8501"
	@echo "make test    pytest (core + every page)"
	@echo "make check   lint + types + tests"
	@echo "make smoke   real-browser smoke test, desktop + phone"
	@echo "make video   smoke test + record artifacts/demo.webm"

setup:
	uv sync
	uv run streamlit skills --yes

run:
	uv run streamlit run streamlit_app.py

test:
	uv run pytest -q

lint:
	uv run ruff check . && uv run ruff format --check .

check: lint
	uv run ty check app app_pages streamlit_app.py scripts
	uv run pytest -q

smoke:
	scripts/smoke.sh

video:
	VIDEO=1 scripts/smoke.sh
