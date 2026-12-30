"""Script to MP3: Google's Indian English voices, a listening check, even loudness and chapter times."""
from __future__ import annotations

import base64
import difflib
import hashlib
import json
import re
import subprocess

import imageio_ffmpeg
import numpy as np
import soundfile as sf

from .llm import LLMError, ModelsGone, QuotaExhausted
from .prompts import HOSTS
from .speech import speakable

RATE = 24000
WORDS_PER_REQUEST = 520        # longer requests drift in tone; shorter ones use up the daily allowance
PACE = (1.3, 4.5)              # words a second; outside this, something was skipped or added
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


def _part(llm, model, listener, turns, voice, say_as, keep):
    """Voices one part, or takes it from an earlier run that was cut short by the daily allowance."""
    request = speech_request(turns, voice, say_as)
    saved = keep / (hashlib.sha256(json.dumps([model, request], sort_keys=True).encode()).hexdigest()[:20] + ".flac")
    if saved.exists():
        print("  part already voiced", flush=True)
        return sf.read(saved, dtype="float32")[0]
    best, score = None, -1.0
    for _ in range(2):
        sound = llm.send([model], request, _sound, stand_in=False)
        words = sum(len(re.sub(r"<[^>]*>|\|[^|]*\|", " ", t["text"]).split()) for t in turns)
        if not PACE[0] < words / (len(sound) / RATE) < PACE[1]:
            print(f"  {len(sound) / RATE:.0f} s for {words} words cannot be right", flush=True)
            continue
        try:
            match = heard(llm, listener, sound, turns, say_as)
        except (QuotaExhausted, LLMError) as e:
            print(f"  could not listen back: {type(e).__name__} {e}")
            match = MIN_MATCH          # the check is a safeguard, so losing it does not stop the show
        print(f"  {len(sound) / RATE:.0f} s voiced, {match:.0%} heard as written", flush=True)
        if match > score:
            best, score = sound, match
        if score >= MIN_MATCH:
            best = _level(best)
            keep.mkdir(parents=True, exist_ok=True)
            sf.write(saved, best, RATE)
            return best
    raise LLMError(f"the voices garbled a passage twice ({score:.0%} heard as written)")


def narrate(script, voice, say_as, wav, llm, closing=""):
    """Writes the WAV and returns chapters as [(seconds, heading)]. One model voices the whole episode."""
    segments = script["segments"]
    if closing:
        last = {"speaker": HOSTS[0], "text": closing, "style": "relaxed, signing off"}
        segments = segments[:-1] + [{**segments[-1], "turns": segments[-1]["turns"] + [last]}]
    for model in voice["models"] + ["stand-in"]:
        if model == "stand-in":            # only if every voice model named in config.yaml has gone
            if not all(m in llm.gone for m in voice["models"]) or not (others := llm.alternatives(voices=True)):
                break
            model = others[0]
            llm.stand_ins.add(model)
        if model in llm.spent or model in llm.gone:
            continue
        chunks, chapters, length = [np.zeros(int(RATE * 0.3), dtype=np.float32)], [], 0.3
        try:
            for seg in segments:
                chapters.append((length, seg["heading"]))
                for turns in parts_of(seg):
                    sound = _part(llm, model, voice["listener"], turns, voice, say_as, wav.parent / "parts")
                    chunks += [sound, np.zeros(int(RATE * 0.35), dtype=np.float32)]
                    length += len(sound) / RATE + 0.35
        except (QuotaExhausted, ModelsGone):
            continue                   # start again with the next model, so the voices do not change halfway
        sf.write(wav, np.concatenate(chunks), RATE)
        return chapters
    if all(m in llm.gone for m in voice["models"]):
        raise ModelsGone("every voice model, " + ", ".join(voice["models"]))
    raise QuotaExhausted


def mp3(wav, out, title, show):
    """Even loudness, 128 kbps, which is Spotify's minimum. Returns the length in seconds."""
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1",
                    "-c:a", "libmp3lame", "-b:a", "128k", "-id3v2_version", "3", "-metadata", f"title={title}", "-metadata", f"album={show}", str(out)], check=True)
    return sf.info(str(wav)).duration
