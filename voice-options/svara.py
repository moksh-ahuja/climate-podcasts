"""Svara, an open model with Indian English voices (Apache 2.0). It speaks one turn at a time."""
import time, wave
import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from snac import SNAC
from passage import TURNS
name = "kenpath/svara-tts-v1"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.bfloat16).eval()
snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
torch.manual_seed(7)
for i, (who, text) in enumerate(TURNS):
    ids = [128259] + tok(f"English ({'Female' if who == 'NAINA' else 'Male'}): {text}").input_ids + [128009, 128260, 128261, 128257]
    t = time.time()
    with torch.inference_mode():
        got = model.generate(torch.tensor([ids]), max_new_tokens=2600, do_sample=True, temperature=0.75, top_p=0.9, top_k=40, repetition_penalty=1.1, eos_token_id=128258)[0, len(ids):].tolist()
    codes = [c - 128266 for c in got if c >= 128266]
    a, b, c = [], [], []
    for f in range(0, len(codes) // 7 * 7, 7):
        x = [codes[f + k] - 4096 * k for k in range(7)]
        if min(x) < 0 or max(x) > 4095: continue
        a.append(x[0]); b += [x[1], x[4]]; c += [x[2], x[3], x[5], x[6]]
    if not a:
        print(i, "no speech", got[:20], flush=True); continue
    with torch.inference_mode():
        sound = snac.decode([torch.tensor([v]) for v in (a, b, c)])[0, 0].numpy()
    with wave.open(f"out/svara-{i}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    took, s = time.time() - t, len(sound) / 24000
    print(f"turn {i}: {s:.1f} s of speech in {took:.0f} s, {took / s:.1f} s per second", flush=True)
