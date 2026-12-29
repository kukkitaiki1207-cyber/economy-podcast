"""1エピソードを生成する: ニュース取得 → 台本 → 音声。

使い方:
  python -m podcast.generate --out out
  python -m podcast.generate --out out --script-file sample.txt   # AI を呼ばずに台本ファイルから
  python -m podcast.generate --out out --no-audio                 # 台本だけ作る
"""
import argparse
import json
import os
from datetime import datetime

from . import config, market, news, script, tts


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out")
    ap.add_argument("--script-file", help="既存の台本（A:/B: 形式）を使う")
    ap.add_argument("--no-audio", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    now = datetime.now(config.JST)

    if args.script_file:
        with open(args.script_file, encoding="utf-8") as f:
            ep = script.parse_script(f.read())
    else:
        items = news.fetch_news()
        if not items:
            raise SystemExit("ニュースが1件も取得できませんでした")
        ep = script.generate_script(news.format_for_prompt(items), market.fetch_markets(), now)

    with open(os.path.join(args.out, "script.txt"), "w", encoding="utf-8") as f:
        f.write(f"<title>{ep['title']}</title>\n<summary>{ep['summary']}</summary>\n<script>\n")
        f.writelines(f"{l['speaker']}: {l['text']}\n" for l in ep["lines"])
        f.write("</script>\n")
    print(f"[generate] {ep['title']} ({len(ep['lines'])} lines, "
          f"{sum(len(l['text']) for l in ep['lines'])} chars)")

    tag = f"ep-{now:%Y%m%d-%H%M}"
    filename = f"episode-{now:%Y%m%d}.mp3"
    meta = {
        "tag": tag,
        "filename": filename,
        "title": f"{now.month}/{now.day} {ep['title']}",
        "summary": ep["summary"],
        "published": now.isoformat(),
    }

    if not args.no_audio:
        mp3_path = os.path.join(args.out, filename)
        duration, engine = tts.render(ep["lines"], mp3_path)
        meta["duration"] = round(duration)
        meta["voice"] = engine
        meta["size"] = os.path.getsize(mp3_path)
        print(f"[generate] wrote {mp3_path} ({meta['duration']}s, {meta['size']} bytes, voice={engine})")

    with open(os.path.join(args.out, "episode.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
