"""Indic-Speak (Indic Open Model License, sign-up needed): named Indian English voices, through its own inference.py."""
import inspect, os, re, sys, time, wave
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, "/tmp/is")
from passage import TURNS
torch.set_num_threads(os.cpu_count())
source = Path("/tmp/is/inference.py")
code = source.read_text()
print("device lines:", [l.strip() for l in code.splitlines() if re.search("cuda|device", l)][:25], flush=True)
if not torch.cuda.is_available():
    source.write_text(re.sub(r"""(['"])cuda(:0)?\1""", '"cpu"', code))
from inference import TTS
print("signatures:", inspect.signature(TTS.__init__), inspect.signature(TTS.__call__), flush=True)
tts = TTS("/tmp/is")
for i, (who, text) in enumerate(TURNS):
    t, said = time.time(), []
    sentences = text.replace("? ", "?|").replace(". ", ".|").split("|")
    parts = []
    for s in sentences:
        if parts and len(parts[-1]) + len(s) < 260: parts[-1] += " " + s
        else: parts.append(s)
    for p in parts:
        got = tts(p, speaker="Kavya" if who == "NAINA" else "Amit")
        got = got[0] if isinstance(got, tuple) else got
        said += [np.asarray(got.float().cpu() if torch.is_tensor(got) else got, np.float32).reshape(-1), np.zeros(2400, np.float32)]
    sound = np.concatenate(said); s = len(sound) / 24000
    with wave.open(f"out/indicspeak-{i}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"turn {i}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
