# Hack for Hearts 2026: base app

A reusable Streamlit base for the **Hack for Hearts** hackathon (AI Disrupt Summit 2026, Perth, 12 Dec 2026). The theme is using AI to help prevent rheumatic heart disease (RHD), working alongside field teams that test for Strep A at the point of care in remote communities.

**Our team's Hack for Hearts project.** The **Clinic dashboard** helps a clinic manager see Strep A testing, positive rates and time to treatment month by month, for a region or one community. It gives a plain-English read-out and shows the data's problems openly. It opens by default.

> **Synthetic data only.** Every record here is made up by a script. No real people, communities or trial data.

## The data

`data/trial/` is the organisers' synthetic dataset, copied unchanged from [perth-ai/hack-for-hearts-data](https://github.com/perth-ai/hack-for-hearts-data) (commit `feca834`). Credit: **Hack for Hearts synthetic dataset, Interfuze**, licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); see `data/trial/LICENSE` and `data/trial/README.md`. It is not real clinical or trial data and must not be used to compare, rank or describe real places.

`data/sample/` holds our own small mock tables from before the data was released (made by `scripts/make_mock_data.py`). The other pages work with **any CSV**: you pick the columns.

## Run it

```bash
uv sync                                   # first time only (installs Python 3.12 deps)
uv run streamlit run streamlit_app.py     # opens http://localhost:8501
```

## Pages

| Page | What it does |
|---|---|
| **Data** | Load the sample or upload one or more CSVs. Shows shape, inferred column types, missing values and a chart for any column. |
| **Where & when** | Tests and results by place and over time, for the health service. Places are listed by name and never ranked or flagged; places with few results show only their test count. Shows a map when there are latitude/longitude columns. |
| **Compare tests** | A quick test against a reference test: sensitivity, specificity, PPV, NPV and agreement, with 95% intervals, overall and by group. |
| **Ask** | A row-free summary of the data you can paste into Claude. With `ANTHROPIC_API_KEY` set, it becomes a live chat. |
| **About** | Template for the problem, the user, the impact and the data-sovereignty note. |

## Swap in the real data (on the day)

1. Follow `docs/swap-in-checklist.md`.
2. Check the **Data** page: are the column types right?
3. On each page, pick the real columns. No code changes are needed to explore.
4. Then specialise: rename pages, delete the ones that don't fit (each page is one file in `app_pages/`, listed in `streamlit_app.py`), and add the feature the brief asks for.

## Test it

```bash
uv run pytest                 # core logic, every page (AppTest) and awkward-CSV robustness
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
app/core/             logic with no Streamlit imports (data, insights, llm; model.py has no page)
app/ui.py             shared Streamlit pieces (picker, banners, charts)
scripts/              mock data generator, browser smoke test
tests/                pytest + AppTest
docs/                 research, pitch templates, rubric, day plan
```

## Ground rules (agreed on the day)

- **Synthetic data only.** Every record is made up by a script. No real patient, community or trial data goes into any tool.
- **Tools for health services, not decisions about people.** No diagnosing or triaging patients, and no scoring or ranking of communities.
- **Data belongs to communities.** Design as if Indigenous Data Sovereignty and the CARE principles govern the data, because in real life they do.
- **Be kind, be inclusive.** Follow the Perth AI code of conduct.

What this means for the app: places are listed by name and never ranked or flagged, small numbers are hidden, there is no per-person risk score or "why was this person flagged" view, and Claude only sees a row-free summary.

## Data sovereignty

The demo uses synthetic data on overseas hosting. A real deployment would be governed by the Aboriginal Community Controlled Health Organisation (ACCHO), follow the CARE and Maiam nayri Wingara principles, and run in the organisation's own systems or an Australian region. The optional Claude feature only sees a summary, never rows.
