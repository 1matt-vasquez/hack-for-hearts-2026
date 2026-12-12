"""Hack for Hearts: a follow-up list for clinics, and a data explorer. Run with: python -m streamlit run app.py"""

import os
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

import ausmap
import data
import forecast
import notes
import worklist

TEAL, OCHRE, INK, MUTED, GRID = "#1F7A72", "#C65D2E", "#2E2420", "#6B5B50", "#EADCC8"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PAGES = {
    "clinic": ("My clinic", "healing"),
    "overview": ("Overview", "story"),
    "map": ("Map", "country"),
    "clean": ("Clean data", None),
    "organise": ("Organise data", "together"),
    "language": ("Languages", "talk"),
}
SOURCES = {
    "Curtin": ("Curtin University Noongar Glossary", "https://courses.edx.org/asset-v1:CurtinX+CAS1x+1T2021+type@asset+block/CAS1x_NoongarGlossary.pdf"),
    "Parks": ("Uluru-Kata Tjuta National Park language fact sheet", "https://www.agriculture.gov.au/sites/default/files/documents/uktnp-a4factsheet-anangulanguage-small.pdf"),
    "AGSA": (
        "Art Gallery of South Australia, Kungka Kuṉpu glossary",
        "https://agsa.sa.gov.au/whats-on/tarnanthi/tarnanthi-2022/tarnanthi-on-tour-kungka-kunpu/kungka-kunpu-glossary",
    ),
    "Wiktionary": ("Wiktionary, Pitjantjatjara entries", "https://en.wiktionary.org/wiki/Category:Pitjantjatjara_lemmas"),
    "SLQ": ("State Library of Queensland, Torres Strait Everyday Words", "https://www.slq.qld.gov.au/sites/default/files/Torres%20Strait%20Everyday%20Words.pdf"),
}
WORD_FILE = Path(__file__).parent / "assets" / "words.csv"

st.set_page_config(page_title="Hack for Hearts", page_icon="🫀", layout="wide")
st.markdown(
    """<style>
.block-container{padding-top:1.6rem;max-width:1180px}
.hero{background:linear-gradient(100deg,#14535C 0%,#1F7A72 100%);border-bottom:7px solid #C65D2E;color:#FFFDF9;border-radius:18px;padding:13px 24px}
.hero h1{color:#FFFDF9;font-size:1.6rem;margin:0;padding:0;line-height:1.2}
.hero p{margin:2px 0 0;font-size:1.02rem;color:#F6EBDC}
.tile{background:#FFFDF9;border:1px solid #E3D3BC;border-radius:14px;padding:9px 18px;height:100%}
.tile .n{font-size:1.9rem;font-weight:700;color:#14535C;line-height:1.15}
.tile.alert .n{color:#A84A24}
.tile .l{font-weight:600}.tile .s{color:#6B5B50;font-size:.88rem}
.word{display:inline-block;background:#F3E0C6;color:#5B2A14;border-radius:999px;padding:2px 12px;font-size:.9rem;font-weight:600;margin-left:8px;vertical-align:middle;white-space:nowrap}
.why{border-left:4px solid #E0A030;padding:2px 12px;color:#4A3B32;margin:-4px 0 14px}
.ramp{height:14px;border-radius:7px;background:linear-gradient(90deg,#FFFAF1,#FBE3C0,#F5C48A,#E99C58,#D0703A,#A84A24,#742E17);border:1px solid #E3D3BC}
</style>""",
    unsafe_allow_html=True,
)


# ---------- cached data ----------


@st.cache_data(show_spinner="Loading the data…")
def load():
    journey = data.build_journey()
    return (
        journey,
        data.build_episodes(),
        data.read_table("communities").merge(data.read_table("regions")[["region_id", "health_region", "jurisdiction"]], on="region_id"),
        data.headline_numbers(journey),
    )


@st.cache_data(show_spinner="Loading the clinic list…")
def load_worklist():
    return worklist.build_worklist(load()[0])


@st.cache_data(show_spinner="Predicting the next three months…")
def load_forecast(kind):
    journey = load()[0]
    return forecast.build_forecast(journey if kind == "tests" else journey[journey["positive"]])


@st.cache_data
def load_table(name):
    return pd.read_csv(data.DATA / f"{name}.csv", dtype=str, keep_default_na=False)


@st.cache_data
def load_messages():
    return data.read_hl7((data.DATA / "gas_poct_hl7_messages.txt").read_text(encoding="utf-8"))


@st.cache_data(show_spinner="Cleaning…")
def clean(table, **options):
    return data.clean_table(table, **options)


# ---------- language ----------


def words():
    if "words" not in st.session_state:
        table = pd.read_csv(WORD_FILE).fillna("")
        table["checked_by"] = ""
        st.session_state.words = table
    return st.session_state.words


def entry(concept):
    """(word, meaning in the source) in the chosen language, or None if no published source gives one."""
    table = words()
    hit = table[(table["language"] == st.session_state.language) & (table["concept"] == concept)]
    if hit.empty or not str(hit.iloc[0]["word"]).strip():
        return None
    return str(hit.iloc[0]["word"]).strip(), str(hit.iloc[0]["meaning"]).strip()


def word(concept):
    found = entry(concept)
    return found[0] if found else None


def heading(text, *concepts):
    """Show the first concept that has a word. The chip gives the source's meaning, never a looser one."""
    found = next((e for e in map(entry, concepts) if e), None)
    chip = f'<span class="word">{escape(found[0])} · {escape(found[1])}</span>' if found else ""
    st.markdown(f"### {text} {chip}", unsafe_allow_html=True)


# ---------- charts ----------


def style(chart, height=270):
    return (
        chart.properties(height=height)
        .configure(background="transparent", font="sans-serif")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor="#CDB99E", tickColor="#CDB99E", labelFontSize=12, titleFontSize=12, titleFontWeight="normal"
        )
        .configure_legend(labelColor=INK, labelFontSize=13, title=None, orient="top")
    )


def bars(table, x, y, order, colour, y_title, x_title=None):
    return style(
        alt.Chart(table)
        .mark_bar(color=colour, size=30, cornerRadiusEnd=4)
        .encode(
            x=alt.X(f"{x}:N", sort=order, title=x_title, axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{y}:Q", title=y_title),
            tooltip=[alt.Tooltip(f"{x}:N"), alt.Tooltip(f"{y}:Q", format=",")],
        )
    )


def why(text):
    st.markdown(f'<div class="why">{text}</div>', unsafe_allow_html=True)


def tile(column, number, label, detail, alert=False):
    column.markdown(
        f'<div class="tile{" alert" if alert else ""}"><div class="n">{number}</div><div class="l">{label}</div><div class="s">{detail}</div></div>', unsafe_allow_html=True
    )


# ---------- pages ----------

EXAMPLES = {"💉 Treated": "Gave Bicillin today. Check again Friday.", "📞 No answer": "No answer. Try again tomorrow.", "🚗 Moved away": "Family moved to another community."}


def day(value):
    return f"{pd.Timestamp(value).day} {pd.Timestamp(value):%b %Y}"


def ago(days):
    return "today" if days == 0 else "1 day ago" if days == 1 else f"{days} days ago"


def page_clinic():
    cases, waiting = load_worklist()
    communities = load()[2].set_index("community_id")
    clinics = communities.loc[sorted(cases["community_id"].unique(), key=lambda c: communities.at[c, "clinic_name"]), "clinic_name"]
    heading("Who needs a follow-up?", "healing")
    a, b, c = st.columns([1.3, 1.2, 1.1], vertical_alignment="bottom")
    clinic = a.selectbox("Clinic", list(clinics.index), index=list(clinics).index("Quandong Bay Health Centre"), format_func=clinics.get)
    older = b.checkbox(f"Include results older than {worklist.RECENT_DAYS} days", key="older")
    c.caption(f"Demo day: {worklist.TODAY:%A} {day(worklist.TODAY)}. All people are synthetic.")

    here = cases[cases["community_id"] == clinic]
    old = here["days_waiting"] >= worklist.RECENT_DAYS
    records = worklist.load_records()
    last = {v: r[-1] for v, r in records.items()}
    # Keep a case on the page after someone has worked on it, even if it is an old one.
    here = here if older else here[~old | here["visit_id"].isin(last)]
    status = here["visit_id"].map(lambda v: worklist.STATUS[last[v]["outcome"]] if v in last else "To do")
    todo, closed = here[status == "To do"], here[status == "Closed"]
    progress = here[~status.isin(["To do", "Closed"])]

    a, b, c = st.columns(3)
    tile(a, len(todo), "to follow up", "positive test, no treatment recorded", alert=len(todo) > 0)
    tile(b, len(progress), "in progress", "contact again, referral or handover")
    tile(c, int((waiting["community_id"] == clinic).sum()), "waiting for a lab result", "no action yet")
    st.write("")
    if not older and old.any():
        st.caption(f"{int(old.sum())} older results also have no treatment recorded. Tick the box above to see them.")
    if message := st.session_state.pop("saved_message", None):
        st.success(message, icon="✅")

    left, right = st.columns([1, 1.5], gap="large")
    open_ids = [*todo["visit_id"], *progress["visit_id"]]
    if st.session_state.get("case") not in open_ids:
        st.session_state.case = open_ids[0] if open_ids else None
    with left:
        for title, group in (("To follow up", todo), ("In progress", progress)):
            if group.empty:
                continue
            st.markdown(f"**{title}** · longest wait first" if title == "To follow up" else f"**{title}**")
            for p in group.itertuples():
                note = f"Result came back {ago(p.days_waiting)}" if title == "To follow up" else worklist.STATUS[last[p.visit_id]["outcome"]]
                if title == "In progress" and last[p.visit_id]["next_date"]:
                    note += f" · {day(last[p.visit_id]['next_date'])}"
                if st.button(
                    f"**{p.participant_id}** · {p.age} years · {p.reason}  \n{note}",
                    key=f"case_{p.visit_id}",
                    width="stretch",
                    type="primary" if p.visit_id == st.session_state.case else "secondary",
                ):
                    st.session_state.case = p.visit_id
                    st.rerun()
        if not open_ids:
            st.success("Everyone on this list has a treatment recorded.", icon="🎉")
        if len(closed):
            with st.expander(f"Closed ({len(closed)})"):
                for p in closed.itertuples():
                    x, y = st.columns([3, 1], vertical_alignment="center")
                    x.write(f"{p.participant_id}: {last[p.visit_id]['treatment']}")
                    if y.button("Undo", key=f"undo_{p.visit_id}"):
                        save(lambda: worklist.undo_record(p.visit_id), f"{p.participant_id} is back on the list.")
    with right:
        if st.session_state.case:
            case_panel(here.set_index("visit_id").loc[st.session_state.case], st.session_state.case, clinic, communities, records)

    st.write("")
    a, b, _ = st.columns([1, 1, 2])
    sheet = here.assign(
        status=status,
        result_date=here["result_date"].dt.strftime("%Y-%m-%d"),
        next_date=here["visit_id"].map(lambda v: (last.get(v) or {}).get("next_date") or ""),
        last_note=here["visit_id"].map(lambda v: (last.get(v) or {}).get("note", "")),
    )
    sheet = sheet[["participant_id", "age", "reason", "test", "result_date", "days_waiting", "status", "next_date", "last_note"]]
    a.download_button("Download list for handover", sheet.to_csv(index=False).encode("utf-8-sig"), "follow_up_list.csv", "text/csv")
    if records and b.button("Reset the demo"):
        save(worklist.clear_records, "The demo is back to the start.")


def save(action, message):
    """Run a change to the saved records, then redraw. A locked file must not crash the page."""
    try:
        action()
    except OSError:
        st.error("The record was not saved. Try again.", icon="💾")
        return
    st.session_state.saved_message = message
    # Start fresh: open the next person and drop the old note.
    st.session_state.case = None
    st.session_state.round = st.session_state.get("round", 0) + 1
    st.rerun()


def case_panel(p, visit_id, clinic, communities, records):
    """Show one person and record what happened."""
    with st.container(border=True):
        st.markdown(f"#### {p['participant_id']} · {p['age']} years · {p['sex']}")
        facts = [
            f"**Positive Strep A test** ({p['test'].lower()}). The result came back on {day(p['result_date'])}.",
            f"**Reason for the visit:** {p['reason'].lower()}, {day(p['visit_date'])}.",
        ]
        staying = p["community_currently_staying_in"]
        if staying != clinic and staying in communities.index:
            facts.append(f"**Where to look:** staying in {communities.at[staying, 'community_name']} at the last update.")
        if pd.notna(p["patient_id"]):
            facts.append("**On the rheumatic heart disease register.**")
        if pd.notna(p["injection_due"]):
            facts.append(
                "**Regular penicillin injection:** "
                + ("due today." if p["injection_due"] == worklist.TODAY else f"due {day(p['injection_due'])}, " + ("given." if p["injection_given"] else "not recorded as given."))
            )
        st.markdown("\n".join(f"- {fact}" for fact in facts))
        for old in records.get(visit_id, []):
            st.markdown(f"🕒 *{old['outcome']}*" + (f" · next {day(old['next_date'])}" if old["next_date"] else "") + " · " + escape(old["note"] or "no note"))

        st.markdown("##### What happened?")
        turn = f"{visit_id}_{st.session_state.get('round', 0)}"
        note_key, read_now = f"note_{turn}", False
        st.caption("Try an example, or write your own note.")
        for column, (label, example) in zip(st.columns(3), EXAMPLES.items()):
            if column.button(label, key=f"{note_key}_{label}", width="stretch"):
                st.session_state[note_key], read_now = example, True
        note = st.text_area("Write a short note. Do not write names.", key=note_key, height=68, max_chars=500, placeholder="For example: Gave Bicillin today. Check again Friday.")
        read_key = f"read_{turn}"
        if st.button("Fill in the form from my note", disabled=not note.strip()) or read_now:
            with st.spinner("Reading the note…"):
                fields, reader = notes.read_note(note.strip(), worklist.TODAY)
            count = st.session_state.get(read_key, {}).get("count", 0) + 1
            st.session_state[read_key] = {**fields, "reader": reader, "count": count}
        fields = st.session_state.get(read_key, {"outcome": None, "treatment": None, "next_date": None, "reader": None, "count": 0})
        if fields["reader"]:
            who = "AI (Claude) read your note." if fields["reader"] == "claude" else "AI is not connected, so simple keyword matching read your note."
            st.info(f"{who} " + ("**Check each answer before you save.**" if fields["outcome"] else "**It was not sure what happened. Please choose.**"), icon="📝")

        # A new key for each reading makes the form take the new answers.
        key = f"{turn}_{fields['count']}"
        outcomes = list(worklist.STATUS)
        outcome = st.selectbox("What happened", outcomes, index=outcomes.index(fields["outcome"]) if fields["outcome"] else None, placeholder="Choose one", key=f"outcome_{key}")
        x, y = st.columns(2)
        treatment = None
        if outcome == "Treatment given":
            known = fields["treatment"] in worklist.TREATMENTS
            treatment = x.selectbox(
                "Treatment given", worklist.TREATMENTS, index=worklist.TREATMENTS.index(fields["treatment"]) if known else None, placeholder="Choose one", key=f"treatment_{key}"
            )
        next_date = y.date_input("Next contact or check", value=fields["next_date"], min_value=worklist.TODAY.date(), format="DD/MM/YYYY", key=f"date_{key}")
        if st.button("Save the record", type="primary", width="stretch"):
            if problem := worklist.check_record(outcome, treatment, next_date):
                st.error(problem, icon="✋")
            else:
                record = {
                    "outcome": outcome,
                    "treatment": treatment,
                    "next_date": str(next_date) if next_date else None,
                    "note": note.strip(),
                    "recorded_on": f"{worklist.TODAY:%Y-%m-%d}",
                }
                result = "closed" if outcome == "Treatment given" else f"in progress: {worklist.STATUS[outcome].lower()}"
                save(lambda: worklist.add_record(visit_id, record), f"Saved. {p['participant_id']} is now {result}.")
        with st.expander("Message to ask the person to come in"):
            who = "your child" if p["age"] < 16 else "you"
            st.code(
                f"Hello, this is {communities.at[clinic, 'clinic_name']}. We would like to see {who} at the clinic soon. Please call us or come in when you can. Thank you.",
                language=None,
                wrap_lines=True,
            )
            st.caption("The message does not mention the test, because other people may see the phone.")
        st.caption("This app does not choose treatment. Follow your clinic's guideline.")


def page_overview():
    journey, episodes, _, n = load()
    heading("What the data tells us", "story", "people")
    a, b, c, d = st.columns(4)
    tile(a, f"{n['positives']:,}", "positive Strep A tests", f"from {n['tests']:,} tests, 2023 to 2025")
    tile(b, f"{n['untreated']:,}", "have no treatment recorded", f"{n['untreated'] / n['positives']:.0%} of positive tests", alert=True)
    tile(c, f"{n['no_prior_arf']:.0%}", "of people with RHD had", "no earlier rheumatic fever recorded", alert=True)
    tile(d, f"{n['doses_missed']:.0%}", "of penicillin injections", "were missed, 2010 to 2025", alert=True)
    st.write("")

    left, right = st.columns(2, gap="large")
    with left:
        heading("Fast tests, fast treatment", "healing")
        days = data.treated_by_day(journey)
        line = alt.Chart(days).encode(
            x=alt.X("Day:Q", title="Days after the visit", axis=alt.Axis(tickCount=8, format="d")),
            y=alt.Y("Share:Q", title="Positive tests with treatment recorded", axis=alt.Axis(format="%"), scale=alt.Scale(domain=[0, 1])),
            color=alt.Color("Test:N", scale=alt.Scale(domain=["Point-of-care", "Laboratory"], range=[TEAL, OCHRE])),
            tooltip=["Test:N", "Day:Q", alt.Tooltip("Share:Q", format=".0%", title="Treated by this day")],
        )
        st.altair_chart(style(line.mark_line(strokeWidth=2) + line.mark_point(filled=True, size=80, opacity=1)), width="stretch")
        why(f"A point-of-care result takes about {n['poct_minutes']:.0f} minutes. A lab result takes about {n['lab_hours']:.0f} hours.")
    with right:
        heading("After a positive test", "sick")
        steps = pd.DataFrame({"Step": ["Positive test", "Treatment recorded", "Follow-up completed"], "Tests": [n["positives"], n["positives"] - n["untreated"], n["followed"]]})
        base = alt.Chart(steps).encode(
            y=alt.Y("Step:N", sort=None, title=None, axis=alt.Axis(labelLimit=200)),
            x=alt.X("Tests:Q", title="Positive tests", scale=alt.Scale(domain=[0, 5600])),
            tooltip=["Step:N", alt.Tooltip("Tests:Q", format=",")],
        )
        st.altair_chart(
            style(base.mark_bar(color=TEAL, size=34, cornerRadiusEnd=4) + base.mark_text(align="left", dx=6, color=INK, fontSize=13).encode(text=alt.Text("Tests:Q", format=","))),
            width="stretch",
        )
        why("The gaps show where a reminder could help. A missing record does not prove care was missed.")

    left, right = st.columns(2, gap="large")
    with left:
        heading("Children and young people are most affected", "children")
        ages = episodes["age_band"].value_counts().reindex(data.AGE_LABELS).rename_axis("Age").reset_index(name="Episodes")
        st.altair_chart(bars(ages, "Age", "Episodes", data.AGE_LABELS, OCHRE, "Episodes, 2010 to 2025", "Age in years"), width="stretch")
        share = episodes["age_band"].isin(["5-14", "15-24"]).mean()
        why(f"{share:.0%} of rheumatic fever episodes happen between ages 5 and 24.")
    with right:
        heading("Rheumatic fever has a season")
        months = episodes["month"].value_counts().sort_index()
        season = pd.DataFrame({"Month": MONTHS, "Episodes": months.to_numpy()})
        st.altair_chart(bars(season, "Month", "Episodes", MONTHS, OCHRE, "Episodes, 2010 to 2025"), width="stretch")
        why(f"January to March has {months.loc[1:3].sum() / months.loc[7:9].sum() - 1:.0%} more episodes than July to September.")


def density_key(title):
    st.markdown(
        f'<div style="margin-top:12px"><b>{title}</b></div><div class="ramp"></div>'
        '<div style="display:flex;justify-content:space-between;color:#6B5B50;font-size:.85rem">'
        "<span>Fewer</span><span>More</span></div>",
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=43_200, show_spinner="Connecting to Google Maps…")
def google_session(key):
    return ausmap.google_tiles(key)


def map_tiles():
    """Google Maps if there is a working key, or None for the free street map."""
    key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not key and (Path(__file__).parent / ".streamlit" / "secrets.toml").exists():
        key = st.secrets.get("GOOGLE_MAPS_API_KEY")
    if not key:
        return None
    try:
        return google_session(key)
    except (requests.RequestException, KeyError, ValueError):
        st.caption("Google Maps did not accept the key, so this is the free street map.")
        return None


def show_map(points, regions, top, focus):
    components.html(ausmap.build_map(points, regions, top, map_tiles(), focus), height=600)
    st.caption("Click a region to zoom in. Click a community to see its details. Click the map once to zoom with the mouse wheel.")


def find_community(points, key):
    """A search box that zooms the map to one community."""
    names = points.set_index("community_id")["community_name"].sort_values()
    return st.selectbox("Find a community", list(names.index), index=None, format_func=names.get, placeholder="All of Australia", key=key)


def few(count):
    """Small counts can identify a person in real data, so hide them here too."""
    return "Fewer than 5" if count < 5 else f"{count:,.0f}"


def page_map():
    heading("Plan supplies across Australia", "country")
    view = st.radio("Map view", ["Predicted need", "Past records"], horizontal=True, label_visibility="collapsed")
    if view == "Predicted need":
        predicted_map()
    else:
        past_map()


def predicted_map():
    communities = load()[2]
    left, right = st.columns([1, 2.6], gap="large")
    with left:
        item = st.radio("Plan for", ["Strep A tests", "Strep A treatments"])
        table, totals, accuracy = load_forecast("tests" if item == "Strep A tests" else "treatments")
        months = [worklist.TODAY.to_period("M") + step for step in forecast.AHEAD]
        period = f"{months[0]:%b %Y} to {months[-1]:%b %Y}"
        st.metric(
            f"Expected, {period}", f"{table['expected'].sum():,.0f}", delta=f"{table['expected'].sum() - table['recent'].sum():+,.0f} on the last 3 full months", delta_color="off"
        )
        full = int(table["high"].sum())
        stock = st.number_input(
            "How many can you send?",
            min_value=0,
            max_value=100_000,
            value=full,
            step=10,
            key=f"stock_{item}",
            help="Start with the full plan. Type a smaller number to see a fair split.",
        )
        density_key("Predicted need")
        slot = st.container()

    plan = communities.merge(table, left_on="community_id", right_index=True).sort_values("clinic_name")
    plan["send"] = forecast.share_stock(plan.set_index("community_id")["high"], stock).reindex(plan["community_id"]).to_numpy()
    plan["records"] = plan["expected"]
    plan["range"] = [f"{low:.0f} to {high:.0f}" for low, high in zip(plan["low"], plan["high"])]
    plan["used"] = plan["recent"].map(few)
    plan["number"] = plan["send"].map("{:,}".format)
    plan["rows"] = [[[f"{item} to send", p.number], [f"Likely need, {period}", p.range], ["Last 3 full months", p.used], ["Change", p.change]] for p in plan.itertuples()]
    with slot:
        focus = find_community(plan, "find_plan")
        st.caption(f"The number on each pin is how many {item} to send.")
    with right:
        show_map(plan, plan.groupby("health_region")["send"].sum().map("{:,}".format), ausmap.density_grid(plan)[2].max(), focus)
    if stock < full:
        st.warning(
            f"**{stock:,} covers {stock / full:.0%} of the full plan of {full:,}.** Each clinic gets the same share of its own plan. Check with each clinic before you send less.",
            icon="📦",
        )
    else:
        st.success(f"**This covers the full plan of {full:,}.** Keep {stock - full:,} in reserve." if stock > full else f"**This covers the full plan of {full:,}.**", icon="📦")

    st.markdown("#### Supply plan")
    sheet = plan[["community_name", "clinic_name", "health_region", "jurisdiction", "used", "range", "change", "send"]].rename(
        columns={
            "community_name": "Community",
            "clinic_name": "Clinic",
            "health_region": "Region",
            "jurisdiction": "State",
            "used": "Last 3 full months",
            "range": "Likely need",
            "change": "Change",
            "send": "To send",
        }
    )
    st.dataframe(sheet, hide_index=True, width="stretch", height=320)
    st.caption("Clinics are in alphabetical order. The plan uses the top of the likely range, so clinics are less likely to run out. It does not count stock already on the shelf.")
    st.download_button("Download the supply plan", sheet.to_csv(index=False).encode("utf-8-sig"), "supply_plan.csv", "text/csv", type="primary")

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### What the model expects")
        base = alt.Chart(totals).encode(
            x=alt.X("Month:T", title=None, axis=alt.Axis(format="%b %Y", tickCount=6)),
            y=alt.Y("Count:Q", title=f"{item} a month, all clinics"),
            color=alt.Color("Type:N", scale=alt.Scale(domain=["Recorded", "Predicted"], range=[TEAL, OCHRE])),
            tooltip=[alt.Tooltip("Month:T", format="%b %Y"), "Type:N", alt.Tooltip("Count:Q", format=",.0f")],
        )
        st.altair_chart(style(base.mark_line(strokeWidth=2) + base.mark_point(filled=True, size=45, opacity=1)), width="stretch")
    with right:
        st.markdown("#### How good is it?")
        methods = pd.DataFrame({"Method": ["This model", "Copy last year", "Copy last 3 months"], "Miss": [accuracy["model"], accuracy["last_year"], accuracy["recent"]]})
        base = alt.Chart(methods).encode(
            y=alt.Y("Method:N", sort=None, title=None, axis=alt.Axis(labelLimit=200)),
            x=alt.X("Miss:Q", title="Average miss for one clinic over 3 months (lower is better)", scale=alt.Scale(domain=[0, methods["Miss"].max() * 1.15])),
            tooltip=["Method:N", alt.Tooltip("Miss:Q", format=".1f")],
        )
        st.altair_chart(
            style(
                base.mark_bar(color=TEAL, size=30, cornerRadiusEnd=4) + base.mark_text(align="left", dx=6, color=INK, fontSize=13).encode(text=alt.Text("Miss:Q", format=".1f")),
                height=190,
            ),
            width="stretch",
        )
        why(f"We tested the model on {accuracy['checks']} earlier dates, using only older data. A clinic's usual count was {accuracy['typical']:.0f} in 3 months.")
    st.info(
        "**Use this to plan supplies, not to judge communities.** The model learns from past tests. A clinic that could not test many people "
        "will look like it needs less than it does, so ask clinics before you decide. The communities are invented and only roughly placed. Real towns on the street map are not part of this data.",
        icon="🧭",
    )


def past_map():
    journey, episodes, communities, _ = load()
    left, right = st.columns([1, 2.6], gap="large")
    with left:
        measure = st.radio("Show", ["Positive Strep A tests", "All Strep A tests", "Rheumatic fever episodes"])
        records = {"Positive Strep A tests": journey[journey["positive"]], "All Strep A tests": journey, "Rheumatic fever episodes": episodes}[measure]
        years = sorted(records["year"].unique())
        year = st.select_slider("Year", ["All years", *years], key=f"year_{len(years)}")
        chosen = records if year == "All years" else records[records["year"] == year]
        density_key("Density of records")
        slot = st.container()
        st.metric(measure, f"{len(chosen):,}")

    def count(table):
        points = communities.merge(table["community_id"].value_counts().rename("records"), left_on="community_id", right_index=True)
        return points.assign(
            number=points["records"].map(lambda n: few(n).replace("Fewer than 5", "<5")), rows=[[[measure, few(n)], ["Years", str(year)]] for n in points["records"]]
        )

    # One scale for all single years, so the colours stay comparable when the slider moves.
    scale_tables = [records] if year == "All years" else [records[records["year"] == y] for y in years]
    top = max(ausmap.density_grid(count(t))[2].max() for t in scale_tables)
    points = count(chosen)
    with slot:
        focus = find_community(points, "find_past")
        st.caption("The number on each pin is the count of records.")
    with right:
        show_map(points, points.groupby("health_region")["records"].sum().map(lambda n: few(n).replace("Fewer than 5", "<5")), top, focus)
    st.info(
        "**This map shows synthetic data.** The communities are invented and only roughly placed. More colour means more records, which depends on "
        "how many people live there and how many are tested. Do not use it to compare or rank real places. "
        "Strep A is a bacterium, not a virus.",
        icon="🗺️",
    )


def choose_table():
    """Let the user pick something to clean. Return (table, name) or (None, None)."""
    options = {
        "Messy example (mistakes added on purpose)": "messy",
        "Analyser messages (HL7)": "hl7",
        "Strep A visits": "gas_visits",
        "Strep A tests": "gas_tests",
        "Strep A treatment": "gas_treatment",
        "Rheumatic fever episodes": "arf_episodes",
        "Upload my own file": "upload",
    }
    name = options[st.selectbox("Choose data to clean", list(options))]
    if name == "messy":
        return data.messy_example(), "messy_example"
    if name == "hl7":
        return load_messages(), "analyser_messages"
    if name != "upload":
        return load_table(name), name
    st.warning("Use synthetic data only. Do not upload real patient data.", icon="🔒")
    file = st.file_uploader("CSV file, or a text file of analyser messages", type=["csv", "txt", "tsv", "hl7"])
    if file is None:
        return None, None
    try:
        table = data.read_upload(file.getvalue())
        if table.attrs.get("long_rows"):
            st.warning(f"{table.attrs['long_rows']:,} rows had too many columns. The extra cells were left out.", icon="✂️")
        return table, Path(file.name).stem
    except Exception as error:  # a bad file must never crash the demo
        st.error(str(error) if isinstance(error, ValueError) else "This file could not be read. Try a CSV file.", icon="📄")
        return None, None


def page_clean():
    heading("Clean the data")
    table, name = choose_table()
    if table is None:
        return
    columns = st.columns(5)
    labels = {"trim": "Remove extra spaces", "blanks": "Tidy blank words", "spelling": "Match spellings", "dates": "Fix date formats", "repeats": "Remove repeats"}
    options = {key: col.checkbox(label, value=True) for col, (key, label) in zip(columns, labels.items())}
    result, changes, check = clean(table, **options)

    a, b, c = st.columns(3)
    tile(a, f"{len(table):,} → {len(result):,}", "rows", "before and after")
    tile(b, f"{sum(count for _, count in changes):,}", "fixes made", "cells tidied and repeated rows removed")
    tile(c, f"{len(check):,}", "rows to check", "a person must decide", alert=len(check) > 0)
    st.write("")
    made = [f"**{count:,}** {label.lower()}" for label, count in changes if count]
    st.markdown(" · ".join(made) if made else "This table is already clean. No fixes were needed.")
    if len(check):
        st.markdown("**Check these rows.** The app does not guess the answer.")
        st.dataframe(check.head(200), hide_index=True, width="stretch")
    before, after = st.columns(2, gap="large")
    before.markdown("**Before**")
    before.dataframe(table.head(200), hide_index=True, width="stretch")
    after.markdown("**After**")
    after.dataframe(result.head(200), hide_index=True, width="stretch")
    if len(result) > 200:
        st.caption("These tables show the first 200 rows. The download has every row.")
    st.download_button("Download clean data", result.to_csv(index=False).encode("utf-8-sig"), f"{name}_clean.csv", "text/csv", type="primary")


def page_organise():
    journey = load()[0]
    heading("Organise the data", "together")
    st.write("This joins four tables into one: visit, test, treatment and follow-up. Each row is one Strep A test.")
    groups = {
        "Age group": "age_band",
        "Type of test": "test_type",
        "Reason for visit": "diagnosis",
        "How the person came in": "recruitment_source",
        "Month": "month",
        "Year": "year",
    }
    a, b, c, d = st.columns(4)
    group_label = a.selectbox("Group by", list(groups))
    result = b.selectbox("Result", ["All results", "Positive", "Negative"])
    treated = c.selectbox("Treatment recorded", ["All", "Yes", "No"])
    years = d.multiselect("Years", sorted(journey["year"].unique()), placeholder="All years")
    view = journey
    if result != "All results":
        view = view[view["positive"] == (result == "Positive")]
    if treated != "All":
        view = view[view["treatment_recorded"] == treated]
    if years:
        view = view[view["year"].isin(years)]
    if view.empty:
        st.info("No tests match these choices. Change a filter.")
        return
    column = groups[group_label]
    summary = (
        view.groupby(column)
        .agg(
            Tests=("visit_id", "size"),
            Positive=("positive", "sum"),
            Treated=("treatment_recorded", lambda s: (s == "Yes").sum()),
            Followed=("follow_up_completed", lambda s: (s == "Yes").sum()),
        )
        .reset_index()
    )
    order = data.AGE_LABELS if column == "age_band" else MONTHS if column == "month" else None
    if column == "month":
        summary[column] = summary[column].map(lambda m: MONTHS[m - 1])
    elif column == "age_band":
        summary = summary.set_index(column).reindex([x for x in order if x in set(summary[column])]).reset_index()
    summary[column] = summary[column].astype(str).replace({"PoCT": "Point-of-care"})
    summary = summary.rename(columns={column: group_label, "Followed": "Followed up"})

    left, right = st.columns([1.2, 1], gap="large")
    with left:
        chart = alt.Chart(summary).encode(
            y=alt.Y(f"{group_label}:N", sort=order or "-x", title=None, axis=alt.Axis(labelLimit=220)), x=alt.X("Tests:Q", title="Number of tests"), tooltip=list(summary.columns)
        )
        st.altair_chart(style(chart.mark_bar(color=TEAL, size=20, cornerRadiusEnd=4), height=max(160, 44 * len(summary))), width="stretch")
    with right:
        st.dataframe(summary, hide_index=True, width="stretch")
    st.markdown(f"**{len(view):,} joined records**")
    tidy = view.drop(columns=["community_id", "positive"])
    tidy["visit_date"] = tidy["visit_date"].dt.strftime("%Y-%m-%d")
    st.dataframe(tidy.head(200), hide_index=True, width="stretch")
    st.download_button("Download organised data", tidy.to_csv(index=False).encode("utf-8-sig"), "organised_strep_a_tests.csv", "text/csv", type="primary")


def page_language():
    heading("Languages", "talk")
    st.write("Choose a language at the top of the page. Words from that language then appear beside the English.")
    st.warning(
        "**A fluent speaker has not checked these words yet.** They come from published word lists. "
        "Sentences and health advice stay in English until a speaker or accredited translator writes them.",
        icon="🗣️",
    )
    st.markdown("**Help us improve.** Speakers can correct a word, add a row, or put their name under *checked_by*.")
    edited = st.data_editor(
        words(), num_rows="dynamic", hide_index=True, width="stretch", key="word_editor", disabled=["source"], column_config={"meaning": "meaning in the source"}
    )
    save, download = st.columns([1, 3])
    if save.button("Use these words", type="primary"):
        st.session_state.words = edited.fillna("").reset_index(drop=True)
        st.session_state.pop("word_editor", None)
        st.rerun()
    download.download_button("Download word list", edited.to_csv(index=False).encode("utf-8-sig"), "words.csv", "text/csv")
    st.caption("Your changes last until you close this page. Download the list to keep them.")
    st.markdown("**Sources**\n" + "\n".join(f"- {key}: [{name}]({url})" for key, (name, url) in SOURCES.items()))
    st.markdown(
        "**Listen in language.** The Take Heart videos about rheumatic heart disease come in many Aboriginal and Torres Strait "
        "Islander languages, including Yolŋu Matha, Warlpiri and West Kimberley Kriol. "
        "[See the NT Health fact sheet](https://health.nt.gov.au/__data/assets/pdf_file/0009/1550979/fact-sheet-take-heart-videos.pdf). "
        "The videos may contain images of people who have died."
    )


# ---------- layout ----------

# Links such as ?page=map&lang=Noongar open the app on a chosen page.
st.session_state.setdefault("page", st.query_params.get("page") if st.query_params.get("page") in PAGES else "clinic")
languages = ["English", *[x for x in words()["language"].unique() if x and x != "English"]]
if st.session_state.get("language") not in languages:
    asked = st.query_params.get("lang")
    st.session_state.language = asked if asked in languages else "English"

hero_slot = st.empty()
tabs = st.columns([1, 1, 0.85, 1.05, 1.2, 1.05, 1.5], vertical_alignment="bottom", gap="small")
# The language box runs first, so the page names below it use the new language at once.
tabs[6].selectbox("🗣️ Language", languages, key="language")
for column, (key, (label, concept)) in zip(tabs, PAGES.items()):
    local = word(concept) if concept else None
    if column.button(f"{label}  \n*{local}*" if local else label, key=f"tab_{key}", width="stretch", type="primary" if st.session_state.page == key else "secondary"):
        st.session_state.page = key
        st.rerun()

greeting = word("hello")
heart = word("heart")
hero_slot.markdown(
    f'<div class="hero"><h1>{escape(greeting) + "! " if greeting else ""}Hack for Hearts{" · " + escape(heart) if heart else ""}</h1>'
    "<p>Follow every positive Strep A test through to treatment, and help stop rheumatic heart disease.</p></div>",
    unsafe_allow_html=True,
)

{"clinic": page_clinic, "overview": page_overview, "map": page_map, "clean": page_clean, "organise": page_organise, "language": page_language}[st.session_state.page]()

st.divider()
st.caption("We acknowledge the Whadjuk people of the Noongar Nation, the Traditional Owners of the land where this app was made. We pay our respects to Elders past and present.")
st.caption(
    "All data is synthetic: Hack for Hearts synthetic dataset, Interfuze (CC BY-NC 4.0). Map outline: Natural Earth. Map tool: Leaflet. "
    "This app does not give medical advice, diagnose people or rank communities."
)
