# Hack for Hearts 2026: a partner app for Strep A field testing

Our team's project for **Hack for Hearts** (AI Disrupt Summit 2026, Perth, 12 Dec 2026): make Strep A data easier for a health service to **see, trust and act on**.

## Hand-in

- **Live demo:** https://hack-for-hearts-strep-a.streamlit.app/?embed=true (Streamlit Community Cloud; the `?embed=true` version hides Streamlit's own buttons. The first visit to *Where to look* after a restart takes about half a minute while the prediction trains).

- **What it does, in one line:** shows a health service where Strep A testing is happening, what it finds and how fast positives are treated; checks whether point-of-care testing and other programs made a difference; flags data that needs a second look and places rising above their own usual; and lets clinics record tests offline and sync later.
- **Who it's for:**
  - **Regional RHD teams and clinic managers** read the dashboard and heat map for their region, to decide where to follow up.
  - **Clinic staff** record tests offline.
  - **Trial and program teams** check what worked and which data to fix.
- **Where a person says yes:** nothing decides anything about a person or a community (no patient scores, no triage, no ranking of places). The regional RHD team reviews every flag with the clinic before acting, and clinicians make every treatment decision.
- **How we used the data:** only the organisers' synthetic dataset, unchanged.
  - **Trusted:** the joins and the README's final-result rule.
  - **Handled:** 39 duplicate analyser messages, 278 failed first runs, a half-month December, and small numbers.
  - **Would not claim:** any effect on ARF, fewer unneeded treatments, or anything about real places. Predictions are a nudge, not a forecast.
- **Results (synthetic):** with point-of-care testing, same-day treatment of positives went up 34 points (95% range 28–39), and positives never treated went down 6 points (2–10), compared in the same months with communities that didn't have it yet.
- **Who we spoke to:** the Strep A skin-sore trial team (UQ). See the About page in the app.


> **Synthetic data only.** Every record here is made up by a script. No real people, communities or trial data.

## The data

`data/trial/` is the organisers' synthetic dataset, copied unchanged from [perth-ai/hack-for-hearts-data](https://github.com/perth-ai/hack-for-hearts-data) (commit `feca834`). Credit: **Hack for Hearts synthetic dataset, Interfuze**, licensed [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); see `data/trial/LICENSE` and `data/trial/README.md`. It is not real clinical or trial data and must not be used to compare, rank or describe real places.

The **Where to look** map uses Mathew's zoomable map (`app/ausmap/`, from the `clinic-followup-app` branch; we added the slide-out insights panel), built with [Leaflet](https://leafletjs.com) (BSD-2, licence in `app/ausmap/assets/leaflet/`). Street tiles are © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors; with no internet it shows the outline of Australia. Its outline of Australia comes from Natural Earth (public domain) and holds shapes only, no records. The organisers' invented communities have rough locations and 17 fall in the sea; the map draws those just inland (display only, the data is unchanged).

**This is the only data the app uses.** The sidebar loads all 19 tables from `data/trial/`, and every page reads them. There's no other sample and no upload.

## Run it

```bash
uv sync                                   # first time only (installs Python 3.12 deps)
uv run streamlit run streamlit_app.py     # opens http://localhost:8501
```

## Pages

| Page | What it does |
|---|---|
| **Dashboard** | Opens first. Tests, positive rate and time to treatment each month, for a region or one community, with a plain-English summary of the last complete month and the data problems shown openly. |
| **What's working** | Point-of-care testing against communities without it yet, same months: same-day treatment, positives never treated, the jump at each start month, and ARF (too few to tell). Also all six modelled programs, each compared with regions without it. |
| **Where to look** | Where positives are above each place's own usual, this month and predicted for the next three. Works without internet (no background map). Shows how good the prediction is. |
| **Data quality** | Communities going quiet against their own history, and analysers or swab collection clearly off the program's standard. |
| **Record a test (offline)** | Offline mode: record a test with no connection; it waits on the laptop and syncs to the health service's store, never counted twice. |
| **Data** | Any of the organisers' tables (pick it in the sidebar): shape, inferred column types, missing values and a chart for any column. |
| **Where & when** | Tests and results by place and over time, for the health service. Places are listed by name and never ranked or flagged; places with few results show only their test count. Shows a map when there are latitude/longitude columns. |
| **Compare tests** | A quick test against a reference test: sensitivity, specificity, PPV, NPV and agreement, with 95% intervals, overall and by group. |
| **Ask the data** (floating button, every page) | Common questions with pre-written answers filled from the data: where to send support, what's working, what's quiet, what's next. Not live AI. |
| **About** | The problem, who it's for, where a person says yes, how we used the data, data sovereignty, who we spoke to. |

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
scripts/              browser smoke test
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
