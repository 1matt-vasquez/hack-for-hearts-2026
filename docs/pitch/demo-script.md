# Two-minute demo script

> **Superseded by [pitch-script.md](pitch-script.md)** (problem, how we solve it, demo; 2 minutes + 1 minute of questions). Use that one on stage.

Run `make run` before you start, so the app is open on the **Clinic dashboard**. Say "synthetic data" and "a person decides" out loud. If the laptop won't connect to the HDMI in 15 seconds, they open the repo instead, so the README's hand-in section has to stand on its own.

| Time | Screen | Say (about this much) |
|---|---|---|
| 0:00–0:15 | Clinic dashboard, top | "Strep A testing in remote clinics now gives a result in 15 minutes instead of days away at a lab. We built the partner app that makes that data easy for a health service to see, trust and act on." |
| 0:15–0:40 | Dashboard: pick a region, read the plain-English box, scroll to time to treatment | "A regional RHD team picks their region and reads it in a minute: tests, positive rate, and how fast positives are treated. Point-of-care positives are treated the same day about twice as often." |
| 0:40–1:05 | Impact: testing & programs: metrics, then the 'testing starts' chart | "Is that real? We compare communities that had point-of-care testing with ones that didn't have it yet, in the same months. Same-day treatment goes up 34 points, and it jumps in the month each community starts. ARF: too few cases to tell, and we say so." |
| 1:05–1:30 | Where to look: click a region pin (panel slides out), then a community; scroll to "Places to check" | "The trial team told us there's no way to see where Strep A will strike next. Click a region and its story slides out: what's rising above its own usual, what's gone quiet, what's predicted. Below, the places to check this month, with plain reasons, never a score. A person decides." |
| 1:30–1:50 | Record a test: switch Work offline on, save a test, switch it off, Sync | "Clinic staff can record a test with no connection. It waits on the laptop and syncs to the community health service's own server, never counted twice." |
| 1:50–2:00 | About page, 'Where a person says yes' | "Nothing here judges a person or a community: the regional team reviews every flag with the clinic. Built only on the organisers' synthetic data." |

## Likely questions (one-line answers)

- **Who controls the data?** The community-controlled health service. Offline records sync to their server, and the app compares places only with their own history.
- **How sure are you about the 34 points?** The 95% range is 28–39, from re-sampling whole communities. With few communities that never had testing, the true uncertainty is a bit wider. It's synthetic data, so the size is illustrative.
- **Why not rank the hotspots?** The ground rules, and communities own their data. We show places above their own usual, by name, and a person decides.
- **What would real data need?** Analyser results flowing in, treatment records checked against clinic notes, and the community's say in what is shown.
