import streamlit as st

from app.core.llm import ask_claude, build_summary, get_api_key

tables = st.session_state.get("tables", {})
if not tables:
    st.info("Choose the sample data or upload a CSV in the sidebar.")
    st.stop()

api_key = get_api_key(st.secrets)
if api_key:
    st.badge("Live answers on", icon=":material/bolt:", color="green")
else:
    st.badge(
        "No API key: copy the summary into Claude", icon=":material/content_copy:", color="gray"
    )

st.caption(
    "Claude only ever sees this summary (column names, counts and ranges), never individual "
    "rows. Even a summary leaves the community's systems when sent, so in real use only send "
    "it with the community-controlled health organisation's agreement. Use the copy button "
    "to paste it into Claude yourself."
)
summary = build_summary(tables)
st.code(summary, language="markdown", height=260, wrap_lines=True)

history = st.session_state.setdefault("ask_history", [])
for msg in history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

question = st.chat_input(placeholder="Ask a question about this data")
if question:
    history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"), st.spinner("Thinking..."):
        answer = ask_claude(question, summary, api_key)
        st.markdown(answer)
    history.append({"role": "assistant", "content": answer})
