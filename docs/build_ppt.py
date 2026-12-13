from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
C = RGBColor(0xA8, 0x1B, 0x50); W = RGBColor(255, 255, 255); K = RGBColor(0x22, 0x22, 0x22); G = RGBColor(0xF3, 0xE6, 0xEB)
prs = Presentation(); prs.slide_width = Inches(10); prs.slide_height = Inches(5.625)
blank = prs.slide_layouts[6]

def rect(s, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    r = s.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h)); r.fill.solid(); r.fill.fore_color.rgb = fill
    if line: r.line.color.rgb = line; r.line.width = Pt(1.25)
    else: r.line.fill.background()
    r.shadow.inherit = False; return r
def text(s, x, y, w, h, t, size=14, bold=False, color=K, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for i, line in enumerate(t if isinstance(t, list) else [t]):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.alignment = align
        r = p.add_run(); r.text = line; r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color; r.font.name = "Arial"; p.space_after = Pt(4)
    return tb
def bullets(s, x, y, w, h, items, size=13):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)); tf = tb.text_frame; tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); p.space_after = Pt(7)
        r = p.add_run(); r.text = "•  " + it; r.font.size = Pt(size); r.font.name = "Arial"; r.font.color.rgb = K
def head(s, t):
    text(s, 0.5, 0.3, 9, 0.6, t, 26, True, C); s.shapes.add_picture("assets/seal.png", Inches(9.05), Inches(4.95), Inches(0.5))
def red(s, title, sub=None):
    rect(s, 0, 0, 10, 5.625, C); lg = rect(s, 3.1, 0.85, 3.8, 1.2, W)
    s.shapes.add_picture("assets/logo_wide.png", Inches(3.1), Inches(0.85), Inches(3.8), Inches(1.2))
    text(s, 0.5, 2.5, 9, 1.0, title, 28 if len(title)<30 else 25, True, W, PP_ALIGN.CENTER)
    if sub: text(s, 0.5, 3.75, 9, 0.5, sub, 13, True, W, PP_ALIGN.CENTER)

s = prs.slides.add_slide(blank); red(s, "AI-Based Automated Content Publishing Workflow", "By Kaushal Dinesh Rajmandai  |  Roll No. 150096725111  |  Case Study 58")
s = prs.slides.add_slide(blank); head(s, "Index")
text(s, 0.7, 1.2, 8, 2.5, ["1.  Problem Statement", "2.  Your solution", "3.  Working (Method/Mind map)", "4.  Conclusion."], 20)

s = prs.slides.add_slide(blank); head(s, "1. Problem Statement")
text(s, 0.5, 1.1, 9, 0.9, "A college club must regularly publish announcements, captions and event updates. Creating content, getting approval and organising schedules by hand is slow and error-prone.", 15)
for i, (h, d) in enumerate([("Slow", "Every post is written, checked and scheduled manually"), ("Risky", "AI drafts can invent times, prizes, links or use copyrighted material"), ("Untracked", "No record of who approved what, or when it was published")]):
    x = 0.5 + i * 3.1; rect(s, x, 2.3, 2.9, 1.9, G); text(s, x + 0.15, 2.4, 2.6, 0.4, h, 17, True, C); text(s, x + 0.15, 2.9, 2.6, 1.3, d, 13)
text(s, 0.5, 4.45, 9, 0.6, "Goal: an AI workflow that generates content, checks its completeness and prepares approved content for publication.", 13, True, C)

s = prs.slides.add_slide(blank); head(s, "2. Your Solution")
bullets(s, 0.5, 1.1, 5.2, 3.8, ["Input: event name, date, audience, objective, platform", "3 engineered prompts: Generate, Refine, Platform-format", "Fact-lock rule: AI may only use the supplied facts", "10 automatic checks: names, dates, tone, invented facts, platform limits, CTA, copyright", "Human approval checklist (5 items) before scheduling", "Auto schedule: 7 days, 2 days and day-of; publish and log"], 13)
rect(s, 6.0, 1.1, 3.5, 3.7, G); text(s, 6.15, 1.2, 3.2, 0.4, "Prototype", 16, True, C)
bullets(s, 6.15, 1.7, 3.25, 3.0, ["Python + Flask web app and CLI", "SQLite: packages, approvals, schedule, audit log", "Works with Anthropic / OpenAI APIs", "pytest: 8 tests, 8 pass"], 12)

s = prs.slides.add_slide(blank); head(s, "3. Working (Method / Mind map)")
steps = [("Event input", "5 facts"), ("P1 Generate", "announcement, caption, creative brief"), ("P2 Refine", "fix validator findings"), ("P3 Format", "Instagram / LinkedIn / WhatsApp / X / Email"), ("Validate", "10 checks, repair loop")]
for i, (a, b) in enumerate(steps):
    x = 0.4 + i * 1.88; r = rect(s, x, 1.2, 1.7, 1.25, W, C, MSO_SHAPE.ROUNDED_RECTANGLE); text(s, x + 0.05, 1.25, 1.6, 0.4, a, 12, True, C, PP_ALIGN.CENTER); text(s, x + 0.05, 1.7, 1.6, 0.8, b, 10, False, K, PP_ALIGN.CENTER)
    if i < 4: text(s, x + 1.68, 1.55, 0.25, 0.4, "›", 20, True, C)
steps2 = [("Store", "SQLite + audit"), ("Human approval", "5-point checklist"), ("Schedule", "T-7, T-2, day-of"), ("Publish", "platform outbox + log")]
for i, (a, b) in enumerate(steps2):
    x = 0.4 + i * 2.35; rect(s, x, 3.0, 2.15, 1.1, C, None, MSO_SHAPE.ROUNDED_RECTANGLE); text(s, x + 0.05, 3.1, 2.05, 0.4, a, 13, True, W, PP_ALIGN.CENTER); text(s, x + 0.05, 3.55, 2.05, 0.5, b, 11, False, W, PP_ALIGN.CENTER)
    if i < 3: text(s, x + 2.13, 3.35, 0.25, 0.4, "›", 20, True, C)
text(s, 0.5, 4.35, 9, 0.7, "Triggers and actions: event submitted → generate + validate → approve → create slots → time reached → publish. Rejected or failing content never reaches the schedule.", 12, False, K)

s = prs.slides.add_slide(blank); head(s, "4. Conclusion")
bullets(s, 0.5, 1.1, 5.1, 3.8, ["5 events tested (Instagram, WhatsApp, LinkedIn, X, Email): all final packages scored 100%", "Validator caught a weak call to action in E3; refine prompt fixed it", "Baseline one-line prompt scored 80% and invented \"link in our bio\"", "5 test cases confirm wrong dates, invented facts, missing input and platform limits are caught", "Approval and schedule records stored for audit", "Limitation: publishing is simulated to an outbox; platform APIs are the next step"], 12.5)
rect(s, 5.9, 1.1, 3.6, 3.6, G)
for i, (n, l) in enumerate([("100%", "validation score, 5 of 5 final packages"), ("8 / 8", "tests passing"), ("15", "publish slots scheduled and released")]):
    text(s, 6.05, 1.25 + i * 1.12, 3.3, 0.6, n, 28, True, C); text(s, 6.05, 1.8 + i * 1.12, 3.3, 0.5, l, 11)

s = prs.slides.add_slide(blank); red(s, "Thank You")
prs.save("docs/Case_Study_58_PPT.pptx")
