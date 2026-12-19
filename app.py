"""Parvarish Coach – multilingual (English / Roman Urdu / Urdu) parenting communication coach."""
import csv
import threading
import time
from collections import OrderedDict
from datetime import datetime, timezone

import streamlit as st

from core import config, lang, llm, prompts, retrieval, safety

st.set_page_config(page_title="Parvarish Coach", page_icon="🌱", layout="centered")

# Each paragraph picks its own direction (left-to-right or right-to-left) from its content.
st.markdown(
    """<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Naskh+Arabic&display=swap');
[data-testid="stChatMessage"] p, [data-testid="stChatMessage"] li, [data-testid="stChatInput"] textarea {
  unicode-bidi: plaintext; text-align: start; font-family: system-ui, "Noto Naskh Arabic", sans-serif; line-height: 1.8;
}</style>""",
    unsafe_allow_html=True,
)


@st.cache_resource
def shared_state():
    return {"lock": threading.Lock(), "day": datetime.now(timezone.utc).date(), "count": 0, "cache": OrderedDict()}


STATE = shared_state()


def daily_budget_ok():
    with STATE["lock"]:
        today = datetime.now(timezone.utc).date()
        if STATE["day"] != today:
            STATE["day"], STATE["count"] = today, 0
        return STATE["count"] < int(config.secret("DAILY_BUDGET", config.DAILY_BUDGET))


def count_call():
    with STATE["lock"]:
        STATE["count"] += 1


def session_ok():
    now = time.time()
    calls = [t for t in st.session_state.setdefault("calls", []) if now - t < 3600]
    st.session_state["calls"] = calls
    return len(calls) < config.SESSION_LIMIT_PER_HOUR


def log_feedback(idx):
    """Stores only the rating and settings, never the conversation text."""
    m = st.session_state["messages"][idx]
    try:
        with open(config.ROOT / "feedback.csv", "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([datetime.now(timezone.utc).isoformat(), st.session_state.get(f"fb_{idx}"),
                                    m.get("module"), m.get("age"), m.get("lang")])
    except OSError:
        pass


# ---------------- sidebar ----------------
messages = st.session_state.setdefault("messages", [])
with st.sidebar:
    lang_choice = st.selectbox("Language / Zubaan / زبان", list(lang.LANG_OPTIONS),
                               format_func=lambda k: lang.LANG_OPTIONS[k])
    ui_code = lang_choice if lang_choice != "auto" else st.session_state.get("last_lang", "en")
    T = lang.ui(ui_code)
    age = st.selectbox(T["age"], config.AGE_BANDS, index=1, format_func=lambda b: T["age_labels"][b])
    module = st.radio(T["module"], list(T["modules"]), format_func=lambda m: T["modules"][m])
    use_web = False
    if config.secret("SERPER_API_KEY"):
        use_web = st.toggle(T["web"], value=False)

# ---------------- header ----------------
st.title(T["title"])
st.caption(T["tagline"])
st.info(T["disclaimer"])

if retrieval.load_store() is None:
    st.error(T["no_index"])
    st.stop()

if not messages:
    st.write(T["welcome"])


def render(m, idx):
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("helplines"):
            st.markdown("**" + lang.ui(m["lang"])["helplines"] + ":** " + " · ".join(f"{k}: {v}" for k, v in m["helplines"].items()))
        if m.get("sources"):
            with st.expander(lang.ui(m["lang"])["sources"]):
                for s in m["sources"]:
                    st.markdown(s)
        if m["role"] == "assistant" and m.get("kind") == "answer":
            st.feedback("thumbs", key=f"fb_{idx}", on_change=log_feedback, args=(idx,))


for i, m in enumerate(messages):
    render(m, i)

# ---------------- chat ----------------
prompt = st.chat_input(T["placeholder"])
if prompt:
    reply_lang = lang_choice if lang_choice != "auto" else lang.detect_lang(prompt)
    st.session_state["last_lang"] = reply_lang
    RT = lang.ui(reply_lang)
    history = [m for m in messages if m.get("kind") in (None, "answer")]
    messages.append({"role": "user", "content": prompt, "lang": reply_lang})
    render(messages[-1], len(messages) - 1)

    reply = {"role": "assistant", "lang": reply_lang, "module": module, "age": age, "kind": "notice", "sources": []}
    flag = safety.check(prompt)
    if flag:
        reply.update(content=safety.message(flag, reply_lang), kind="safety",
                     helplines=config.secret("HELPLINES", None) or config.HELPLINES)
    elif not session_ok():
        reply["content"] = RT["limit"]
    elif not daily_budget_ok():
        reply["content"] = RT["busy"]
    else:
        key = (" ".join(prompt.lower().split()), age, reply_lang, module, use_web)
        with STATE["lock"]:
            cached = STATE["cache"].get(key) if not history else None
        if cached:
            reply.update(cached, kind="answer")
        else:
            with st.spinner(RT["thinking"]):
                chunks = retrieval.search(prompt, age)
                if use_web:
                    chunks += retrieval.web_search(prompt)
                msgs = prompts.build_messages(prompt, history, chunks, age, reply_lang, module)
                st.session_state["calls"].append(time.time())
                count_call()
                try:
                    text, _model = llm.generate(msgs)
                    reply.update(content=text, kind="answer",
                                 sources=[prompts.format_source(i, c) for i, c in enumerate(chunks, 1)])
                    if not history:
                        with STATE["lock"]:
                            STATE["cache"][key] = {"content": text, "sources": reply["sources"]}
                            while len(STATE["cache"]) > 200:
                                STATE["cache"].popitem(last=False)
                except llm.LLMUnavailable:
                    reply["content"] = RT["unavailable"]

    messages.append(reply)
    render(reply, len(messages) - 1)
