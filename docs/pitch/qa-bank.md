# Q&A: questions the judges might ask, with answers

We get **1 minute of questions**, so that's two or three answers. Give the first sentence, then stop. Add the second only if they look unsatisfied. If you don't know, say what you'd check to find out: that scores better on honesty than a guess.

**Who answers:** the **driver** takes model, data and tech questions; the **speaker** takes user, community, pilot and money questions. Hand over in three words: "Luca, the model?"

Every number here comes from the organisers' synthetic dataset, as the app showed it on 12 Dec 2026. Page names are the new ones: **Clinic dashboard**, **Where to look** (the map), **Impact: testing & programs**, **Data quality**, **Record a test (offline)**, **Ask (demo)**.

---

## The 10 most likely: learn these first

1. **What predictive model are you using?**
   A gradient-boosted tree model (scikit-learn's HistGradientBoosting) with a Poisson loss, because we're predicting small counts: positive Strep A tests per community per month. It predicts 1, 2 and 3 months ahead, one model for each, and only sees what was known before the month it predicts.

2. **How accurate is it?**
   We hid recent months and predicted them. It misses by about 1.4 positives per community per month, against 1.5 for a seasonal average and 1.6 for last year's average. Most communities only have 2 or 3 positives a month, so that's why we call it a nudge to look, not a forecast.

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
   The prediction is machine learning, trained only on community-level monthly counts, never on people. The chat on **Ask (demo)** has pre-written answers filled with live numbers. It's not live AI on purpose, so it works offline and nothing leaves the laptop.

9. **What did you learn from the experts today?**
   The trial team told us there's no way to see where Strep A is coming next, which is why we built **Where to look**. We didn't speak to community members today, and a pilot would start with them.

10. **What's next?**
    A six-month pilot with one community-controlled health service, running alongside how they work now. They set the questions and the data rules first (see `pilot-plan.md`).

---

## The prediction model (Alex Jenkins will push here)

**What features does it use?**
We tested 13 groups of features (31 in all) and kept the 7 groups that made predictions better:
- the community's own past positives
- community size, remoteness and share of children
- the calendar: wet season, school and public holidays
- positives in nearby communities (within 300 km) and the rest of the region
- tests done and the positive rate
- untreated positives and follow-up
- recent skin infections and antibiotics

**Which features didn't help?**
Point-of-care status, how people were found (screening or outreach), skin-sore detail, data quality, people staying away from home, and the region's rheumatic fever register numbers. We tested them, and they didn't make predictions better, so we left them out.

**How did you choose the features?**
Forward selection. We started from the community's own past positives, added whichever group lowered the miss the most, and stopped when nothing helped.

**Isn't that over-fitted? You chose features on the same months you tested on.**
Yes, that's a fair hit: choosing features on the same hidden months makes the score a little optimistic. Across 13 sets of hidden months (1,677 predictions), it beat the seasonal method by only 2% (1.49 against 1.52). With real data we'd choose features on one period and report on a later one.

**What about leakage?**
A model for "3 months ahead" only sees features from 3 months before the month it predicts. The only thing it knows about the target month is the calendar, which is known in advance.

**Why gradient boosting and not something fancier, like a neural network or an LSTM?**
There are 43 communities and about 3 years of months, which is too little data for deep learning. Boosted trees with a Poisson loss suit small counts, and we kept the model shallow (depth 3) so it can't memorise.

**What if the model is worse than a simple method?**
The app checks that every time it loads. If the model doesn't beat both the seasonal method and last year's average, the map uses the seasonal method instead.

**What's the seasonal method?**
It takes each community's own level over its last 12 months, with the season taken out, times how busy that calendar month is across all trial communities. It's simple enough for a person to check by hand.

**Why didn't you use rainfall, housing or ceremony seasons?**
The communities are invented, so real weather can't be attached honestly. Housing crowding is real data about real places, which the ground rules rule out. Ceremony seasons need the communities' own input.

**How do you decide a place is "rising above its own usual"?**
Its usual is the average of its last 12 months. It's flagged when this month's positives are more than its usual plus 2 × √usual, which is more than chance would explain for small counts. In November 2025, three communities were above their usual.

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

**What would real data need?**
Analyser results flowing in automatically, treatment records checked against clinic notes, and the community's say in what's shown and to whom.

**Did you check the other programs in the data?**
Yes. **Impact: testing & programs** compares each of the 6 modelled programs (for example, the skin sore screening program and outreach injection nurses). It looks at the 4 years before and after, in regions with the program against regions without it.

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

**What does success look like in a pilot?**
More positives treated the same day, untreated positives followed up faster, and clinic staff saying it saves them time. The health service decides whether it's worth keeping.

---

## If you get a question you can't answer

> "Good question. We haven't tested that yet. The way we'd find out is [what you'd check], and we'd do that with the pilot partner."
