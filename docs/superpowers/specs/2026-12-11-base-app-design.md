# Hack for Hearts: base app design (pre-build, 11 Dec 2026)

Approved by Luca in conversation on 11 Dec 2026 ("go ahead and build that").

## Intent

This is a **reusable base**, not the product. The real brief and synthetic data sets are revealed at 10:05 AM on Sat 12 Dec, and the problem could be completely different from anything guessed tonight. The base exists so the team spends tomorrow on the problem, not on setup:
- data loading
- profiling
- charts
- a model
- explanations
- tests
- a theme
- docs

Everything must work for **any CSV schema**. Each page must be easy to delete or rename.

**Why these pages.** The event page, challenge video and trial page all point at one context. Field teams test for Strep A at the point of care (cobas Liat, 15 min) on skin-sore swabs in remote communities. The challenge is to "build the partner app to that work". The event page says faster testing "gives a clearer picture of where infections are happening". So the base leans towards three questions: where and when infections cluster, how a point-of-care test compares with the lab, and who might need follow-up. It still handles anything else.

## Goals
- Load one or more CSVs (upload, or the bundled synthetic sample) and profile them in seconds, whatever the columns.
- Generic views:
  - where and when (place × time × outcome)
  - test agreement (any two yes/no columns)
  - a baseline model with plain-language explanations and a fairness check
- Works with **no API key and poor connectivity**. The Ask page degrades to a copyable summary.
- Usable at phone width; calm, accessible health-sector look.
- Tested: pytest unit tests, Streamlit AppTest smoke tests of every page, and a Playwright click-through that can record a demo video.
- Docs ready: README, CLAUDE.md, domain brief, pitch, Q&A, video script, pilot plan, rubric and day plan templates.

## Non-goals (tonight)
- Guessing the final product, user or target.
- Real patient data, or any non-synthetic data.
- Accounts, logins, databases or a backend.
- Polished final copy: About and the pitch are templates.

## Anti-goals (a failure even if it works)
- Hard-coding column names from tonight's mock data into page logic.
- Real Aboriginal community names in fake data. Use "Community 01" and so on, for cultural safety.
- Claiming Australian hosting or production readiness. The demo is synthetic data on overseas hosting.
- A model presented as clinical advice. Every prediction view carries "decision support, not diagnosis".

## Constraints
- Python 3.12 (uv), Streamlit 1.68, pandas 3.1 (copy-on-write, string dtype), scikit-learn 1.10, shap 0.54.1, fairlearn 0.15, anthropic 2.20 (optional at runtime).
- No Anthropic API key. Luca uses Claude Code on Max, which apps cannot use. A key may be added later via `st.secrets` or `ANTHROPIC_API_KEY`.
- Hosting is undecided (live link, laptop demo or video). The app must run locally with `uv run streamlit run app/Home.py`, and must be deployable to Streamlit Community Cloud or Render without code changes.

## Approaches considered
1. **Streamlit multipage with `st.navigation`, logic in small modules (chosen).** It's the fastest path for a Python developer and keeps each page in one file. It has Streamlit's own agent skill and AppTest, and deploys free from GitHub. The trade-off is a generic look and that it's not a native phone app.
2. **Single-page Streamlit with tabs.** Simpler, but every feature shares one file, so tomorrow's edits would collide and pages can't be dropped cleanly.
3. **Static HTML/JS app (Claude Artifacts).** Better as an offline phone-style field app, but it can't run pandas, scikit-learn or SHAP. Kept as tomorrow's fallback if the brief demands an offline mobile form.

## Design

### Layout
```
app/
  Home.py            entry: st.navigation, sidebar data picker, page config
  core/
    data.py          load CSVs, sample data, column-type inference, profile
    insights.py      where/when aggregation, test agreement metrics
    model.py         preprocessing pipeline, baselines, metrics, SHAP, plain-language reasons, fairness
    llm.py           data summary builder, optional Claude call, no-key fallback
    ui.py            shared UI helpers (disclaimer, empty states, column pickers)
  views/
    data_page.py
    where_when.py
    compare_tests.py
    model_page.py
    ask.py
    about.py
data/sample/         synthetic CSVs (committed, clearly labelled)
scripts/make_mock_data.py
tests/               pytest: core modules + AppTest per page
scripts/smoke.sh     Playwright CLI click-through (+ optional video)
.streamlit/config.toml  theme
```
`core/` has no Streamlit imports. That keeps it unit-testable and reusable if tomorrow needs a different front end.

### Shared state
The sidebar on every page holds:
- the data source (sample or upload)
- the uploaded files (multiple)
- the active table

Tables live in `st.session_state["tables"]`, a dict of name to DataFrame. Loading is cached with `st.cache_data`.

### Pages
1. **Data:**
   - shape, column list with inferred role (id, date, numeric, category, yes/no, text, coordinates)
   - missing values, numeric summary, first rows
   - an auto chart per chosen column
   - a download of the cleaned table
2. **Where and when:**
   - pick a place column, a date column (optional), an outcome column, and which value counts as positive (auto-suggested)
   - shows counts and positive rate by place (sorted, with a minimum-count filter so tiny groups aren't flagged), and a weekly or monthly trend
   - a map if latitude/longitude columns exist
   - flags "hotspots": places whose rate is well above the overall rate, with a count threshold. Plain rule; no ML.
3. **Compare tests:**
   - pick a "quick test" column and a "reference" column, both yes/no
   - shows a 2×2 table, sensitivity, specificity, PPV, NPV and agreement, with Wilson 95% intervals and counts
   - optional breakdown by a group column
4. **Model:**
   - pick a target (binary, or one class vs the rest) and features (ID-like and leakage-suspect columns suggested for exclusion)
   - trains logistic regression and gradient boosting with a stratified split, and shows ROC AUC, recall, precision and a confusion matrix at an adjustable threshold
   - SHAP global importance, and for one chosen row, a plain-language "why flagged" built from the top SHAP contributions, no LLM needed
   - fairness: fairlearn `MetricFrame` recall and selection rate by a chosen group column
   - banner: "Decision support on synthetic data, not a diagnosis."
5. **Ask:**
   - builds a compact text summary of the active table plus any model results
   - if a key is present: a chat with Claude over that summary, never raw rows
   - if no key: shows the summary with a copy button and a note to paste it into Claude
6. **About:** template sections for the problem, who it's for, impact story, data sovereignty (CARE principles, Maiam nayri Wingara, community control, Australian hosting for real use, synthetic-only demo) and team.

### Synthetic data (`scripts/make_mock_data.py`, fixed seed)
- `data/sample/strep_a_tests.csv`, about 2,000 rows:
  - test_id, test_date (12 months), community (Community 01–12), remoteness (regional/remote/very remote), latitude, longitude (jittered fake points inside WA's bounding box, not real places), age, sex, sore_site, sore_count, poc_result, lab_result, days_to_lab_result, treated_same_day, household_size, prior_skin_sores_12m
  - target-like field: `lab_result`
  - built-in signal: 2–3 hotspot communities with a seasonal rise; POC sensitivity about 0.9 and specificity about 0.95 against the lab
- `data/sample/patient_register.csv`, about 600 rows: HANDOFF's RHD-style register (patient_id, age, sex, region, household_size, prior_arf_episodes, sore_throat_presentations_12m, skin_sore_presentations_12m, bpg_doses_due, bpg_doses_received, adherence_pct, distance_to_clinic_km, missed_appointments, echo_result, rhd_severity, high_risk). This exercises multi-file upload and the Model page.
- Both files carry a `SYNTHETIC` note: in the README, in the app banner when the sample is used, and in a header comment written to a sidecar `data/sample/README.md`.

### Theme
`.streamlit/config.toml`:
- light base, deep teal primary, warm neutral background, high-contrast text, system font stack
- layout `centered` on narrow screens
- no red/green-only encodings; charts use colour plus labels

### Testing
- **Unit:**
  - type inference on odd schemas (all-text, dates as strings, yes/no as Y/N/1/0/"Positive")
  - profile on an empty table
  - where/when aggregation and hotspot rule
  - agreement metrics against a hand-computed 2×2
  - model pipeline trains on both sample files and on a random schema
  - SHAP reasons have the right length and sign
  - LLM fallback with no key
- **AppTest:** every page renders with the sample data and no exceptions; key widgets exist.
- **Playwright CLI script:** open each page, upload a CSV, run the model, screenshot. Optional `video-start` for the backup demo.

## Left to the builder
- Exact chart types (Streamlit native charts or Altair).
- Thresholds for the hotspot rule and minimum counts, as long as they're on screen and adjustable.
- Copy wording, kept plain and short.
