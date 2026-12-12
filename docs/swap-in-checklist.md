# Swap in the real data: checklist (10:05 on the day)

Work top to bottom. Each step names the file to change. The base runs on any CSV without code changes, so steps 1–4 need no coding.

## 1. Load and look (no code, about 10 minutes)
- [ ] Done 12 Dec: the organisers' data is in `data/trial/` (committed, credited), and the app loads it by default.
- [ ] `make run`, then in the sidebar choose **Upload CSVs** and add every file.
- [ ] **Data** page, each table: row count, column types (the "Type" column), missing values. Note anything typed wrong. For example, a date read as text, or a yes/no read as a category.
- [ ] **Ask** page: copy the summary into Claude Code and ask "What questions can this data answer for a field team?"
- [ ] Fill in `docs/research/brief-notes.md`: brief wording, data sets, user, demo sentence.

## 2. Make the real data the default (5 minutes)
- [ ] If the organisers allow it, copy the synthetic CSVs into `data/sample/` (delete or keep the mock ones). `app/core/data.py:load_sample_tables()` loads every `*.csv` there, largest first.
- [ ] If not allowed in the repo, keep using **Upload CSVs**. Say so in the demo.
- [ ] Update `data/sample/README.md`.

## 3. Fix any wrong column types (only if step 1 found some)
- [ ] `app/core/data.py`:
  - [ ] Yes/no words not recognised: add them to `TRUE_WORDS` / `FALSE_WORDS`.
  - [ ] Latitude/longitude columns with other names: add those names to `LAT_NAMES` / `LON_NAMES`.
  - [ ] Odd date formats: add them to `DATE_SHAPE`.
- [ ] Add a test for each fix in `tests/test_data.py`. Run `make test`.

## 4. Point the pages at the right columns (no code)
- [ ] Each page picks defaults with `prefer=[...]` words in `app_pages/*.py`. If the defaults are wrong for the real columns, add the real column words to the front of those lists, so the demo opens on the right view without clicks.

## 5. Specialise (the actual work)
- [ ] Check every feature against the ground rules (README.md): a tool for the health service, never one that diagnoses, triages or scores people, or ranks or flags communities. Keep small numbers hidden.
- [ ] Delete pages that don't serve the demo story: remove the file in `app_pages/`, its `st.Page` entry in `streamlit_app.py`, and its entries in `PAGES` in `tests/test_app.py`, `tests/test_robustness.py` and `scripts/smoke.sh`.
- [ ] Rename pages to the user's words (`title=` and `help=` in `streamlit_app.py`).
- [ ] New logic goes in `app/core/` with a pytest test; new UI goes in `app_pages/`.
- [ ] Fill in the About page (`app_pages/about.py`): the bracketed parts.

## 6. Before the 2:45 freeze
- [ ] `make check` (lint + types + tests) is green.
- [ ] `make smoke` is green, after updating `scripts/smoke/*.js` if the click path changed.
- [ ] Push. The hosted app redeploys from `main` on its own; open the URL on a phone.
- [ ] `make video` to record the backup demo `artifacts/demo.webm`.
- [ ] Deck: fill in the template slides (link in `docs/overnight-report.md`).
