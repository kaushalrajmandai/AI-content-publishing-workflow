"""Flask UI:  python -m content_workflow.app   ->  http://127.0.0.1:5000"""
import json, os
from flask import Flask, render_template, request, redirect, url_for, flash
from . import store, pipeline, scheduler, validator
from .providers import get_provider, ROOT

app = Flask(__name__, static_folder="static")
app.secret_key = "club-workflow-dev"
PROVIDER = os.environ.get("PROVIDER", "template")


def db():
    return store.conn()


@app.get("/")
def index():
    c = db()
    return render_template("index.html", packages=store.list_packages(c), platforms=validator.PLATFORMS,
                           samples=json.loads((ROOT / "samples" / "events.json").read_text()), provider=PROVIDER)


@app.post("/generate")
def generate():
    f = request.form
    ev = {k: f.get(k, "").strip() for k in ["club", "name", "date", "time", "venue", "audience", "objective", "platform", "tone", "details", "registration_link"]}
    ev["id"] = f.get("id") or "W" + store.now()[-8:].replace(":", "")[:6]
    ev["tone"] = ev["tone"] or "friendly"
    c = db()
    pk = pipeline.run(ev, get_provider(f.get("provider") or PROVIDER), c)
    flash(f"{ev['id']}: {pk['status'].replace('_', ' ')}")
    return redirect(url_for("package", pid=ev["id"]))


@app.get("/package/<pid>")
def package(pid):
    c = db()
    pk = store.get_package(c, pid)
    appr = [dict(r) for r in c.execute("SELECT * FROM approvals WHERE package_id=? ORDER BY id", (pid,))]
    sched = [dict(r) for r in c.execute("SELECT * FROM schedule WHERE package_id=? ORDER BY publish_at", (pid,))]
    audit = [dict(r) for r in c.execute("SELECT * FROM audit WHERE package_id=? ORDER BY id", (pid,))]
    return render_template("package.html", pk=pk, approvals=appr, sched=sched, audit=audit, checklist=scheduler.CHECKLIST)


@app.post("/package/<pid>/review")
def review(pid):
    f = request.form
    decision = "rejected" if f.get("decision") == "reject" else "approved"
    try:
        scheduler.approve(db(), pid, f.get("reviewer", "").strip() or "anonymous",
                          {k: f.get(k) == "on" for k in scheduler.CHECKLIST}, f.get("comment", ""), decision)
        flash(f"Package {decision}")
    except ValueError as e:
        flash(str(e))
    return redirect(url_for("package", pid=pid))


@app.post("/package/<pid>/schedule")
def do_schedule(pid):
    try:
        scheduler.schedule(db(), pid); flash("Publishing slots created")
    except ValueError as e:
        flash(str(e))
    return redirect(url_for("package", pid=pid))


@app.post("/publish")
def publish():
    n = scheduler.publish_due(db())
    flash(f"{len(n)} due slot(s) published to outbox")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=False)
