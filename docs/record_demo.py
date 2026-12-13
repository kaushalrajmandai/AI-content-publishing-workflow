"""Drives the web UI with Playwright: records a walkthrough video + takes report screenshots."""
import time
from playwright.sync_api import sync_playwright
B = "http://127.0.0.1:5000"; S = "docs/shots"
CAP = """(t)=>{let d=document.getElementById('cap');if(!d){d=document.createElement('div');d.id='cap';
d.style.cssText='position:fixed;left:0;right:0;bottom:0;background:rgba(168,27,80,.95);color:#fff;font:600 20px Inter,Arial;padding:14px 24px;z-index:9999';document.body.appendChild(d)}d.textContent=t}"""

def cap(p, t): p.evaluate(CAP, t); time.sleep(2.2)
def shot(p, name, full=True): p.evaluate("document.getElementById('cap')&&document.getElementById('cap').remove()"); p.screenshot(path=f"{S}/{name}.png", full_page=full)

with sync_playwright() as pw:
    br = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = br.new_context(viewport={"width": 1280, "height": 800}, record_video_dir="docs/video/raw", record_video_size={"width": 1280, "height": 800})
    p = ctx.new_page(); p.goto(B); time.sleep(1)
    cap(p, "Step 1: The club submits event details: name, date, audience, objective, platform")
    p.select_option("#sample", "0"); time.sleep(1); p.select_option("select[name=provider]", "recorded")
    p.evaluate("window.scrollTo(0,250)"); shot(p, "01_form_filled", full=False); cap(p, "Sample event E1 loaded (Instagram, enthusiastic tone)")
    p.click("button:has-text('Generate content package')"); p.wait_for_load_state(); time.sleep(1)
    cap(p, "Step 2: Prompts run: generate -> refine -> platform format. Output is auto-validated")
    shot(p, "02_package_e1"); p.evaluate("window.scrollTo(0,0)")
    p.evaluate("window.scrollTo(0,900)"); cap(p, "Validation checks: name, date, accuracy, tone, platform, CTA, copyright"); 
    p.evaluate("window.scrollTo(0,1500)"); cap(p, "Step 3: Human approval. Approving without the full checklist is blocked")
    p.fill("input[name=reviewer]", "Demo Reviewer"); p.click("button:has-text('Approve')"); time.sleep(1.5)
    shot(p, "03_approval_blocked", full=False)
    cap(p, "Blocked: checklist incomplete. Now the reviewer ticks every item")
    p.fill("input[name=reviewer]", "Demo Reviewer")
    for k in ["facts_verified", "names_dates_ok", "assets_licensed", "permissions_obtained", "tone_ok"]: p.check(f"input[name={k}]")
    p.fill("input[name=comment]", "Checked against club plan"); time.sleep(1)
    p.click("button:has-text('Approve')"); p.wait_for_load_state(); time.sleep(1)
    cap(p, "Approved. Approval record saved with reviewer, checklist and timestamp")
    p.click("button:has-text('Create publishing schedule')"); p.wait_for_load_state(); time.sleep(1)
    cap(p, "Step 4: Three publishing slots created: T-7 announcement, T-2 teaser, day-of reminder")
    shot(p, "04_scheduled_e1")
    # missing input test
    p.goto(B); p.fill("#f_name", "Poster Making Contest"); p.fill("#f_audience", "All students"); p.select_option("#f_platform", "Instagram")
    p.fill("#f_objective", "Invite students to join"); p.fill("#f_id", "X1")
    cap(p, "Test: submitting an event with no date")
    p.click("button:has-text('Generate content package')"); p.wait_for_load_state(); time.sleep(1)
    cap(p, "Blocked before any AI call: 'Missing required input field: date'")
    shot(p, "05_needs_info", full=False)
    # E3 shows refine fixing CTA
    p.goto(B); p.select_option("#sample", "2"); p.select_option("select[name=provider]", "recorded"); p.click("button:has-text('Generate content package')"); p.wait_for_load_state(); time.sleep(1)
    p.evaluate("document.querySelectorAll('h2').forEach(h=>{if(h.textContent.startsWith('Stage'))h.scrollIntoView()})")
    cap(p, "Stage comparison: draft failed the CTA check; the refine prompt fixed it")
    shot(p, "06_package_e3")
    p.goto(B); cap(p, "Dashboard: all packages with validation score and workflow status"); time.sleep(1)
    ctx.close(); br.close()
