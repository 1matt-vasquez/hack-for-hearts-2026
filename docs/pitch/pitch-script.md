# Pitch script: 2 minutes + 1 minute of questions

**Format:** 2 minutes on our laptop through HDMI, then 1 minute of questions. No slides: we show the app.

**Who says what:** Matthew does the problem, Luca does the solution, then you take turns through three scenarios. **Luca drives the laptop the whole time.** When Matthew speaks, Luca clicks on the words in **bold**.

| Time | Part | Speaker | Screen |
|---|---|---|---|
| 0:00–0:20 | The problem | Matthew | Dashboard |
| 0:20–0:35 | Our solution | Luca | Dashboard |
| 0:35–0:50 | Scenario 1: how did last month go? | Matthew | Dashboard |
| 0:50–1:25 | Scenario 2: where might Strep A pick up next? (the novel part) | Luca | Where to look |
| 1:25–1:45 | Scenario 3: just ask | Matthew | Ask the data |
| 1:45–2:00 | Close | Luca | Ask the data |

The wording builds on Eric's Gemini draft (GitHub issue #2), cut to fit 2 minutes and split into the three scenarios.

**Set up before you go up:**
1. Open **Dashboard** with **All communities** selected. The numbers below are for all communities.
2. Open **Where to look** once, then go back to **Dashboard**. That way the map has loaded and won't spin on stage. It opens on **Dec 2026 (predicted)** by itself.
3. Clear the chat in **Ask the data**.

---

## The problem · Matthew (0:00–0:20)

> Rheumatic heart disease starts with something simple: a Strep A sore throat or skin sore. Left untreated, it can lead to rheumatic fever and lifelong heart damage. Over 12,000 Australians live with it, and 81% are First Nations people.
>
> Field teams can now test for Strep A on the spot, in under an hour. But the data comes in messy, so regional teams can't see what's actually happening.

## Our solution · Luca (0:20–0:35)

> So we built a companion tool for regional RHD teams. It works offline, shows what testing is finding, looks ahead, and answers their questions in plain English.
>
> A person decides everything: there are no patient scores, and we never rank communities.

## Scenario 1: how did last month go? · Matthew (0:35–0:50)

**Screen:** Dashboard. Point at the four numbers.

> Scenario one: it's Monday morning. How did last month go? 332 tests, 45% positive, 61% treated the same day, and 13 untreated positives to double-check against clinic records.

## Scenario 2: where might Strep A pick up next? · Luca (0:50–1:25)

This is the longest scenario: it's what's new.

**Clicks:** open **Where to look**. It opens on **Dec 2026 (predicted)**, so there's nothing to drag.
- On **"February 2027"**, point along the **When** slider in the sidebar.
- On **"160"**, point at **Predicted positives** in the sidebar.
- On **"own usual"**, point at the coloured glow on the map.

> Scenario two is the novel part. The trial team told us they want to look ahead, not just react.
>
> So the app predicts positive tests for every trial community, month by month, up to **February 2027**, from each place's own history and seasons. This December, it expects about **160** positives.
>
> What's novel is how it shows it: each place is compared only with its **own usual**, never ranked against others. The data ends in 2025, so it's a nudge to look, not a forecast.

## Scenario 3: just ask · Matthew (1:25–1:45)

**Clicks:** Luca opens **Ask the data** (bottom right) on **"ask"**, then taps **Is point-of-care testing making a difference?**

> Scenario three: a manager just wants to **ask**. Is point-of-care testing working? Clinics with it treated 34 more in every 100 positives on the same day. Rheumatic fever? Too few cases to tell, so it says so.

## Close · Luca (1:45–2:00)

> The regional team reviews every flag with the clinic, and clinicians make every decision. Everything you saw is synthetic data. Next, we want to co-design a pilot with one community-controlled health service. Thank you.

---

## If you're running long

- **Cut first:** "in under an hour" (the problem).
- **Cut second:** "month by month" (Scenario 2).
- **Never cut:** "the novel part", "a person decides everything", "never ranked", "a nudge to look, not a forecast", "too few cases to tell" and "synthetic data". Honesty and safety are 40 of the 100 points.

## If you're running short

Pick one, in this order:

1. **The 2015 trap (Luca).** Open **What's working** and pick **Reporting change** under **Program** in the sidebar.
   > We also caught a trap. In 2015, some regions started recording rheumatic fever, and cases almost doubled, from 32 to 62 per 100,000. That's counting, not disease, and the app says so.
2. **Another question (Matthew).** In **Ask the data**, tap **Where should we send support this month?**
   > It lists 17 communities with a reason to check in, by region and never ranked, like "testing went quiet" or "no treatment recorded".

---

## One minute of questions

Answer in one or two sentences, then stop. **Luca** takes model, data and tech questions. **Matthew** takes user, community, pilot and money questions. The full list is in [qa-bank.md](qa-bank.md).

| If they ask | Say |
|---|---|
| **What model do you use?** | It learns from each community's past months to guess its positive tests each month, up to February 2027. On months it hadn't seen, it's usually off by about one and a half tests per community. |
| **The data ends in 2025. How can you predict December 2026?** | The first three months use the full model. After that it's each place's own usual seasonal pattern, and the map labels it a rough guide. |
| **Is the chatbot live AI?** | No, on purpose. The answers are worked out from the data on the laptop, so it works offline and nothing leaves the health service. |
| **Who controls the data?** | The community-controlled health service. Records sync to their own server, and each place is only compared with its own history. |
| **Is it clinically safe?** | It doesn't diagnose, triage or score anyone. It shows a health service where to look, and clinicians decide treatment as they do now. |
| **How sure are you about the 34?** | Somewhere between 28 and 39, at 95%. It's synthetic data, so the size is illustrative; the method is the point. |
| **Why not rank the hotspots?** | The ground rules, and communities own their data. We show each place against its own usual, and a person decides what it means. |
| **Does it add work for a clinic?** | No new data entry. It reads what the analysers and clinics already record. |
| **Did you talk to community?** | We spoke to the Strep A trial team today, not to community members, and we say so. A pilot starts with the health service setting the questions. |
| **Did the data fool you anywhere?** | Nearly: a 2015 reporting change makes rheumatic fever look like it doubled in some regions (32 to 62 per 100,000, against 59 to 64 elsewhere). That's counting, not disease, and the app flags it on What's working. |
| **What's next?** | A six-month pilot with one community-controlled health service, running alongside how they work now. |

## Where the numbers come from

All from the organisers' synthetic dataset, as the app shows them on 12 Dec 2026. Check them on screen before going up, because a teammate's change can move them.

| Number | Where it is on screen |
|---|---|
| 332 tests, 45% positive, 61% same day, 13 not treated (November 2025) | Dashboard, All communities |
| About 160 positives predicted for December 2026 (seasonal pattern; the data ends Nov 2025) | Where to look, as it opens (Dec 2026 predicted) |
| Off by about 1.4 positives per community per month (1.41) | Where to look → "How the prediction works" |
| Predictions run to Feb 2027 (about 184 positives that month) | Where to look → drag **When** to the end |
| 34 more in every 100 positives treated on the day (28 to 39) | Ask the data → "Is point-of-care testing making a difference?", and the What's working page |
| 2015 reporting change: 32 → 62 per 100,000, against 59 → 64 in other regions | What's working → Program: Reporting change |
| 17 communities with a reason to check in | Ask the data → "Where should we send support this month?" |
| 12,236 living with ARF or RHD, 81% First Nations (to 31 Dec 2025) | AIHW, in `docs/research/domain-brief.md` (not in the app) |
