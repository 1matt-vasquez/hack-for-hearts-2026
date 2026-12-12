# Pitch script: 2 minutes + 1 minute of questions

**Format (from the organisers):** 2 minutes on our own laptop through HDMI, then 1 minute of questions. No slides: we show the app. If the laptop won't connect within 15 seconds, the judges open the repo instead, so the README's hand-in section has to stand on its own.

**Shape:** the problem (25 s), how we solve it (20 s), the demo (65 s), the close (10 s). About 280 spoken words, which is 2 minutes at a calm pace.

**Before you go up:**
- The app is running and open on **Clinic dashboard**, with **All communities** selected in the sidebar (the numbers below are for all communities).
- Open **Impact: testing & programs** and **Where to look** once beforehand, so they've loaded and nothing spins on stage.
- **Who says what:** Matthew does the problem, Luca does how we solve it, and then you take turns: Matthew on the dashboard, Luca on Impact, Matthew on Where to look, Luca on the close.
- **Luca drives the laptop the whole time,** so nobody passes it across mid-demo. When Matthew is speaking, Luca switches screens on Matthew's cue words (in **bold**).
- Every number below is on screen when you say it, and all of them come from the organisers' synthetic data.

---

## 1. The problem (0:00–0:25) · Matthew

Clinic dashboard on screen; don't touch it yet.

> Rheumatic heart disease starts with something small: a sore throat or a skin sore caused by Strep A. Untreated, it can lead to rheumatic fever and lifelong heart damage. Of the 12,000 Australians living with it, 81% are First Nations people, and it most often starts in childhood.
>
> Field teams now test for Strep A on the spot, in under an hour instead of days. But the data comes in messy, and regional health teams can't easily see what it's telling them.

## 2. How we solve it (0:25–0:45) · Luca

> We built the partner app for that testing, for regional RHD teams and clinic managers. It shows what's happening in their region, checks fairly whether point-of-care testing works, and shows where Strep A is above each place's own usual.
>
> It works offline, and a person decides everything: no patient scores, no ranking of communities.

## 3. Demo (0:45–1:50) · taking turns

**Clinic dashboard (0:45–1:00) · Matthew.** Point at the four numbers.

> This is **Monday morning** for a regional team. Last month: 332 tests, 45% positive, 61% treated the same day, and 13 positives not treated, to check against clinic records.

**Impact: testing & programs (1:00–1:25) · Luca.** Open it as you say **"worth it"**. Point at the four numbers, then the chart's jump at "Testing starts".

> Is point-of-care testing **worth it**? We compare communities that had it with ones that didn't have it yet, in the same months. Same-day treatment goes up 34 points. Positives never treated drop from 13 in 100 to 7. Rheumatic fever? Too few cases to tell, and we say so.

**Where to look (1:25–1:50) · Matthew.** Luca opens it on **"next"**, picks **Rising above its own usual**, then **Predicted, next 3 months** on **"prediction"**.

> The trial team told us they can't see where Strep A is coming **next**. This map compares each community only with its own usual, never with each other. The three-month **prediction** beats a seasonal average, but only slightly, so it's a nudge to look, not a forecast.

## 4. Close (1:50–2:00) · Luca

Stay on the map.

> The regional team reviews every flag with the clinic, and clinicians decide treatment. All of this is synthetic data. Next, we want to pilot it with one community-controlled health service. Thank you.

---

## If you're running long

- **Cut first:** "and it most often starts in childhood" (save 3 s).
- **Cut second:** "to check against clinic records" (save 2 s), and point at the number instead.
- **Never cut:** "a person decides everything", "too few cases to tell", "a nudge to look, not a forecast" and "synthetic data". The judges score honesty and safety, which is 40 of the 100 points.

## If you're running short (or a judge asks about clinics with no signal)

Open **Record a test (offline)**, switch **Work offline** on, save a test, switch it off and press **Sync**:

> Clinic staff can record a test with no connection. It waits on the laptop and syncs to the health service's own server later, never counted twice.

---

## One minute of questions

The full list, with follow-ups on the model, data, community, tech and money, is in [qa-bank.md](qa-bank.md).

Answer in one or two sentences, then stop. **Luca** takes model, data and tech questions; **Matthew** takes user, community, pilot and money questions.

| If they ask | Say |
|---|---|
| **Who controls the data?** | The community-controlled health service. Offline records sync to their own server, and the app only compares a place with its own history. |
| **Is it clinically safe?** | It doesn't diagnose, triage or score anyone. It shows a health service where to look, and clinicians decide treatment as they do now. |
| **How sure are you about the 34 points?** | The 95% range is 28 to 39, from re-sampling whole communities, over 28 months. It's synthetic data, so the size is illustrative; the method is the point. |
| **What model do you use, and how good is it?** | It learns from each community's past months to guess its positive tests for the next three months. On months it hadn't seen, it's off by about one and a half tests, a little better than the usual for that time of year, so it's a nudge to look, not a forecast. |
| **Why not rank the hotspots?** | The ground rules, and communities own their data. We show each place against its own usual, by name, and a person decides what it means. |
| **Does it add work for a clinic?** | No new data entry. It reads what the analysers and clinics already record; the offline form is only for places with no signal. |
| **Where's the AI?** | The prediction is a machine-learning model trained only on community-level monthly counts, never on people. The chat on **Ask (demo)** has pre-written answers filled with live numbers: not live AI, on purpose, so it works offline and nothing leaves the laptop. |
| **What would real data need?** | Analyser results flowing in, treatment records checked against clinic notes, and the community's say in what's shown. |
| **Did you talk to community?** | We spoke to the Strep A skin-sore trial team today, not to community members, and we say so. A pilot starts with the health service setting the questions. |
| **What's next?** | A six-month pilot with one community-controlled health service, running alongside how they work now. |

## Where the numbers come from

All from the organisers' synthetic dataset in `data/trial/`, as the app shows them on 12 Dec 2026. Check them on screen before going up, because a teammate's change can move them.

| Number | Screen |
|---|---|
| 332 tests, 45% positive, 61% same day, 13 not treated (November 2025, all communities) | Clinic dashboard |
| +34 points same-day treatment (range 28–39); never treated 13% → 7% | Impact: testing & programs |
| 3 communities clearly above their own usual (November 2025) | Where to look → Rising above its own usual |
| Prediction off by 1.41 positives vs 1.49 seasonal and 1.60 last year's average (the 5 hidden periods on screen); 1.49 vs 1.52 across 13 hidden periods | Where to look → "How the prediction works" |
| 12,236 people living with ARF or RHD, 81% First Nations (data to 31 Dec 2025) | AIHW, see `docs/research/domain-brief.md` (not in the app) |
