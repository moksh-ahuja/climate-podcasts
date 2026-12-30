"""Indic Parler-TTS (Apache 2.0, sign-up needed): named Indian English voices, one sentence group at a time."""
import os, time, wave
import numpy as np, torch
from parler_tts import ParlerTTSForConditionalGeneration
from transformers import AutoTokenizer
from passage import TURNS
LOOK = {"NAINA": "Mary speaks in a warm, expressive, conversational tone with an Indian accent, at a moderate pace. The recording is very high quality, very clear audio, very close up.",
        "KABIR": "Thoma speaks in a relaxed, expressive, conversational tone with an Indian accent, at a moderate pace and a low pitch. The recording is very high quality, very clear audio, very close up."}
name = "ai4bharat/indic-parler-tts"
model = ParlerTTSForConditionalGeneration.from_pretrained(name).eval()
tok, look = AutoTokenizer.from_pretrained(name), AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
rate = model.config.sampling_rate
for i, (who, text) in enumerate(TURNS):
    torch.manual_seed(7)
    said, t, d = [], time.time(), look(LOOK[who], return_tensors="pt")
    for part in text.replace("? ", "?|").replace(". ", ".|").split("|"):
        p = tok(part, return_tensors="pt")
        with torch.inference_mode():
            said += [model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids, prompt_attention_mask=p.attention_mask).float().numpy().reshape(-1), np.zeros(rate // 6, np.float32)]
    sound = np.concatenate(said); s = len(sound) / rate
    with wave.open(f"out/parler-{i}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    print(f"turn {i}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
