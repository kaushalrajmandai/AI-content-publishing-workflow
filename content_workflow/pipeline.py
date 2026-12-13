"""Orchestrates GENERATE -> validate -> REFINE -> validate -> FORMAT -> validate (+ repair loop)."""
import json
from . import prompts as P, validator as V, store
from .providers import parse_json

MAX_REPAIRS = 2


def run(ev, complete, c):
    stages = {}
    pre = V.check_input(ev)
    if pre:
        v = {"checks": [{"name": "Input completeness", "passed": False, "detail": "; ".join(pre)}], "issues": pre, "score": 0, "passed": False}
        store.save_package(c, ev, stages, None, v, "needs_info")
        return store.get_package(c, ev["id"])

    def call(tpl, stage, draft=None, issues=None):
        raw = complete(P.render(tpl, ev, draft, issues), ev["id"], stage)
        pkg = parse_json(raw)
        stages[stage] = {"output": pkg, "validation": V.validate(ev, pkg)}
        return pkg

    try:
        draft = call(P.GENERATE, "p1")
        refined = call(P.REFINE, "p2", draft, stages["p1"]["validation"]["issues"])
        final = call(P.FORMAT, "p3", refined)
        for i in range(MAX_REPAIRS):
            if stages["p3"]["validation"]["passed"]: break
            final = _repair(ev, complete, final, stages, i)
    except Exception as e:  # provider/JSON error -> keep the trail, send to revision
        v = {"checks": [], "issues": [f"Pipeline error: {e}"], "score": 0, "passed": False}
        store.save_package(c, ev, stages, None, v, "needs_revision")
        return store.get_package(c, ev["id"])
    last = list(stages.values())[-1]
    v = last["validation"]
    store.save_package(c, ev, stages, last["output"], v, "pending_approval" if v["passed"] else "needs_revision")
    return store.get_package(c, ev["id"])


def _repair(ev, complete, draft, stages, i):
    key = f"p3_fix{i+1}"
    last_issues = list(stages.values())[-1]["validation"]["issues"]
    raw = complete(P.render(P.REFINE, ev, draft, last_issues), ev["id"], key)
    pkg = parse_json(raw)
    stages[key] = {"output": pkg, "validation": V.validate(ev, pkg)}
    return pkg
