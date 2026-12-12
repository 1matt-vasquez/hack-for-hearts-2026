# Clinic follow-up app

A second app, separate from the main one. It helps a clinic follow every positive Strep A test through to treatment, and helps a planner send enough supplies.

**Synthetic data only.** It reads the organisers' dataset in `data/trial/data/`: Hack for Hearts synthetic dataset, Interfuze (CC BY-NC 4.0).

## Run it

```bash
cd clinic_followup
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Run it from this folder, so that it uses its own theme. Use Python 3.12 or later.

## Pages

| Page | What it does |
|---|---|
| My clinic | Lists positive tests with no treatment recorded, longest wait first. Records what happened. |
| Overview | Key numbers and charts |
| Map | Zoomable map. Predicts tests and treatments for the next three months, and splits a limited stock |
| Clean data | Fixes spaces, spellings, dates and repeats. Lists rows for a person to check |
| Organise data | Joins visits, tests, treatment and follow-up |
| Languages | Words from published lists in five languages. No fluent speaker has checked them yet |

## Optional keys

The app works without any key. Set these as environment variables. `GOOGLE_MAPS_API_KEY` can also go in `clinic_followup/.streamlit/secrets.toml`, which git ignores.

- `ANTHROPIC_API_KEY`: Claude reads the worker's note. Without it, keyword matching is used and the page says so.
- `GOOGLE_MAPS_API_KEY`: Google Maps background (Map Tiles API). Without it, OpenStreetMap is used.

Neither has been tested with a real key yet.

## Check against the team's ground rules before merging

- **Uploads:** the Clean data page lets a person upload a file. The main app does not allow uploads.
- **People:** My clinic lists synthetic people by waiting time. It gives no risk score and does not choose treatment.
- **Map:** it shows supply numbers for each community, in alphabetical order in the table. It does not rank communities.

Map tool: [Leaflet](https://leafletjs.com) (BSD-2, licence in `assets/leaflet/`). Map outline: Natural Earth (public domain).
