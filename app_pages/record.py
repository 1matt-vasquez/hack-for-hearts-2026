"""Offline mode: clinic staff record a test with no connection; it waits in the laptop's
outbox and syncs to the shared store when the connection is back. No names, ever."""

import pandas as pd
import streamlit as st

from app.core.offline import (
    RESULTS,
    TREATMENTS,
    add_record,
    is_online,
    new_record,
    pending,
    sync,
    synced,
)
from app.ui import outbox_dir, shared_dir

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "communities" not in tables:
    st.info(
        "This page needs the organisers' communities table: see the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()

outbox, shared = outbox_dir(), shared_dir()
st.caption(
    "For clinic staff with patchy internet: record each Strep A test as it happens. It is "
    "saved on this laptop straight away and sent to the health service's shared store when "
    "there is a connection. Each test has its own ID, so syncing twice never counts it twice."
)

with st.container(horizontal=True, vertical_alignment="center"):
    work_offline = st.toggle(
        "Work offline",
        key="work_offline",
        help="For the demo: behave as if there is no connection.",
    )
    online = (not work_offline) and is_online()
    if online:
        st.badge("Online: can sync", icon=":material/cloud_done:", color="green")
    else:
        st.badge("Offline: saving on this laptop", icon=":material/cloud_off:", color="orange")

st.warning(
    "Synthetic data only today: enter made-up tests. The form has no name, date of birth or "
    "any other identifier, by design.",
    icon=":material/science:",
)

comm = tables["communities"]
in_trial = comm[comm.get("in_gas_trial", pd.Series("Yes", index=comm.index)) == "Yes"]
names = dict(
    zip(
        in_trial["community_id"],
        in_trial.get("community_name", in_trial["community_id"]),
        strict=False,
    )
)

with st.form("record_test", clear_on_submit=True, border=True):
    st.markdown("**Record a test**")
    left, right = st.columns(2)
    with left:
        community = st.selectbox(
            "Community", sorted(names, key=lambda c: names[c]), format_func=lambda c: names[c]
        )
        visit_date = st.date_input("Date of visit", value="today", format="DD/MM/YYYY")
        test_type = st.segmented_control(
            "Test",
            ["PoCT", "Laboratory culture"],
            default="PoCT",
            required=True,
            format_func=lambda t: "Point-of-care" if t == "PoCT" else "Lab culture",
        )
    with right:
        result = st.selectbox("Result", RESULTS)
        treatment = st.segmented_control("Treatment", TREATMENTS, default="Same day", required=True)
        protocol = st.segmented_control(
            "Swab collected to protocol", ["Yes", "No"], default="Yes", required=True
        )
    saved = st.form_submit_button("Save", icon=":material/save:", type="primary")

if saved:
    rec = new_record(
        community_id=community,
        visit_date=str(visit_date),
        test_type=str(test_type),
        result=result,
        treatment=str(treatment),
        collected_according_to_protocol=str(protocol),
    )
    add_record(outbox, rec)
    st.toast("Saved on this laptop.", icon=":material/check_circle:")

waiting = pending(outbox)
st.subheader(f"Waiting to sync: {len(waiting)}", anchor=False)
if waiting:
    show = pd.DataFrame(waiting)
    show["community"] = show["community_id"].map(names)
    st.dataframe(
        show[["community", "visit_date", "test_type", "result", "treatment"]].rename(
            columns={
                "community": "Community",
                "visit_date": "Date",
                "test_type": "Test",
                "result": "Result",
                "treatment": "Treatment",
            }
        ),
        hide_index=True,
        alt="Tests recorded on this laptop that have not been synced yet",
    )

if st.button(
    "Sync now",
    icon=":material/sync:",
    disabled=not (online and waiting),
    help="Needs a connection and at least one waiting test.",
):
    out = sync(outbox, shared)
    st.success(
        f"Sent {out['sent']} test(s). {out['already_there']} were already there and were not "
        "counted again. The dashboard now includes them.",
        icon=":material/cloud_done:",
    )
    st.rerun()

st.caption(
    f"Synced so far: {len(synced(shared)):,} tests. In real use the shared store is the "
    "community-controlled health service's own server, so the data stays with the community. "
    "In this demo it is a folder on this laptop."
)
