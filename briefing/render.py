"""Build the static newspaper-style website from the saved daily JSON files."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from html import escape
from pathlib import Path

from . import config

SITE_NAME = "The Global Politics Briefing"
TAGLINE = f"World affairs, gathered from {len(config.SOURCES)} news sources"

REGION_ORDER = [
    "East Asia",
    "US",
    "Europe",
    "Middle East",
    "Africa",
    "South & Southeast Asia",
    "Latin America",
    "Global / other",
]

CSS = """
:root{
  --bg:#f6f1e7;--ink:#121212;--muted:#5d584d;--rule:#121212;--hair:#cfc8b8;--accent:#8c1c13;--panel:#efe8d9;
  --serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,serif;
  --sans:"Helvetica Neue",Helvetica,Arial,sans-serif;
}
@media(prefers-color-scheme:dark){:root{
  --bg:#15130f;--ink:#ece6d8;--muted:#a49d8c;--rule:#ece6d8;--hair:#3a362d;--accent:#e57b69;--panel:#1d1a14}}
*{box-sizing:border-box}
html{scroll-behavior:smooth;scroll-padding-top:56px}
body{margin:0;background:var(--bg);color:var(--ink);font:18px/1.55 var(--serif);-webkit-font-smoothing:antialiased}
a{color:inherit;overflow-wrap:anywhere}
.lead,.side,.card{min-width:0}
a:hover{color:var(--accent)}
.wrap{max-width:1120px;margin:0 auto;padding:0 20px}

/* Masthead */
.strip{display:flex;justify-content:space-between;gap:12px;font:12px/1 var(--sans);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);padding:12px 0;border-bottom:1px solid var(--hair)}
.masthead{text-align:center;padding:18px 0 14px;border-bottom:4px double var(--rule)}
.masthead h1{margin:0;font:700 clamp(1.9rem,6.2vw,3.6rem)/1.05 var(--serif);letter-spacing:-.01em}
.masthead h1 a{text-decoration:none;color:inherit}
.masthead p{margin:6px 0 0;font:italic 15px var(--serif);color:var(--muted)}
nav.sections{position:sticky;top:0;z-index:10;background:var(--bg);border-bottom:1px solid var(--rule);font:600 12px/1 var(--sans);letter-spacing:.09em;text-transform:uppercase}
nav.sections .wrap{display:flex;gap:22px;overflow-x:auto;white-space:nowrap;padding-top:14px;padding-bottom:14px;scrollbar-width:none}
nav.sections .wrap::-webkit-scrollbar{display:none}
nav.sections a{text-decoration:none;color:var(--ink)}
nav.sections a:hover{color:var(--accent)}
nav.sections .spacer{flex:1}

/* Front page */
.front{display:grid;grid-template-columns:minmax(0,2.1fr) minmax(0,1fr);gap:0;margin-top:24px}
.lead{padding-right:28px;border-right:1px solid var(--hair)}
.side{padding-left:28px}
.kicker{font:700 11.5px/1.2 var(--sans);letter-spacing:.11em;text-transform:uppercase;color:var(--accent);margin:0 0 6px}
.kicker .dev{background:var(--accent);color:var(--bg);padding:2px 6px;margin-left:8px;letter-spacing:.08em}
.lead h2{margin:0 0 14px;font:700 clamp(1.8rem,4.2vw,2.8rem)/1.12 var(--serif);letter-spacing:-.01em}
figure{margin:0 0 12px}
figure img{display:block;width:100%;aspect-ratio:16/9;object-fit:cover;background:var(--panel)}
figcaption{font:11px/1.3 var(--sans);color:var(--muted);margin-top:5px;letter-spacing:.03em}
.lead .summary{font-size:1.14rem}
.note{font:italic 15.5px/1.5 var(--serif);color:var(--muted);margin:10px 0 0;padding-left:12px;border-left:2px solid var(--hair)}
.note b{font:700 10.5px var(--sans);font-style:normal;letter-spacing:.1em;text-transform:uppercase;color:var(--ink)}
ul.srcs{list-style:none;margin:12px 0 0;padding:0;font:13px/1.55 var(--sans)}
ul.srcs li{margin:3px 0}
ul.srcs .by{color:var(--muted);text-transform:uppercase;font-size:10.5px;letter-spacing:.07em;margin-left:6px}
.earlier{font:13px/1.5 var(--sans);color:var(--muted);margin-top:10px;padding-top:8px;border-top:1px dotted var(--hair)}
.earlier b{color:var(--ink);letter-spacing:.06em;font-size:10.5px;text-transform:uppercase}

/* Sidebar */
.box{margin:0 0 26px}
.box h4{margin:0 0 10px;padding-bottom:6px;border-bottom:2px solid var(--rule);font:700 12px/1 var(--sans);letter-spacing:.12em;text-transform:uppercase}
.brief{font-size:1.02rem;line-height:1.55}
.brief::first-letter{font:700 3.1rem/.8 var(--serif);float:left;padding:4px 8px 0 0;color:var(--accent)}
.box ol,.box ul{margin:0;padding:0;list-style:none}
.box li{padding:9px 0;border-bottom:1px solid var(--hair);font-size:1rem;line-height:1.35}
.box li:last-child{border-bottom:0}
.box li small{display:block;font:12px/1.4 var(--sans);color:var(--muted);margin-top:3px}
.box li a{text-decoration:none;font-weight:700}
.box li a:hover{text-decoration:underline}

/* Sections */
.section{margin-top:38px}
.section>h3{display:flex;align-items:center;gap:14px;margin:0 0 18px;font:700 13px/1 var(--sans);letter-spacing:.14em;text-transform:uppercase}
.section>h3::after{content:"";flex:1;border-top:1px solid var(--rule)}
.section>h3::before{content:"";width:10px;height:10px;background:var(--accent)}
.grid{display:grid;gap:30px 0}
.grid.c1{grid-template-columns:minmax(0,1fr)}
.grid.c1>.card{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:0 28px;align-items:start}
.grid.c1>.card>figure{grid-row:1/span 6}
.grid.c1>.card:not(:has(figure)){display:block}
.grid.c2{grid-template-columns:repeat(2,minmax(0,1fr))}
.grid.c3{grid-template-columns:repeat(3,minmax(0,1fr))}
.card{padding:0 24px;border-left:1px solid var(--hair)}
.grid.c1>.card,.grid.c2>.card:nth-child(2n+1),.grid.c3>.card:nth-child(3n+1){border-left:0;padding-left:0}
.grid.c2>.card:nth-child(2n),.grid.c3>.card:nth-child(3n){padding-right:0}
.card h3{margin:0 0 8px;font:700 1.3rem/1.2 var(--serif)}
.card .summary{font-size:1rem;line-height:1.5}

.page-title{margin:30px 0 6px;font:700 13px var(--sans);letter-spacing:.14em;text-transform:uppercase}
.archive{list-style:none;margin:0;padding:0}
.archive li{padding:12px 0;border-bottom:1px solid var(--hair)}
.archive a.d{font:700 14px var(--sans);letter-spacing:.04em;text-decoration:none;margin-right:10px}
.warn{font:12px/1.5 var(--sans);color:var(--muted);margin-top:40px;padding-top:12px;border-top:1px solid var(--hair)}
footer{font:12px/1.6 var(--sans);color:var(--muted);margin:44px 0 40px;padding-top:14px;border-top:4px double var(--rule);text-align:center}

@media(max-width:900px){
  .front{grid-template-columns:1fr}
  .lead{padding-right:0;border-right:0}
  .side{padding-left:0;margin-top:26px;padding-top:20px;border-top:1px solid var(--rule)}
  .grid.c1,.grid.c2,.grid.c3{grid-template-columns:1fr;gap:26px}
  .grid.c1>.card{display:block}
  .card,.grid>.card:nth-child(n){padding:0 0 22px;border-left:0;border-bottom:1px solid var(--hair)}
}
"""


EXT = 'target="_blank" rel="noopener noreferrer"'  # every outside link opens in a new tab


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def _page(title: str, body: str, nav_links: str, strip_right: str = "") -> str:
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<meta name="referrer" content="no-referrer">
<title>{escape(title)}</title><style>{CSS}</style></head>
<body>
<div class="wrap">
  <div class="strip"><span>{escape(strip_right)}</span><span>Morning edition</span></div>
  <header class="masthead"><h1><a href="index.html">{escape(SITE_NAME)}</a></h1><p>{escape(TAGLINE)}</p></header>
</div>
<nav class="sections"><div class="wrap">{nav_links}</div></nav>
<div class="wrap">
{body}
</div>
</body></html>"""


def _figure(story: dict) -> str:
    img = story.get("image")
    if not img:
        return ""
    # Link to the article the photo came from. Older saved days only recorded the outlet's
    # name, so fall back to that outlet's link in the story, then to the first source.
    link = img.get("link")
    if not link:
        match = next((x for x in story["sources"] if x["source"] == img["credit"]), None)
        link = (match or story["sources"][0])["link"] if story["sources"] else ""
    # If the publisher's image server refuses us (or the link rots), drop the figure instead of showing a broken icon.
    pic = (
        f'<img src="{escape(img["url"], quote=True)}" alt="" loading="lazy" referrerpolicy="no-referrer" '
        f'onerror="this.closest(\'figure\').remove()">'
    )
    if link:
        pic = f'<a href="{escape(link, quote=True)}" {EXT}>{pic}</a>'
    return f'<figure>{pic}<figcaption>Photo: {escape(img["credit"])}</figcaption></figure>'


def _kicker(story: dict, n_days: int, region: str = "") -> str:
    dev = f'<span class="dev">DEVELOPING &middot; DAY {n_days}</span>' if n_days > 1 else ""
    label = f"{escape(region)} &middot; {escape(story['theme'])}" if region else escape(story["theme"])
    return f'<p class="kicker">{label}{dev}</p>'


def _sources(story: dict) -> str:
    items = "".join(
        f'<li><a href="{escape(s["link"], quote=True)}" {EXT}>{escape(s["title"])}</a>'
        f'<span class="by">{escape(s["source"])}</span></li>'
        for s in story["sources"]
    )
    return f'<ul class="srcs">{items}</ul>'


def _note(story: dict) -> str:
    if not story.get("coverage_note"):
        return ""
    return f'<p class="note"><b>How outlets framed it</b><br>{escape(story["coverage_note"])}</p>'


def _earlier_html(earlier: list[tuple[str, str]], date_exists: set[str]) -> str:
    if not earlier:
        return ""
    links = " &middot; ".join(
        (f'<a href="{d}.html">{d}</a>' if d in date_exists else d) + f" &ndash; {escape(h)}" for d, h in earlier
    )
    return f'<div class="earlier"><b>Earlier</b> {links}</div>'


def _story_history(days: list[dict]) -> dict[str, list[tuple[str, str]]]:
    """Map story key -> [(date, headline), ...] across all saved days, oldest first."""
    history: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for day in days:
        for story in day["stories"]:
            history[story["key"]].append((day["date"], story["headline"]))
    return history


def _earlier(history: dict, key: str, today: str) -> list[tuple[str, str]]:
    return [(d, h) for d, h in history.get(key, []) if d < today]


def _render_lead(story: dict, earlier: list, date_exists: set[str]) -> str:
    return (
        f'<div class="lead" id="{_slug(story["key"])}">'
        f'{_kicker(story, len(earlier) + 1, story["region"])}'
        f'<h2>{escape(story["headline"])}</h2>{_figure(story)}'
        f'<div class="summary">{escape(story["summary"])}</div>'
        f'{_note(story)}{_sources(story)}{_earlier_html(earlier, date_exists)}</div>'
    )


def _render_card(story: dict, earlier: list, date_exists: set[str]) -> str:
    return (
        f'<article class="card" id="{_slug(story["key"])}">{_figure(story)}{_kicker(story, len(earlier) + 1)}'
        f'<h3>{escape(story["headline"])}</h3><div class="summary">{escape(story["summary"])}</div>'
        f'{_note(story)}{_sources(story)}{_earlier_html(earlier, date_exists)}</article>'
    )


def _render_sidebar(day: dict, developing: list[tuple[dict, int]]) -> str:
    out = ['<aside class="side">']
    out.append(f'<div class="box"><h4>The day in brief</h4><div class="brief">{escape(day["overview"])}</div></div>')
    if developing:
        items = "".join(
            f'<li><a href="#{_slug(s["key"])}">{escape(s["headline"])}</a><small>Day {n} of coverage</small></li>'
            for s, n in developing
        )
        out.append(f'<div class="box"><h4>Developing stories</h4><ul>{items}</ul></div>')
    if day.get("reading_list"):
        items = "".join(
            f'<li><a href="{escape(r["link"], quote=True)}" {EXT}>{escape(r["title"])}</a>'
            f'<small>{escape(r["source"])} &mdash; {escape(r["why"])}</small></li>'
            for r in day["reading_list"]
        )
        out.append(f'<div class="box"><h4>Worth reading in full</h4><ul>{items}</ul></div>')
    out.append("</aside>")
    return "".join(out)


def _render_day(day: dict, history: dict, date_exists: set[str]) -> tuple[str, str]:
    """Returns (body html, nav links html)."""
    today = day["date"]
    stories = day["stories"]
    lead, rest = stories[0], stories[1:]

    developing = [
        (s, len(_earlier(history, s["key"], today)) + 1) for s in stories if _earlier(history, s["key"], today)
    ]

    body = [
        f'<section class="front">{_render_lead(lead, _earlier(history, lead["key"], today), date_exists)}'
        f'{_render_sidebar(day, developing)}</section>'
    ]

    by_region: dict[str, list[dict]] = defaultdict(list)
    for story in rest:
        by_region[story["region"]].append(story)
    regions = [r for r in REGION_ORDER + sorted(set(by_region) - set(REGION_ORDER)) if r in by_region]
    nav = []
    for region in regions:
        nav.append(f'<a href="#{_slug(region)}">{escape(region)}</a>')
        stories_here = by_region[region]
        cards = "".join(_render_card(s, _earlier(history, s["key"], today), date_exists) for s in stories_here)
        cols = min(len(stories_here), 3)
        body.append(
            f'<section class="section" id="{_slug(region)}"><h3>{escape(region)}</h3>'
            f'<div class="grid c{cols}">{cards}</div></section>'
        )

    if day.get("warnings"):
        items = "".join(f"<li>{escape(w)}</li>" for w in day["warnings"])
        body.append(f'<div class="warn">Feed issues today:<ul>{items}</ul></div>')
    body.append(
        "<footer>Summaries are written by an AI from headlines and short feed snippets, not full articles. "
        "Photos belong to the outlets credited and are loaded from their servers. Check the linked sources before relying on details."
        "</footer>"
    )
    nav.append('<span class="spacer"></span><a href="archive.html">Archive</a>')
    return "".join(body), "".join(nav)


def build_site(data_dir: Path, site_dir: Path) -> list[Path]:
    """Render every saved day plus the index and archive pages."""
    site_dir.mkdir(parents=True, exist_ok=True)
    days = [json.loads(p.read_text()) for p in sorted(data_dir.glob("????-??-??.json"))]
    if not days:
        raise RuntimeError(f"No briefings found in {data_dir}")
    history = _story_history(days)
    date_exists = {d["date"] for d in days}
    written = []

    def write(name: str, html_: str) -> None:
        path = site_dir / name
        path.write_text(html_)
        written.append(path)

    for day in days:
        body, nav = _render_day(day, history, date_exists)
        page = _page(f"{SITE_NAME} - {day['date']}", body, nav, day["date_long"])
        write(f"{day['date']}.html", page)
        if day is days[-1]:
            write("index.html", page)

    rows = []
    for day in reversed(days):
        top = "; ".join(escape(s["headline"]) for s in day["stories"][:3])
        rows.append(f'<li><a class="d" href="{day["date"]}.html">{escape(day["date_long"])}</a>{top}</li>')
    body = f'<h2 class="page-title">Archive</h2><ul class="archive">{"".join(rows)}</ul>'
    write("archive.html", _page(f"{SITE_NAME} - Archive", body, '<a href="index.html">Today</a>', "All editions"))
    return written
