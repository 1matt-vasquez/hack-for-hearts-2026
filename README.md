# Hack for Hearts 2026: base app

A reusable Streamlit base for the **Hack for Hearts** hackathon (AI Disrupt Summit 2026, Perth, 12 Dec 2026). The theme is using AI to help prevent rheumatic heart disease (RHD), working alongside field teams that test for Strep A at the point of care in remote communities.

> **Synthetic data only.** Everything in `data/sample/` is made up by `scripts/make_mock_data.py`. Never put real patient data in this repo or in a hosted copy of the app.

The real brief and data sets arrive on the day. This base exists so the team spends the day on the problem, not on setup. Every page works with **any CSV**: you pick the columns.

## Run it

```bash
uv sync                                   # first time only (installs Python 3.12 deps)
uv run streamlit run streamlit_app.py     # opens http://localhost:8501
```

## Pages

| Page | What it does |
|---|---|
| **Data** | Load the sample or upload one or more CSVs. Shows shape, inferred column types, missing values and a chart for any column. |
| **Where & when** | Positive rate by place and over time. Hotspots are flagged when a place's 95% interval sits above the overall rate. Shows a map when there are latitude/longitude columns. |
| **Compare tests** | A quick test against a reference test: sensitivity, specificity, PPV, NPV and agreement, with 95% intervals, overall and by group. |
| **Model** | Logistic regression and gradient boosting on any yes/no target, plus a plain-language "why was this row flagged" (SHAP) and a fairness check by group (fairlearn). |
| **Ask** | A row-free summary of the data you can paste into Claude. With `ANTHROPIC_API_KEY` set, it becomes a live chat. |
| **About** | Template for the problem, the user, the impact and the data-sovereignty note. |

## Swap in the real data (on the day)

1. Upload the organisers' CSVs in the sidebar (**Upload CSVs**), or drop them in `data/raw/`, which is gitignored.
2. Check the **Data** page: are the column types right?
3. On each page, pick the real columns. No code changes are needed to explore.
4. Then specialise: rename pages, delete the ones that don't fit (each page is one file in `app_pages/`, listed in `streamlit_app.py`), and add the feature the brief asks for.

## Test it

```bash
uv run pytest                 # 56 tests: core logic and every page (Streamlit AppTest)
uv run ruff check .           # lint
uv run ty check app app_pages streamlit_app.py scripts   # types
scripts/smoke.sh              # real browser, desktop + phone, screenshots in artifacts/smoke/
VIDEO=1 scripts/smoke.sh      # also records artifacts/demo.webm as a backup demo video
```

`scripts/smoke.sh` needs the Playwright CLI (`npm install -g @playwright/cli@latest`).

## Deploy

- **Streamlit Community Cloud (main):**
  1. At share.streamlit.io, create an app from this repo with main file `streamlit_app.py`.
  2. Under Advanced settings, pick Python 3.12.
  3. It installs from `uv.lock`.
  4. Add `ANTHROPIC_API_KEY` under Secrets only if you have one.
  5. Hosting is in the US.
- **Render (backup):** New Blueprint from this repo. It reads `render.yaml` (free plan, Singapore). It sleeps after 15 minutes idle.
- **Laptop (no internet needed):** `uv run streamlit run streamlit_app.py`. Everything works offline except the map tiles and the live Claude answers.

## Layout

```
streamlit_app.py      entry point: navigation + sidebar data picker
app_pages/            one file per page
app/core/             logic with no Streamlit imports (data, insights, model, llm)
app/ui.py             shared Streamlit pieces (picker, banners, charts)
scripts/              mock data generator, browser smoke test
tests/                pytest + AppTest
docs/                 research, pitch templates, rubric, day plan
```

## Data sovereignty

The demo uses synthetic data on overseas hosting. A real deployment would be governed by the Aboriginal Community Controlled Health Organisation (ACCHO), follow the CARE and Maiam nayri Wingara principles, and run in the organisation's own systems or an Australian region. The optional Claude feature only sees a summary, never rows.
