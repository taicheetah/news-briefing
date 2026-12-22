"""Entry point: fetch -> summarize -> save -> render.

Usage:
    python -m briefing.main                 # build today's briefing and the site
    python -m briefing.main --render-only   # rebuild the site from saved data (no API call)
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config
from .fetch import fetch_articles
from .render import build_site
from .timing import log
from .summarize import load_history, summarize, validate

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SITE_DIR = ROOT / "site"


def build_today() -> None:
    now = datetime.now(ZoneInfo(config.TIMEZONE))
    today = now.date()
    DATA_DIR.mkdir(exist_ok=True)

    log("Fetching feeds...")
    articles, warnings = fetch_articles()
    for w in warnings:
        log(f"  warning: {w}")
    if len(articles) < 30:
        # Almost certainly a network or feed outage; do not publish a thin briefing.
        sys.exit(f"Only {len(articles)} articles fetched - aborting so yesterday's page stays up.")
    log(f"  {len(articles)} articles from {len({a.source for a in articles})} sources")

    log(f"Summarizing with {config.MODEL}...")
    briefing, usage = summarize(articles, load_history(DATA_DIR, today), today)
    log("Summary received")
    briefing = validate(briefing, articles)
    if len(briefing.stories) < 3:
        sys.exit(f"Model produced only {len(briefing.stories)} usable stories - aborting.")

    by_id = {a.id: a for a in articles}

    def ref(a):
        return {"source": a.source, "title": a.title, "link": a.link}

    def refs(ids):
        """One link per outlet (first = best, as ranked by the model), at most 6."""
        seen, out = set(), []
        for i in ids:
            a = by_id[i]
            if a.source not in seen:
                seen.add(a.source)
                out.append(ref(a))
        return out[:6]

    def lead_image(ids):
        """First image among the cited articles (best source first), with its credit."""
        for i in ids:
            if by_id[i].image:
                return {"url": by_id[i].image, "credit": by_id[i].source, "link": by_id[i].link}
        return None

    record = {
        "date": today.isoformat(),
        "date_long": f"{now:%A}, {now.day} {now:%B %Y}",
        "generated_at": now.isoformat(timespec="seconds"),
        "overview": briefing.overview,
        "stories": [
            {
                "key": s.key,
                "headline": s.headline,
                "region": s.region,
                "theme": s.theme,
                "summary": s.summary,
                "coverage_note": s.coverage_note,
                "image": lead_image(s.article_ids),
                "sources": refs(s.article_ids),
            }
            for s in briefing.stories
        ],
        "reading_list": [{**ref(by_id[r.article_id]), "why": r.why} for r in briefing.reading_list],
        "warnings": warnings,
        "usage": usage,
    }
    out = DATA_DIR / f"{today.isoformat()}.json"
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n")
    log(f"Saved {out.name} ({len(record['stories'])} stories, usage: {usage})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true", help="rebuild the site from data/ without fetching or calling the API")
    args = parser.parse_args()

    if not args.render_only:
        build_today()
    pages = build_site(DATA_DIR, SITE_DIR)
    log(f"Wrote {len(pages)} pages to {SITE_DIR.name}/. Done.")


if __name__ == "__main__":
    main()
