import streamlit as st

st.caption("Fill in the bracketed parts on the day, once the brief is out.")

st.subheader("The problem", anchor=False)
st.markdown(
    """
Acute rheumatic fever (ARF) can follow an untreated Group A Streptococcus (Strep A)
infection of the throat or skin, and repeated episodes can permanently damage heart valves:
rheumatic heart disease (RHD). In Australia, ARF and RHD persist almost entirely in Aboriginal
and Torres Strait Islander communities, many of them remote. Stopping Strep A early is how
you stop both.

Field teams are already testing for Strep A at the point of care in remote communities,
where sending samples to a lab is slow. **[The specific problem from today's brief.]**
"""
)

st.subheader("Who it's for", anchor=False)
st.markdown(
    """
- **[Primary user, for example a remote clinic nurse or Aboriginal Health Practitioner.]**
- **[What they're trying to do, and what gets in the way today.]**
- **[Who else benefits: the trial team, the community-controlled health organisation.]**
"""
)

st.subheader("What it does", anchor=False)
st.markdown(
    """
**[One sentence.]** It works offline-first on a laptop or phone browser, and every
explanation is in plain words a busy clinician can check.
"""
)

st.subheader("Impact", anchor=False)
st.markdown(
    """
**[The before-and-after story: time saved, infections caught earlier, follow-ups not
missed. Use numbers from the synthetic data only as an illustration.]**
"""
)

st.subheader("Data sovereignty and cultural safety", anchor=False)
st.markdown(
    """
- **Community control.** Data about Aboriginal and Torres Strait Islander people belongs to
  those communities. Real use would be governed by the community-controlled health
  organisation, following the **CARE principles** (Collective benefit, Authority to control,
  Responsibility, Ethics) and the **Maiam nayri Wingara** Indigenous Data Sovereignty
  principles.
- **Hosting.** This demo runs on synthetic data on overseas hosting. A real deployment would
  run inside the organisation's own systems or an Australian cloud region, and keep working
  with poor or no connectivity.
- **AI.** The optional Claude feature only ever sees a summary, never rows. It is off
  without an API key, and the rest of the app works without it.
- **A tool for the health service, not decisions about people.** It does not diagnose,
  triage or score patients, and it never ranks or flags communities. Places are listed by
  name, and small numbers are hidden so no one can be identified.
"""
)

st.subheader("Team", anchor=False)
st.markdown("**[Names and roles.]**")

st.caption("Built for Hack for Hearts, AI Disrupt Summit 2026, Perth. Synthetic data only.")
