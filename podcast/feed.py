"""エピソード一覧（data/episodes.json）を更新し、RSS フィードとサイトを site/ に書き出す。

  python -m podcast.feed --add out/episode.json --site site
古くなって削除すべき Release のタグは site 外の out/expired_tags.txt に書き出す。
"""
import argparse
import json
import os
from datetime import datetime
from email.utils import format_datetime
from xml.sax.saxutils import escape

from . import config

DB = os.path.join("data", "episodes.json")


def repo_info() -> tuple[str, str]:
    repo = os.getenv("GITHUB_REPOSITORY", "your-name/economy-podcast")
    owner, name = repo.split("/", 1)
    site = os.getenv("SITE_URL") or f"https://{owner.lower()}.github.io/{name}/"
    return repo, site.rstrip("/") + "/"


def audio_url(ep: dict, site: str) -> str:
    """MP3 は GitHub Pages から配信する（Release の直リンクは audio/mpeg で返らず、再生できないアプリがあるため）"""
    return f"{site}audio/{ep['tag']}.mp3"


def make_cover(path: str) -> None:
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGB", (1400, 1400), (18, 52, 110))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 980, 1400, 1400], fill=(242, 169, 0))
    font_big = ImageFont.load_default(size=150)
    font_small = ImageFont.load_default(size=90)
    d.text((110, 380), "MORNING", font=font_big, fill="white")
    d.text((110, 560), "ECONOMY", font=font_big, fill="white")
    d.text((110, 1130), "daily news podcast", font=font_small, fill=(18, 52, 110))
    img.save(path, "PNG")


def build_rss(episodes: list[dict], repo: str, site: str) -> str:
    items = []
    for ep in episodes:
        url = audio_url(ep, site)
        pub = format_datetime(datetime.fromisoformat(ep["published"]))
        desc = escape(ep.get("summary") or ep["title"])
        items.append(f"""    <item>
      <title>{escape(ep['title'])}</title>
      <description>{desc}</description>
      <itunes:summary>{desc}</itunes:summary>
      <enclosure url="{escape(url)}" length="{ep.get('size', 0)}" type="audio/mpeg"/>
      <guid isPermaLink="false">{escape(ep['tag'])}</guid>
      <pubDate>{pub}</pubDate>
      <itunes:duration>{ep.get('duration', 0)}</itunes:duration>
      <itunes:explicit>false</itunes:explicit>
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(config.SHOW_TITLE)}</title>
    <link>{site}</link>
    <atom:link href="{site}feed.xml" rel="self" type="application/rss+xml"/>
    <description>{escape(config.SHOW_DESCRIPTION)}</description>
    <language>{config.SHOW_LANGUAGE}</language>
    <itunes:author>{escape(config.SHOW_AUTHOR)}</itunes:author>
    <itunes:image href="{site}cover.png"/>
    <itunes:category text="News"><itunes:category text="Business News"/></itunes:category>
    <itunes:explicit>false</itunes:explicit>
    <itunes:block>Yes</itunes:block>
{chr(10).join(items)}
  </channel>
</rss>
"""


def build_index(episodes: list[dict], repo: str, site: str) -> str:
    rows = "\n".join(
        f'<li><b>{escape(ep["title"])}</b><br><audio controls preload="none" '
        f'src="{audio_url(ep, site)}"></audio></li>'
        for ep in episodes)
    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(config.SHOW_TITLE)}</title>
<style>body{{font-family:sans-serif;max-width:640px;margin:2em auto;padding:0 1em}}li{{margin:1em 0}}audio{{width:100%}}code{{word-break:break-all}}</style>
</head><body><h1>{escape(config.SHOW_TITLE)}</h1>
<p>ポッドキャストアプリに次のURLを登録してください:<br><code>{site}feed.xml</code></p>
<p><small>{escape(config.SHOW_DESCRIPTION)}</small></p><ul>{rows}</ul></body></html>
"""


def build_today(ep: dict, site: str) -> str:
    """いつも同じURLで最新回を再生できるページ（カレンダーの予定などからのリンク用）。"""
    published = datetime.fromisoformat(ep["published"]).astimezone(config.JST)
    minutes = round(ep.get("duration", 0) / 60)
    return f"""<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(ep["title"])}</title>
<style>
:root{{color-scheme:light dark}}
body{{font-family:system-ui,sans-serif;max-width:640px;margin:0 auto;padding:1.5em 1em;line-height:1.8}}
h1{{font-size:1.4em;line-height:1.5;margin:.2em 0 1em}}
audio{{width:100%;height:54px}}
.sub{{opacity:.75;font-size:.9em;margin:0}}
#old{{border:1px solid #c80;border-radius:8px;padding:.6em 1em}}
</style></head><body>
<p class="sub">{escape(config.SHOW_TITLE)}　{published:%Y/%m/%d}　約{minutes}分</p>
<h1>{escape(ep["title"])}</h1>
<p id="old" hidden>今日の回はまだ届いていません。下は前回の放送です。</p>
<audio controls preload="metadata" src="{audio_url(ep, site)}"></audio>
<h2>今日の概要</h2>
<p>{escape(ep.get("summary") or "")}</p>
<p class="sub"><a href="{site}">これまでの回を見る</a></p>
<p class="sub">AIによる要約です。投資助言ではありません。</p>
<script>
var today = new Date().toLocaleDateString("sv-SE", {{timeZone: "Asia/Tokyo"}});
if (today !== "{published:%Y-%m-%d}") {{
  document.getElementById("old").hidden = false;
  document.querySelector("h2").textContent = "概要";
}}
</script></body></html>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", help="追加する episode.json")
    ap.add_argument("--site", default="site")
    ap.add_argument("--expired-out", default=os.path.join("out", "expired_tags.txt"))
    args = ap.parse_args()

    episodes = []
    if os.path.exists(DB):
        with open(DB, encoding="utf-8") as f:
            episodes = json.load(f)
    if args.add:
        with open(args.add, encoding="utf-8") as f:
            new = json.load(f)
        episodes = [e for e in episodes if e["tag"] != new["tag"]]
        episodes.insert(0, new)
    episodes.sort(key=lambda e: e["published"], reverse=True)
    keep, expired = episodes[: config.KEEP_EPISODES], episodes[config.KEEP_EPISODES:]

    os.makedirs("data", exist_ok=True)
    with open(DB, "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False, indent=2)
    os.makedirs(os.path.dirname(args.expired_out) or ".", exist_ok=True)
    with open(args.expired_out, "w", encoding="utf-8") as f:
        f.writelines(e["tag"] + "\n" for e in expired)

    repo, site = repo_info()
    os.makedirs(args.site, exist_ok=True)
    with open(os.path.join(args.site, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(build_rss(keep, repo, site))
    with open(os.path.join(args.site, "index.html"), "w", encoding="utf-8") as f:
        f.write(build_index(keep, repo, site))
    if keep:
        os.makedirs(os.path.join(args.site, "today"), exist_ok=True)
        with open(os.path.join(args.site, "today", "index.html"), "w", encoding="utf-8") as f:
            f.write(build_today(keep[0], site))
    make_cover(os.path.join(args.site, "cover.png"))
    print(f"[feed] {len(keep)} episodes, {len(expired)} expired -> {site}feed.xml")


if __name__ == "__main__":
    main()
