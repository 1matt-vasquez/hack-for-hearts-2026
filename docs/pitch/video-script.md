# Backup demo video (60–90 seconds)

**Purpose:** if the wifi or the hosted app fails during judging, play this. Record it by 2:45 PM.

## Record
1. Automated click-through, recorded by the browser smoke script:
   ```bash
   VIDEO=1 scripts/smoke.sh   # writes artifacts/demo.webm
   ```
   Edit `scripts/smoke.sh` and `scripts/smoke/*.js` so the clicks follow the demo story, not every page.
2. Or record by hand: macOS **Cmd+Shift+5**, then "Record selected portion", on the app window, with the voice-over below.

## Script (fill in on the day)

| Time | On screen | Voice-over |
|---|---|---|
| 0:00–0:08 | Title card / app home | "[App] helps [user] [job]." |
| 0:08–0:25 | Load the day's data | "This is the organisers' synthetic data: [what one row is]." |
| 0:25–0:50 | The key view | "[The number that matters, and what it means.]" |
| 0:50–1:10 | Click: why | "It shows why, in plain words, so a clinician can check it." |
| 1:10–1:25 | Trust | "Works offline. The community controls the data. Decision support, not diagnosis." |
| 1:25–1:30 | Close | "[One line.]" |

Captions: put the voice-over text on screen too (the venue may be noisy, and captions help everyone).
