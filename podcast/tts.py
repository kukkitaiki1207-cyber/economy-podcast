"""台本を読み上げて MP3 にまとめる。ふだんは Gemini、使えないときは VOICEVOX。"""
import io
import re
import time
import wave

import lameenc
import requests

from . import config, gemini_tts

SPEAKERS = {config.HOST["label"]: config.HOST["speaker_id"],
            config.GUEST["label"]: config.GUEST["speaker_id"]}


def wait_for_engine(timeout_sec: int = 600) -> None:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = requests.get(f"{config.VOICEVOX_URL}/version", timeout=5)
            if r.ok:
                print(f"[tts] VOICEVOX engine {r.text}")
                _check_speakers()
                return
        except requests.RequestException:
            pass
        time.sleep(3)
    raise RuntimeError("VOICEVOX エンジンに接続できません")


def _check_speakers() -> None:
    """設定した話者IDが、意図したキャラクターの声かを確かめる（違えば止めて、正しいIDを表示する）。"""
    speakers = requests.get(f"{config.VOICEVOX_URL}/speakers", timeout=30).json()
    by_id = {s["id"]: (sp["name"], s["name"]) for sp in speakers for s in sp["styles"]}
    for role in (config.HOST, config.GUEST):
        name, style = by_id.get(role["speaker_id"], ("?", "?"))
        print(f"[tts] {role['label']}: id={role['speaker_id']} -> {name}（{style}）")
        if name != role["name"]:
            ids = [f"{i}:{s}" for i, (n, s) in by_id.items() if n == role["name"]]
            raise RuntimeError(f"話者IDが {role['name']} ではありません。{role['name']} のID: {ids}")


def _chunks(text: str, limit: int = 100) -> list[str]:
    """長い発言は句点で区切って合成を安定させる。"""
    if len(text) <= limit:
        return [text]
    parts = [p for p in re.split(r"(?<=[。！？])", text) if p.strip()]
    out, buf = [], ""
    for p in parts:
        if buf and len(buf) + len(p) > limit:
            out.append(buf)
            buf = ""
        buf += p
    if buf:
        out.append(buf)
    return out


def _synthesize(text: str, speaker: int) -> bytes:
    base = config.VOICEVOX_URL
    q = requests.post(f"{base}/audio_query", params={"text": text, "speaker": speaker}, timeout=120)
    q.raise_for_status()
    query = q.json()
    query.update(speedScale=config.SPEED_SCALE, outputSamplingRate=config.SAMPLE_RATE,
                 outputStereo=False, prePhonemeLength=0.05, postPhonemeLength=0.05)
    r = requests.post(f"{base}/synthesis", params={"speaker": speaker}, json=query, timeout=600)
    r.raise_for_status()
    with wave.open(io.BytesIO(r.content)) as w:
        assert w.getframerate() == config.SAMPLE_RATE and w.getsampwidth() == 2 and w.getnchannels() == 1
        return w.readframes(w.getnframes())


def _voicevox_pcm(lines: list[dict]) -> bytes:
    wait_for_engine()
    silence = b"\x00\x00" * int(config.SAMPLE_RATE * config.PAUSE_BETWEEN_LINES_SEC)
    pcm = bytearray()
    for i, line in enumerate(lines, 1):
        speaker = SPEAKERS[line["speaker"]]
        for chunk in _chunks(line["text"]):
            pcm += _synthesize(chunk, speaker)
        pcm += silence
        if i % 10 == 0:
            print(f"[tts] {i}/{len(lines)} lines")
    return bytes(pcm)


def render(lines: list[dict], out_path: str) -> tuple[float, str]:
    """台本を MP3 に書き出し、再生時間（秒）と使った音声エンジンの名前を返す。"""
    engine = config.TTS_ENGINE
    if engine == "gemini":
        try:
            pcm = gemini_tts.render_pcm(lines)
        except Exception as e:  # noqa: BLE001
            print(f"::warning::Gemini の音声が使えないため VOICEVOX に切り替えます: {str(e)[:300]}")
            engine = "voicevox"
    if engine != "gemini":
        pcm = _voicevox_pcm(lines)

    enc = lameenc.Encoder()
    enc.set_bit_rate(config.MP3_BITRATE_KBPS)
    enc.set_in_sample_rate(config.SAMPLE_RATE)
    enc.set_channels(1)
    enc.set_quality(2)
    mp3 = enc.encode(pcm) + enc.flush()
    with open(out_path, "wb") as f:
        f.write(mp3)
    return len(pcm) / 2 / config.SAMPLE_RATE, engine
