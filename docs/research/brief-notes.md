# Brief notes (12 Dec)

Sources:
- hackathon.perthai.org, every page: the home hub (Home, Team, Help, Vote, Q&A), challenge, timeline, venue, resources and prompt pack. Also the site's scripts (`content.js`, `brief.js`), which hold the full judging rubric.
- The challenge video's transcript.
- Every resource the site links to.
- The data repo, cloned at 11:30.

## The brief
**"Make Strep A data easier to see, trust and act on."** Take a synthetic dataset from a fictional Strep A trial and make it easier for a health service to see, trust and act on:
- The trial runs 2023–2025 and covers clinic visits, tests, treatment, and the point-of-care analyser's own result messages.
- It was rolled out community by community.
- It is linked to an ARF and RHD register covering 2010–2025.

**What the organiser said in the room:** the data has mistakes. Clean it up and visualise it, so frontline health workers can inform their decisions along the way.

Video: "Field teams are already testing for Strep A in remote communities. Your challenge: build the partner app to that work." Judges' Choice leads to entrepreneurship coaching and grant applications "with the aim of launching the app for real".

### Levels (start at Bronze; a great Bronze beats a broken Gold)
- **Bronze:** a clear chart or one-page dashboard showing Strep A tests, positivity and time to treatment over time, by community or region. Add a plain-English read-out a clinic manager could use.
- **Silver:** show whether point-of-care testing (or one of the *modelled programs* in `initiatives.csv`) made a difference, from time to treatment through to ARF. Compare against communities that didn't have it yet. Flag communities going quiet, and data that can't be trusted.
- **Gold:** open. Your own idea, built on Bronze and Silver.

### Judging rubric (weights add to 100; scored 1–5): see docs/rubric.md §B
| Criterion | Weight |
|---|---|
| Useful on Monday | 25 |
| Honest with the data | 20 |
| Safe and respectful by design | 20 |
| Built and grown together | 15 |
| Clear to a non-technical reader | 10 |
| Ready to carry forward | 10 |

"Safe and respectful" rewards asking a mentor, or the Heart Foundation crew, about the communities we serve. **Do this and note who we asked.**

### Ground rules
- Synthetic only.
- Tools for health services, not decisions about people: no triage, and no scoring or ranking of communities.
- Data belongs to communities (CARE).
- Be kind.

Silver's "flag communities going quiet" means data quality judged against each community's *own* history, never a league table.

## How the day runs
- **11:30 data out.** Repo: `https://github.com/perth-ai/hack-for-hearts-data`. It's a template repo, cloned at 11:30 and copied unchanged into `data/trial/` of our team repo (lucathebazooka/hack-for-hearts-2026, public).
- **Every team works in its own PUBLIC GitHub repo,** made with "Use this template".
  - Paste its address on the hub's Team tab, and push little and often: the projector shows commit counts.
  - `scripts/into_team_repo.sh <team repo>` copies our app in. It leaves out docs/, secrets and caches.
- Book 10 minutes with the trial domain specialist on the hub's Help tab, 11:30–14:30, one booking per team.
- Mentors cover: data (odd values, joins, rates, the HL7 file), AI and code, and design and demo.
- Specialists cover: health context, and cultural safety (framing, language, data sovereignty).
- 12:00 lunch in room 417.
- **15:00 submissions close** on the Team tab.
- **15:15 presentations:** 2 minutes on your own laptop through HDMI, then 1 minute of questions. **No slides: show the thing.** If the laptop won't connect within 15 seconds, they open the repo instead.
- 16:45 winners announced.

### What to hand in before 15:00
1. Project name and one line on what it does.
2. Who it's for and what they would do with it.
3. Where a person says yes: who checks or approves the output, and when.
4. How we used the data: what we trusted, what we threw out, what we would not claim.
5. Public team GitHub repo.
6. Demo link, if we have one.

## The data (from the repo README and data_dictionary.csv)
- Made by Interfuze. Licence: CC BY-NC 4.0, credit "Hack for Hearts synthetic dataset, Interfuze".
- Region labels are neutral and community and clinic names are invented. "Do not use it to compare, rank or describe real places."
- Contents: 19 CSVs, `data_dictionary.csv`, and the HL7 file with its guide (`README_POCT_HL7.md`).
- **The app loads all 20 tables in about 2 seconds:** sidebar → Trial data. It reads `data/trial/` by default, then `data/raw/`, or `$DATA_DIR`.

| Area | Tables (rows) |
|---|---|
| Strep A trial, 2023–2025 | gas_visits (12,567), gas_tests (11,509), gas_treatment (11,509), gas_outcomes (11,509), gas_participants (8,133), gas_poct_runs (6,200) + gas_poct_hl7_messages.txt |
| Places | communities (59; 43 in the trial, 38 with a PoCT start date), regions (20, in NT, WA, QLD, SA and NSW), population (3,840), age_bands |
| Register, 2010–2025 | patients (10,394), arf_episodes (7,702), rhd_diagnoses (7,441), prophylaxis_doses (568,433), echocardiograms (58,148), surgery (1,987) |
| Convenience | monthly_counts (region × month ARF), adherence_summary (patient × year) |
| Programs | initiatives (6): skin sore screening (R01, R02, 2018–21); remote housing upgrade (R06 WA, from 2019); **reporting change, notification starts (R06–R10 WA, 2015)**; outreach injection nurses (R05, 2020); community prevention program (R11, R12, 2021); clinic recall upgrade (R16, 2017) |

How the tables join:
- tests → visits on `visit_id`, and visits → communities on `community_id`. Each is one-to-one or many-to-one, with no orphans.
- One treatment and one outcome per test.
- **Final result** = `result_2_if_repeat` if present, else `result_1`. If the point-of-care test never gave a valid result, use `lab_culture_result`.
- Results are the words "Strep A detected" / "Strep A not detected", plus "Assay Invalid. Repeat Assay.", "Strep A Indeterminate. Repeat Assay." and "Error Assay Aborted.".
- CSV times are clinic local time; HL7 times are UTC.

### Data quality: what's clean and what isn't (scanned 11:35)
**Clean:**
- No duplicate IDs or rows in any table.
- No unreadable dates. Nothing happens before birth or after death, and no visit comes before consent.
- No negative times or impossible ages, and adherence never exceeds 100%.
- Every link between tables resolves.
- No point-of-care test happens before its community's start date.

**To handle openly (this is the "honest with the data" score):**
1. **39 HL7 messages were sent twice.** The file has 6,239 messages for 6,200 runs, and each duplicate is identical, including its message ID. Remove duplicates on `message_control_id`.
2. **308 analyser runs gave no result:** 159 invalid, 84 indeterminate, 65 aborted. Repeats are in `result_2_if_repeat`, and 30 repeats were invalid again.
3. **649 tests (5.6%) weren't collected to protocol:** insufficient volume, dry lesion, lesion cleaned first, wrong temperature, untrained collector, or more than 2 hours' delay.
4. **Communities going quiet:** some trial communities have months with no visits. C048 has 7 empty months and C055 has 5.
5. **WA ARF counts jump in 2015 because notification started then** (initiative I03; WA Health confirms notifiable from 19 June 2015). That's a reporting change, not more disease.
6. **Five trial communities never got point-of-care testing** (lab only). These are the natural comparison group for Silver.
7. **Only 49 ARF episodes (0.6%) link back to a Strep A visit.** ARF "after a positive test" rests on very small numbers.
8. **The two test types turn around very differently:** point-of-care takes 0.4–1.5 hours (median 0.7), and lab culture takes 48–120 hours (median 84). Never average them together.

## Resources the site links to (all read)
- AIHW ARF/RHD, MnW, CARE, CSIRO and the SToPPING ARF trial: summarised in domain-brief.md.
- **Menzies guideline:** the **2025 edition** replaces 2020 (rhdaustralia.org.au/arf-rhd-guidelines). Update any "2020 guideline" wording.
- **The Kids, June 2026:** molecular point-of-care throat testing in Kimberley schools found 1 in 6 children with Strep A, more than half with no symptoms. Symptom-based care misses infections. Now scaling as START Strep A across WA, NT, SA and QLD.
- **WA RHD Register:** ARF and RHD notifiable in WA since 19 June 2015. Clinicians must notify every case and the treatment given. Data goes monthly to health services and annually to AIHW, and only clinicians get read-only access.
- **Monash CARE page:** Indigenous Data Sovereignty means communities govern the collection, ownership and use of data about them. CARE = Collective benefit, Authority to control, Responsibility, Ethics. It complements FAIR.
- **Prompt pack** (hackathon.perthai.org/prompts): prompts for getting to know the data, Bronze chart, Bronze dashboard, Silver intervention, Silver sites going quiet, and checking your own work.
- **No-code options:** Datawrapper, Flourish, Looker Studio.

## Our choice
- **User:** [e.g. a remote clinic manager, or the field team lead]
- **Job they're doing:** [what they need to decide or do this week]
- **Our demo in one sentence:** "[User] opens [app], sees [X], and [does Y] in [time]."
- **Who says yes:** [who checks or approves the output, and when]

## What we heard in the room
| Who | What they said | So we will |
|---|---|---|
| Organiser | Data has mistakes; clean up, visualise, so frontline workers can inform decisions as they go | Data-quality view + Bronze dashboard |

## Open questions
- [ ] Laundry idea: there is no laundry program in `initiatives.csv`. The closest is the remote housing upgrade (R06, 2019, incidence), which fits Silver as a modelled program.
- [ ] Ask the domain specialist which mistakes matter most to a clinic.
