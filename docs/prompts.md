# Ready-to-paste prompts for the day

Paste these into Claude Code in this repo. Each one names the files it relies on, so Claude starts with context. Replace the `[...]` parts.

## 10:05 Brief intake
```
Here is today's challenge brief: [paste]. Read docs/research/domain-brief.md and
docs/rubric.md. Fill in docs/research/brief-notes.md (brief word for word, data sets
table left blank) and the "B. The brief's criteria" table in docs/rubric.md. Then give me
three candidate users and demo stories in one line each, ranked by fit with the brief
and the judges. Don't write code yet.
```

## 10:15 Profile the real data
```
The organisers' CSVs are in data/raw/. For each file: rows, what one row is, key
columns, types our app infers (use app.core.data.infer_roles), missing values, and
anything surprising. Add the table to docs/research/brief-notes.md. Then list which of
our pages (Data, Where & when, Compare tests, Ask) fit this data and which to
delete. Check every idea against the ground rules in README.md: nothing that diagnoses,
triages or scores people, or ranks communities. Follow docs/swap-in-checklist.md.
```

## 10:35 Specialise the base
```
We chose: user = [...], demo story = "[...]". Use superpowers brainstorming briefly,
then change the base app to serve only that story: delete pages we don't need (file +
streamlit_app.py + tests/test_app.py PAGES + scripts/smoke.sh PAGES), rename the rest in
the user's words, and set the prefer=[...] column hints so the demo opens on the right
view. Keep app/core schema-agnostic. Run make check after each change.
```

## Add one focused feature
```
Add [feature] for [user]. Logic in app/core with a pytest test written first; UI in
app_pages/[page].py following the developing-with-streamlit skill (alt= on charts,
labels on inputs). Use the real column names only as prefer= hints. Run make check and
make smoke, then commit.
```

## 2:15 Pitch from what we built
```
Read docs/research/brief-notes.md, docs/research/domain-brief.md and the current app.
Fill in docs/pitch/pitch-script.md (2 minutes, our demo story, only numbers we can show
on screen), the About page placeholders in app_pages/about.py, and the template deck
(link in docs/overnight-report.md). Keep every bracketed placeholder we can't fill and
list them.
```

## Q&A drill
```
Role-play the judges listed in docs/rubric.md section D, one at a time. Ask me the
hardest question each would ask about our app and brief, wait for my answer, then score
it 1-5 and give a better two-sentence answer. Update docs/pitch/qa-bank.md with the
best answers.
```

## Before the 2:45 freeze
```
Run make check and make smoke. Fix only crashes. Then make video for the backup demo,
push, and tell me the URL of the hosted app (if deployed) to open on my phone.
```
