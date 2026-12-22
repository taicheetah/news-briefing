"""Download all RSS feeds and return a de-duplicated list of recent articles."""

from __future__ import annotations

import calendar
import html
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import feedparser
import requests

from . import config

DEFAULT_UA = "Mozilla/5.0 (compatible; PersonalNewsBriefing/1.0)"
TAG_RE = re.compile(r"<[^>]+>")
IMG_RE = re.compile(r"""<img[^>]+src=["']([^"']+)""", re.I)
SPACE_RE = re.compile(r"\s+")
# Tracking pixels and icons that some feeds list as their "image".
NOT_PHOTO_RE = re.compile(r"pixel|tracking|spacer|1x1|logo|favicon", re.I)


@dataclass
class Article:
    id: int
    source: str
    title: str
    summary: str
    link: str
    published: datetime | None
    image: str = ""


def _clean(text: str) -> str:
    return SPACE_RE.sub(" ", html.unescape(TAG_RE.sub(" ", text or ""))).strip()


def _published(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        parsed = entry.get(key)
        if parsed:
            return datetime.fromtimestamp(calendar.timegm(parsed), tz=timezone.utc)
    return None


def _image(entry) -> str:
    """Best image URL for an entry from the formats feeds commonly use, or ''."""
    candidates: list[tuple[int, str]] = []  # (width, url)

    def add(url, width=0):
        if isinstance(url, str) and url.startswith(("http://", "https://")) and not NOT_PHOTO_RE.search(url):
            try:
                candidates.append((int(width or 0), url))
            except (TypeError, ValueError):
                candidates.append((0, url))

    for m in entry.get("media_thumbnail", []) or []:
        add(m.get("url"), m.get("width"))
    for m in entry.get("media_content", []) or []:
        if m.get("medium") == "image" or str(m.get("type", "")).startswith("image"):
            add(m.get("url"), m.get("width"))
    for link in entry.get("links", []) or []:
        if link.get("rel") == "enclosure" and str(link.get("type", "")).startswith("image"):
            add(link.get("href"))
    if not candidates:
        html_blobs = [entry.get("summary", "")] + [c.get("value", "") for c in entry.get("content", []) or []]
        for blob in html_blobs:
            for url in IMG_RE.findall(blob or ""):
                add(html.unescape(url))
    # Skip tiny icons, then take the widest known image (else the first).
    candidates = [c for c in candidates if c[0] == 0 or c[0] >= 120]
    if not candidates:
        return ""
    url = max(candidates, key=lambda c: c[0])[1] if any(c[0] for c in candidates) else candidates[0][1]
    # BBC feeds only list 240px thumbnails; the same path with 800 serves a usable size.
    return url.replace("/ace/standard/240/", "/ace/standard/800/")


def _fetch_one(source: dict) -> tuple[dict, list[dict], str | None]:
    """Returns (source, raw entries, error message)."""
    # A None header value makes requests drop its default User-Agent entirely.
    headers = {
        "Accept": "application/rss+xml, application/xml, text/xml, */*",
        "User-Agent": source.get("ua", DEFAULT_UA),
    }
    try:
        resp = requests.get(source["url"], headers=headers, timeout=20)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        if not parsed.entries:
            return source, [], "feed parsed but contained no entries"
        return source, list(parsed.entries), None
    except Exception as exc:  # one broken feed must never stop the briefing
        return source, [], f"{type(exc).__name__}: {exc}"


def fetch_articles() -> tuple[list[Article], list[str]]:
    """Fetch every configured feed. Returns (articles, warnings)."""
    now = datetime.now(timezone.utc)
    warnings: list[str] = []
    collected: list[Article] = []
    seen_titles: set[str] = set()

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_fetch_one, config.SOURCES))

    for source, entries, error in results:
        if error:
            warnings.append(f"{source['name']}: {error}")
            continue
        kept = 0
        suffix = source.get("strip_suffix", "")
        # Analysis outlets publish rarely, so they get a longer window.
        hours = config.ANALYSIS_ARTICLE_AGE_HOURS if source["kind"] == "analysis" else config.MAX_ARTICLE_AGE_HOURS
        cutoff = now - timedelta(hours=hours)
        for entry in entries:
            published = _published(entry)
            # Undated entries are kept; dated ones must be recent.
            if published and published < cutoff:
                continue
            title = _clean(entry.get("title", ""))
            if suffix and title.endswith(suffix):
                title = title[: -len(suffix)].rstrip()
            link = entry.get("link", "")
            if not title or not link:
                continue
            key = re.sub(r"\W+", "", title.lower())
            if key in seen_titles:
                continue
            seen_titles.add(key)
            summary = _clean(entry.get("summary", ""))
            if summary.lower().startswith(title.lower()[:40]):
                summary = ""  # Google News repeats the title as the summary
            collected.append(
                Article(
                    id=0,
                    source=source["name"],
                    title=title,
                    summary=summary[: config.MAX_SUMMARY_CHARS],
                    link=link,
                    published=published,
                    image=_image(entry),
                )
            )
            kept += 1
            if kept >= config.MAX_ARTICLES_PER_FEED:
                break
        if kept == 0:
            warnings.append(f"{source['name']}: no articles in the last {hours}h")

    for i, article in enumerate(collected, start=1):
        article.id = i
    return collected, warnings
