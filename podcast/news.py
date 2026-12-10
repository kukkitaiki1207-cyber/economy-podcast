"""RSS から直近の経済ニュースを集める。"""
import calendar
import html
import re
from datetime import datetime, timedelta, timezone

import feedparser

from . import config

_TAG_RE = re.compile(r"<[^>]+>")


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub(" ", text or ""))).strip()


def _published(entry) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        t = entry.get(key)
        if t:
            return datetime.fromtimestamp(calendar.timegm(t), tz=timezone.utc)
    return None


def fetch_news() -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(hours=config.NEWS_MAX_AGE_HOURS)
    items, seen = [], set()
    for url in config.NEWS_FEEDS:
        try:
            feed = feedparser.parse(url, agent="Mozilla/5.0 (podcast-bot)")
        except Exception as e:  # noqa: BLE001
            print(f"[news] skip {url}: {e}")
            continue
        count = 0
        for entry in feed.entries:
            title = _clean(entry.get("title", ""))
            if not title:
                continue
            pub = _published(entry)
            if pub and pub < cutoff:
                continue
            # Google ニュースのタイトルは「見出し - 媒体名」形式
            key = re.sub(r"\s+-\s+[^-]+$", "", title)[:40]
            if key in seen:
                continue
            seen.add(key)
            summary = _clean(entry.get("summary", ""))
            if summary.startswith(title[:20]):
                summary = ""  # 見出しの繰り返しだけの要約は捨てる
            items.append({
                "title": title,
                "summary": summary[:300],
                "published": pub.astimezone(config.JST).strftime("%m/%d %H:%M") if pub else "",
                "_ts": pub.timestamp() if pub else 0,
            })
            count += 1
            if count >= config.NEWS_MAX_PER_FEED:
                break
        print(f"[news] {count:3d} items from {url[:70]}")
    items.sort(key=lambda x: x["_ts"], reverse=True)
    return items[: config.NEWS_MAX_ITEMS]


def format_for_prompt(items: list[dict]) -> str:
    lines = []
    for i, it in enumerate(items, 1):
        line = f"{i}. [{it['published']}] {it['title']}"
        if it["summary"]:
            line += f"\n   {it['summary']}"
        lines.append(line)
    return "\n".join(lines)
