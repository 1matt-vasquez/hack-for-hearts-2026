# Brief notes (12 Dec)

Source: hackathon.perthai.org, all pages: home hub, challenge, timeline, venue, resources and prompt pack. Read at 11:10, before the data was released.

## The brief
Take a synthetic dataset from a fictional Strep A trial and make it easier for a health service to see, trust and act on. The trial runs 2023–2025 and covers clinic visits, tests, treatment, and the point-of-care analyser's own result messages. It was rolled out community by community. The dataset is linked to an ARF and RHD register covering 2010–2025.

Built with the Heart Foundation, UQ (the Poche Centre, which hosts SToPPING ARF) and CSIRO. "Today we build ideas they may choose to use."

### Levels (start at Bronze; a great Bronze beats a broken Gold)
- **Bronze:** a clear chart or one-page dashboard showing Strep A tests, positivity and time to treatment over time, by community or region. Add a plain-English read-out a clinic manager could use.
- **Silver:** show whether point-of-care testing (or one of the *modelled programs*) made a difference, from time to treatment through to ARF. Compare against communities that didn't have it yet. Flag communities going quiet, and data that can't be trusted.
- **Gold:** open. Your own idea, built on Bronze and Silver.

The laundry idea may fit Silver as one of the "modelled programs". Check the data dictionary for it.

### Ground rules
- Synthetic only.
- Tools for health services, not decisions about people: no triage, and no scoring or ranking of communities.
- Data belongs to communities (CARE).
- Be kind.

Note: Silver asks us to *flag* sites going quiet and untrustworthy data. That is data quality compared with each community's own history, not a ranking.

## How the day runs
- **11:30 data out.** The data repo is not public until then (GitHub returns 404 at 11:11). "Everyone gets help from the moment the data is out, so nobody gets a head start." Don't use the data before 11:30.
- **Every team works in its own PUBLIC GitHub repo**, made with "Use this template" on the data repo. Judges look at it, and the projector shows each team's commit count. Paste the repo address on the hub's Team tab, and push little and often.
  - Our base-app repo is private and separate. On the day: create the team repo from the template, then copy the base app into it (see below).
- Mentors and domain specialists from 11:30. Book 10 minutes with the trial specialist on the Help tab, 11:30–14:30, one booking per team.
- Lunch at 12:00 in room 417.
- **15:00 submissions close** (on the Team tab).
- **15:15 presentations:** 2 minutes on your own laptop through HDMI, then 1 minute of questions. **No slides needed: show the thing.** If a laptop won't connect within 15 seconds, they open the repo instead.
- 16:45 winners announced.

### What to hand in before 15:00
1. Project name and one line on what it does.
2. Who it's for and what they would do with it.
3. Where a person says yes: who checks or approves the output, and when.
4. How we used the data: what we trusted, what we threw out, what we would not claim.
5. Public team GitHub repo.
6. Demo link, if we have one.

### Judging
- Booth scores in the afternoon decide who presents (about 8–9 teams).
- Judges' Choice: half booth scores, half presentation. $500, plus support to take the project further.
- People's Choice: $500, by room vote.
- Judges:
  - Prof Ray Mahoney (CSIRO)
  - Alex Jenkins (WA Data Science Innovation Hub)
  - Mario D'Orazio (Heart Foundation)
  - Dr Sam Donegan (MLAI): new, not in our earlier notes
  - Lindsey Duncan (Interfuze)

## Data sets (from the resources page and prompt pack; confirm against data_dictionary.csv at 11:30)
Repo: `https://github.com/perth-ai/hack-for-hearts-data`. ZIP backup: `hackathon.perthai.org/data/strep-a-synthetic.zip`. A host also has a copy on USB.

Contents: CSV tables, the analyser's HL7 result messages, and `data_dictionary.csv`.

| Table | Named columns we know of | Joins |
|---|---|---|
| gas_participants | participant_id | |
| gas_visits | visit_id, participant_id, community_id | |
| gas_tests | visit_id, test_type (lab culture or point of care), result_1 ("Strep A detected" …), result_turnaround_hours, protocol deviations | visit_id |
| gas_treatment | days_to_treatment (0 = same day) | visit_id? |
| gas_outcomes | ? | |
| gas_poct_runs | analyser runs: invalid, indeterminate or aborted | |
| communities | community_id, region, poct_start_date (blank = never) | community_id |
| arf_episodes | preceding_gas_visit_id | patient_id |
| RHD register | patient_id | |

**This doesn't match our mock data.** Ours is one flat `strep_a_tests` table for one year. Theirs is several linked tables across 2010–2025. The base app reads any CSV, but most Bronze and Silver measures need joins first (tests → visits → communities). So the first build step is a small join step in `app/core/` that produces one tidy table per question.

## Our choice
- **User:** [e.g. a clinic manager in a remote health service]
- **Job they're doing:** [what they need to decide or do]
- **Our demo in one sentence:** "[User] opens [app], sees [X], and [does Y] in [time]."
- **Who says yes:** [who checks or approves the output, and when]

## What we heard in the room
| Who | What they said | So we will |
|---|---|---|
| | | |

## Open questions
- [ ] Is a laundry (or another program) one of the "modelled programs"? Check the data dictionary.
- [ ] Can we present from Streamlit on the laptop over HDMI? (Yes, but test it at the booth.)
- [ ] Base app into the public team repo: copy the files in, or add the data to our repo and make it public?
