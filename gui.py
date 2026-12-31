import os
from datetime import date 
import pandas as pd 
import streamlit as st 
import aiscorer
import storage
from fetcher import API_ERRORS, Result, earliest_allowed, explain_error, next_best, process_week, weeks
from providers import PROVIDERS, TOPICS

MODERULES = "Normal (rules)"
MODEAI = "AI re-rank"

def init_state():
    ss = st.session_state
    defaults = {
        "job": None,
        "stories": [],
        "pools": {},
        "seen": set(),
        "kept": set(),
        "version": 0,
        "frame": None, 
        "frame_version": -1,
        "problem": "", 
        "notice": "", 
        "saved_keys": storage.load_keys(),
    }
    for key, val in defaults.items():
        ss.setdefault(key, val)

def start_job():
    ss = st.session_state
    ss.problem = ""
    ss.notice = ""

    provider = PROVIDERS[ss.provider]
    news_key = (ss.get(f"newskey_{provider.name}") or "").strip()
    start = ss.start 
    end = min(ss.end, date.today())
    count = int(ss.count)
    topics = list(ss.topics)
    if not news_key or not topics or start > end:
        ss.problem = "Need an API key, at least one topic, and a valid date range"
        return
    keys = ss.saved_keys
    keys[provider.name] = news_key
    rater = None 
    if ss.mode == MODEAI:
        ai_name = ss.ai_provider
        ai_key = (ss.get(f"aikey_{ai_name}") or "").strip()
        model = (ss.get(f"aimodel_{ai_name}") or "").strip()
        if not ai_key or not model:
            ss.problem = "AI mode needs an AI key and a model name"
            return 
        rater = aiscorer.make_rater(aiscorer.PRESETS[ai_name]["base"], ai_key, model)
        keys[f"AI:{ai_name}"] = ai_key
        keys[f"AIMODEL:{ai_name}"] = model 
    storage.save_keys(keys)
    ss.job = {
        "args": (provider, news_key, topics, start, end, count, ss.per_topic, ss.paid, rater),
        "blocks": list(weeks(start, end)),
        "i": 0,
        "res": Result(),
        "state": {"dead": False},
        "cache": storage.load_cache(),
        "status": "running",
        "error": None ,
        "cancelled": False ,
    }
    ss.stories = []
    ss.pools = {}
    ss.seen = set()
    ss.version += 1

def finish_job(error = None, cancelled = False):
    job = st.session_state.job
    res = job["res"]
    res.chosen.sort(key = lambda a: a["date"])
    st.session_state.stories = list(res.chosen)
    st.session_state.pools = dict(res.owner)
    st.session_state.seen = set(res.seen)
    st.session_state.version += 1
    job["error"] = error 
    job["cancelled"] = cancelled
    job["status"] = "stopped" if (error or cancelled) else "done"

def cancel_job():
    finish_job(cancelled=True)

def retry_job():
    job = st.session_state.job
    job["status"] = "running"
    job["error"] = None 
    job["cancelled"] = False 

def reroll(urls):
    ss = st.session_state
    swapped = 0
    empty = 0
    for url in urls:
        idx = next((i for i, s in enumerate(ss.stories) if s["url"] == url), None)
        if idx is None or url in ss.kept:
            continue 
        ranked = ss.pools.get(url, [])
        replacement = next_best(ranked, ss.seen)
        if replacement is None:
            empty += 1
            continue
        ss.seen.add(replacement["url"])
        ss.pools[replacement["url"]] = ranked 
        ss.stories[idx] = replacement
        swapped += 1

    ss.version += 1
    note = f"Rerolled {swapped}"
    if empty:
        note += f" {empty} had no more stories left for their week"
    ss.notice = note

def reroll_ticked():
    ss = st.session_state
    edits = (ss.get(f"table_{ss.version}") or {}).get("edited_rows", {})
    urls = [
        ss.stories[int(i)]["url"]
        for i, row in edits.items()
        if row.get("Reroll") and int(i) < len(ss.stories)
    ]
    if urls:
        reroll(urls)
    else:
        ss.notice = "Tick the reroll box on some rows first"

def reroll_all():
    ss = st.session_state
    reroll([s["url"] for s in ss.stories if s["url"] not in ss.kept])

def format_why(story):
    if story.get("ai_score") is not None:
        return f"AI {story['ai_score']:g}, rules {story['rule_score']:g}: {story['ai_reason']}"
    return story["why"]

def build_frame(stories, kept):
    return pd.DataFrame(
        [
            {
                "Keep": s["url"] in kept,
                "Reroll": False,
                "Date": s["date"],
                "Topic": s["topic"],
                "Score": s["score"],
                "Title": s["title"],
                "Why": format_why(s),
                "Link": s["url"],
            }
            for s in stories
        ]
    )

def run_one_week(bar):
    job = st.session_state.job
    provider, key, topics, start, end, count, per_topic, paid, rater = job["args"]
    first, last = job["blocks"][job["i"]]
    total = len(job["blocks"])
    steps_per_week = len(topics) + (1 if rater else 0)
    done = 0

    def show(text):
        nonlocal done
        pct = min((job["i"] + done / steps_per_week) / total, 1.0)
        bar.progress(pct, text=f"{text}  (week {job['i'] + 1} of {total})")

    def step():
        nonlocal done 
        done += 1
    
    try:
        process_week(
            provider, key, topics, first, last, count, per_topic, paid, 
            job["cache"], job["res"], job["state"], rater, None, show, step, )
    except API_ERRORS as err:
        storage.save_cache(job["cache"])
        finish_job(error = explain_error(provider, err))
        return 
    
    storage.save_cache(job["cache"])
    job["i"] += 1
    if job["i"] >= total:
        finish_job()

def draw_sidebar(saved_keys):
    with st.sidebar:
        st.header("Settings")
        provider_name = st.selectbox("News provider", list(PROVIDERS), key="provider")
        provider = PROVIDERS[provider_name]
        default_key = saved_keys.get(provider.name) or os.environ.get(provider.env, "")
        st.text_input("News API key", key=f"newskey_{provider.name}", value=default_key, autocomplete="off")
        st.caption(provider.note)
        st.date_input("From", value=date(2026, 8, 1), key="start")
        st.date_input("To", value=date(2027, 1, 31), key="end")
        st.number_input("Stories per week", min_value=1, max_value=20, value=3, key="count")
        st.checkbox("Per topic (count applies to each topic)", key="per_topic")
        st.checkbox("Paid plan", key="paid")
        default_topics = [t for t in TOPICS if t != "sport"]
        st.multiselect("Topics", TOPICS, default=default_topics, key="topics")
        earliest = earliest_allowed(provider, st.session_state.paid)
        if earliest and st.session_state.start < earliest:
            st.warning(f"{provider.name} only goes back to about {earliest} on this plan. Older weeks will be empty")
        st.divider()
        st.radio("Scoring", [MODERULES, MODEAI], key="mode")
        ai_on = st.session_state.mode == MODEAI
        ai_name = st.selectbox("AI provider", list(aiscorer.PRESETS), key="ai_provider", disabled = not ai_on)
        preset = aiscorer.PRESETS[ai_name]
        default_ai_key = saved_keys.get(f"AI:{ai_name}") or os.environ.get(preset["env"], "")
        default_model = saved_keys.get(f"AIMODEL:{ai_name}") or preset["model"]
        st.text_input("AI API key", key=f"aikey_{ai_name}", disabled=not ai_on, value=default_ai_key, autocomplete="off")
        st.text_input("Model name", key=f"aimodel_{ai_name}", disabled=not ai_on, value=default_model)
        st.caption(preset["note"])

st.set_page_config(page_title="Newslet", layout="wide")
init_state()
ss = st.session_state

draw_sidebar(ss.saved_keys)
st.title("Newslet")
job = ss.job 
running = bool(job and job["status"] == "running")
can_retry = bool(job and job["status"] == "stopped" and job["i"] < len(job["blocks"]))

cols = st.columns([1, 1, 1, 6])
cols[0].button("Find", type = "primary", on_click=start_job, disabled=running)
if running:
    cols[1].button("Cancel", on_click=cancel_job)
if can_retry:
    cols[2].button("Retry", on_click=retry_job)
if ss.problem:
    st.error(ss.problem)
if job and job["status"] == "stopped":
    if job.get("cancelled"):
        st.info("Cancelled. Retry is going to continue from where it stopped, the finished weeks are cached")
    elif job["error"]:
        st.error(f"{job['error']} Retry is going to continue from the failed week")
if job and job["res"].warnings:
    st.warning("\n".join(dict.fromkeys(job["res"].warnings[:6])))
bar = st.empty()
if running:
    bar.progress(job["i"] / len(job["blocks"]), text="Starting...")
actions_area = st.container()
if ss.stories:
    if ss.frame_version != ss.version:
        ss.frame = build_frame(ss.stories, ss.kept)
        ss.frame_version = ss.version

    col_config = {
        "Keep": st.column_config.CheckboxColumn(width=55),
        "Reroll": st.column_config.CheckboxColumn(width=60),
        "Date": st.column_config.TextColumn(width=90),
        "Topic": st.column_config.TextColumn(width=95),
        "Score": st.column_config.NumberColumn(format="%.1f", width=55),
        "Title": st.column_config.TextColumn(width=420),
        "Link": st.column_config.LinkColumn(display_text="Source", width=55),
        "Why": st.column_config.TextColumn(width=420),
    }

    edited = st.data_editor(
        ss.frame,
        column_order=["Keep", "Reroll", "Date", "Topic", "Score", "Title", "Link", "Why"],
        row_height=38,
        key=f"table_{ss.version}",
        hide_index = True,
        width = "stretch", 
        disabled = ["Date", "Topic", "Score", "Title", "Why", "Link"],
        column_config=col_config,
    )
    ss.kept = set(edited.loc[edited["Keep"], "Link"])
    with st.expander("Read full article"):
        for s in ss.stories:
            st.markdown(f"**[{s['title']}]({s['url']})**")
            st.caption(format_why(s))
    export = edited.drop(columns=["Reroll"])
    if ss.kept:
        export = export[export["Link"].isin(ss.kept)]
    with actions_area:
        row = st.columns([2, 2, 2, 4])
        row[0].button("Reroll ticked", on_click = reroll_ticked, disabled=running)
        row[1].button("Reroll all", on_click = reroll_all, disabled=running, help="Replaces every story that is not kept")
        row[2].download_button(
            "Export CSV", 
            export.to_csv(index=False).encode("utf-8-sig"), 
            file_name = "newslet.csv",
            mime = "text/csv",
        )
        line = f"{len(ss.stories)} stories, {len(ss.kept)} kept. Export saves kept stories, or all if none are kept"
        if ss.notice:
            line += f" {ss.notice}"
        st.caption(line)
elif job and job["status"] == "done":
    st.info("No stories found for that range, provider, and topics")

if running:
    run_one_week(bar)
    st.rerun()


