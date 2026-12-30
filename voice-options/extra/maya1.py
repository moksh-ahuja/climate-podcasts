"""Maya1 (Apache 2.0): a voice made from a description, one turn at a time."""
import os, time, wave
import numpy as np, torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from snac import SNAC
from passage import TURNS
LOOK = {"NAINA": "Realistic female voice in her 30s with an Indian accent. Warm, curious podcast host, medium pitch, conversational pacing, natural emphasis.",
        "KABIR": "Realistic male voice in his 30s with an Indian accent. Relaxed podcast host, low pitch, warm timbre, conversational pacing, slightly sceptical."}
name = "maya-research/maya1"
tok = AutoTokenizer.from_pretrained(name)
model = AutoModelForCausalLM.from_pretrained(name, torch_dtype=torch.bfloat16).eval()
snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").eval()
for i, (who, text) in enumerate(TURNS):
    torch.manual_seed(7)
    said, t = [], time.time()
    # Long turns drift, so each is read in halves at a sentence end.
    parts, sentences = [], text.replace("? ", "?|").replace(". ", ".|").split("|")
    for s in sentences:
        if parts and len(parts[-1]) + len(s) < 260: parts[-1] += " " + s
        else: parts.append(s)
    for part in parts:
        ids = [128259, 128000] + tok(f'<description="{LOOK[who]}"> {part}', add_special_tokens=False).input_ids + [128009, 128260, 128261, 128257]
        with torch.inference_mode():
            got = model.generate(torch.tensor([ids]), max_new_tokens=2048, min_new_tokens=28, do_sample=True, temperature=0.4, top_p=0.9, repetition_penalty=1.1, eos_token_id=128258, pad_token_id=128263)[0, len(ids):].tolist()
        codes = [c - 128266 for c in got if 128266 <= c <= 156937]
        a, b, c = [], [], []
        for f in range(0, len(codes) // 7 * 7, 7):
            x = [v % 4096 for v in codes[f:f + 7]]
            a.append(x[0]); b += [x[1], x[4]]; c += [x[2], x[3], x[5], x[6]]
        if a:
            with torch.inference_mode():
                said += [snac.decode([torch.tensor([v]) for v in (a, b, c)])[0, 0].numpy(), np.zeros(2400, np.float32)]
    if not said:
        print(i, "no speech", flush=True); continue
    sound = np.concatenate(said); s = len(sound) / 24000
    with wave.open(f"out/maya1-{i}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"turn {i}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
