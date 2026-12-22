# Daily Global Politics Briefing

Fetches 22 RSS feeds each morning, has Gemini pick/cluster/summarize the day's
stories, and publishes a static site (today + archive + developing-story tracking).

## Run locally
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    export GEMINI_API_KEY=...           # free key: https://aistudio.google.com/apikey
    .venv/bin/python -m briefing.main   # builds data/<date>.json and site/
    open site/index.html
    .venv/bin/python -m briefing.main --render-only   # rebuild pages, no API call

## Configure
Everything adjustable is in `briefing/config.py`: sources, time zone, model, article limits.

## Deploy (GitHub Pages)
1. Create a GitHub repo and push this folder (the repo must be public for free Pages).
2. Settings > Secrets and variables > Actions: add `GEMINI_API_KEY`.
3. Settings > Pages: set Source to "GitHub Actions".
4. Actions tab > "Daily briefing" > Run workflow once to test. After that it runs daily.
