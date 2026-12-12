import streamlit as st

st.caption(
    "Hack for Hearts, AI Disrupt Summit 2026, Perth. Built on the organisers' synthetic dataset."
)

st.subheader("In one line", anchor=False)
st.markdown(
    "**A partner app for Strep A field testing:** it shows a health service where testing is "
    "happening, what it finds and how fast positives are treated; checks whether "
    "point-of-care testing and other programs made a difference; flags data that needs a "
    "second look and places rising above their own usual; and lets clinics record tests "
    "offline and sync later."
)

st.subheader("The problem", anchor=False)
st.markdown(
    """
Acute rheumatic fever (ARF) can follow an untreated Strep A infection of the throat or skin,
and repeated episodes damage heart valves: rheumatic heart disease (RHD). In Australia it falls
hardest on Aboriginal and Torres Strait Islander people in remote communities.

What we heard from the trial team today: swabs go to a lab days away, so many are never sent
and people are treated without a result; Strep A isn't notifiable, so there is no real
surveillance, and no way to see ahead where it will strike next. New point-of-care tests give
a result in 15 minutes, which makes a new kind of data possible.
"""
)

st.subheader("Who it's for, and what they do with it", anchor=False)
st.markdown(
    """
- **Regional RHD teams and clinic managers** open the **Clinic dashboard** for their region or
  community, read the plain-English summary, and check **Where to look** for places running above
  their own usual, to decide where to follow up (school or household clusters, skin-pack stock,
  staffing).
- **Clinic staff** (Aboriginal health workers and practitioners) use
  **Record a test (offline)**, which works with no connection and syncs later.
- **The trial and program teams** use **What's working** and **Data quality**
  to see whether point-of-care testing and other programs made a difference, and which data
  to fix.
"""
)

st.subheader("Where a person says yes", anchor=False)
st.markdown(
    """
- Nothing here decides anything about a person or a community. There are no patient scores,
  no triage and no ranking of places.
- **The regional RHD team reviews every flag** (a quiet month, an analyser with many failed
  runs, a place above its own usual) **with the clinic before acting**, at their regular
  review.
- Clinicians make every treatment decision, as now.
"""
)

st.subheader("How we used the data", anchor=False)
st.markdown(
    """
- **Used:** only the organisers' synthetic dataset (github.com/perth-ai/hack-for-hearts-data,
  Interfuze, CC BY-NC 4.0), unchanged. No other data.
- **Trusted:** the joins (every test, visit, treatment and community links up), and the final
  result as the data README defines it (repeat result, else lab culture).
- **Handled or threw out:** 39 analyser messages sent twice (counted once); 278 point-of-care
  runs with no result first time (used the repeat or the lab result); December 2025 is only
  half a month (left out of read-outs); small numbers are hidden or never flagged on chance.
- **Would not claim:** any effect on ARF (only a few dozen ARF episodes link back to a test);
  fewer unneeded treatments (the data doesn't show it); anything about real places (the data
  is made up). The predictions are a nudge to look, not a forecast: they miss by about 1.5
  positives per community a month, and past February 2026 they are a rough guide.
"""
)

st.subheader("Data sovereignty and cultural safety", anchor=False)
st.markdown(
    """
- **Community control.** Data about Aboriginal and Torres Strait Islander people belongs to
  those communities. Real use would be governed by the community-controlled health
  organisation, following the **CARE principles** (Collective benefit, Authority to control,
  Responsibility, Ethics) and the **Maiam nayri Wingara** principles.
- **Offline first, synced to the community's own server.** Tests recorded offline wait on the
  clinic's laptop and sync to the health service's own store, never to us.
- **Places are compared only with their own history**, listed by name, never ranked.
- **AI.** The optional Claude feature only ever sees a summary, never rows, and the app works
  without it.
"""
)

st.subheader("Who we spoke to", anchor=False)
st.markdown(
    """
- A member of the Strep A skin-sore trial team (UQ), about how testing works in the clinics,
  the data, and what an app should do. Their name isn't recorded here.
- **[Add anyone else: a cultural-safety specialist, Heart Foundation crew, mentors.]**
"""
)

st.subheader("Next steps", anchor=False)
st.markdown(
    """
- Co-design with one Aboriginal Community Controlled Health Organisation: they set the
  questions and the data rules.
- Run alongside the trial clinics, with real point-of-care data flowing in from the analysers.
- Make Strep A surveillance national, as the expert asked: one dashboard any RHD team can open
  for its own region.
"""
)

st.subheader("Team", anchor=False)
st.markdown("**[Names and roles.]**")
