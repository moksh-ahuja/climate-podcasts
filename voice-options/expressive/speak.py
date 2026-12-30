"""Models that listeners rank highest for expression. The two voices are first made up from a description by Breeze TTS 2, so no real person is copied."""
import json, os, subprocess, sys, time
from pathlib import Path
import numpy as np, soundfile as sf
from huggingface_hub import hf_hub_download
from passage import TURNS
which, out = sys.argv[1], Path("out")
out.mkdir(exist_ok=True)
cli = next(p for p in Path("/tmp/a/build").rglob("audiocpp_cli") if p.is_file())
def get(repo, name): return hf_hub_download(repo, name, local_dir="/tmp/m")
def run(path, *args):
    t = time.time()
    r = subprocess.run([str(cli), "--backend", "cpu", "--threads", str(os.cpu_count()), *args, "--out", str(path)], capture_output=True, text=True)
    if r.returncode or not Path(path).exists():
        print(path, "FAILED", r.returncode, r.stdout[-1500:], r.stderr[-2500:], flush=True); return False
    s = sf.info(str(path)).duration
    print(f"{path}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
    return True
DESIGN = {
    "NAINA": "An Indian woman in her early thirties with a natural, educated Indian English accent. Bright, warm, medium-pitched voice. She is telling a close friend something that fascinates her, animated and quick, with lively rises and falls, small pauses for effect and a smile in the voice.",
    "KABIR": "An Indian man in his late thirties with a natural, educated Indian English accent. Low, warm, slightly gravelly voice. He is reacting to a friend in a relaxed conversation, amused and a little sceptical, with expressive intonation and natural changes of pace.",
}
REF = {
    "NAINA": "So I went back to the numbers last night, and honestly? They surprised me. The plant looked fine on paper. But when you check what it actually earned, month by month, the story changes completely!",
    "KABIR": "Hang on, hang on. Who is actually paying for that? Because if the answer is the farmer, then I really don't think we should call it a success yet. Let's slow down and look at it properly.",
}
HOW = ["Telling a friend a puzzle that intrigues her, building suspense, stressing the contrast between the two places.",
       "Surprised at first, then thinking aloud and offering his own guess, casual and confident.",
       "Granting him the point warmly, then leaning in to explain, stressing the key figures.",
       "Pushing back good-naturedly, a little sceptical, as if to say come on."]
SHORT = ["[intrigued, telling a friend a puzzle]", "[surprised, then thinking aloud]", "[warmly granting the point, then explaining]", "[pushing back good-naturedly]"]
breeze = get("audio-cpp/audio.cpp-gguf", "Breeze-TTS-2-GGUF/breeze-tts-2-q8_0.gguf")
for who in REF:
    ref = out / f"{which}-ref-{who}.wav"
    if not run(ref, "--task", "vdes", "--family", "breeze_tts", "--model", breeze, "--text", REF[who], "--request-option", "instruct=" + DESIGN[who],
               "--request-option", "guidance_scale=2.0", "--request-option", "seed=11"): sys.exit(1)
ref = {w: str(out / f"{which}-ref-{w}.wav") for w in REF}
if which == "breeze":
    for i, (who, text) in enumerate(TURNS):
        run(out / f"breeze-{i}.wav", "--task", "clon", "--family", "breeze_tts", "--model", breeze, "--text", text, "--voice-ref", ref[who], "--reference-text", REF[who],
            "--request-option", "instruct=" + HOW[i], "--request-option", "guidance_scale=1.5", "--request-option", "seed=11")
    sys.exit()
Path(breeze).unlink()
n = {"NAINA": 0, "KABIR": 1}
script = "\n".join(f"<|speaker:{n[w]}|> {s} {t}" for (w, t), s in zip(TURNS, SHORT))
if which == "s2pro":
    m = get("audio-cpp/audio.cpp-gguf", "Fish-Audio-S2-Pro-GGUF/fish-audio-s2-pro-q8_0.gguf")
    refs = json.dumps([{"text": f"<|speaker:{n[w]}|> {REF[w]}", "audio": ref[w]} for w in n])
    run(out / "s2pro-0.wav", "--task", "clon", "--family", "fish_audio", "--model", m, "--text", script, "--request-option", "multi_reference_cond=" + refs,
        "--text-chunk-size", "400", "--max-tokens", "1500", "--seed", "11")
else:
    m = get("pentacoxian-dev/drama3-small-GGUF", "drama3-small-IQ3_XXS.gguf") if which == "drama3small" else get("Jmica/Drama-3-GGUF", "drama-3-backbone-8bit-experts-Q2_K.gguf")
    print("model", round(Path(m).stat().st_size / 2**30, 1), "GiB", flush=True)
    refs = json.dumps([{"text": f"<|speaker:{n[w]}|> {REF[w]}", "audio_path": ref[w]} for w in n])
    run(out / f"{which}-0.wav", "--task", "tts", "--family", "fish_drama3", "--model", m, "--text", script, "--request-option", "multi_reference_cond=" + refs,
        "--request-option", "text_chunk_size=400", "--request-option", "max_tokens=1024", "--request-option", "seed=11", "--session-option", "fish_drama3.context_length=4096",
        "--session-option", "moe_cpu_expert_layers=40", "--session-option", "moe_cpu_expert_mmap=true")
