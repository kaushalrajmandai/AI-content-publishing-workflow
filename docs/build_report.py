import json, html, base64, sqlite3, subprocess, re
from pathlib import Path
from content_workflow import store, prompts as P, validator as V, scheduler
from content_workflow.providers import parse_json
R = Path(__file__).resolve().parent.parent
e = html.escape
def b64(p): return "data:image/png;base64," + base64.b64encode(Path(p).read_bytes()).decode()
c = store.conn(); pk = {p["id"]: p for p in store.list_packages(c)}
ids = ["E1", "E2", "E3", "E4", "E5"]
base = (R/"samples/recorded/E1_baseline.txt").read_text()
bev = pk["E1"]["event"]; bpk = {"announcement": base, "caption": base, "hashtags": ["#GitAndGitHub"]*7, "creative_description": "", "cta": ""}
bval = V.validate(bev, bpk)
def pre(t): return f"<pre>{e(t)}</pre>"
def fig(name, cap, w=100): return f'<figure><img src="{b64(R/"docs/shots"/name)}" style="width:{w}%"><figcaption>{e(cap)}</figcaption></figure>'

tests = [("TC1", "Happy path", "Complete input produces a package passing all 10 checks (score 100%)", "test_tc1_happy_path"),
 ("TC2", "Names and dates", "Wrong event name, wrong date (17 Jan) and wrong weekday are detected", "test_tc2_name_and_date_verification"),
 ("TC3", "Accuracy / hallucination", "Invented time, URL, prize claim and [link] placeholder are flagged", "test_tc3_hallucination_detection"),
 ("TC4", "Missing input", "Blank date/platform stops the workflow before any AI call (status needs_info)", "test_tc4_missing_input_blocks_generation"),
 ("TC5", "Platform and tone", "X post over 280 chars, slang/emoji in a formal post, hashtags in email are rejected", "test_tc5_platform_and_tone_rules")]
res = Path(R/"runs/pytest_results.txt").read_text()
def status(n): return "PASS" if re.search(n + r".*PASSED", res) else "FAIL"

def pkg_html(i):
    p = pk[i]; ev, f = p["event"], p["final"]
    meta = f'{e(ev["club"])} · {ev["date"]} · {e(ev["time"])} · {e(ev["venue"])} · {ev["platform"]} · tone: {ev["tone"]}'
    return f'''<div class="pkg"><h4>Package {i}: {e(ev["name"])}</h4><p class="meta">{meta}<br>Audience: {e(ev["audience"])}<br>Objective: {e(ev["objective"])}</p>
{('<p><b>Subject:</b> '+e(f["subject"])+'</p>') if f.get("subject") else ""}<p class="lbl">Announcement</p>{pre(f["announcement"])}<p class="lbl">Caption</p>{pre(f["caption"])}
<p><b>Hashtags:</b> {e(" ".join(f["hashtags"])) or "none (platform convention)"}</p><p class="lbl">Creative description</p>{pre(f["creative_description"])}<p><b>CTA:</b> {e(f["cta"])}</p></div>'''

names = [k for k in [c_["name"] for c_ in pk["E1"]["validation"]["checks"]]]
ver_rows = ""
for i in ids:
    ch = {x["name"]: x["passed"] for x in pk[i]["validation"]["checks"]}
    ver_rows += f"<tr><td>{i}</td>" + "".join(f'<td class="{"ok" if ch[n] else "no"}">{"✔" if ch[n] else "✘"}</td>' for n in names) + f'<td>{pk[i]["validation"]["score"]}%</td></tr>'
short = ["Input", "Package", "Name", "Date", "Accuracy", "Tone", "Platform", "CTA", "Copyright", "Length"]
stage_rows = ""
for i in ids:
    s = pk[i]["stages"]; stage_rows += f'<tr><td>{i}</td>' + "".join(f'<td>{s[k]["validation"]["score"]}%</td>' for k in ["p1", "p2", "p3"]) + f'<td>{e("; ".join(s["p1"]["validation"]["issues"]) or "none")}</td></tr>'

db = sqlite3.connect(R/"runs/workflow.db"); db.row_factory = sqlite3.Row
appr = "".join(f'<tr><td>{r["package_id"]}</td><td>{r["reviewer"]}</td><td>{r["decision"]}</td><td>5/5 items ticked</td><td>{e(r["comment"])}</td><td>{r["ts"]}</td></tr>' for r in db.execute("select * from approvals order by id"))
sched = "".join(f'<tr><td>{r["package_id"]}</td><td>{r["slot"]}</td><td>{r["platform"]}</td><td>{r["publish_at"]}</td><td>{r["status"]}</td></tr>' for r in db.execute("select * from schedule order by package_id, publish_at"))

def tpl(t): return pre(t.replace("{fact_lock}", P.FACT_LOCK).split("OUTPUT:")[0].strip() + "\nOUTPUT: JSON only (schema fixed)")

html_doc = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@page{{size:Letter;margin:0.9in 1in}}
body{{font:10.5pt/1.5 Inter,Arial,sans-serif;color:#111}}h2{{font-size:14pt;margin:22px 0 8px}}h3{{font-size:11.5pt;margin:14px 0 4px}}h4{{font-size:11pt;margin:6px 0 2px}}
.cover{{text-align:center;page-break-after:always;padding-top:20px}}.cover img{{width:290px}}.cover .a{{font-size:16pt;font-weight:700;margin-top:90px}}.cover .b{{font-size:16pt;font-weight:700;margin-top:75px}}.cover .c{{margin-top:34px;font-size:11pt}}
.cover .t{{font-weight:700;font-size:12pt;margin-top:48px}}.cover .n{{font-weight:700;margin-top:40px;font-size:10pt}}.cover .r{{color:#555;margin-top:6px}}
.idx{{page-break-after:always}}.idx h2{{font-size:14pt}}ol li{{margin:4px 0}}
table{{border-collapse:collapse;width:100%;margin:8px 0;font-size:8.8pt}}th,td{{border:1px solid #999;padding:4px 6px;vertical-align:top;text-align:left}}th{{background:#f0e6ea}}
pre{{white-space:pre-wrap;font:8.3pt/1.4 ui-monospace,Menlo,monospace;background:#f5f2f3;padding:7px 9px;border-radius:4px;margin:3px 0}}
.ok{{color:#1b7f4b;text-align:center;font-weight:700}}.no{{color:#b3261e;text-align:center;font-weight:700}}.meta{{color:#555;font-size:9pt;margin:2px 0 6px}}.lbl{{font-weight:700;margin:6px 0 0;font-size:9.5pt}}
figure{{margin:10px 0;text-align:center;page-break-inside:avoid}}figcaption{{font-size:8.5pt;color:#555}}img{{border:1px solid #ccc}}.pkg{{margin:10px 0 16px;page-break-inside:auto}}
.flow{{display:flex;gap:5px;align-items:stretch;margin:8px 0}}.flow div{{flex:1;border:1px solid #A81B50;border-radius:4px;padding:5px;font-size:8.5pt;text-align:center}}.flow b{{display:block;color:#A81B50}}.arrow{{flex:0 0 12px!important;border:0!important;padding:0!important;align-self:center;color:#A81B50;font-weight:700}}
</style></head><body>
<div class="cover"><img src="{b64(R/'assets/logo_wide.png')}" style="border:0"><div class="a">School of Future Tech</div><div class="b">Case Study Report</div><div class="c">on</div>
<div class="t">Case Study 58: AI-Based Automated Content Publishing Workflow</div><div class="c">by</div><div class="n">Kaushal Dinesh Rajmandai</div><div class="r">150096725111</div></div>
<div class="idx"><h2>Index</h2><ol><li>Introduction to the Case Study.</li><li>Problem Statement / Case Background (Abstract).</li><li>Problem Statement / Case Study Design.</li><li>Methods &amp; Algorithms Technology Applied in the Problem Statement / Case Study.</li><li>Problem Statement / Case Study Implementation Details and Snapshots.</li><li>Problem Statement / Case Study Results and Conclusion.</li><li>References</li></ol></div>

<h2>1. Introduction to the Case Study</h2>
<p>College clubs publish announcements, captions and event updates every week. Writing each post, getting it approved and remembering to publish it on time is repetitive manual work, and mistakes such as a wrong date or an invented detail directly damage the club's credibility.</p>
<p>This case study builds an <b>AI-based automated content publishing workflow</b>. A club submits five facts (event name, date, audience, objective, platform). Large-language-model prompts generate an announcement, a caption and a creative description, an automated validator checks completeness and accuracy, a human approver signs off against a copyright and permissions checklist, and approved content is scheduled and published automatically. The study covers AI-powered content workflows, triggers/actions/automation, prompts for different content formats, and copyright and approval requirements.</p>

<h2>2. Problem Statement / Case Background (Abstract)</h2><h3>Background</h3>
<p>Manual content handling has three weaknesses: it is slow, quality depends on who writes the post, and there is no record of who approved what. Generative AI can draft quickly, but it can also invent times, prizes, speakers or links, and it can reproduce copyrighted material. A usable workflow therefore needs fact control, automatic checking and a human approval gate, not just a prompt.</p>
<h3>Abstract</h3>
<p>This report presents a working prototype in Python (Flask web app, CLI, SQLite). Three engineered prompts handle <i>generation</i>, <i>refinement</i> and <i>platform-specific formatting</i>. A rule-based validator runs 10 checks (input completeness, package completeness, event name, date and weekday, invented facts, tone, platform rules, call to action, copyright flags, length). The workflow was run on five event situations (Instagram, WhatsApp, LinkedIn, X and Email). All five final packages scored 100% on validation; in one case (E3) the validator caught a weak call to action in the first draft and the refine prompt fixed it. Five test cases confirm that errors are detected, and approval records and a publishing schedule are stored for audit.</p>

<h2>3. Problem Statement / Case Study Design</h2>
<p>The system is a pipeline with a human approval gate. Each automation follows a trigger, then action pattern.</p>
<div class="flow"><div><b>1 Input</b>name, date, audience, objective, platform</div><span class="arrow">→</span><div><b>2 Generate</b>Prompt P1</div><span class="arrow">→</span><div><b>3 Refine</b>Prompt P2 + validator findings</div><span class="arrow">→</span><div><b>4 Format</b>Prompt P3 for platform</div><span class="arrow">→</span><div><b>5 Validate</b>10 checks, repair loop</div></div>
<div class="flow"><div><b>6 Store</b>SQLite package + audit log</div><span class="arrow">→</span><div><b>7 Approve</b>human checklist (5 items)</div><span class="arrow">→</span><div><b>8 Schedule</b>T-7, T-2, day-of slots</div><span class="arrow">→</span><div><b>9 Publish</b>platform outbox + log</div></div>
<h3>Stages</h3><ol><li><b>Data acquisition:</b> the event form (or CLI JSON) with five required and six optional fields. Missing required fields stop the run before any AI call.</li>
<li><b>Content generation (P1):</b> announcement, caption, creative description, CTA and hashtags in a fixed JSON schema.</li>
<li><b>Refinement (P2):</b> the draft plus the validator's findings go back to the model to be fixed.</li>
<li><b>Platform formatting (P3):</b> length, hashtag and emoji rules of Instagram, LinkedIn, WhatsApp, X or Email are applied.</li>
<li><b>Validation:</b> up to two automatic repair rounds; anything still failing is marked <i>needs_revision</i>.</li>
<li><b>Approval:</b> status moves <i>pending_approval → approved/rejected</i>. Approval is refused unless all five checklist items are ticked.</li>
<li><b>Scheduling and publishing:</b> three slots per event (7 days before, 2 days before, morning of the event); a publisher job releases due slots.</li></ol>

<h2>4. Methods &amp; Algorithms Technology Applied in the Problem Statement / Case Study</h2>
<h3>Prompt engineering methods</h3><ul><li><b>Role and context:</b> the model is told it is the communications officer of a college club.</li><li><b>Fact lock:</b> only the supplied event facts may be used; no invented speakers, prizes, times, URLs or placeholders.</li><li><b>Structured output:</b> fixed JSON schema so output can be parsed and validated.</li><li><b>Prompt chaining:</b> generate, then refine with tool feedback, then format per platform.</li><li><b>Constraint prompting:</b> platform rules (word counts, hashtag counts, 280 characters on X) are inserted per platform.</li><li><b>Copyright-safe creative briefs:</b> original or licensed imagery only; no logos, characters or celebrity photos.</li></ul>
<h3>Automation concepts</h3><table><tr><th>Trigger</th><th>Actions</th></tr><tr><td>T1 event submitted</td><td>A1 run P1→P2→P3; A2 validate; A3 store package; A4 queue for approval</td></tr><tr><td>T2 reviewer approves</td><td>A5 write approval record (reviewer, checklist, time); A6 create three publish slots</td></tr><tr><td>T3 slot time reached</td><td>A7 write post to platform outbox; A8 mark published and audit-log it</td></tr></table>
<h3>Validation techniques</h3><p>Regular-expression date parsing in several formats with weekday check, a facts-only rule for times, numbers and URLs, claim-word detection (free, prize, certificate and so on), tone rules (emoji limits, slang words), platform limits, and copyright red-flag terms.</p>
<h3>Technology stack</h3><ul><li>Python 3, Flask (web UI), SQLite (storage), Requests (API calls), pytest (tests).</li><li>LLM providers behind one interface: Anthropic API, OpenAI-compatible API, recorded replay, and an offline template generator.</li><li>Playwright for screenshots and screen recording.</li></ul>
<h3>Copyright and approval requirements</h3><p>No copyrighted text, lyrics, logos, characters or celebrity images are used. Speaker photos, names and quotes need written consent (E5 explicitly omits the speaker photo). The approver must confirm licensed assets and permissions before anything is scheduled.</p>

<h2>5. Problem Statement / Case Study Implementation Details and Snapshots.</h2>
<h3>5.1 Project structure</h3>{pre("content_workflow/prompts.py     three prompts + baseline\ncontent_workflow/pipeline.py    generate -> refine -> format -> repair loop\ncontent_workflow/validator.py   10 automated checks\ncontent_workflow/providers.py   anthropic | openai | recorded | template\ncontent_workflow/store.py       SQLite: packages, approvals, schedule, audit\ncontent_workflow/scheduler.py   approval gate, slots, publisher\ncontent_workflow/app.py         Flask web UI      cli.py  command line\nsamples/events.json             5 sample events   tests/  pytest suite")}
<h3>5.2 The three prompts</h3><p><b>Prompt 1: Generate</b></p>{tpl(P.GENERATE)}<p><b>Prompt 2: Refine</b></p>{tpl(P.REFINE)}<p><b>Prompt 3: Platform format</b></p>{tpl(P.FORMAT)}
<h3>5.3 Output comparison (event E1, Instagram)</h3><p>A naive one-line prompt (baseline) was compared with the engineered chain. The same model was used for every run. The baseline output is below.</p>{pre(base)}
<table><tr><th>Prompt</th><th>Validator score</th><th>Observations</th></tr>
<tr><td>Baseline (one line)</td><td>{bval["score"]}%</td><td>{e("; ".join(bval["issues"]))}. It also tells readers to use "the link in our bio", an invented detail; omits time, venue and the 60-seat limit; no creative brief.</td></tr>
<tr><td>P1 Generate</td><td>{pk["E1"]["stages"]["p1"]["validation"]["score"]}%</td><td>Full package in the fixed schema; all facts present (time, venue, laptop, 60 seats); no invented details.</td></tr>
<tr><td>P2 Refine</td><td>{pk["E1"]["stages"]["p2"]["validation"]["score"]}%</td><td>Tighter wording, filler removed, facts unchanged.</td></tr>
<tr><td>P3 Format</td><td>{pk["E1"]["stages"]["p3"]["validation"]["score"]}%</td><td>Instagram layout: hook line, line breaks, 2 emojis, 8 hashtags.</td></tr></table>
<p><b>Effect of refinement (all events):</b> the first draft scored {", ".join(f"{i} {pk[i]['stages']['p1']['validation']['score']}%" for i in ids)}. For E3 the validator reported <i>"Clear call to action: no actionable call to action"</i>. The first CTA was <i>"{e(pk["E3"]["stages"]["p1"]["output"]["cta"])}"</i> and after P2 it became <i>"{e(pk["E3"]["final"]["cta"])}"</i>.</p>
<h3>5.4 Five sample event content packages</h3>{"".join(pkg_html(i) for i in ids)}
<h3>5.5 Snapshots of the prototype</h3>
{fig("01_form_filled.png","Figure 1: Event submission form with sample E1 loaded",85)}{fig("c2_validation.png","Figure 2: Automated validation checks on the generated E1 package",90)}
{fig("03_approval_blocked.png","Figure 3: Approval blocked when the checklist is incomplete",85)}{fig("c4_records.png","Figure 4: E1 after approval: approval record, three publishing slots and audit log",85)}
{fig("c6_stages.png","Figure 5: E3 stage comparison: first draft failed the CTA check, refine fixed it",90)}{fig("05_needs_info.png","Figure 6: Missing date blocks generation before any AI call (test TC4)",85)}{fig("07_dashboard.png","Figure 7: Dashboard with all packages and statuses",85)}

<h2>6. Problem Statement / Case Study Results and Conclusion.</h2>
<h3>6.1 Test cases and content verification</h3>
<table><tr><th>ID</th><th>Test</th><th>What is verified</th><th>Result</th></tr>{"".join(f"<tr><td>{a}</td><td>{b}</td><td>{d}</td><td class='{'ok' if status(n)=='PASS' else 'no'}'>{status(n)}</td></tr>" for a,b,d,n in tests)}</table>
<p>The suite also covers the refine loop repairing a deliberately flawed draft, the approval gate (cannot schedule before approval, incomplete checklist refused, rejection stops the flow) and publishing. Result: 8 of 8 tests pass.</p>
<p><b>Content verification of the five real packages</b> (names, dates, tone, accuracy and more):</p>
<table><tr><th>Event</th>{"".join(f"<th>{s}</th>" for s in short)}<th>Score</th></tr>{ver_rows}</table>
<table><tr><th>Event</th><th>P1</th><th>P2</th><th>P3</th><th>Issues found in first draft</th></tr>{stage_rows}</table>
<h3>6.2 Automation configuration and approval records</h3><p>Approval records stored by the workflow (reviewer name is a demo placeholder):</p>
<table><tr><th>Package</th><th>Reviewer</th><th>Decision</th><th>Checklist</th><th>Comment</th><th>Time (IST)</th></tr>{appr}</table>
<p>Publishing schedule created after approval (slots T-7 days 10:00, T-2 days 18:00, event day 08:00):</p>
<table><tr><th>Package</th><th>Slot</th><th>Platform</th><th>Publish at</th><th>Status</th></tr>{sched}</table>
<p>For the demonstration the publisher was run with time moved forward so that all 15 slots were released into <code>runs/outbox/&lt;platform&gt;/</code>; in real use it publishes only slots whose time has arrived.</p>
<h3>Findings</h3><ul><li>An engineered, fact-locked prompt chain produced complete, platform-correct packages; the naive baseline missed required details and invented a reference.</li><li>Automated validation caught a real weakness (E3 call to action) and a design problem in the validator itself (poster aspect ratios were first mistaken for invented numbers), which was fixed by checking numbers only in public-facing copy.</li><li>The approval checklist enforces copyright and consent decisions by a human; AI output is never published unreviewed.</li><li>Quality still depends on accurate input facts; the validator can only check text against the facts it is given.</li></ul>
<h3>Limitations</h3><ul><li>The five packages were generated by Claude Haiku in separate sessions and replayed through the workflow. The live Anthropic/OpenAI providers are implemented but were not exercised with an API key here.</li><li>Publishing writes to an outbox folder. Posting to Instagram, LinkedIn, X or WhatsApp needs each platform's API or a scheduler such as Buffer or Zapier.</li><li>The validator is rule-based, so unusual phrasing of invented facts can slip past it, which is why human approval remains mandatory.</li></ul>
<h3>Conclusion</h3><p>This case study delivers a complete workflow: prompts that generate, refine and format club content; automatic checks of names, dates, tone and accuracy; a human approval gate tied to copyright and consent; and stored approval and scheduling records. It reduces manual effort while keeping a person responsible for what is published, and it can be extended with real platform APIs and a larger set of validation rules.</p>

<h2>7. References</h2><ul><li>Python, Flask, SQLite and pytest official documentation.</li><li>Anthropic documentation: Messages API and prompt engineering overview (docs.claude.com).</li><li>OpenAI API documentation: chat completions.</li><li>Playwright for Python documentation.</li><li>India Copyright Act, 1957 (general reference on permissions for text, images and music).</li><li>Course material, AI Tools &amp; Prompt Engineering, ITM Skills University.</li></ul>
</body></html>'''
Path(R/"docs/report.html").write_text(html_doc)
