"""番組の設定。ここを書き換えればニュース源・声・番組名などを変更できます。"""
import os
from zoneinfo import ZoneInfo

JST = ZoneInfo("Asia/Tokyo")

# ---- 番組情報 ----
SHOW_TITLE = (os.getenv("SHOW_TITLE") or "朝の世界経済ニュース")
SHOW_DESCRIPTION = (
    "毎朝6時半、世界のマーケットと経済ニュース、投資に関わる大きな流れを1回でまとめてお届けする、"
    "個人用の自動生成ポッドキャストです。投資助言ではありません。"
    "内容はAIによる要約のため、正確な情報は必ず一次情報をご確認ください。"
    " 音声: AI音声（Google Gemini）。一部の回は VOICEVOX:玄野武宏 / VOICEVOX:春日部つむぎ"
)
SHOW_AUTHOR = (os.getenv("SHOW_AUTHOR") or "Morning Economy Bot")
SHOW_LANGUAGE = "ja"

# ---- ニュース源（RSS）。取得に失敗したものはスキップされます ----
NEWS_FEEDS = [
    # ---- 海外（英語。台本では日本語で解説されます）----
    # CNBC トップニュース / 経済
    "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114",
    "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=20910258",
    # BBC ビジネス
    "https://feeds.bbci.co.uk/news/business/rss.xml",
    # Google News（米国版）ビジネス
    "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=en-US&gl=US&ceid=US:en",
    # Google News（米国版）市場・中央銀行・原油・中国経済など（直近1日）
    "https://news.google.com/rss/search?q=stocks+OR+%22Federal+Reserve%22+OR+ECB+OR+oil+OR+%22China+economy%22+OR+Treasury+yields+when:1d&hl=en-US&gl=US&ceid=US:en",
    # ---- 国内・日本語 ----
    # Google ニュース: ビジネス / 国際
    "https://news.google.com/rss/headlines/section/topic/BUSINESS?hl=ja&gl=JP&ceid=JP:ja",
    "https://news.google.com/rss/headlines/section/topic/WORLD?hl=ja&gl=JP&ceid=JP:ja",
    # Google ニュース: 日本の市場関連（直近1日）
    "https://news.google.com/rss/search?q=%E6%97%A5%E7%B5%8C%E5%B9%B3%E5%9D%87+OR+%E7%82%BA%E6%9B%BF+OR+%E6%97%A5%E9%8A%80+when:1d&hl=ja&gl=JP&ceid=JP:ja",
    # Yahoo!ニュース 経済トピックス
    "https://news.yahoo.co.jp/rss/topics/business.xml",
]
NEWS_MAX_AGE_HOURS = 30   # これより古い記事は除外
NEWS_MAX_ITEMS = 80       # 台本生成に渡す最大件数
NEWS_MAX_PER_FEED = 12    # 1つのフィードから取る最大件数（偏り防止）

# ---- 台本生成（Gemini API 無料枠）----
# 上から順に試し、使えなければ次のモデルへ。無料で使えるモデルは Google AI Studio の料金ページで確認できます
GEMINI_MODELS = [m.strip() for m in (
    os.getenv("GEMINI_MODELS") or "gemini-3.8-flash,gemini-3.6-flash,gemini-3.5-flash-lite,gemini-2.5-flash"
).split(",") if m.strip()]
# Google検索での裏取り。最新の Flash 系は無料枠では検索が使えないため既定は無効
# （市況の数字は market.py で無料取得したデータを使うので、無効でも数字は正確です）
USE_WEB_SEARCH = (os.getenv("USE_WEB_SEARCH") or "0") == "1"
TARGET_MINUTES = 20
CHARS_PER_MINUTE = 420   # 実際に読み上げられる速さ（文字/分）。台本の長さの目標に使う

# ---- 出演者 ----
# gemini_voice: ふだんの声。一覧は https://ai.google.dev/gemini-api/docs/speech-generation#voices
# name / speaker_id: Gemini が使えない日の予備の声（VOICEVOX）
HOST = {"label": "A", "name": "玄野武宏", "speaker_id": 11, "gemini_voice": "Charon",
        "persona": "落ち着いたメインキャスター。丁寧語で、ニュースの要点と背景を簡潔に分かりやすく伝える。"}
GUEST = {"label": "B", "name": "春日部つむぎ", "speaker_id": 8, "gemini_voice": "Sulafat",
         "persona": "明るく聡明なアシスタントキャスター。丁寧語で、リスナーが抱きそうな疑問を質問したり、"
                    "暮らしや資産への影響を補足したりする。キャラクターらしい独特の語尾は使わない。"}

# ---- 音声合成（Gemini 無料枠）----
# "gemini" か "voicevox"。gemini で失敗したときは自動で voicevox に切り替わる
TTS_ENGINE = (os.getenv("TTS_ENGINE") or "gemini")
GEMINI_TTS_MODELS = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
GEMINI_TTS_STYLE = "speaking at a brisk pace"   # 話し方の短い指示。空にすると約15%ゆっくりになる
GEMINI_TTS_MAX_CHARS = 2100     # 1回に合成する文字数（約5分。1回の上限は約10分）
GEMINI_TTS_REQUEST_TIMEOUT_SEC = 150   # 1回の待ち時間の上限（ふだんは1分以内に終わる）
GEMINI_TTS_TIME_LIMIT_SEC = 20 * 60   # これを超えたら予備の声に切り替え、6:30 の公開に間に合わせる

# ---- 音声合成（VOICEVOX・予備）----
VOICEVOX_URL = (os.getenv("VOICEVOX_URL") or "http://localhost:50021")
SPEED_SCALE = float((os.getenv("SPEED_SCALE") or "1.15"))
SAMPLE_RATE = 24000
PAUSE_BETWEEN_LINES_SEC = 0.35
MP3_BITRATE_KBPS = 64

# ---- 配信 ----
KEEP_EPISODES = 30   # フィードに残すエピソード数（古いものはReleaseごと削除）
