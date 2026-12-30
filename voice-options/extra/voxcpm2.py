"""VoxCPM2 (Apache 2.0): each voice is designed from a description once, then kept for every turn."""
import time, wave
import numpy as np, soundfile as sf, torch
from voxcpm import VoxCPM
from passage import DESIGN, REF, TURNS
model = VoxCPM.from_pretrained("openbmb/VoxCPM2", load_denoiser=False, optimize=False, device="cpu")
rate = model.tts_model.sample_rate
torch.manual_seed(7)
for who in REF:
    sf.write(f"/tmp/{who}.wav", model.generate(text=f"({DESIGN[who]}){REF[who]}"), rate)
    print("designed", who, flush=True)
for i, (who, text) in enumerate(TURNS):
    t = time.time()
    sound = model.generate(text=text, prompt_wav_path=f"/tmp/{who}.wav", prompt_text=REF[who], reference_wav_path=f"/tmp/{who}.wav")
    s = len(sound) / rate
    with wave.open(f"out/voxcpm2-{i}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"turn {i}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
