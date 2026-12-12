# Q&A: questions the judges might ask, with answers

We get **1 minute of questions**, so that's two or three answers. Give the first sentence, then stop. Add the second only if they look unsatisfied. If you don't know, say what you'd check to find out: that scores better on honesty than a guess.

**Who answers:** **Luca** takes model, data and tech questions; **Matthew** takes user, community, pilot and money questions. Hand over in three words: "Luca, the model?"

Every number here comes from the organisers' synthetic dataset, as the app showed it on 12 Dec 2026. Page names as they are now: **Dashboard**, **Where to look** (the map), **What's working**, **Data quality**, **Record a test (offline)**, and the **Ask the data** chat button (bottom right).

---

## The 10 most likely: learn these first

1. **What predictive model are you using?**
   It learns from each community's past months to guess how many positive Strep A tests it will have each month, up to February 2027. It looks at things like the wet season, school holidays, and what's happening in nearby communities.
   *If a data person wants the name:* gradient-boosted trees (scikit-learn), set up for small counts.

2. **How accurate is it?**
   We tested it on months it hadn't seen. For each community, it's usually off by about one and a half positive tests a month. That's why we call it a nudge to look, not a forecast.

3. **Who controls the data?**
   The community-controlled health service. Offline records sync to their own server, the app only compares a place with its own history, and nothing is sent to an outside AI.

4. **How do you know point-of-care testing made the difference?**
   Communities started at different times, so in each month we compare the ones that had it with the ones that didn't have it yet. That takes out the wet season and anything else that changed for everyone. Same-day treatment went up 34 points (95% range 28 to 39), and it jumps in the very month each community starts.

5. **Isn't "Where to look" just a hotspot list?**
   No: each place is compared only with its own usual, never with other places, and it's never ranked. It gives a plain reason, like "positives above its own usual" or "testing went quiet", and the regional team decides with the clinic.

6. **Is it clinically safe?**
   It doesn't diagnose, triage or score anyone. It shows a health service where to look, and clinicians decide treatment exactly as they do now.

7. **Who would use this on Monday?**
   The regional RHD team and clinic managers, at their regular review. They'd check the 13 untreated positives against clinic records and call the clinics that went quiet.

8. **Where's the AI?**
   The prediction is machine learning. It learns only from monthly totals for each community, never from information about people. The **Ask the data** chat has pre-written answers filled with live numbers. It's not live AI on purpose, so it works offline and nothing leaves the laptop.

9. **What did you learn from the experts today?**
   The trial team told us there's no way to see where Strep A is coming next, which is why we built **Where to look**. We didn't speak to community members today, and a pilot would start with them.

10. **What's next?**
    A six-month pilot with one community-controlled health service, running alongside how they work now. They set the questions and the data rules first.

---

## The prediction model (Alex Jenkins will push here)

Keep these answers in plain words. Only use the technical terms in *italics* if the judge uses them first.

**What does it look at?**
Seven things about each community: how many positives it had in past months, its size and how remote it is, the time of year (wet season and holidays), what's happening in nearby communities, how much testing it's doing, how many positives went untreated, and recent skin infections. Never anything about a person.

**How did you pick those seven?**
We tried 13 kinds of information and kept only the ones that made the guesses better. We added them one at a time and stopped when nothing else helped.
*Technical: forward selection over 13 feature groups (31 features); 7 groups kept.*

**What did you leave out, and why?**
We tried six more kinds of information, like how people were found for testing and data quality, but they didn't make the guesses better. We didn't use rainfall because the communities are invented, so we couldn't match them to real weather. We didn't use housing because that's real data about real places, which the rules don't allow.

**Isn't your accuracy a bit too good to be true?**
Probably a little, yes: we picked what it looks at using the same months we tested it on. With real data, we'd test it on months it has never seen in any way.

**The data ends in 2025. How can you predict December 2026?**
The first three months after the data ends use the full model. After that, it's each community's own usual level and its seasonal pattern only, and the map labels those months a rough guide. When we tested that a year ahead on months we already had, it was off by about the same, 1.5 tests, because this synthetic data is very steady. Real data wouldn't be.

**Could it cheat by seeing the future?**
No. When it guesses three months ahead, it only sees what was known three months earlier. The one thing it knows about the future month is the calendar.

**Why not something fancier, like a neural network?**
There are only 43 communities and three years of data, which is too little for that. A simpler model is easier to check and less likely to fool itself.
*Technical: gradient-boosted trees with a Poisson loss, depth 3, one model for each month ahead.*

**What if the model gets worse?**
The app checks every time it starts. If the model stops doing well on hidden months, the map falls back to each community's own usual level, adjusted for how busy that month usually is. Anyone can check that by hand.

**How do you decide a place is "rising above its own usual"?**
We compare this month with the same community's own average over the last year. It's only flagged when the jump is bigger than normal ups and downs would explain. In November 2025, three communities were.
*Technical: flagged when positives > usual + 2 × √usual.*

---

## The data (honesty is 20 of the 100 points)

**What did you find wrong with the data, and what did you do about it?**
- 39 analyser messages were sent twice. We counted each test once, by message ID.
- 278 tests had no result on the first run. We used the repeat run, or the lab result for the same swab.
- 649 swabs weren't collected to protocol. We kept them and showed them, so results can be read with care.
- December 2025 is only half finished. Read-outs and charts stop at November.

**What would you not claim?**
Any effect on rheumatic fever, since only 49 rheumatic fever episodes link back to a Strep A test. We also don't claim fewer unneeded injections: about 14% of negative results were treated both before and after point-of-care testing. And nothing here is about real places.

**How do you handle small numbers?**
A rate is hidden when there are fewer than 20 tests in a month. In a place's panel on the map, counts under 5 show as "<5". The point-of-care comparison comes with a 95% range.

**How sure are you about the 34 points?**
It's 28 to 39 at 95%, from re-sampling whole communities 300 times, over 28 months with enough positives in both groups. Only 5 communities never had point-of-care testing, so the true uncertainty is a bit wider. It's synthetic data, so the size is illustrative and the method is the point.

**What does "gone quiet" mean?**
A community ran no tests when it usually runs some, or ran fewer than a third of its usual. Usual means the median of its last 6 months that had any tests. It's a prompt to call the clinic, since it could be staff away, an analyser down or records not entered. It's never a verdict.

**Did the data fool you anywhere?**
Nearly. In 2015, some regions started recording rheumatic fever, and cases almost doubled there, from 32 to 62 per 100,000, against 59 to 64 elsewhere. That's counting, not disease, and **What's working** flags it (pick **Reporting change** under **Program**).

**What would real data need?**
Analyser results flowing in automatically, treatment records checked against clinic notes, and the community's say in what's shown and to whom.

**Did you check the other programs in the data?**
Yes. **What's working** compares each of the 6 modelled programs (for example, the skin sore screening program and outreach injection nurses). It looks at the 4 years before and after, in regions with the program against regions without it.

---

## Community, culture and safety (Ray Mahoney)

**How does this fit how field teams actually work?**
It reads what the analysers and clinics already record, so there's no new data entry. The offline form is only for places with no signal. The regional team uses it at the review they already hold.

**Doesn't flagging a community stigmatise it?**
That's why we never compare places with each other: each one is only compared with its own history. The reasons are framed as prompts to support the clinic, like stocking skin packs or planning outreach, not as judgements.

**Did you consult Aboriginal and Torres Strait Islander people?**
Not community members today, and we say so. We spoke to the trial team, and the pilot starts with the community-controlled health service setting the questions and the data rules, under the CARE principles.

**What does Indigenous data sovereignty mean in your design?**
The community-controlled health service owns the data and decides who sees what. Records sync to their own server, not ours. In a real deployment, the app runs on their system or in Australia.

**What happens if the prediction is wrong?**
Nothing happens automatically. A wrong prediction means a phone call that turns out not to be needed. It never changes anyone's treatment.

---

## Tech (Lindsey Duncan, Michelle Sandford)

**What's it built with?**
Python and Streamlit, with scikit-learn for the model. It's open source on GitHub, with automated tests for the logic and every page.

**Does it work offline?**
Yes, it runs on a laptop with no connection. Only the street map behind the map page needs the internet; without it, you see the outline of Australia.

**How does offline sync avoid double counting?**
Every record gets its own ID when it's saved. When the connection is back, sync skips any ID that's already on the server, so syncing twice, or a dropped connection halfway through, never counts a test twice.

**What's stored about a person?**
In an offline record: community, date, test type, result and treatment. No names, and no identifiers.

**Where is it hosted?**
Today it runs on this laptop, on synthetic data. Any online copy (Streamlit Community Cloud) is hosted in the US, so with real data it would run on the health service's own system or in an Australian region instead.

**Why not use live AI in the chat?**
It has to work with no connection, and community data shouldn't leave the service. If a service wanted it, the code to send Claude a summary of totals only (never individual records) is already written.

**Did you use AI to build it?**
Yes, Claude Code. The logic has automated tests, and we checked every number we quote against the app.

---

## Money and taking it further (Mario D'Orazio)

**Who pays?**
At first, a pilot grant (for example the Heart Foundation's First Nations grants). If it helps, the health service's own budget or a state RHD program would pay.

**What does it cost to run?**
Very little to host: it runs on a laptop or a small server. The real cost is people's time: co-design with the community and part-time maintenance. We haven't priced that yet, and we'd do it with the pilot partner.

**Why you? Will you keep going?**
We built a working tool in a day, and we want to take it to a pilot. The judges' choice coaching and grant help is exactly what we'd use it for.

**What would the pilot look like?**
Six months with one community-controlled health service. Month 1: they set the questions, the data rules and the ethics. Months 2 and 3: it runs alongside how they work now, at one or two clinics, with no change to clinical decisions. Months 4 to 6: we measure whether it helps and report back, and they decide whether to keep it, change it or stop.

**What does success look like in a pilot?**
More positives treated the same day, untreated positives followed up faster, and clinic staff saying it saves them time. The health service decides whether it's worth keeping.

---

## If you get a question you can't answer

> "Good question. We haven't tested that yet. The way we'd find out is [what you'd check], and we'd do that with the pilot partner."
