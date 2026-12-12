# Q&A bank

Answer in two or three sentences, then stop. If you don't know, say what you'd test to find out. Draft answers are in *italics*; fix them once the brief is known.

**Who answers:** the builder takes the data, model, tech, privacy and cost questions; the storyteller takes user, impact, community, pilot and partner questions. Hand over in one line.

## Top 8: drill these first
1. **Who controls the data?** *The community-controlled health organisation does. Today's demo is synthetic data; a real deployment runs in their system or an Australian region, follows the CARE and Maiam nayri Wingara principles, and the AI only ever sees summaries, never individual records.*
2. **Is it clinically safe?** *It's decision support, not a diagnosis: it shows its reasons, and a clinician makes every call. Before real use, it would be validated against outcomes in a pilot with clinical oversight.*
3. **How accurate is it, and how do you know?** *[Model or rule numbers on held-back data; what we'd measure in a pilot.] We also checked that it works as well for very remote as for regional communities.*
4. **Does this add work for a busy clinic?** *[It must remove a step: what it replaces.] No new data entry: it uses what field teams already record.*
5. **What if there's no internet?** *It runs on a laptop with no connection; only the map needs the internet.*
6. **Why does this need AI?** *[The specific part AI does that a spreadsheet can't, for the health service, e.g. summarising the week's testing for the team meeting, or checking the quick test against the lab. Never ranking people or communities.]*
7. **Who pays, and what's next?** *[Pilot partner, cost, grant] — see pilot-plan.md.*
8. **What did the people in the room tell you?** *[Quote from the health researchers today.]*

## Clinical and trial (Ray Mahoney)
- Why skin sores, not just sore throats? *In remote communities Strep A skin sores (impetigo) are very common, and the national guideline says finding and treating skin infections may help reduce ARF. There's no TGA-approved point-of-care test for Strep A in skin sores yet, which is the gap SToPPING ARF is testing.*
- How good is the quick test? *On throat swabs, published studies of the cobas Liat report sensitivity of about 96–98% and specificity of 93–99%. Skin-swab accuracy is what the trial is measuring now, so we treat it as unknown.* [see domain-brief §3]
- How does this fit the SToPPING ARF point-of-care workflow? *[Where it sits: before/after the 15-minute test, at handover to the lab.]*
- What happens with a false negative? *[Show the sensitivity and what the app does when the lab disagrees.]*
- Does it tell anyone who to treat? *No. It's a tool for the health service, not a decision about a person: clinicians use their own judgement and the national guideline. We don't diagnose, triage or score anyone.*

## Data and model (Alex Jenkins)
- Isn't this overfitting synthetic data? *Yes, the numbers are illustrative; the pipeline is the point. With real data we'd re-validate with time-based splits.*
- Leakage? *We drop columns only known after the outcome by default; [example].*
- Small groups? *Every rate has a 95% interval, and places with few results show only their test count, so no one can be identified.*
- Why not rank communities or flag hotspots? *The event rules, and the community's right to control its own data, rule that out. Places are listed by name, never ranked; the community decides what its numbers mean.*

## Sovereignty and culture
- Did you consult community? *Not today, and we say so. A pilot starts with the ACCHO setting the questions, as SToPPING ARF itself did.*
- Where would data be hosted? *In the organisation's own system or an Australian cloud region; never with the AI provider.*

## Business and scale (Mario D'Orazio, Lindsey Duncan)
- Cost to run? *[Hosting $/month; AI cost per summary; staff time.]*
- Who maintains it? *[Partner + us, open-source core.]*
- Why you? *[Team, what we built today, commitment to continue.]*
