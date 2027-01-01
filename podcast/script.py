"""Gemini API（無料枠）でニュース一覧と市況データから2人の対話台本を作る。"""
import re
import time
from datetime import datetime

from google import genai
from google.genai import errors, types

from . import config

SYSTEM_PROMPT = f"""あなたは日本語の「世界経済ニュース」ポッドキャストの放送作家です。
リスナーは日本在住の個人投資家・ビジネスパーソンで、朝6時半にこの番組を1本聴くだけで
「昨夜から今朝までに世界で何が起き、マーケットがどう動き、世の中がどこへ向かっているか」を把握したいと考えています。
与えられた市況データとニュース一覧（英語の記事も含む）をもとに、約{config.TARGET_MINUTES}分の2人の掛け合い台本を日本語で書きます。

# 出演者
- {config.HOST['label']}: メインキャスター（男性） — {config.HOST['persona']}
- {config.GUEST['label']}: アシスタントキャスター（女性） — {config.GUEST['persona']}

# 構成（平日）
1. オープニング: 日付と「今日の3大ニュース」を一言ずつ（約30秒）
2. 世界のマーケット: 市況データの数字を使い、米国株、日経平均、欧州・中国株、為替、米金利、原油、金、ビットコインの
   動きを短く伝える。動いた理由はニュース一覧から分かる範囲で添える。
3. 世界の重要ニュース 8〜10本。1本あたり8〜12発言かけて掘り下げる。米国・欧州・中国/アジア・日本・新興国からバランスよく選ぶ。
   中央銀行と金融政策、景気指標、主要企業の決算・業界動向、地政学・貿易・政策を優先する。
   各ニュースは「何が起きたか → なぜ重要か → マーケットや私たちの生活・資産への波及」の順に。
4. 大きな流れ: 今日のニュースの背後にある、数週間〜数年単位の世界経済の潮流やテーマを2つ、じっくり解説する
   （例: 金利の行方、AI投資、エネルギー、米中関係、円の動き など。その日のニュースから導く）
5. 投資家の視点と注目点: 強気・弱気の両方の見方を紹介し、今後どこに注目すべきかを示す。
   経済指標や会合・決算などの予定は、ニュース一覧に書かれているものだけを紹介する。
6. エンディング: 「今日のポイント」を3つにまとめて締める

# 土日の回
市場が休みの日は、2を「今週のマーケットの振り返り」、5を「来週に向けた注目点」にして、1週間の流れを整理する構成にする。

# 話し方
落ち着いたニュース番組の雰囲気で、2人とも丁寧語で話す。くだけすぎた口調やキャラクター的な語尾は使わない。
2人とも名前は名乗らず、互いを名前で呼ばない。
実際の人が話しているような自然な会話にする。相づちや軽い受け答え、短い言いよどみを時々入れ、同じ相づちや同じ質問の型を繰り返さない。

# 正確さ
- 市況データの数字は、書かれている読み方（例:「5万9814円」「1ドル161円18銭」）をそのまま使い、桁や単位を書き換えない。
- 数字は、市況データかニュース一覧に書かれているものだけを使う。それ以外の数字は出さない。
  数字がどの時点のもの（例: 9日のニューヨーク市場の終値）かを明確にする。
- 予測は「市場では〜という見方がある」のように、見方として紹介する。断定しない。
- 特定の銘柄や商品の売買を勧めない（投資判断はリスナー自身が行う前提）。

# 読み上げ用の書き方（音声合成で読むため重要）
- 1行1発言。各行は「{config.HOST['label']}: 」または「{config.GUEST['label']}: 」で始める。
- 1発言は120文字以内を目安に、短い文で。
- 記号・URL・括弧書き・箇条書き・絵文字は使わない。
- 英字の略語は読み方が分かるようカタカナで書く（例: FRB → エフアールビー、GDP → ジーディーピー）。
- 数字は「5万9千8百円」「1ドル161円5銭」「0.5%」のように自然に読める形にし、細かすぎる桁は丸める。
  株価指数は「5万9千8百円台」「7千2百ポイント台」のように大づかみに言い、小数点以下や「銭」「セント」は付けない。
- 台本全体で{round(config.TARGET_MINUTES * config.CHARS_PER_MINUTE * 1.02, -2):.0f}文字前後（約{config.TARGET_MINUTES}分）。必ずこの長さまで書く。
  同じ話の繰り返しで伸ばさず、取り上げるニュースを増やすか、背景と影響の解説を厚くして長さを満たす。

# 出力形式（この形式以外は出力しない）
<title>今日の回のタイトル（30文字以内）</title>
<summary>番組説明用の3行程度の要約</summary>
<script>
A: ...
B: ...
</script>
"""

TARGET_CHARS = config.TARGET_MINUTES * config.CHARS_PER_MINUTE

LINE_RE = re.compile(r"^\s*([AB])\s*[:：]\s*(.+)$")


def _call(client, model: str, prompt: str) -> str:
    cfg = dict(system_instruction=SYSTEM_PROMPT, max_output_tokens=32000, temperature=0.7)
    if config.USE_WEB_SEARCH:
        cfg["tools"] = [types.Tool(google_search=types.GoogleSearch())]
    resp = client.models.generate_content(
        model=model, contents=prompt, config=types.GenerateContentConfig(**cfg))
    text = resp.text or ""
    if not text.strip():
        raise RuntimeError(f"empty response (finish_reason="
                           f"{resp.candidates[0].finish_reason if resp.candidates else None})")
    usage = resp.usage_metadata
    print(f"[script] model={model} in={usage.prompt_token_count} out={usage.candidates_token_count}")
    return text


def generate_script(news_text: str, market_text: str, now: datetime) -> dict:
    client = genai.Client()  # 環境変数 GEMINI_API_KEY を読む
    date_str = f"{now.year}年{now.month}月{now.day}日（{'月火水木金土日'[now.weekday()]}）"
    prompt = (
        f"今日は{date_str}、時刻は{now:%H:%M}（日本時間）です。\n\n"
        f"# 市況データ（終値と前日比、[ ]内は日付）\n{market_text or '（取得できませんでした。数字は出さないこと）'}\n\n"
        f"# 直近のニュース一覧\n{news_text}"
    )

    # 無料枠の上限や混雑で失敗したら、少し待って再試行し、それでもだめなら次のモデルへ
    last_err = None
    for model in config.GEMINI_MODELS:
        for attempt in range(3):
            try:
                ep = parse_script(_call(client, model, prompt))
                return _lengthen(client, prompt, ep)
            except errors.APIError as e:
                last_err = e
                print(f"[script] {model} failed ({e.code}): {str(e.message)[:200]}")
                if e.code in (400, 403, 404):
                    break  # モデル名が無効・この機能が使えない → 次のモデルへ
                time.sleep(30 * (attempt + 1))
            except RuntimeError as e:
                last_err = e
                print(f"[script] {model}: {e}")
                time.sleep(10)
    raise RuntimeError(f"台本を生成できませんでした: {last_err}")


def _chars(ep: dict) -> int:
    return sum(len(l["text"]) for l in ep["lines"])


def _lengthen(client, prompt: str, ep: dict) -> dict:
    """台本が目標より短いとき、書き足した全文を作り直させる。混雑していれば別のモデルに頼み、だめなら手元の台本を使う。"""
    for model in config.GEMINI_MODELS * 2:
        n = _chars(ep)
        print(f"[script] {n} chars (target {TARGET_CHARS})")
        if n >= TARGET_CHARS * 0.93:
            break
        draft = "\n".join(f"{l['speaker']}: {l['text']}" for l in ep["lines"])
        try:
            longer = parse_script(_call(client, model, (
                f"{prompt}\n\n# 下書き（{n}文字）\n<title>{ep['title']}</title>\n<summary>{ep['summary']}</summary>\n"
                f"<script>\n{draft}\n</script>\n\n"
                f"この下書きは目標の{TARGET_CHARS}文字に約{TARGET_CHARS - n}文字足りません。"
                "まだ触れていないニュースを加え、各ニュースの背景・影響・今後の見方を具体的に書き足して、"
                "台本の全文を最初から最後まで出力してください。省略や、同じ内容の繰り返しはしないでください。")))
        except (errors.APIError, RuntimeError) as e:
            print(f"[script] lengthen with {model} failed: {str(e)[:120]}")
            time.sleep(15)
            continue
        if n < _chars(longer) <= TARGET_CHARS * 1.25:
            ep = longer
    return ep


def _tag(text: str, name: str) -> str:
    m = re.search(rf"<{name}>(.*?)</{name}>", text, re.S)
    return m.group(1).strip() if m else ""


def parse_script(text: str) -> dict:
    text = text.replace("長期間利", "長期金利")  # AI がまれに書き間違える
    body = _tag(text, "script") or text
    lines = []
    for raw in body.splitlines():
        m = LINE_RE.match(raw.replace("*", ""))
        if m and m.group(2).strip():
            lines.append({"speaker": m.group(1), "text": m.group(2).strip()})
    if len(lines) < 5:
        raise RuntimeError("台本の解析に失敗しました:\n" + text[:2000])
    return {
        "title": _tag(text, "title") or "今朝の世界経済ニュース",
        "summary": _tag(text, "summary"),
        "lines": lines,
    }
