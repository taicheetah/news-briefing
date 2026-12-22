"""Ask Gemini to pick, cluster and summarize the day's stories."""

from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path
from typing import Literal

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, Field

from . import config
from .timing import log
from .fetch import Article

Region = Literal[
    "East Asia",
    "US",
    "Europe",
    "Middle East",
    "Africa",
    "South & Southeast Asia",
    "Latin America",
    "Global / other",
]
Theme = Literal[
    "Conflict & security",
    "Elections & government",
    "Diplomacy & summits",
    "Trade & sanctions",
    "Other politics",
]


class Story(BaseModel):
    key: str = Field(description="Stable lowercase-hyphen slug for the underlying ongoing story, e.g. 'ukraine-peace-talks'. Reuse a key from the recent history when this is the same ongoing story.")
    headline: str = Field(description="Plain, factual headline you write yourself, under 100 characters.")
    region: Region
    theme: Theme
    summary: str = Field(description="3-5 sentences: what happened, why it matters, what to watch next.")
    coverage_note: str = Field(description="One or two sentences on how outlets differ in framing or emphasis, only if visible in the supplied text. Empty string otherwise.")
    article_ids: list[int] = Field(description="IDs of the supplied articles this story is based on, best sources first.")


class ReadingItem(BaseModel):
    article_id: int
    why: str = Field(description="One sentence on why it is worth reading in full.")


class Briefing(BaseModel):
    overview: str = Field(description="3-5 sentence overview of the day in global politics.")
    stories: list[Story] = Field(description="8-12 stories, most important first.")
    reading_list: list[ReadingItem] = Field(description="3-5 in-depth or analysis pieces worth reading in full.")


SYSTEM_PROMPT = """\
You write a personal daily briefing on global politics for a single reader.
You are given a numbered list of articles collected from RSS feeds (headline plus a short snippet) and a list of stories from recent days.

Choose the 8-12 most significant stories of the last day, in two tiers:
- Priority regions: the US (domestic politics and foreign policy), Europe (including Russia and Ukraine), East Asia and the Middle East. About two thirds of the stories (about 8 of 12) must come from these four, and each of them should get at least one story whenever it has real news that day.
- Other regions: Africa, South & Southeast Asia, Latin America, and global stories (the UN, multilateral bodies, cross-regional events). Use at most about a third of the stories (up to 4) for these, and only for major events. Never fill these slots with minor stories just to reach a count.
If you write fewer than 12 stories, keep the same two-thirds proportion.
Across all stories, also keep a mix of themes: conflict and security, elections and government, diplomacy and summits, and trade and sanctions. Do not force a region or theme that has no real news that day. Skip sport, entertainment, lifestyle, ordinary crime and purely corporate news unless it has a clear political or geopolitical dimension.

Rules:
- region is where the main political action or decision happens. A US government decision or US domestic politics belongs under 'US' even when another country reacts to it.
- US-Asia stories: use 'East Asia' when the story is mainly about China, Taiwan, Japan or the Koreas (their policies, military moves, markets, reactions or the Taiwan Strait), even when the US is involved. Use 'US' when the main action is a US government decision or US domestic politics.
- You only see headlines and short snippets, never full articles. Write only what the supplied text supports. Do not add facts from memory about today's events, and say so in the summary ("reports indicate", "details are limited") when the text is thin. Background that explains why something matters is fine if you are confident of it.
- Merge articles about the same event into one story, and cite every article you used in article_ids. Prefer stories covered by several outlets, and cite sources from different countries when available.
- Write neutrally. Attribute contested claims to the source or party making them.
- coverage_note: mention a difference in framing or emphasis only when it is visible in the supplied text; never speculate about outlet bias.
- Developing stories: if a story continues one from the recent history, reuse that story's exact key. Otherwise make a new key.
- reading_list: pick 3-5 articles, mostly from sources marked "analysis", that are worth reading in full. Do not repeat the same article in two places if you can avoid it.
- Article IDs must be copied exactly from the list."""


def _format_history(history: list[dict]) -> str:
    if not history:
        return "(none - this is the first briefing)"
    lines = []
    for day in history:
        for story in day["stories"]:
            lines.append(f"{day['date']} | key={story['key']} | {story['headline']}")
    return "\n".join(lines)


def _format_articles(articles: list[Article]) -> str:
    kinds = {s["name"]: s["kind"] for s in config.SOURCES}
    lines = []
    for a in articles:
        snippet = f" -- {a.summary}" if a.summary else ""
        lines.append(f"[{a.id}] {a.source} ({kinds.get(a.source, '?')}): {a.title}{snippet}")
    return "\n".join(lines)


def load_history(data_dir: Path, today: date) -> list[dict]:
    """Return the most recent saved briefings before today, oldest first."""
    days = []
    for path in sorted(data_dir.glob("????-??-??.json")):
        if path.stem < today.isoformat():
            days.append(json.loads(path.read_text()))
    return days[-config.HISTORY_DAYS :]


RETRYABLE = (404, 429, 500, 502, 503, 504)  # 404 = this model name is not available to the key


def _generate(client: genai.Client, model: str, contents: str, gen_config: types.GenerateContentConfig):
    """One model, two attempts. 429/5xx are usually Google being briefly overloaded."""
    for attempt in (1, 2):
        started = time.monotonic()
        log(f"  {model}: sending request (attempt {attempt}/2)")
        try:
            response = client.models.generate_content(model=model, contents=contents, config=gen_config)
            log(f"  {model}: answered in {time.monotonic() - started:.1f}s")
            return response
        except errors.APIError as exc:
            log(f"  {model}: error {exc.code} after {time.monotonic() - started:.1f}s")
            if exc.code in (429, 500, 502, 503, 504) and attempt == 1:
                log("  waiting 20s before retrying")
                time.sleep(20)
                continue
            raise


def summarize(articles: list[Article], history: list[dict], today: date) -> tuple[Briefing, dict]:
    """Returns (briefing, usage info). Reads GEMINI_API_KEY (or GOOGLE_API_KEY) from the environment."""
    client = genai.Client()
    user_message = (
        f"Today is {today.isoformat()}.\n\n"
        f"## Recent stories (for developing-story tracking)\n{_format_history(history)}\n\n"
        f"## Articles\n{_format_articles(articles)}"
    )
    gen_config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        response_mime_type="application/json",
        response_schema=Briefing,
        temperature=0.3,
        max_output_tokens=32000,  # thinking models count their reasoning against this too
    )

    # Each model has its own capacity, so when one is overloaded the next one usually works.
    response, used_model, last_error = None, None, None
    for model in [config.MODEL, *config.FALLBACK_MODELS]:
        try:
            response = _generate(client, model, user_message, gen_config)
            used_model = model
            break
        except errors.APIError as exc:
            if exc.code not in RETRYABLE:
                raise  # e.g. 400 bad key or bad request: another model will not help
            reason = (exc.message or "").replace("\n", " ")[:110]
            log(f"  {model} unavailable ({exc.code}: {reason}); trying the next model")
            last_error = exc
    if response is None:
        raise RuntimeError(
            "Every configured Gemini model failed. If these are 503/429 errors, Google is overloaded: "
            "try again in a few minutes. If they are 404s, fix the model names in briefing/config.py."
        ) from last_error
    if used_model != config.MODEL:
        log(f"  (used fallback model {used_model})")

    candidate = response.candidates[0] if response.candidates else None
    reason = str(candidate.finish_reason) if candidate and candidate.finish_reason else "no candidates"
    if candidate is None or "STOP" not in reason:
        raise RuntimeError(f"Gemini did not finish normally: {reason} (prompt feedback: {response.prompt_feedback})")

    briefing = response.parsed
    if not isinstance(briefing, Briefing):
        try:
            briefing = Briefing.model_validate_json(response.text or "")
        except Exception as exc:
            raise RuntimeError(f"Gemini returned output that does not match the schema: {exc}") from exc

    meta = response.usage_metadata
    usage = {
        "model": used_model,
        "input_tokens": getattr(meta, "prompt_token_count", None),
        "output_tokens": getattr(meta, "candidates_token_count", None),
        "thinking_tokens": getattr(meta, "thoughts_token_count", None),
    }
    return briefing, usage


def validate(briefing: Briefing, articles: list[Article]) -> Briefing:
    """Drop references to article IDs the model invented and duplicate keys."""
    valid = {a.id for a in articles}
    seen_keys: set[str] = set()
    stories = []
    for story in briefing.stories:
        story.article_ids = [i for i in dict.fromkeys(story.article_ids) if i in valid]
        if not story.article_ids or story.key in seen_keys:
            continue
        seen_keys.add(story.key)
        stories.append(story)
    briefing.stories = stories
    briefing.reading_list = [r for r in briefing.reading_list if r.article_id in valid]
    return briefing
