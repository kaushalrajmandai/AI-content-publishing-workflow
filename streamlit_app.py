"""Streamlit front end. Run locally:  streamlit run streamlit_app.py
Deploy: Streamlit Community Cloud -> main file streamlit_app.py; add GEMINI_API_KEY under app Secrets."""
import json, datetime as dt
from pathlib import Path
import streamlit as st
from content_workflow import store, pipeline, scheduler, validator
from content_workflow.providers import get_provider

ROOT = Path(__file__).parent
SAMPLES = json.loads((ROOT / "samples" / "events.json").read_text())
st.set_page_config(page_title="Club Content Workflow", page_icon="📣", layout="wide")
st.markdown("<style>h1,h2,h3{color:#A81B50}</style>", unsafe_allow_html=True)
st.title("AI-Based Automated Content Publishing Workflow")
st.caption("Case Study 58 · AI Tools & Prompt Engineering · ITM Skills University")

if "db" not in st.session_state:
    st.session_state.db = store.conn(":memory:")   # per-visitor demo storage
c = st.session_state.db

with st.sidebar:
    st.header("Settings")
    provider = st.selectbox("AI provider", ["gemini", "recorded", "template"],
                            help="gemini = live Google Gemini; recorded = saved real outputs for the 5 sample events; template = offline rules")
    try: secret = st.secrets["GEMINI_API_KEY"]
    except Exception: secret = ""
    key = model = ""
    if provider == "gemini":
        key = secret or st.text_input("Gemini API key", type="password", help="Kept only in this session")
        model = st.text_input("Model", "gemini-flash-latest")
        if not key: st.info("Add a Gemini API key to generate live content.")

tab1, tab2 = st.tabs(["1 · New event", "2 · Packages, approval & schedule"])
with tab1:
    pick = st.selectbox("Load a sample", ["(blank)"] + [f"{s['id']} · {s['name']}" for s in SAMPLES])
    s = SAMPLES[int(pick[1]) - 1] if pick != "(blank)" else {}
    with st.form("event"):
        a, b = st.columns(2)
        name = a.text_input("Event name *", s.get("name", ""), key=f"name_{pick}")
        date = b.text_input("Date * (YYYY-MM-DD)", s.get("date", ""), key=f"date_{pick}")
        club = a.text_input("Club", s.get("club", ""), key=f"club_{pick}"); time_ = b.text_input("Time", s.get("time", ""), key=f"time__{pick}")
        venue = a.text_input("Venue", s.get("venue", ""), key=f"venue_{pick}"); audience = b.text_input("Audience *", s.get("audience", ""), key=f"audience_{pick}")
        platform = a.selectbox("Platform *", validator.PLATFORMS, index=validator.PLATFORMS.index(s.get("platform", "Instagram")), key=f"platform_{pick}")
        tones = ["friendly", "enthusiastic", "energetic", "formal", "professional"]
        tone = b.selectbox("Tone", tones, index=tones.index(s.get("tone", "friendly")), key=f"tone_{pick}")
        objective = st.text_area("Objective *", s.get("objective", ""), key=f"obj_{pick}"); details = st.text_area("Extra facts the AI may use", s.get("details", ""), key=f"det_{pick}")
        go = st.form_submit_button("Generate content package")
    if go:
        ev = dict(id=(s.get("id") if s and s.get("name") == name else "W" + dt.datetime.now().strftime("%H%M%S")), club=club, name=name, date=date.strip(),
                  time=time_, venue=venue, audience=audience, objective=objective, platform=platform, tone=tone, details=details, registration_link="")
        try:
            fn = get_provider(provider, api_key=key, model=model) if provider == "gemini" else get_provider(provider)
            with st.spinner("Generating, refining, formatting, validating..."):
                pk = pipeline.run(ev, fn, c)
            st.success(f"{ev['id']}: {pk['status'].replace('_', ' ')} (validation {pk['validation']['score']}%). Open tab 2.")
        except Exception as e:
            st.error(f"Could not run: {e}")

with tab2:
    pkgs = store.list_packages(c)
    if not pkgs: st.info("No packages yet.")
    for p in pkgs:
        with st.expander(f"{p['id']} · {p['event']['name']} · {p['status'].replace('_', ' ')} · {p['validation']['score']}%"):
            f = p["final"]
            if f:
                if f.get("subject"): st.markdown(f"**Subject:** {f['subject']}")
                st.markdown("**Announcement**"); st.code(f["announcement"], language=None)
                st.markdown("**Caption**"); st.code(f["caption"], language=None)
                st.markdown("**Hashtags:** " + (" ".join(f["hashtags"]) or "none")); st.markdown("**Creative description**"); st.write(f["creative_description"]); st.markdown(f"**CTA:** {f['cta']}")
            st.markdown("**Validation**")
            for ch in p["validation"]["checks"]: st.write(("✅ " if ch["passed"] else "❌ ") + ch["name"] + (f" — {ch['detail']}" if ch["detail"] else ""))
            if not p["validation"]["checks"]:
                for i in p["validation"]["issues"]: st.write("❌ " + i)
            if p["status"] == "pending_approval":
                st.markdown("**Human approval**")
                who = st.text_input("Reviewer name", key=f"w{p['id']}")
                ticks = {k: st.checkbox(v, key=f"{p['id']}{k}") for k, v in scheduler.CHECKLIST.items()}
                c1, c2 = st.columns(2)
                for label, dec, col in (("Approve", "approved", c1), ("Reject", "rejected", c2)):
                    if col.button(label, key=f"{p['id']}{dec}"):
                        try: scheduler.approve(c, p["id"], who or "anonymous", ticks, "", dec); st.rerun()
                        except ValueError as e: st.error(str(e))
            if p["status"] == "approved" and st.button("Create schedule", key=f"s{p['id']}"):
                scheduler.schedule(c, p["id"]); st.rerun()
            rows = [dict(r) for r in c.execute("SELECT slot,platform,publish_at,status FROM schedule WHERE package_id=?", (p["id"],))]
            if rows: st.table(rows)
