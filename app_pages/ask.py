"""Demo chat: common questions with pre-written answers, filled with numbers from the
organisers' data. Not live AI: nothing is sent anywhere, and it works offline."""

import pandas as pd
import streamlit as st

from app.core.silver import community_months, did_same_day, quiet_flags
from app.pipeline import map_state

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info("The organisers' dataset is missing: see the sidebar.", icon=":material/folder_open:")
    st.stop()
tests = tables["trial_tests"]


@st.cache_data(show_spinner=False)
def _testing_effect(_tests: pd.DataFrame, n: int) -> tuple[dict, dict, pd.DataFrame]:
    del n
    cm = community_months(_tests)
    return did_same_day(cm), did_same_day(cm, col="pos_untreated"), quiet_flags(cm)


state = map_state(tables)
same, untreated, quiet = _testing_effect(tests, len(tests))
names = tests.groupby("community_id").agg(
    community=("community", "first"), region=("region", "first")
)
end = state["cm"]["month"].max()
next_month = end + pd.DateOffset(months=1)


def _support() -> str:
    flagged = {cid: why for cid, why in state["signals"].items() if why and cid in names.index}
    if not flagged:
        return "Nothing stands out this month against each community's own history."
    by_region: dict[str, list[str]] = {}
    for cid, why in flagged.items():
        extra = f" (+{len(why) - 1} more)" if len(why) > 1 else ""
        by_region.setdefault(names.at[cid, "region"], []).append(
            f"**{names.at[cid, 'community']}**: {why[0]}{extra}"
        )
    lines = [f"{len(flagged)} communities have a reason to check in, by region (not ranked):"]
    for region in sorted(by_region):
        lines.append(f"\n**{region}**")
        lines += [f"- {item}" for item in sorted(by_region[region])]
    lines.append(
        "\nEach reason compares a community with its own history or the program standard. "
        "Open **Where to look** and click a pin for the full story. The regional RHD team "
        "decides, with the clinic."
    )
    return "\n".join(lines)


def _testing() -> str:
    return (
        f"Yes, for speed of treatment. In the same months, communities with point-of-care "
        f"testing treated **{same['effect'] * 100:.0f} more in every 100 positives on the day** "
        f"(likely {same['low'] * 100:.0f} to {same['high'] * 100:.0f}) than communities that "
        f"didn't have it yet: {same['live_share']:.0%} against {same['never_share']:.0%}. "
        f"Positives never treated fell by about {abs(untreated['effect']) * 100:.0f} in every "
        "100. We can't yet say anything about rheumatic fever: too few cases link back to a "
        "test. See **Impact: testing & programs**."
    )


def _quiet() -> str:
    recent = quiet[quiet["month"] > end - pd.DateOffset(months=3)]
    if recent.empty:
        return "No community went quiet in the last three months."
    items = [
        f"- **{c}**: " + ", ".join(f"{m:%b %Y}" for m in sorted(g["month"]))
        for c, g in recent.groupby("community")
    ]
    return (
        "These communities ran far fewer tests than their own usual in the last three months "
        "(listed by name):\n" + "\n".join(items) + "\n\nA quiet month can mean staff away, the "
        "analyser down, or records not entered. Worth a call to the clinic."
    )


def _month_name(m: int) -> str:
    return pd.Timestamp(2025, m, 1).strftime("%B")


def _season() -> str:
    season = state["season"]
    top = sorted(season, key=lambda m: -season[m])[:3]
    low = sorted(season, key=lambda m: season[m])[:2]
    return (
        f"The wet season. Across trial communities, {', '.join(_month_name(m) for m in top)} "
        f"run about {(max(season.values()) - 1) * 100:.0f}% above an average month, and "
        f"{' and '.join(_month_name(m) for m in low)} about "
        f"{(1 - min(season.values())) * 100:.0f}% below. Stock skin packs and plan outreach "
        "before November."
    )


def _next() -> str:
    pred = state["pred"]
    total = pred[pred["month"] == next_month]["expected"].sum()
    rising = [
        names.at[cid, "community"]
        for cid, why in state["signals"].items()
        if any(w.startswith("Predicted to rise") for w in why) and cid in names.index
    ]
    method = "the feature model" if state["use_features"] else "the seasonal method"
    text = (
        f"About **{total:.0f} positive tests** expected across trial communities in "
        f"{next_month:%B %Y} ({method}). "
    )
    if rising:
        text += "Expected to rise above their own usual: " + ", ".join(sorted(rising)) + ". "
    return text + (
        "Predictions are a nudge to look, not a forecast: they miss by about 1.5 positives per "
        "community per month."
    )


def _trust() -> str:
    return (
        "Mostly, with known gaps that the app handles openly: 39 analyser messages were sent "
        "twice (counted once); 278 tests needed a repeat run; 649 swabs weren't taken to "
        "protocol; and the last month is only half finished, so read-outs stop a month earlier. "
        "Small numbers are hidden. See **Data quality**."
    )


def _limits() -> str:
    return (
        "It's synthetic: the places and effects are invented, so it shows how a tool would "
        "work, not facts about real communities. It can't show the effect on rheumatic fever "
        "yet (too few linked cases), it has no rainfall or housing data, and the predictions "
        "only slightly beat a simple average. Nothing here decides anything about a person."
    )


ANSWERS = {
    "Where should we send support this month?": _support,
    "Is point-of-care testing making a difference?": _testing,
    "Which communities have gone quiet?": _quiet,
    "When is Strep A busiest?": _season,
    "What's expected next month?": _next,
    "How much can we trust this data?": _trust,
    "What can't this data tell us?": _limits,
}
KEYWORDS = {
    "Where should we send support this month?": ["support", "resource", "focus", "send", "where"],
    "Is point-of-care testing making a difference?": ["point", "poct", "difference", "work"],
    "Which communities have gone quiet?": ["quiet", "drop", "stopped", "fewer"],
    "When is Strep A busiest?": ["season", "busiest", "wet", "when"],
    "What's expected next month?": ["next", "predict", "expect", "forecast"],
    "How much can we trust this data?": ["trust", "quality", "reliable", "error", "mistake"],
    "What can't this data tell us?": ["can't", "cannot", "limit", "not tell"],
}

st.warning(
    "**Demo chat.** Answers are pre-written and filled with numbers from the organisers' "
    "synthetic data. It is not live AI: nothing is sent anywhere, and it works offline.",
    icon=":material/smart_toy:",
)

history = st.session_state.setdefault("demo_chat", [])
picked = st.pills(
    "Common questions", list(ANSWERS), selection_mode="single", key="demo_pick", default=None
)
typed = st.chat_input("Ask about this data (demo)")


def _answer(question: str) -> str:
    if question in ANSWERS:
        return ANSWERS[question]()
    q = question.lower()
    for key, words in KEYWORDS.items():
        if any(w in q for w in words):
            return ANSWERS[key]()
    return "In this demo I can answer these questions:\n" + "\n".join(f"- {k}" for k in ANSWERS)


question = typed or (picked if picked and st.session_state.get("demo_last") != picked else None)
if question:
    if picked:
        st.session_state["demo_last"] = picked
    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": _answer(question)})

for msg in history[-8:]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
if history and st.button("Clear chat", icon=":material/delete_sweep:", key="demo_clear"):
    st.session_state["demo_chat"] = []
    st.session_state["demo_last"] = None
    st.rerun()
