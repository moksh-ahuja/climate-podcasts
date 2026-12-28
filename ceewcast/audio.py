"""Script to MP3: Google's Indian English voices, a listening check, even loudness, chapter times, and the show cover."""
from __future__ import annotations

import base64
import difflib
import re
import subprocess
import textwrap

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

from .llm import LLMError, QuotaExhausted
from .prompts import HOSTS
from .speech import speakable

RATE = 24000
WORDS_PER_REQUEST = 520        # longer requests drift in tone; shorter ones use up the daily allowance
MIN_MATCH = 0.8                # share of the script's words that have to be heard, in order


def parts_of(segment):
    """A segment's turns, cut into requests of a sensible length."""
    out, words = [[]], 0
    for t in segment["turns"]:
        n = len(t["text"].split())
        if out[-1] and words + n > WORDS_PER_REQUEST:
            out.append([])
            words = 0
        out[-1].append(t)
        words += n
    # A stub of one or two lines sounds abrupt, so it joins the part before it.
    if len(out) > 1 and len(out[-1]) < 3:
        stub = out.pop()
        out[-1] += stub
    return out


def speech_request(turns, voice, say_as):
    parts = []
    for t in turns:
        meta = {"speaker": t["speaker"].title()}
        if t.get("style", "").strip():
            meta["style"] = t["style"].strip()[:80]
        parts.append({"text": speakable(t["text"], say_as), "speechMetadata": meta})
    voices = [{"speaker": h.title(), "voiceConfig": {"voice": voice[h]}} for h in HOSTS]
    return {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "languageCode": "en-IN", "multiSpeakerVoiceConfig": {"speakerVoiceConfigs": voices}}}}


def _sound(parts):
    data = b"".join(base64.b64decode(p["inlineData"]["data"]) for p in parts if "inlineData" in p)
    if data[:4] == b"RIFF":
        data = data[data.index(b"data") + 8:]
    if len(data) < RATE:
        raise ValueError("no audio")
    return np.frombuffer(data[:len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768


def _words(text):
    text = re.sub(r"<[^>]*>|\|[^|]*\|", " ", text.lower())
    return [w for w in re.findall(r"[a-z']+", text) if len(w) > 2]     # figures are written in too many ways to compare


def heard(llm, models, sound, turns, say_as):
    """How much of the script can be heard in the recording, from 0 to 1."""
    pcm = (np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes()
    header = b"RIFF" + (36 + len(pcm)).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") * 2 \
        + RATE.to_bytes(4, "little") + (RATE * 2).to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little") + b"data" + len(pcm).to_bytes(4, "little")
    body = {"contents": [{"role": "user", "parts": [{"inlineData": {"mimeType": "audio/wav", "data": base64.b64encode(header + pcm).decode()}}]}]}
    text = llm.send(models, body, lambda ps: " ".join(p.get("text") or p.get("audioTranscription", {}).get("text", "") for p in ps))
    want = _words(" ".join(speakable(t["text"], say_as) for t in turns))
    match = difflib.SequenceMatcher(None, want, _words(text), autojunk=False)
    return sum(b.size for b in match.get_matching_blocks()) / max(1, len(want))


def _level(sound):
    """Brings each part to the same loudness, so the joins cannot be heard."""
    loud = sound[np.abs(sound) > 0.01]
    return sound * min(0.08 / (np.sqrt(np.mean(loud ** 2)) if len(loud) else 1), 8)


def _part(llm, model, listener, turns, voice, say_as):
    best, score = None, -1.0
    for _ in range(2):
        sound = llm.send([model], speech_request(turns, voice, say_as), _sound)
        try:
            match = heard(llm, listener, sound, turns, say_as)
        except (QuotaExhausted, LLMError) as e:
            print(f"  could not listen back: {type(e).__name__} {e}")
            match = MIN_MATCH          # the check is a safeguard, so losing it does not stop the show
        print(f"  {len(sound) / RATE:.0f} s voiced, {match:.0%} heard as written", flush=True)
        if match > score:
            best, score = sound, match
        if score >= MIN_MATCH:
            return _level(best)
    raise LLMError(f"the voices garbled a passage twice ({score:.0%} heard as written)")


def narrate(script, voice, say_as, wav, llm, closing=""):
    """Writes the WAV and returns chapters as [(seconds, heading)]. One model voices the whole episode."""
    segments = script["segments"]
    if closing:
        last = {"speaker": HOSTS[0], "text": closing, "style": "relaxed, signing off"}
        segments = segments[:-1] + [{**segments[-1], "turns": segments[-1]["turns"] + [last]}]
    for model in voice["models"]:
        if model in llm.spent:
            continue
        chunks, chapters, length = [np.zeros(int(RATE * 0.3), dtype=np.float32)], [], 0.3
        try:
            for seg in segments:
                chapters.append((length, seg["heading"]))
                for turns in parts_of(seg):
                    sound = _part(llm, model, voice["listener"], turns, voice, say_as)
                    chunks += [sound, np.zeros(int(RATE * 0.35), dtype=np.float32)]
                    length += len(sound) / RATE + 0.35
        except QuotaExhausted:
            continue                   # start again with the next model, so the voices do not change halfway
        sf.write(wav, np.concatenate(chunks), RATE)
        return chapters
    raise QuotaExhausted


def _font(size, bold=False):
    for name in ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def cover(path, title):
    """Square show cover, deliberately plain so it cannot pass for the publisher's own."""
    img = Image.new("RGB", (1600, 1600), "#10312b")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 1600, 36), fill="#e8b04a")
    d.multiline_text((130, 330), "\n".join(textwrap.wrap(title, 14)[:5]), font=_font(168, True), fill="white", spacing=40)
    d.multiline_text((130, 1330), "Unofficial. AI-generated from\nopenly licensed reports.", font=_font(58), fill="#c9d8d2", spacing=22)
    img.save(path, quality=90)


def mp3(wav, out, title, show):
    """Even loudness, 128 kbps, which is Spotify's minimum. Returns the length in seconds."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "128k", "-id3v2_version", "3", "-metadata", f"title={title}", "-metadata", f"album={show}", str(out)], check=True)
    return sf.info(str(wav)).duration
