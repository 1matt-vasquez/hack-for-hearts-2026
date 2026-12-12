# Day plan: Sat 12 Dec 2026

Venue: Curtin Library, Building 105, Level 4 (Room 105.434A), Bentley. Source: perthai.org/summit-2026/agenda, which says times are "subject to minor changes".

## Before leaving home
- [ ] Laptop and charger, water bottle. Phone charged (for the hotspot if the wifi dies).
- [ ] `git pull && uv sync && uv run pytest` all green.
- [ ] Open the deployed URL(s) once to wake them (if deployed).
- [ ] `artifacts/demo.webm` backup video exists (`VIDEO=1 scripts/smoke.sh`).

## Timeline

| Time | What | Notes |
|---|---|---|
| 8:00 | Optional coffee (Hexagon cart near B105) | |
| 8:40 | Registration, morning tea, start-up expo (L4) | Find teammates; swap GitHub handles |
| 9:20 | Welcome (Tim Winton LT) | |
| 9:35 | Keynote | |
| **10:05** | **Hackathon kicks off: brief and data revealed** | Start the 30-minute block below |
| 10:35 | Decide user + problem + demo story | Write it in `docs/research/brief-notes.md` |
| 10:35–12:00 | Build block 1: real data in, first focused page working end to end | Commit every 30 minutes |
| 11:05 | Michelle Sandford talk (Microsoft) | Optional |
| 12:00–1:00 | Lunch (hacking continues) | Talk to Ray Mahoney / health researchers with the questions in the domain brief |
| 1:00–2:15 | Build block 2: the one feature that wins the demo; polish copy | |
| 2:15–2:45 | Deck and pitch script locked; record the backup video | |
| **2:45** | **Code freeze.** Deploy/push, open the URL, test on a phone | Only fix crashes after this |
| 3:00 | Rehearse the pitch twice with a timer | |
| **3:20–4:07** | **Judging and demos (groups A and B) + audience voting** | People's choice vote: the story must land with a general audience |
| 4:45–5:05 | Awards (Tim Winton LT) | |

## First 30 minutes after the brief (10:05–10:35)
1. **Read the brief twice.** Copy its exact wording of the problem, the user and the judging criteria into `docs/research/brief-notes.md` and `docs/rubric.md`.
2. **Load the data:** upload every CSV in the app's sidebar. On **Data**, check row counts, column types and missing values. Save the raw files in `data/raw/` (gitignored).
3. **Ask Claude** with the data summary from the **Ask** page: "What questions can this data answer for a field team?"
4. **Pick one user and one job.** Example: "a remote clinic's team lead preparing the weekly testing summary" (a job for the health service, never one that scores people or ranks communities). Write the one-sentence demo story.
5. **Decide what to delete.** Every page that doesn't serve that story goes (`app_pages/` + `streamlit_app.py` + tests).
6. **Split the team:** data · app/UI · research/pitch · business case.

## Rules for the day
- The demo story beats features. One flow that works end to end.
- Synthetic data only, and say so on screen.
- Commit and push at least every 30 minutes; never demo uncommitted code.
- If the wifi fails: run locally (`uv run streamlit run streamlit_app.py`), or play `artifacts/demo.webm`.
