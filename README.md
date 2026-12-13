# AI-Based Automated Content Publishing Workflow (Case Study 58)

Club submits event facts -> Gemini generates announcement, caption, creative brief -> validator checks -> human approves -> schedule -> publish.

## Run locally
    pip install -r requirements.txt
    python -m pytest -q
    streamlit run streamlit_app.py          # paste your Gemini key in the sidebar, or choose "recorded"

## Deploy (Streamlit Community Cloud)
1. Push this folder to a GitHub repo. 2. share.streamlit.io -> New app -> pick repo, branch main, file `streamlit_app.py`.
3. Advanced settings -> Secrets: `GEMINI_API_KEY = "your-key"`. 4. Deploy.
Never commit your key. `.streamlit/secrets.toml` is git-ignored.

## Providers
gemini (GEMINI_API_KEY, GEMINI_MODEL) | anthropic | openai | recorded (saved outputs for 5 samples) | template (offline)

Also included: Flask UI (`python -m content_workflow.app`), CLI (`python -m content_workflow.cli demo`).
Note: storage in the hosted app is per-visitor and in-memory; publishing writes to an outbox, not real social platforms.
