# Hack for Hearts: how we're judged (self-scoring checklist)

The judging rubric isn't published yet. Fill in the brief's exact wording at 10:05. Until then, this is built from the event page, the challenge video and the theme.

**Status labels:** ✅ done · ◐ partly · ✗ missing · 🎤 pitch only

Last updated 11 Dec 2026, evening (pre-build).

## A. The awards

| Award | Source wording | What it rewards | Our evidence | Status |
|---|---|---|---|---|
| Best on the day / **people's choice** | Event page: "The strongest team output at demo time." Video: "voted by those watching presentations on the day" | A demo a general audience gets in 30 seconds | [TBD] | ✗ |
| Best to take it further / **judges' choice** | Event page: "best placed to keep going after the summit". Video: coaching and grants "with the aim of launching the app for real" | A real user, a pilot path, a team that will continue | [TBD] | ✗ |

## B. The brief's criteria (paste at 10:05)

| Criterion (brief wording) | Our evidence | Status | Owner |
|---|---|---|---|
| [TBD] | | | |
| [TBD] | | | |

## C. Theme requirements (from the event page and HANDOFF)

| Requirement | How the base covers it | Status |
|---|---|---|
| Helps the people tackling RHD: field teams, clinics | About page template; user picked at 10:35 | ◐ |
| Uses the synthetic data set(s) | Any CSV loads; multi-file upload | ✅ |
| Respects community control of data (Indigenous data sovereignty) | About page: CARE and Maiam nayri Wingara; no rows sent to AI; synthetic-only banners | ◐ (needs a sentence specific to the brief) |
| Cultural safety | Neutral fake place names; plain language; no ranking of communities, small numbers hidden | ◐ |
| Low connectivity | Works offline on a laptop; system fonts; map is the only online piece | ✅ |
| Clinic workload | [The feature must save time, not add data entry] | ✗ |
| Uses AI meaningfully | Optional Claude summary chat; [the AI feature chosen for the brief, at service level] | ✗ |

## D. Judges and what they'll probe

| Judge | Likely questions | Our answer lives in |
|---|---|---|
| Prof Ray Mahoney (UQ / CSIRO; Chief Investigator, SToPPING ARF) | Does this fit how field teams and ACCHOs actually work? Is it clinically safe? Who controls the data? | `docs/pitch/qa-bank.md` §Clinical, §Sovereignty |
| Mario D'Orazio (Heart Foundation) | Could this really launch? Who pays? Who's the partner? | `docs/pitch/pilot-plan.md`, `business-case.md` |
| Alex Jenkins (WA Data Science Innovation Hub) | Is the data science sound: validation, leakage, small groups, bias? | §Data and model |
| Lindsey Duncan (Interfuze) | Is it buildable, secure, maintainable, and the right use of AI? | §Tech |
| More TBA | | |
