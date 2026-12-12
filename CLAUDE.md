# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A schema-agnostic Streamlit base app for the Hack for Hearts hackathon (12 Dec 2026). The context is preventing rheumatic heart disease, with partner apps for field teams doing point-of-care Strep A tests in remote Aboriginal and Torres Strait Islander communities.

The real brief and synthetic data sets are revealed on the day. The base is meant to be specialised quickly, not guessed at. `HANDOFF.md` has the event context and the two-phase plan. `docs/` holds research, pitch templates and the day plan.

## Commands

```bash
uv sync                                        # install (Python 3.12, from uv.lock)
uv run streamlit run streamlit_app.py          # run locally on :8501
uv run pytest                                  # all tests
uv run pytest tests/test_model.py::test_reasons_for_row   # one test
uv run ruff check . && uv run ruff format .    # lint + format (line length 100)
uv run ty check app app_pages streamlit_app.py scripts    # type check
scripts/smoke.sh                               # Playwright CLI: every page, desktop + phone
VIDEO=1 scripts/smoke.sh                       # also record artifacts/demo.webm
```

To check a change in the real running app without a browser, use Streamlit's agent API:
- Start it with `uv run streamlit run streamlit_app.py --server.headless=true --server.address=127.0.0.1 --server.port=<free port> --server.enableAgentApi=true`.
- Then `POST /_stcore/agent/interact` (see the `developing-with-streamlit` skill).
- Never put `enableAgentApi` in `.streamlit/config.toml`.

## Architecture

- **`app/core/`: no Streamlit imports.** All logic lives here and is unit-tested with plain pytest.
  - `data.py`: loads any CSV, whatever its encoding or delimiter. `infer_roles()` classifies every column as id / date / numeric / binary / category / text / latitude / longitude / empty. Pages offer columns by role, never by name. Dates parse ISO first, then day-first (Australian). `to_binary()` maps Positive/Negative, Y/N, 1/0 and similar to nullable booleans.
  - `insights.py`: rates by group with Wilson intervals (name order, small numbers marked `suppressed`), trends, and quick-vs-reference test agreement.
  - `model.py`: logistic regression and HistGradientBoosting behind one `ColumnTransformer`. No page uses it: the Model page was removed under the ground rules. Only build on it for service-level questions (for example, test volumes), never to score people or places.
    - One-hot names use a `§` separator, so SHAP values are summed back to the original columns. `reasons_for_row()` depends on this.
    - `suggest_features()` drops IDs, text, dates, coordinates and columns sharing the target's first word (leakage guard).
  - `llm.py`: `build_summary()` produces a row-free text summary. `ask_claude()` uses `claude-opus-5-5` with server-side fallbacks. With no key it returns a fixed fallback string. Only the summary is ever sent to Claude.
- **`app/ui.py`:** shared Streamlit presentation: sidebar data picker, role-based column pickers (`column_select(..., prefer=, avoid=)`), banners, and ECharts helpers.
- **`streamlit_app.py`:** entry point. It calls `st.navigation` with top nav over `app_pages/*.py`, runs the sidebar data picker, and renders the shared page title. Pages must not call `st.title` themselves.
- **Shared state:** `st.session_state["tables"]` (dict of name to DataFrame) and `["active_table"]` are set by the sidebar every run. `["model_run"]` and `["model_signature"]` hold the last trained `ModelRun`. The tables are the organisers' dataset in `data/trial/`, with the joined `trial_tests` first, then the rest largest-first.
- **Adding or removing a page:** add or delete a file in `app_pages/` and its `st.Page` entry in `streamlit_app.py`. Then update `PAGES` in `tests/test_app.py` and `PAGES` in `scripts/smoke.sh`.

## Rules for this repo

- **Event ground rules (agreed 12 Dec 2026):**
  - Synthetic data only.
  - Build tools for health services, not decisions about people: no diagnosing or triaging patients, and no scoring or ranking of communities. That means no hotspot flags, no league tables, no per-person risk scores and no "why was this person flagged" views.
  - Data belongs to communities (Indigenous Data Sovereignty, CARE).
  - Be kind and inclusive.

- Keep page logic schema-agnostic. Generic pages (Data, Where & when, Compare tests, Ask) use roles and `prefer=` hints, never column names. Trial-specific logic lives in `app/core/trial.py` and `app/core/silver.py`.
- **Use only the organisers' dataset** (github.com/perth-ai/hack-for-hearts-data), committed unchanged in `data/trial/` (CC BY-NC 4.0, credit Interfuze). No mock sample, no uploads. `DATA_DIR` overrides the folder, for tests only. Tests use the real data through the `trial_tables` / `trial_joined` fixtures.
- Any view that shows a model output shows `ui.disclaimer()` ("Decision support on synthetic data, not a diagnosis.").
- The app must work with no API key and poor connectivity:
  - System fonts only.
  - The map is the only feature that needs the internet.
  - The key comes from `st.secrets` or `ANTHROPIC_API_KEY`; `.streamlit/secrets.toml` is gitignored.
- Streamlit conventions, per the bundled `developing-with-streamlit` skill:
  - `alt=` on every chart, dataframe and map.
  - `width=` instead of `use_container_width`.
  - Theme via `.streamlit/config.toml`, not CSS.
  - `st.echarts_chart` for charts.
- The `.claude/skills/developing-with-streamlit` symlink is created by `uv run streamlit skills --yes` and is gitignored. Re-run that after a fresh clone.

## Deploy

- **Streamlit Community Cloud:** main file `streamlit_app.py`, Python 3.12. It installs from `uv.lock`. Hosting is in the US.
- **Render (backup):** `render.yaml`, free plan, Singapore. It sleeps after 15 minutes idle.
- **Laptop:** the offline fallback.
