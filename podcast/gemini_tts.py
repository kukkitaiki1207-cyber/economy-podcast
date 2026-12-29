"""Gemini の音声合成（無料枠）で、2人の会話を人間らしい声にする。

1回の呼び出しで作れる長さに上限があるため、台本を数分ずつに分けて合成し、つなげる。
無料枠の上限や混雑で作れなかったときは TTSError を出し、呼び出し側が VOICEVOX に切り替える。
"""
import base64
import io
import time
import wave

from google import genai

from . import config

VOICES = {r["label"]: r["gemini_voice"] for r in (config.HOST, config.GUEST)}


class TTSError(RuntimeError):
    pass


def split_lines(lines: list[dict], max_chars: int) -> list[list[dict]]:
    """発言の途中で切らずに、だいたい同じ長さのかたまりに分ける。"""
    total = sum(len(l["text"]) for l in lines)
    count = max(1, -(-total // max_chars))
    parts, buf, done = [], [], 0
    for line in lines:
        buf.append(line)
        done += len(line["text"])
        if len(parts) < count - 1 and done >= total * (len(parts) + 1) / count:
            parts.append(buf)
            buf = []
    if buf:
        parts.append(buf)
    return parts


def _to_pcm(data: bytes) -> bytes:
    if data[:4] != b"RIFF":
        return data
    with wave.open(io.BytesIO(data)) as w:
        if (w.getframerate(), w.getsampwidth(), w.getnchannels()) != (config.SAMPLE_RATE, 2, 1):
            raise TTSError(f"想定外の音声形式: {w.getparams()}")
        return w.readframes(w.getnframes())


def _synthesize(client, model: str, lines: list[dict]) -> bytes:
    content = []
    for line in lines:
        meta = {"type": "speech_metadata", "speaker": line["speaker"]}
        if config.GEMINI_TTS_STYLE:
            meta["style"] = config.GEMINI_TTS_STYLE
        # < > と | は音声合成への指示記号なので、台本に混ざっていたら取り除く
        text = line["text"].translate(str.maketrans("", "", "<>|"))
        content.append({"type": "text", "text": text, "annotations": [meta]})
    result = client.interactions.create(
        model=model,
        input=[{"type": "user_input", "content": content}],
        response_format={"type": "audio", "mime_type": "audio/l16", "sample_rate": config.SAMPLE_RATE},
        generation_config={"speech_config": {
            "speakers": [{"speaker": s, "voice": v} for s, v in VOICES.items()]}},
        timeout=config.GEMINI_TTS_REQUEST_TIMEOUT_SEC,
    )
    audio = result.output_audio
    if not audio or not audio.data:
        raise TTSError("音声が返りませんでした")
    pcm = _to_pcm(base64.b64decode(audio.data))

    # 途中で切れた・余計な音が続いた音声を、話す速さから見つける
    chars = sum(len(l["text"]) for l in lines)
    seconds = len(pcm) / 2 / config.SAMPLE_RATE
    if not 3.5 <= chars / max(seconds, 0.1) <= 12:
        raise TTSError(f"長さが不自然です（{chars}文字で{seconds:.0f}秒）")
    return pcm


def render_pcm(lines: list[dict]) -> bytes:
    """台本全体の音声（24kHz・16bit・モノラル）を返す。

    うまくいかない部分は次のモデル（同じ名前の声）で作り、できあがった部分はそのまま使う。
    """
    # 再試行はこの関数で行うので、ライブラリ側の自動再試行は止める（待ち時間が何倍にも延びるため）
    client = genai.Client(http_options={"api_version": "v1beta", "retry_options": {"attempts": 1}})
    parts = split_lines(lines, config.GEMINI_TTS_MAX_CHARS)
    gap = b"\x00\x00" * int(config.SAMPLE_RATE * config.PAUSE_BETWEEN_LINES_SEC)
    deadline = time.time() + config.GEMINI_TTS_TIME_LIMIT_SEC
    tries = [m for m in config.GEMINI_TTS_MODELS for _ in range(2)] * 2
    done, last_err = [], None
    for i, part in enumerate(parts, 1):
        for attempt, model in enumerate(tries):
            if time.time() > deadline:
                raise TTSError(f"時間切れ（{i}/{len(parts)}、最後のエラー: {last_err}）")
            start = time.time()
            try:
                pcm = _synthesize(client, model, part)
            except Exception as e:  # noqa: BLE001  どんな失敗でも VOICEVOX で番組を出せるようにする
                last_err = e
                print(f"[tts] {model} {i}/{len(parts)} failed after {time.time() - start:.0f}s: "
                      f"{type(e).__name__}: {str(e)[:600]}")
                time.sleep(min(15 * (attempt + 1), 45))
                continue
            print(f"[tts] {model} {i}/{len(parts)}: {len(pcm) / 2 / config.SAMPLE_RATE:.0f}s "
                  f"(took {time.time() - start:.0f}s)")
            done.append(pcm)
            break
        else:
            raise TTSError(f"Gemini で音声を作れませんでした（{i}/{len(parts)}）: {last_err}")
    return gap.join(done)
