"""LLM providers. All expose  complete(prompt, event_id, stage) -> str.

gemini    : needs GEMINI_API_KEY (model via GEMINI_MODEL, default gemini-flash-latest)
anthropic : needs ANTHROPIC_API_KEY (model via ANTHROPIC_MODEL)
openai    : needs OPENAI_API_KEY  (model via OPENAI_MODEL, endpoint via OPENAI_BASE_URL; works with any
            OpenAI-compatible server incl. Gemini/Groq/Ollama)
recorded  : replays real model outputs saved in samples/recorded/<event>_<stage>.json (offline demo)
template  : deterministic offline generator, zero dependencies (fallback / unit tests)
"""
import json, os, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_json(text: str) -> dict:
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.I)
    s, e = t.find("{"), t.rfind("}")
    if s == -1 or e == -1:
        raise ValueError("model did not return JSON")
    d = json.loads(t[s:e + 1])
    d.setdefault("subject", "")
    d["hashtags"] = [h if str(h).startswith("#") else "#" + str(h) for h in d.get("hashtags", [])]
    return d


def anthropic_provider():
    import requests
    key = os.environ["ANTHROPIC_API_KEY"]
    model = os.environ.get("ANTHROPIC_MODEL", "claude-haiku-5-5")

    def complete(prompt, event_id=None, stage=None):
        r = requests.post("https://api.anthropic.com/v1/messages",
                          headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
                          json={"model": model, "max_tokens": 1500, "temperature": 0.4,
                                "messages": [{"role": "user", "content": prompt}]}, timeout=90)
        r.raise_for_status()
        return r.json()["content"][0]["text"]
    return complete


def gemini_provider(api_key=None, model=None):
    import requests
    key = api_key or os.environ["GEMINI_API_KEY"]
    model = model or os.environ.get("GEMINI_MODEL", "gemini-flash-latest")

    def complete(prompt, event_id=None, stage=None):
        r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                          headers={"x-goog-api-key": key, "Content-Type": "application/json"},
                          json={"contents": [{"parts": [{"text": prompt}]}],
                                "generationConfig": {"temperature": 0.4, "responseMimeType": "application/json"}}, timeout=90)
        if r.status_code != 200:
            raise RuntimeError(f"Gemini API error {r.status_code}: {r.text[:300]}")
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]
    return complete


def openai_provider():
    import requests
    key = os.environ["OPENAI_API_KEY"]
    model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    base = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1")

    def complete(prompt, event_id=None, stage=None):
        r = requests.post(f"{base}/chat/completions", headers={"Authorization": f"Bearer {key}"},
                          json={"model": model, "temperature": 0.4,
                                "messages": [{"role": "user", "content": prompt}]}, timeout=90)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    return complete


def recorded_provider(directory=None):
    d = Path(directory or ROOT / "samples" / "recorded")

    def complete(prompt, event_id=None, stage=None):
        f = d / f"{event_id}_{stage}.json"
        if not f.exists():
            raise FileNotFoundError(f"no recorded output for {event_id}/{stage}")
        return f.read_text()
    return complete


def template_provider():
    """Offline generator: facts-only, tone-aware. Parses the event back out of the prompt's EVENT FACTS block."""
    def complete(prompt, event_id=None, stage=None):
        ev = {m.group(1): m.group(2).strip() for m in re.finditer(r"^- (\w+): (.*)$", prompt, re.M)}
        ev = {k: ("" if v == "(not provided)" else v) for k, v in ev.items()}
        return json.dumps(_template(ev))
    return complete


def _fmt_date(iso):
    import datetime
    d = datetime.date.fromisoformat(iso)
    return f"{d.day} {d.strftime('%B %Y')}"


def _template(ev):
    name, when = ev["name"], _fmt_date(ev["date"])
    at = " at " + ev["time"] if ev.get("time") else ""
    where = " in " + ev["venue"] if ev.get("venue") else ""
    tone, plat = ev.get("tone", "friendly"), ev["platform"]
    ann = (f"The {ev.get('club', 'club')} is pleased to announce {name}, to be held on {when}{at}{where}. "
           f"This event is meant for {ev['audience']}. Our objective: {ev['objective'].rstrip('.')}. "
           f"{ev.get('details', '')} We look forward to your participation.").strip()
    emo = {"formal": "", "professional": "", "friendly": " 🙂", "enthusiastic": " 🚀", "energetic": " ⚡"}.get(tone, "")
    cap = f"{name} is coming on {when}{at}{where}!{emo}"
    tags = "#" + re.sub(r"\W", "", name.title()), "#ITMSkillsUniversity", "#FutureTech"
    tags = list(tags) + ["#CampusLife", "#ClubEvents", "#Students"]
    subject = ""
    if plat == "X": cap, tags = cap[:200], tags[:2]
    if plat in ("WhatsApp", "Email"): tags = []
    if plat == "Email": subject = f"Invitation: {name} on {when}"[:70]
    if plat == "LinkedIn": tags = tags[:4]
    return {"announcement": ann, "caption": cap, "hashtags": tags,
            "creative_description": f"Poster in the university's crimson and white palette with the title '{name}' in large bold type, "
                                    f"the date '{when}' beneath it, and an original abstract illustration related to the theme. Use only original or licensed artwork.",
            "cta": "Register now to confirm your participation.", "subject": subject}


def get_provider(name, **kw):
    if name == "gemini":
        return gemini_provider(**kw)
    return {"anthropic": anthropic_provider, "openai": openai_provider,
            "recorded": recorded_provider, "template": template_provider}[name]()
