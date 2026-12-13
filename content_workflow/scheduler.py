"""Approval gate + publication scheduling + (simulated) publisher.

Automation triggers/actions
  T1 new event submitted        -> A1 run generate/refine/format, A2 validate, A3 store, A4 queue for approval
  T2 reviewer approves          -> A5 write approval record, A6 create 3 publish slots
  T3 slot time reached (cron)   -> A7 publish to platform outbox, A8 mark published + audit log
"""
import json, datetime as dt
from pathlib import Path
from . import store

CHECKLIST = {
    "facts_verified": "Event name, date, time and venue verified against the club's plan",
    "names_dates_ok": "Names of people/organisations and all dates checked in the text",
    "assets_licensed": "Images/fonts/music are original, licensed or have written permission",
    "permissions_obtained": "Speaker/participant consent obtained for photos, names and quotes",
    "tone_ok": "Tone suits the audience and the university's communication guidelines",
}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
OUTBOX = Path(__file__).resolve().parent.parent / "runs" / "outbox"


def approve(c, pid, reviewer, checklist: dict, comment="", decision="approved"):
    pkg = store.get_package(c, pid)
    if not pkg: raise KeyError(pid)
    if pkg["status"] != "pending_approval":
        raise ValueError(f"package is '{pkg['status']}', only pending_approval packages can be reviewed")
    if decision == "approved":
        missing = [k for k in CHECKLIST if not checklist.get(k)]
        if missing: raise ValueError("approval blocked, checklist incomplete: " + ", ".join(missing))
    c.execute("INSERT INTO approvals(package_id,reviewer,decision,checklist,comment,ts) VALUES(?,?,?,?,?,?)",
              (pid, reviewer, decision, json.dumps(checklist), comment, store.now()))
    store.set_status(c, pid, "approved" if decision == "approved" else "rejected", f"by {reviewer}")


def build_slots(ev, final, now=None):
    now = now or dt.datetime.now(IST)
    d = dt.date.fromisoformat(ev["date"])
    def at(day, h): return dt.datetime(day.year, day.month, day.day, h, 0, tzinfo=IST)
    plan = [("announcement", at(d - dt.timedelta(days=7), 10), final["announcement"]),
            ("teaser", at(d - dt.timedelta(days=2), 18), final["caption"]),
            ("day_of_reminder", at(d, 8), final["caption"])]
    slots = []
    for name, t, body in plan:
        if t < now:  # never schedule in the past: send ASAP (next hour)
            t = (now + dt.timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        slots.append((name, t, body))
    return slots


def schedule(c, pid, now=None):
    pkg = store.get_package(c, pid)
    if pkg["status"] != "approved":
        raise ValueError(f"cannot schedule: status is '{pkg['status']}' (needs approved)")
    ev, final = pkg["event"], pkg["final"]
    tags = " ".join(final.get("hashtags", []))
    for name, t, body in build_slots(ev, final, now):
        text = (f"Subject: {final['subject']}\n\n" if final.get("subject") and name == "announcement" else "") + body + (f"\n\n{tags}" if tags and ev["platform"] != "X" else "")
        c.execute("INSERT INTO schedule(package_id,slot,platform,publish_at,body,status) VALUES(?,?,?,?,?,'scheduled')",
                  (pid, name, ev["platform"], t.isoformat(timespec="minutes"), text))
    store.set_status(c, pid, "scheduled", "3 slots created")


def publish_due(c, now=None, outbox=None):
    now = now or dt.datetime.now(IST)
    out = Path(outbox or OUTBOX)
    done = []
    for r in c.execute("SELECT * FROM schedule WHERE status='scheduled'").fetchall():
        if dt.datetime.fromisoformat(r["publish_at"]) <= now:
            f = out / r["platform"].lower() / f"{r['package_id']}_{r['slot']}.txt"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(r["body"])  # real deployments call the platform API / Buffer / Zapier webhook here
            c.execute("UPDATE schedule SET status='published', published_at=? WHERE id=?", (store.now(), r["id"]))
            store.log(c, r["package_id"], "published", f"{r['slot']} -> {f.name}")
            done.append(r["id"])
    for (pid,) in c.execute("SELECT DISTINCT package_id FROM schedule").fetchall():
        if not c.execute("SELECT 1 FROM schedule WHERE package_id=? AND status!='published'", (pid,)).fetchone():
            if store.get_package(c, pid)["status"] == "scheduled":
                store.set_status(c, pid, "published", "all slots published")
    c.commit()
    return done
