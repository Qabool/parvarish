"""Parvarish Coach – multilingual (English / Roman Urdu / Urdu) parenting communication coach."""
import csv
import threading
import time
from collections import OrderedDict
from datetime import datetime, timezone

import streamlit as st

from core import config, lang, llm, prompts, retrieval, safety, web
from core.ui_style import CSS

st.set_page_config(page_title="Parvarish Coach", page_icon="🌱", layout="centered", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)

MOD_ICON = {"coach": "💬", "script": "🗣️", "habit": "🌱"}


# ---------------- shared state, limits, feedback ----------------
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


def queue_prompt(text):
    st.session_state["queued"] = text


def reset_chat():
    st.session_state["messages"] = []


def typewriter(text):
    words = text.split(" ")
    for i in range(0, len(words), 3):
        yield " ".join(words[i:i + 3]) + " "
        time.sleep(0.025)


def export_text(m):
    src = "\n".join(s.replace("**", "") for s in m.get("sources", []))
    return f"{m['content']}\n\n{src}\n\nParvarish Coach: general parenting guidance, not medical advice."


# ---------------- language and settings ----------------
messages = st.session_state.setdefault("messages", [])
lang_choice = st.session_state.get("lang_choice", "auto")
ui_code = lang_choice if lang_choice != "auto" else st.session_state.get("last_lang", "en")
T = lang.ui(ui_code)
kb = retrieval.kb_status()
has_index = kb["state"] == "ok"
has_serper = bool(config.secret("SERPER_API_KEY"))

use_web = False
with st.sidebar:
    st.markdown(T["about"])
    if has_serper and has_index:
        use_web = st.toggle(T["web"], value=True, key="use_web_toggle")
    elif has_serper:
        use_web = True  # live mode is the only source when there is no FAISS index
    st.caption(T["privacy"])
    st.divider()
    if kb["state"] == "ok":
        st.caption(f"📚 Knowledge base loaded: {kb['chunks']} passages ({kb['model'].split('/')[-1]})")
    elif kb["state"] == "missing":
        st.warning("Knowledge base files not found (index/faiss.index and index/chunks.json). Answers use live web search only.")
    else:
        st.error("Knowledge base failed to load: " + kb["error"])

if not has_index and not has_serper:
    st.error(T["no_sources"])
    st.stop()

# ---------------- hero ----------------
badges = "".join(f'<span class="badge">{b}</span>' for b in T["badges"])
st.markdown(
    f'<div class="hero"><div class="badges">{badges}</div>'
    f'<h1>🌱 {T["title"].replace("🌱 ", "")}</h1><p>{T["tagline"]}</p></div>'
    f'<div class="note">ℹ️ {T["disclaimer"]}</div>',
    unsafe_allow_html=True,
)

with st.container(border=True):
    c1, c2 = st.columns(2)
    with c1:
        sel = st.pills(T["age"], config.AGE_BANDS, default="3-5", format_func=lambda b: T["age_short"][b], key="age")
        age = sel or st.session_state.get("age_last", "3-5")
        st.session_state["age_last"] = age
        st.caption(T["age_labels"][age])
    with c2:
        st.selectbox(T["language"] + " / Zubaan / زبان" if ui_code == "en" else "Language / Zubaan / زبان",
                     list(lang.LANG_OPTIONS), format_func=lambda k: lang.LANG_OPTIONS[k], key="lang_choice")
    selm = st.pills(T["module"], list(MOD_ICON), default="coach", key="module",
                    format_func=lambda m: f"{MOD_ICON[m]} {T['module_short'][m]}")
    module = selm or st.session_state.get("module_last", "coach")
    st.session_state["module_last"] = module
    st.caption(f"{T['modules'][module]}: {T['module_help'][module]}")

newchat_slot = st.empty()  # filled at the end of the script so it appears right after the first answer

# ---------------- starter cards (shown until the first message) ----------------
queued = st.session_state.pop("queued", None)
starter_slot = st.empty()
if not messages and not queued:
    with starter_slot.container():
        st.markdown(f'<div class="starters-title">✨ {T["try"]}</div>', unsafe_allow_html=True)
        for i, text in enumerate(lang.STARTERS[ui_code][age]):
            st.button(text, key=f"starter_{i}", on_click=queue_prompt, args=(text,))


# ---------------- rendering ----------------
def render(m, idx, animate=False):
    mt = lang.ui(m["lang"])
    with st.chat_message(m["role"], avatar="🌱" if m["role"] == "assistant" else "🧑"):
        kind = m.get("kind")
        if m["lang"] == "ur":  # marker used by the CSS to switch this message (including lists) to right-to-left
            st.markdown('<span class="rtl-flag"></span>', unsafe_allow_html=True)
        if kind == "answer":
            st.markdown(f'<span class="chip">{MOD_ICON[m["module"]]} {mt["modules"][m["module"]]} · {mt["age_short"][m["age"]]}</span>',
                        unsafe_allow_html=True)
        if kind == "safety":
            st.warning(m["content"], icon="🛟")
        elif kind == "notice":
            st.info(m["content"], icon="ℹ️")
        elif animate and m["role"] == "assistant":
            st.write_stream(typewriter(m["content"]))
        else:
            st.markdown(m["content"])
        if m.get("helplines"):
            st.markdown("**" + mt["helplines"] + ":** " + " · ".join(f"{k}: {v}" for k, v in m["helplines"].items()))
        if m.get("sources"):
            with st.expander("📚 " + mt["sources"] + f" ({len(m['sources'])})"):
                for s in m["sources"]:
                    st.markdown(s)
        if m["role"] == "assistant" and kind == "answer":
            f1, f2, _ = st.columns([1.2, 2.2, 3])
            with f1:
                st.feedback("thumbs", key=f"fb_{idx}", on_change=log_feedback, args=(idx,))
            with f2:
                st.download_button("⬇ " + mt["download"], export_text(m), file_name="parvarish-answer.txt", key=f"dl_{idx}")


for i, m in enumerate(messages):
    render(m, i)

# ---------------- chat ----------------
typed = st.chat_input(T["placeholder"], key="chat")
prompt = typed or queued
if prompt:
    starter_slot.empty()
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
            holder = st.empty()
            with holder.container():
                with st.status(RT["thinking"], expanded=False) as status:
                    search_q = prompt
                    if reply_lang != "en" and (use_web or not retrieval.is_multilingual()):
                        # the knowledge base and trusted websites are English: turn the message into an English query first
                        status.update(label=RT["searching"])
                        st.session_state["calls"].append(time.time())
                        count_call()
                        search_q = llm.rewrite_query(prompt, age)
                    chunks = retrieval.search(search_q, age)
                    if use_web:
                        status.update(label=RT["searching"])
                        chunks += web.live_context(web.add_age_terms(search_q[:200], age))
                    status.update(label=RT["writing"])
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
                    status.update(label=RT["done"], state="complete")
            holder.empty()

    messages.append(reply)
    render(reply, len(messages) - 1, animate=(reply.get("kind") == "answer"))

if messages:
    with newchat_slot.container():
        _, right = st.columns([3, 1.6])
        right.button("↺ " + T["new_chat"], key="new_chat", on_click=reset_chat)
