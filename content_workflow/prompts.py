"""Prompt templates for the three workflow stages (+ a naive baseline for comparison).

Stage 1  GENERATE  : draft announcement, caption, creative description from event facts.
Stage 2  REFINE    : repair the draft using the automated validator's findings.
Stage 3  FORMAT    : adapt the refined content to the target platform's conventions.
BASELINE           : the "first attempt" prompt used only to show why the engineered prompts help.
"""
import json

SCHEMA = (
    '{"announcement": "...", "caption": "...", "hashtags": ["..."], '
    '"creative_description": "...", "cta": "...", "subject": "... (Email only, else empty string)"}'
)

PLATFORM_RULES = {
    "Instagram": "Caption 80-220 words max 2200 chars; friendly hook in first line; 2-4 emojis; 6-12 hashtags; line breaks for readability.",
    "LinkedIn": "Professional voice; 90-200 words; at most 1 emoji; 3-5 hashtags at the end; no slang.",
    "WhatsApp": "Short broadcast message under 120 words; *bold* for key details; max 3 emojis; no hashtags (return an empty list).",
    "X": "Caption must be 280 characters or fewer INCLUDING hashtags; 1-3 hashtags; at most 2 emojis.",
    "Email": "Provide a subject line under 70 characters; formal salutation and sign-off; announcement is the email body (80-180 words); no hashtags (empty list).",
}

FACT_LOCK = (
    "FACT LOCK: Use ONLY the facts in EVENT FACTS. Do not invent speakers, prizes, certificates, "
    "free food, sponsors, times, venues, prices, numbers, URLs or quotes. If a detail is empty, omit it "
    "(do not use placeholders like [link]). The date must match exactly."
)


def event_block(ev: dict) -> str:
    keys = ["club", "name", "date", "time", "venue", "audience", "objective", "platform", "tone", "details", "registration_link"]
    return "\n".join(f"- {k}: {ev.get(k) or '(not provided)'}" for k in keys)


BASELINE = (
    "Write a social media post for this college club event.\n"
    "Event: {name}\nDate: {date}\nFor: {audience}\nGoal: {objective}\nPlatform: {platform}"
)

GENERATE = """You are the social media and communications officer of a college club at ITM Skills University.
Create a content package for the event below.

EVENT FACTS
{event}

TASK
Write: (1) a formal ANNOUNCEMENT of 60-120 words, (2) a platform-ready CAPTION, (3) a CREATIVE DESCRIPTION
(a text brief for a poster designer: layout, colour mood, key text on poster, suggested imagery; use only
original or licensed imagery, no copyrighted characters, logos or celebrity photos), (4) a one-line CTA,
(5) hashtags.

RULES
- {fact_lock}
- Tone: {tone}. Audience: {audience}.
- State the event name and the date (write it like "16 January 2027") in both the announcement and the caption.
- Platform conventions: {platform_rules}

OUTPUT: return ONLY valid JSON, no markdown fences, matching exactly:
{schema}
"""

REFINE = """You are an editor reviewing a club content package before it goes to a faculty approver.

EVENT FACTS
{event}

CURRENT DRAFT (JSON)
{draft}

AUTOMATED VALIDATOR FINDINGS
{issues}

TASK
Fix every finding. Also check: names and date match EVENT FACTS exactly, tone is "{tone}", the CTA is clear,
no invented details (see FACT LOCK), no copyrighted material, and the text is concise.
{fact_lock}
If there are no findings, still tighten wording and remove filler, but change no facts.

OUTPUT: return ONLY the corrected package as valid JSON in this exact shape (no markdown fences):
{schema}
"""

FORMAT = """You are a platform formatting specialist.

Adapt the approved-content draft below for {platform}. Keep every fact unchanged.

EVENT FACTS
{event}

REFINED CONTENT (JSON)
{draft}

PLATFORM RULES for {platform}: {platform_rules}

Rewrite "caption" (and "announcement"/"subject" where the rules need it) to follow the rules exactly.
{fact_lock}

OUTPUT: return ONLY valid JSON, no markdown fences, in this exact shape:
{schema}
"""


def render(template: str, ev: dict, draft=None, issues=None) -> str:
    return template.format(
        event=event_block(ev),
        name=ev.get("name", ""), date=ev.get("date", ""), audience=ev.get("audience", ""),
        objective=ev.get("objective", ""), platform=ev.get("platform", ""), tone=ev.get("tone", "friendly"),
        platform_rules=PLATFORM_RULES.get(ev.get("platform", ""), "Follow normal conventions."),
        fact_lock=FACT_LOCK, schema=SCHEMA,
        draft=json.dumps(draft, indent=2, ensure_ascii=False) if draft is not None else "",
        issues="\n".join(f"- {i}" for i in issues) if issues else "- (none)",
    )
