"""Rule-based output validation: completeness, names, dates, tone, accuracy (no invented facts),
platform limits and copyright red flags. Pure Python, deterministic, unit-tested."""
import re
from datetime import date

REQUIRED_INPUT = ["name", "date", "audience", "objective", "platform"]
PLATFORMS = ["Instagram", "LinkedIn", "WhatsApp", "X", "Email"]
SECTIONS = ["announcement", "caption", "creative_description", "cta"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
MON_ABBR = {m[:3]: i + 1 for i, m in enumerate(MONTHS)}
MON_ABBR["sept"] = 9
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⬆⏰⏳✅❌]")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.I)
TIME_RE = re.compile(r"\b\d{1,2}(?::\d{2})?\s?(?:am|pm|a\.m\.|p\.m\.)|\b\d{1,2}:\d{2}\b", re.I)
_MON = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DM_RE = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?{_MON}\b(?:,?\s+(\d{{4}}))?", re.I)
MD_RE = re.compile(rf"\b{_MON}\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?:,?\s+(\d{{4}}))?", re.I)
NUM_DATE_RE = re.compile(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b|\b(\d{4})-(\d{2})-(\d{2})\b")

CASUAL = ["lit", "epic", "guys", "gonna", "wanna", "dope", "yolo", "bro", "lol", "omg"]
CLAIM_WORDS = ["free", "prize", "prizes", "certificate", "certificates", "cash", "sponsor", "sponsored",
               "chief guest", "refreshments", "lunch", "snacks", "swag", "goodies", "guaranteed", "internship",
               "trophy", "trophies", "gift", "voucher", "t-shirt"]
COPYRIGHT_FLAGS = ["©", "all rights reserved", "lyrics", "marvel", "disney", "avengers", "harry potter",
                   "netflix", "spotify", "bollywood song", "photo credit", "getty", "shutterstock"]
TONE_EMOJI_MAX = {"formal": 0, "professional": 1, "friendly": 3, "enthusiastic": 5, "energetic": 3}


def _parse_dates(text: str):
    """Return list of (month, day, year|None, raw) found in text."""
    out = []
    for m in DM_RE.finditer(text):
        out.append((MON_ABBR[m.group(2).lower()[:4] if m.group(2).lower().startswith("sept") else m.group(2).lower()[:3]], int(m.group(1)), m.group(3), m.group(0)))
    for m in MD_RE.finditer(text):
        out.append((MON_ABBR[m.group(1).lower()[:4] if m.group(1).lower().startswith("sept") else m.group(1).lower()[:3]], int(m.group(2)), m.group(3), m.group(0)))
    for m in NUM_DATE_RE.finditer(text):
        if m.group(1):
            out.append((int(m.group(2)), int(m.group(1)), m.group(3), m.group(0)))  # dd/mm/yyyy
        else:
            out.append((int(m.group(5)), int(m.group(6)), m.group(4), m.group(0)))
    return out


def _allowed_dates(ev: dict):
    """Dates that may appear in output: the event date, plus any date written inside objective/details
    (e.g. 'rescheduled from 6 February')."""
    ok = set()
    try:
        y, mo, d = map(int, ev["date"].split("-"))
        ok.add((mo, d))
    except Exception:
        pass
    for src in (ev.get("objective", ""), ev.get("details", "")):
        for mo, d, _y, _raw in _parse_dates(src):
            ok.add((mo, d))
    return ok


def check_input(ev: dict):
    issues = []
    for k in REQUIRED_INPUT:
        if not str(ev.get(k, "")).strip():
            issues.append(f"Missing required input field: {k}")
    if ev.get("platform") and ev["platform"] not in PLATFORMS:
        issues.append(f"Unsupported platform '{ev['platform']}' (use one of {', '.join(PLATFORMS)})")
    if ev.get("date"):
        try:
            y, mo, d = map(int, ev["date"].split("-"))
            date(y, mo, d)
        except Exception:
            issues.append("Date must be a real calendar date in YYYY-MM-DD format")
    return issues


def _all_text(pkg: dict) -> str:
    parts = [str(pkg.get(k, "")) for k in ["subject", "announcement", "caption", "creative_description", "cta"]]
    parts += [str(h) for h in pkg.get("hashtags", [])]
    return "\n".join(parts)


def validate(ev: dict, pkg: dict):
    """Return {'checks': [{name, passed, detail}], 'issues': [...], 'score': 0-100, 'passed': bool}."""
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "passed": bool(ok), "detail": detail})

    inp = check_input(ev)
    add("Input completeness", not inp, "; ".join(inp) or "all five required fields supplied")
    if inp:
        return _finish(checks)

    platform, tone = ev["platform"], (ev.get("tone") or "friendly").lower()
    missing = [s for s in SECTIONS if not str(pkg.get(s, "")).strip()]
    add("Package completeness", not missing, ("missing: " + ", ".join(missing)) if missing else "announcement, caption, creative description, CTA present")

    ann, cap = str(pkg.get("announcement", "")), str(pkg.get("caption", ""))
    name_l = ev["name"].lower()
    in_ann, in_cap = name_l in ann.lower(), (name_l in cap.lower() or platform == "Email")
    add("Event name correct", in_ann and in_cap, "" if in_ann and in_cap else f"'{ev['name']}' must appear in announcement and caption")

    text = _all_text(pkg)
    y, mo, d = map(int, ev["date"].split("-"))
    allowed = _allowed_dates(ev)
    found = _parse_dates(text)
    bad_dates = [raw for (m_, d_, y_, raw) in found if (m_, d_) not in allowed or (y_ and int(y_) != y)]
    has_date = any((m_, d_) == (mo, d) for (m_, d_, _y, _r) in found)
    wd_true = WEEKDAYS[date(y, mo, d).weekday()]
    bad_wd = [w for w in WEEKDAYS if re.search(rf"\b{w}\b", text.lower()) and w != wd_true]
    add("Date correct", has_date and not bad_dates and not bad_wd,
        "; ".join(filter(None, [
            "" if has_date else "event date not stated",
            ("wrong/unsupported date(s): " + ", ".join(bad_dates)) if bad_dates else "",
            ("wrong weekday: " + ", ".join(bad_wd) + f" (actual {wd_true})") if bad_wd else ""])) or f"{d} {MONTHS[mo-1].title()} {y} ({wd_true.title()}) verified")

    facts = " ".join(str(v) for v in ev.values()).lower()
    bad_times = [t for t in TIME_RE.findall(text) if re.sub(r"[\s.]", "", t.lower()) not in re.sub(r"[\s.]", "", facts)]
    bad_urls = [u for u in URL_RE.findall(text) if u.lower().rstrip(".,)") not in facts]
    ph = re.findall(r"\[[^\]]{1,40}\]|\{[^}]{1,40}\}", text)
    claims = [w for w in CLAIM_WORDS if re.search(rf"\b{re.escape(w)}\b", text.lower()) and not re.search(rf"\b{re.escape(w)}\b", facts)]
    inp_nums = set(re.findall(r"\d+", facts))
    copy_text = "\n".join(str(pkg.get(k, "")) for k in ["subject", "announcement", "caption", "cta"])  # design briefs may cite poster ratios, pt sizes
    body_nums = re.findall(r"(?<![A-Za-z0-9_])\d+(?![A-Za-z_])", re.sub(r"#\w+", "", URL_RE.sub("", copy_text)))
    allowed_nums = inp_nums | {str(y), str(d), str(mo)} | {str(d).zfill(2)}
    bad_nums = sorted({n for n in body_nums if n not in allowed_nums and n.lstrip("0") not in allowed_nums and not DM_RE.search(n)})
    acc = []
    if bad_times: acc.append("unsupported time(s): " + ", ".join(bad_times))
    if bad_urls: acc.append("invented URL(s): " + ", ".join(bad_urls))
    if ph: acc.append("unfilled placeholder(s): " + ", ".join(ph))
    if claims: acc.append("unsupported claim(s): " + ", ".join(claims))
    if bad_nums: acc.append("numbers not in event facts: " + ", ".join(bad_nums))
    add("Accuracy (no invented facts)", not acc, "; ".join(acc) or "times, URLs, numbers and claims all traceable to event facts")

    low = text.lower()
    emoji_n = len(EMOJI_RE.findall(cap + ann))
    casual = [w for w in CASUAL if re.search(rf"\b{w}\b", low)]
    tone_issue = []
    if emoji_n > TONE_EMOJI_MAX.get(tone, 3): tone_issue.append(f"{emoji_n} emoji(s) too many for '{tone}' tone")
    if tone in ("formal", "professional") and casual: tone_issue.append("casual words: " + ", ".join(casual))
    if tone in ("enthusiastic", "energetic", "friendly") and "!" not in cap and emoji_n == 0 and platform != "Email":
        tone_issue.append(f"'{tone}' tone expected exclamation or emoji energy")
    add("Tone matches request", not tone_issue, "; ".join(tone_issue) or f"'{tone}' tone consistent")

    tags = pkg.get("hashtags", []) or []
    plat = []
    full_cap = cap + (" " + " ".join(tags) if platform == "X" and tags else "")
    if platform == "X" and len(full_cap) > 280: plat.append(f"X post is {len(full_cap)} chars (>280)")
    if platform == "Instagram":
        if not 5 <= len(tags) <= 15: plat.append(f"Instagram needs 5-15 hashtags, found {len(tags)}")
        if len(cap) > 2200: plat.append("caption over 2200 chars")
    if platform == "LinkedIn" and not 1 <= len(tags) <= 6: plat.append(f"LinkedIn needs 1-6 hashtags, found {len(tags)}")
    if platform in ("WhatsApp", "Email") and tags: plat.append(f"{platform} should not use hashtags")
    if platform == "WhatsApp" and len((cap).split()) > 130: plat.append("WhatsApp message over 130 words")
    if platform == "Email":
        sub = str(pkg.get("subject", "")).strip()
        if not sub or len(sub) > 70: plat.append("Email needs a subject of 1-70 characters")
    if any(not str(h).startswith("#") for h in tags): plat.append("hashtags must start with #")
    add("Platform formatting", not plat, "; ".join(plat) or f"{platform} conventions met")

    cta = str(pkg.get("cta", ""))
    cta_ok = bool(re.search(r"\b(register|sign up|join|rsvp|reply|submit|send|donate|apply|audition|confirm|come|attend|save|book|enrol|enroll|contact|walk)\b", (cta + " " + cap).lower()))
    add("Clear call to action", cta_ok and len(cta.split()) <= 30, "" if cta_ok else "no actionable call to action")

    cr = [w for w in COPYRIGHT_FLAGS if w in low]
    quotes = re.findall(r"[\"“][^\"”]{25,}[\"”]\s*[-—–]\s*\w+", text)
    add("Copyright & permissions", not cr and not quotes,
        ("flags: " + ", ".join(cr + ["attributed quotation"] * bool(quotes))) if (cr or quotes) else "no copyrighted names, lyrics or attributed quotes")

    wc = len(ann.split())
    add("Announcement length", 30 <= wc <= 200, f"{wc} words")
    return _finish(checks)


def _finish(checks):
    issues = [f"{c['name']}: {c['detail']}" for c in checks if not c["passed"]]
    passed = sum(c["passed"] for c in checks)
    return {"checks": checks, "issues": issues, "score": round(100 * passed / len(checks)), "passed": not issues}
