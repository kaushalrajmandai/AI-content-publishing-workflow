"""SQLite persistence: packages, approval records, publishing schedule, audit log."""
import json, sqlite3, datetime as dt
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "runs" / "workflow.db"
SCHEMA = """
CREATE TABLE IF NOT EXISTS packages(
  id TEXT PRIMARY KEY, event TEXT, stages TEXT, final TEXT, validation TEXT,
  status TEXT, created_at TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS approvals(
  id INTEGER PRIMARY KEY AUTOINCREMENT, package_id TEXT, reviewer TEXT, decision TEXT,
  checklist TEXT, comment TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS schedule(
  id INTEGER PRIMARY KEY AUTOINCREMENT, package_id TEXT, slot TEXT, platform TEXT, publish_at TEXT,
  body TEXT, status TEXT, published_at TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, package_id TEXT, action TEXT, detail TEXT, ts TEXT);
"""
STATUSES = ["needs_info", "needs_revision", "pending_approval", "approved", "rejected", "scheduled", "published"]


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(timespec="seconds")


def conn(path=None):
    c = sqlite3.connect(path or DB, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def log(c, pid, action, detail=""):
    c.execute("INSERT INTO audit(package_id,action,detail,ts) VALUES(?,?,?,?)", (pid, action, detail, now()))


def save_package(c, ev, stages, final, validation, status):
    t = now()
    c.execute("INSERT OR REPLACE INTO packages VALUES(?,?,?,?,?,?,?,?)",
              (ev["id"], json.dumps(ev), json.dumps(stages), json.dumps(final), json.dumps(validation), status, t, t))
    log(c, ev["id"], "generated", f"status={status} score={validation.get('score')}")
    c.commit()


def get_package(c, pid):
    r = c.execute("SELECT * FROM packages WHERE id=?", (pid,)).fetchone()
    if not r: return None
    d = dict(r)
    for k in ("event", "stages", "final", "validation"):
        d[k] = json.loads(d[k]) if d[k] else None
    return d


def list_packages(c):
    return [get_package(c, r["id"]) for r in c.execute("SELECT id FROM packages ORDER BY id")]


def set_status(c, pid, status, detail=""):
    c.execute("UPDATE packages SET status=?, updated_at=? WHERE id=?", (status, now(), pid))
    log(c, pid, f"status->{status}", detail)
    c.commit()
