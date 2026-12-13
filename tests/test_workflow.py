"""Five test cases for output validation, plus end-to-end workflow tests. Run: pytest -q"""
import json, copy, datetime as dt
from pathlib import Path
import pytest
from content_workflow import validator as V, pipeline, store, scheduler
from content_workflow.providers import get_provider, parse_json

EVENTS = {e["id"]: e for e in json.loads((Path(__file__).parent.parent / "samples" / "events.json").read_text())}


@pytest.fixture
def c():
    return store.conn(":memory:")


def good(ev):
    return parse_json(get_provider("template").__call__(__import__("content_workflow.prompts", fromlist=["x"]).render(
        __import__("content_workflow.prompts", fromlist=["x"]).GENERATE, ev)))


# ---- TC1: happy path - complete input yields a package that passes every check
def test_tc1_happy_path(c):
    pk = pipeline.run(EVENTS["E1"], get_provider("template"), c)
    assert pk["status"] == "pending_approval" and pk["validation"]["score"] == 100


# ---- TC2: names/dates - wrong date, wrong weekday and wrong event name are caught
def test_tc2_name_and_date_verification():
    ev = EVENTS["E1"]  # 16 Jan 2027 is a Saturday
    pkg = good(ev)
    pkg["caption"] = "Join the Git Bootcamp on 17 January 2027!"
    issues = " ".join(V.validate(ev, pkg)["issues"])
    assert "Event name" in issues and "Date correct" in issues
    pkg = good(ev); pkg["caption"] += " See you on Sunday!"
    assert "wrong weekday" in " ".join(V.validate(ev, pkg)["issues"])


# ---- TC3: accuracy - invented time, URL, prize, placeholder are flagged
def test_tc3_hallucination_detection():
    ev = EVENTS["E2"]
    pkg = good(ev)
    pkg["caption"] += " Starts 4 PM, win cash prizes! Register at https://rangmanch.fake/join [link]"
    r = V.validate(ev, pkg)
    d = " ".join(r["issues"])
    assert not r["passed"] and "unsupported time" in d and "invented URL" in d and "unsupported claim" in d and "placeholder" in d


# ---- TC4: input completeness - missing date / platform stops the workflow before any LLM call
def test_tc4_missing_input_blocks_generation(c):
    ev = dict(EVENTS["E1"], id="X1", date="", platform="")
    called = []
    pk = pipeline.run(ev, lambda *a, **k: called.append(1) or "{}", c)
    assert pk["status"] == "needs_info" and not called
    assert "Missing required input field: date" in pk["validation"]["issues"]


# ---- TC5: platform + tone - X over 280 chars, formal tone with emoji/slang, hashtags on email
def test_tc5_platform_and_tone_rules():
    ev = EVENTS["E4"]; pkg = good(ev)
    pkg["caption"] = "CodeSprint Hackathon 13 February 2027 " + "x" * 260
    assert "280" in " ".join(V.validate(ev, pkg)["issues"])
    ev = EVENTS["E3"]; pkg = good(ev); pkg["caption"] = "Campus Blood Donation Drive on 5 February 2027 is lit guys! 🔥🔥"
    assert "Tone matches request" in " ".join(V.validate(ev, pkg)["issues"])
    ev = EVENTS["E5"]; pkg = good(ev); pkg["hashtags"] = ["#a"]
    assert "should not use hashtags" in " ".join(V.validate(ev, pkg)["issues"])


# ---- workflow tests
def test_refine_loop_repairs_bad_draft(c):
    ev = EVENTS["E1"]; t = get_provider("template")
    def flaky(prompt, eid, stage):
        out = json.loads(t(prompt))
        if stage == "p1": out["caption"] += " Free lunch at 4 PM!"
        return json.dumps(out)
    pk = pipeline.run(ev, flaky, c)
    assert not pk["stages"]["p1"]["validation"]["passed"] and pk["status"] == "pending_approval"


def test_approval_gate_and_schedule(c):
    pipeline.run(EVENTS["E3"], get_provider("template"), c)
    with pytest.raises(ValueError): scheduler.schedule(c, "E3")            # cannot schedule before approval
    with pytest.raises(ValueError): scheduler.approve(c, "E3", "r", {"facts_verified": True})  # incomplete checklist
    scheduler.approve(c, "E3", "Dr. Reviewer", {k: True for k in scheduler.CHECKLIST})
    scheduler.schedule(c, "E3")
    slots = c.execute("SELECT * FROM schedule").fetchall()
    assert len(slots) == 3 and all(s["status"] == "scheduled" for s in slots)
    assert scheduler.publish_due(c, dt.datetime(2020, 1, 1, tzinfo=scheduler.IST)) == []   # nothing due in the past
    assert len(scheduler.publish_due(c, dt.datetime(2100, 1, 1, tzinfo=scheduler.IST), outbox="/tmp/outbox_test")) == 3
    assert store.get_package(c, "E3")["status"] == "published"


def test_rejection_stops_pipeline(c):
    pipeline.run(EVENTS["E2"], get_provider("template"), c)
    scheduler.approve(c, "E2", "r", {}, "tone off", "rejected")
    with pytest.raises(ValueError): scheduler.schedule(c, "E2")
