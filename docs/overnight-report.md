# Overnight report (11–12 Dec 2026)

Finished 11:20 PM Perth. I stopped early because every remaining idea would have been a new feature, not prep. Weekly usage: **34% at the start, 34% at the end** (see `docs/overnight-log.md`).

## First things to do in the morning
1. `git pull && uv sync && make check`. It should say 78 passed.
2. **If you want a hosted link** (both accounts are signed in):
   - **Render (easiest):**
     1. dashboard.render.com → New → Blueprint.
     2. Pick `lucathebazooka/hack-for-hearts-2026` → Apply. It reads `render.yaml` (free plan, Singapore).
     3. The first build takes about 3–5 minutes. The free service sleeps after 15 minutes idle, so open it about 5 minutes before demos.
   - **Streamlit Community Cloud:**
     1. share.streamlit.io → your avatar → Settings → Linked accounts → **Private access → Connect here**, and approve on GitHub. It can't see the private repo until you do.
     2. Create app → Deploy a public app from GitHub, using repo `lucathebazooka/hack-for-hearts-2026`, branch `main` and file `streamlit_app.py`.
     3. Advanced settings → Python 3.12.
3. Open `docs/day-plan.md` on your phone. Kickoff is **10:05**, freeze at **2:45**, demos at **3:20**.
4. At 10:05, follow `docs/swap-in-checklist.md`, using the prompts in `docs/prompts.md`.

## Done and tested
| What | Where | Tested |
|---|---|---|
| **Tools:** uv + Python 3.12, Context7, PubMed connector, Playwright CLI + Chromium, Streamlit skills, Mac notification hook | your machine | Each checked working (the notification hook only fires on real Claude prompts) |
| **Private repo:** 20 commits, all pushed | github.com/lucathebazooka/hack-for-hearts-2026 | — |
| **Base app:** Data, Where & when, Compare tests, Model, Ask, About. Works with any CSV, phone width, no API key, offline (except map tiles) | `streamlit_app.py`, `app_pages/`, `app/core/` | 78 pytest tests; `make smoke` passes (real browser, desktop + phone, upload, train) |
| **Hardening:** awkward-CSV robustness tests, plus fixes from an independent code review | `tests/test_robustness.py` | All green |
| **Synthetic data** (fake communities, inland coordinates) | `data/sample/`, `make data` | — |
| **Backup demo video** pipeline | `make video` → `artifacts/demo.webm` | Recorded a valid 3.5 MB file. Play it in **Chrome**: QuickTime can't open .webm |
| **Docs:** domain brief (checked sources), day plan, rubric, brief notes, pitch, Q&A, video script, pilot plan, business case, swap-in checklist, prompts, team setup | `docs/` | — |
| **Slide deck template**, 7 slides, AIHW figures in | https://claude.ai/artifact/4DC2HNvNNB83KAfHD7UtBh (exports to .pptx/PDF) | Checked visually |
| **Shortcuts:** `make run`, `make check`, `make smoke`, `make video` | `Makefile` | — |

## What the code review caught (all fixed)
- **Critical: positive-value pickers gave silently wrong rates.**
  - Example: a 0/1 result column with blanks showed **67% instead of 33%**.
  - They now default to **Auto (yes/no words)**, which counts every spelling (Positive/POS/Y/1/Detected) and treats "Pending" as blank.
- **Headers that differed only by a space** crashed every page.
- **URN/MRN/encounter numbers** were suggested as model features.
- **Infinite or blank columns** showed raw tracebacks.
- **Four smaller issues:**
  - a clearer trend message
  - no hotspots when nothing is positive
  - an empty-column label
  - retraining after a same-name upload

## Decisions I made for you (change any of them)
- **Layout:** the entry point is `streamlit_app.py` with pages in `app_pages/`, per Streamlit's own guidance.
- **Ask page model:** `claude-opus-5-5` at low effort, with server-side fallbacks. It's only live if someone adds an API key.
- **Dates:** read day-first (Australian) unless ISO.
- **Repeating `site_id`/`clinic_id` columns** stay usable as places; person IDs are always treated as IDs.
- **Sample data:** the large Strep A table opens by default.
- **Fonts:** system fonts only, so the app looks the same offline.
- **Not installed:** the K-Dense SHAP skill. It failed review: it pre-approves any shell command and would downgrade SHAP.

## Not done / needs you
- **No hosted deploy** (you deferred it); the steps are above.
- **Decimal-comma numbers** (`12,5`) stay text. That's unlikely in Australian data.
- **Gemini CLI config:** you have one. If you want its settings in Claude Code, reply `/import`.
- **Unverified in the domain brief:** Lindsey Duncan's exact role, and the Vanguard grant amount.
