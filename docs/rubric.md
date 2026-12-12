# Hack for Hearts: how we're judged (self-scoring checklist)

The official rubric is in section B, with the weights. Sections A and C come from the event page, the challenge video and the theme.

**Status labels:** ✅ done · ◐ partly · ✗ missing · 🎤 pitch only

Last updated 12 Dec 2026, 11:35 (data out).

## A. The awards

| Award | Source wording | What it rewards | Our evidence | Status |
|---|---|---|---|---|
| Best on the day / **people's choice** | Event page: "The strongest team output at demo time." Video: "voted by those watching presentations on the day" | A demo a general audience gets in 30 seconds | [TBD] | ✗ |
| Best to take it further / **judges' choice** | Event page: "best placed to keep going after the summit". Video: coaching and grants "with the aim of launching the app for real" | A real user, a pilot path, a team that will continue | [TBD] | ✗ |

## B. The official rubric (from the hub's content.js, reworked by the organisers 11 Dec)

Judges score each criterion 1–5 (3 = solid, 5 = outstanding). The weights add to 100.

| Criterion | Weight | What a 5 looks like | Our evidence | Status |
|---|---|---|---|---|
| **Useful on Monday** | 25 | A named user could open it on Monday and act on it as it is. Who would use it, and for what decision? | [user + decision] | ✗ |
| **Honest with the data** | 20 | Gaps, odd values and small numbers handled openly. It says what it can't show, and claims no effect without a fair comparison | Small numbers hidden; [data-quality page] | ◐ |
| **Safe and respectful by design** | 20 | A person checks or decides, with no verdicts on people or communities. Framed by strengths, designed as if communities own their data, and shaped by Aboriginal health perspectives the team sought during the day (ask a mentor or the Heart Foundation crew) | No ranking or scoring; [who we asked] | ◐ |
| **Built and grown together** | 15 | Something that works, not slides. The whole team shaped and improved it through the day, with help from mentors or specialists (commit history shows it) | [team repo commits] | ✗ |
| **Clear to a non-technical reader** | 10 | Plain words, labelled charts. A clinic manager gets the point in under a minute | Plain-language captions | ◐ |
| **Ready to carry forward** | 10 | A next step and people keen to continue: a user to partner with, and a sense of what real data would need | `docs/pitch/qa-bank.md` (pilot answers) | ◐ |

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
| Mario D'Orazio (Heart Foundation) | Could this really launch? Who pays? Who's the partner? | `docs/pitch/qa-bank.md` (money and pilot) |
| Alex Jenkins (WA Data Science Innovation Hub) | Is the data science sound: validation, leakage, small groups, bias? | §Data and model |
| Lindsey Duncan (Interfuze) | Is it buildable, secure, maintainable, and the right use of AI? | §Tech |
| More TBA | | |
