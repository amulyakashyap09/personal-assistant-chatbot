"""Streamlit UI:  streamlit run app.py

Chat with the LangGraph agent, approve/decline risky actions, and get the 9 AM brief pushed in.
The scheduler (sync every 15 min + daily brief) runs as a background thread of this server process.
"""
import json
import uuid

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.types import Command

import memory
from agent import build_graph, open_checkpointer, pending_actions, thread_config
from briefing import run_morning_brief
from config import BRIEF_HOUR, BRIEF_MINUTE, MODEL
from scheduler import start_scheduler
from sync import sync_all

st.set_page_config(page_title="Executive Assistant", page_icon="📅", layout="wide")


@st.cache_resource
def boot():
    """Runs once per server process (not per rerun): scheduler + compiled graph."""
    start_scheduler()  # first sync fires immediately in the background
    return build_graph(open_checkpointer())


graph = boot()
if "thread_id" not in st.session_state:
    st.session_state.thread_id = st.query_params.get("thread", "main")
cfg = thread_config(st.session_state.thread_id)


def run(payload):
    """Invoke the graph (new message or approval resume) and surface errors in the chat."""
    try:
        with st.spinner("Working..."):
            graph.invoke(payload, cfg)
    except GraphRecursionError:
        st.session_state.error = "I hit my step limit; please try a narrower request."
    except Exception as e:
        st.session_state.error = f"Something went wrong: {e}"
    st.rerun()


# ---------------- sidebar ----------------
with st.sidebar:
    st.title("📅 Executive Assistant")
    st.caption(f"Model: {MODEL} · Brief daily at {BRIEF_HOUR:02d}:{BRIEF_MINUTE:02d}")

    if st.button("➕ New conversation", use_container_width=True):
        st.session_state.thread_id = uuid.uuid4().hex[:8]
        st.query_params["thread"] = st.session_state.thread_id
        st.rerun()
    c1, c2 = st.columns(2)
    if c1.button("☀️ Brief now", use_container_width=True):
        with st.spinner("Preparing brief..."):
            err = run_morning_brief()
        st.toast(f"Brief failed: {err}" if err else "Brief ready - see below")
    if c2.button("🔄 Sync now", use_container_width=True):
        with st.spinner("Syncing Calendar & Gmail..."):
            try:
                st.toast("Synced %d events, %d emails" % sync_all())
            except Exception as e:
                st.toast(f"Sync failed: {e}")

    st.subheader("Morning briefs")
    briefs = memory.recent_notifications("brief")
    if not briefs:
        st.caption("No brief yet.")
    for i, b in enumerate(briefs):
        with st.expander(b["title"], expanded=(i == 0)):
            st.markdown(b["body"])

    with st.expander("🧠 Long-term memory (facts)"):
        st.text(memory.facts_text())
    st.caption(f"Conversation: `{st.session_state.thread_id}`")


@st.fragment(run_every="30s")
def notifier():
    """Push channel: the scheduler writes notifications to SQLite; this polls and toasts them."""
    for n in memory.take_unseen_notifications():
        st.toast(f"☀️ {n['title']} is ready (sidebar)", icon="🔔")


notifier()

# ---------------- chat ----------------
st.header("Chat")
for m in graph.get_state(cfg).values.get("messages", []):
    if isinstance(m, HumanMessage):
        st.chat_message("user").markdown(m.text)
    elif isinstance(m, AIMessage):
        if m.tool_calls:
            st.caption("🔧 " + ", ".join(c["name"] for c in m.tool_calls))
        if m.text:
            st.chat_message("assistant").markdown(m.text)

if err := st.session_state.pop("error", None):
    st.error(err)

actions = pending_actions(graph, cfg)
if actions:
    with st.chat_message("assistant"):
        st.warning("Approval needed before I continue:")
        with st.form("approval"):
            decisions = {}
            for a in actions:
                st.markdown(f"**{a['name']}**")
                st.code(json.dumps(a["args"], indent=2, default=str), language="json")
                decisions[a["id"]] = st.radio("Decision", ["Approve", "Decline"], index=1,
                                              key=f"d_{a['id']}", horizontal=True) == "Approve"
            if st.form_submit_button("Submit"):
                run(Command(resume=decisions))

if prompt := st.chat_input("Ask about your calendar or email...", disabled=bool(actions)):
    st.chat_message("user").markdown(prompt)
    run({"messages": [HumanMessage(prompt)]})
