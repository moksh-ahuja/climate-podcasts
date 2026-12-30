"""Maya 2 Native (Apache 2.0) without a graphics card: its plain decoder instead of its CUDA engine, with the engine's sampling settings."""
import json, os, sys, time, wave
from pathlib import Path
sys.path.insert(0, os.environ["MAYA"])
import numpy as np, torch, yaml
from passage import TURNS
from maya3 import hub
from maya3.prompt import MODES, VoiceRegistry, load_named_voices, DEFAULT_BUILDER
from maya3.text import normalise_text
from scripts import s2_serve_controls as S
from transformers import MimiModel
from tts.data.packing_v2 import PackerV2
from tts.model.load_s3 import load_model_for_eval
from tts.tokens import AEOS_CLASS

name, woman, man = sys.argv[1:4]
torch.set_num_threads(os.cpu_count()); torch.manual_seed(7)
flags = open("/proc/cpuinfo").read()
dtype = torch.bfloat16 if "avx512_bf16" in flags or "amx_bf16" in flags else torch.float32
got = hub.resolve("maya-research/maya2-native")
root = Path(os.environ["MAYA"])
model, _ = load_model_for_eval(got["ckpt"], device="cpu", dtype=dtype, cfg={"model": {"backbone": got["backbone_dir"], "attn": "sdpa"}, "data": {"max_tokens": 8192}},
                               config=str(root / "configs/s3_fresh_v1.yaml"), amortize_frac=1.0, require_anchor=True, verbose=False)
model.depth.float()
packer = PackerV2(model.backbone.tokenizer, model.backbone.token_ids, max_tokens=8192)
prior = S.load_prior(str(root / "configs/text_frames_prior.json"))
mimi = MimiModel.from_pretrained(got["mimi_dir"]).eval()
voices = VoiceRegistry(); load_named_voices(voices, got["voices_json"])
print("loaded", dtype, flush=True)

@torch.inference_mode()
def speak(voice, text):
    use_icl, use_mem = MODES[voice.mode]
    builder = voice.builder or DEFAULT_BUILDER
    voice.prefix = builder.prefix(packer, voice)
    voice.spk_refs = np.asarray(voice.ecapa, np.float32).reshape(1, 192) if voice.ecapa is not None else np.zeros((1, 192), np.float32)
    mem = model.depth.spk_memory(torch.as_tensor(voice.spk_refs)[None], "ecapa", null_mask=torch.tensor([not use_mem]))
    mask = torch.ones(1, 1, dtype=torch.bool)
    emb, _ = S.prompt_from_example(builder.example(packer, voice, text, "en"), model, "cpu", dtype, 32)
    likely, spread = S.expected_frames(prior, "en", len(text))
    cap, least = int(2 * (likely + spread) + 40), max(4, int(0.5 * likely))
    h, past = model.backbone(emb.to(dtype), use_cache=True)
    h, frames, recent, hazard = h[:, -1], [], [], 0.0
    for t in range(cap):
        logits = model.backbone.cb0_logits(h).float()[0].clone()
        for c in set(recent[-12:]): logits[c] -= 0.8
        logits /= 0.9
        logits[logits < logits.topk(64).values[-1]] = -float("inf")
        p = logits.softmax(-1); end = float(p[AEOS_CLASS])
        if t >= least:
            hazard = 1 - (1 - hazard) * (1 - end)
            if int(p.argmax()) == AEOS_CLASS or end >= 0.35 or hazard >= 0.6: break
        p[AEOS_CLASS] = 0
        first = int(torch.multinomial(p / p.sum(), 1)); recent.append(first)
        frame = S.depth_generate(model.depth, h.float(), torch.tensor([first]), mem, 32, 0.7, 64, 0.0, mask)[0]
        frames.append(frame)
        h, past = model.backbone(model.audio_in.frames(frame[None, :], frame.shape[0])[None].to(dtype), past_key_values=past, use_cache=True)
        h = h[:, -1]
        if t == 25: print("  first 2 s of speech made", flush=True)
    return mimi.decode(torch.stack(frames, -1)[None].long())[0][0, 0].float().numpy()

for i, (who, text) in enumerate(TURNS):
    t, voice = time.time(), voices.get(woman if who == "NAINA" else man)
    pieces = S.split_text(normalise_text(text, "en"), "en", prior, 20.0)
    sound = np.concatenate([x for p in pieces for x in (speak(voice, p), np.zeros(3600, np.float32))])
    with wave.open(f"out/{name}-{i}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes((np.clip(sound, -1, 1) * 32767).astype("<i2").tobytes())
    s = len(sound) / 24000
    print(f"turn {i} {voice.id} ({voice.mode}): {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
