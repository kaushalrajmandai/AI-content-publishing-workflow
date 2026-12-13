# AI-Based Automated Content Publishing Workflow

**Case Study 58 · AI Tools & Prompt Engineering · ITM Skills University**

**Live app:** https://ai-content-publishing-workflowgit-5uiycfhk5vryuwi2vq2kag.streamlit.app

A college club enters five facts about an event (name, date, audience, objective, platform). The system uses Google Gemini to write an announcement, a caption and a creative description, checks the output automatically, asks a human to approve it, then schedules it for publishing.

## How it works

```
Event input → P1 Generate → P2 Refine → P3 Platform format → Validate (10 checks)
            → Store → Human approval (5-item checklist) → Schedule (T-7, T-2, day-of) → Publish + audit log
```

| Stage | What it does |
|---|---|
| **P1 Generate** | Writes announcement, caption, creative brief, CTA and hashtags in a fixed JSON format |
| **P2 Refine** | Fixes any problems the validator found in the draft |
| **P3 Format** | Applies the platform's rules (Instagram, LinkedIn, WhatsApp, X, Email) |
| **Validator** | Checks input, completeness, event name, dates and weekday, invented facts, tone, platform limits, call to action, copyright flags, length |
| **Approval** | A reviewer must tick all 5 checklist items (facts, names/dates, licensed assets, permissions, tone) before anything is scheduled |
| **Scheduler** | Creates 3 slots per event and writes due posts to an outbox folder |

A fact-lock rule tells the AI to use only the supplied facts, so it does not invent times, prizes, speakers or links.

## Use the live app

1. Open the live app link above.
2. In the sidebar, keep **AI provider** as `gemini` and **Model** as `gemini-2.5-flash`, and enter a Gemini API key if asked. You can also choose `recorded` to replay saved sample outputs without an API key.
3. In **1 · New event**, load a sample or fill in your own event, then click **Generate content package**.
4. In **2 · Packages, approval & schedule**, review the validation checks, tick the approval checklist, approve, and create the schedule.

## Run locally

```bash
pip install -r requirements.txt
python -m pytest -q                         # 8 tests
streamlit run streamlit_app.py              # web app
python -m content_workflow.cli demo --provider recorded   # command-line demo
```

For Gemini, set the key first:

```bash
export GEMINI_API_KEY="your-key"            # Windows PowerShell: $env:GEMINI_API_KEY="your-key"
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub.
2. Go to https://share.streamlit.io and create a new app from this repo, with main file `streamlit_app.py`.
3. In **Advanced settings → Secrets**, add: `GEMINI_API_KEY = "your-key"`
4. Deploy. Never commit your API key.

## Project structure

```
streamlit_app.py                 Streamlit web app
content_workflow/
  prompts.py                     Generate, Refine, Format prompts + baseline
  pipeline.py                    Prompt chain + automatic repair loop
  validator.py                   10 automated checks
  providers.py                   gemini | anthropic | openai | recorded | template
  store.py                       SQLite: packages, approvals, schedule, audit log
  scheduler.py                   Approval gate, schedule slots, publisher
  app.py, cli.py                 Flask UI and command line
samples/events.json              5 sample events
samples/recorded/                Saved model outputs for offline replay
tests/test_workflow.py           5 test cases + workflow tests
docs/                            Report and demo material
```

## Test cases

| ID | Test | Checks |
|---|---|---|
| TC1 | Happy path | Complete input passes all checks |
| TC2 | Names and dates | Wrong event name, date or weekday is caught |
| TC3 | Accuracy | Invented time, URL, prize or placeholder is flagged |
| TC4 | Missing input | Blank date or platform stops the run before any AI call |
| TC5 | Platform and tone | X over 280 characters, slang in a formal post, hashtags in an email are rejected |

## Limitations

- Publishing writes to an outbox folder. Posting to real platforms needs each platform's API or a scheduler such as Buffer or Zapier.
- Storage in the hosted app is per visitor and in memory, so it resets when the session ends.
- The validator is rule-based, so human approval stays mandatory.
- All event details in the samples are made-up sample data.

## Author

Kaushal Dinesh Rajmandai · B.Tech CSE · ITM Skills University, Navi Mumbai
GitHub: https://github.com/kaushalrajmandai
