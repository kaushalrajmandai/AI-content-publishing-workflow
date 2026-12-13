"""Command line:  python -m content_workflow.cli <command>
  run      --event E1|all --provider recorded|template|anthropic|openai
  review   --id E1 --reviewer NAME [--reject]        (approves with a full checklist; use the web UI for per-item review)
  schedule --id E1|all
  publish  [--force]                                 (publish every due slot; --force treats all slots as due)
  status
  demo                                               (run everything end to end for the 5 sample events)
"""
import argparse, json, datetime as dt
from pathlib import Path
from . import store, pipeline, scheduler
from .providers import get_provider, ROOT

EVENTS = ROOT / "samples" / "events.json"


def load_events():
    return json.loads(EVENTS.read_text())


def main(argv=None):
    ap = argparse.ArgumentParser(prog="content_workflow")
    sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run"); r.add_argument("--event", default="all"); r.add_argument("--provider", default="recorded")
    a = sp.add_parser("review"); a.add_argument("--id", required=True); a.add_argument("--reviewer", required=True); a.add_argument("--reject", action="store_true"); a.add_argument("--comment", default="")
    s = sp.add_parser("schedule"); s.add_argument("--id", default="all")
    p = sp.add_parser("publish"); p.add_argument("--force", action="store_true")
    sp.add_parser("status")
    d = sp.add_parser("demo"); d.add_argument("--provider", default="recorded")
    args = ap.parse_args(argv)
    c = store.conn()

    if args.cmd == "run":
        complete = get_provider(args.provider)
        for ev in load_events():
            if args.event in ("all", ev["id"]):
                pk = pipeline.run(ev, complete, c)
                print(f"{ev['id']}  {pk['status']:<17} score={pk['validation']['score']}  {ev['name']}")
                for i in pk["validation"]["issues"]: print("     -", i)
    elif args.cmd == "review":
        chk = {k: not args.reject for k in scheduler.CHECKLIST}
        scheduler.approve(c, args.id, args.reviewer, chk, args.comment, "rejected" if args.reject else "approved")
        print(args.id, "->", store.get_package(c, args.id)["status"])
    elif args.cmd == "schedule":
        for pk in store.list_packages(c):
            if args.id in ("all", pk["id"]) and pk["status"] == "approved":
                scheduler.schedule(c, pk["id"]); print(pk["id"], "scheduled")
    elif args.cmd == "publish":
        now = dt.datetime(2100, 1, 1, tzinfo=scheduler.IST) if args.force else None
        print("published slots:", scheduler.publish_due(c, now))
    elif args.cmd == "status":
        for pk in store.list_packages(c):
            print(f"{pk['id']}  {pk['status']:<17} {pk['event']['name']}")
    elif args.cmd == "demo":
        complete = get_provider(args.provider)
        for ev in load_events():
            pk = pipeline.run(ev, complete, c)
            print(f"[generate] {ev['id']} {pk['status']} score={pk['validation']['score']}")
            if pk["status"] == "pending_approval":
                scheduler.approve(c, ev["id"], "Demo Reviewer (faculty coordinator)", {k: True for k in scheduler.CHECKLIST}, "Checked against club plan")
                scheduler.schedule(c, ev["id"])
                print(f"[approve+schedule] {ev['id']}")
        print("[publish due slots]", scheduler.publish_due(c))


if __name__ == "__main__":
    main()
