"""Open models on this machine's processor, through audio.cpp. Prints how long each takes for a second of speech."""
import os, subprocess, sys, time, wave
from pathlib import Path
from huggingface_hub import hf_hub_download
from passage import DESIGN, REF, TURNS
which, cli = sys.argv[1], sys.argv[2]
out, refs = Path("out"), Path("refs")
out.mkdir(exist_ok=True); refs.mkdir(exist_ok=True)
def length(p):
    with wave.open(str(p)) as w: return w.getnframes() / w.getframerate()
def get(repo, file): return hf_hub_download(repo, file, local_dir="models")
def run(path, *args):
    t = time.time()
    r = subprocess.run([cli, "--backend", "cpu", "--threads", str(os.cpu_count()), *args, "--out", str(path)], capture_output=True, text=True)
    took = time.time() - t
    if r.returncode or not Path(path).exists():
        print(path, "FAILED", r.returncode, r.stdout[-1500:], r.stderr[-2500:], flush=True); return
    print(f"{path}: {length(path):.1f} s of speech in {took:.0f} s, {took / length(path):.1f} s per second", flush=True)
MAIN = "audio-cpp/audio.cpp-gguf"
if which == "qwen":
    m = get(MAIN, "Qwen3-TTS-12Hz-1.7B-VoiceDesign-GGUF/qwen3-tts-12hz-1.7b-voicedesign-q8_0.gguf")
    for who in REF:
        run(refs / f"{who}.wav", "--task", "vdes", "--family", "qwen3_tts", "--model", m, "--text", REF[who], "--instruct", DESIGN[who], "--language", "English", "--seed", "7")
    b = get(MAIN, "Qwen3-TTS-12Hz-1.7B-Base-GGUF/qwen3-tts-12hz-1.7b-base-q8_0_v2.gguf")
    for i, (who, text) in enumerate(TURNS):
        run(out / f"qwen-{i}.wav", "--task", "clon", "--family", "qwen3_tts", "--model", b, "--text", text, "--voice-ref", str(refs / f"{who}.wav"), "--reference-text", REF[who], "--language", "English", "--seed", "7")
else:
    n = {"NAINA": 1, "KABIR": 2}
    samples = "voice_samples=" + ",".join(str(refs / f"{w}.wav") for w in n)
    if which == "moss":
        m = get("christopherthompson81/MOSS-TTSD-GGUF", "moss_ttsd_q8_0_codec_f16.gguf")
        run(out / "moss.wav", "--task", "clon", "--family", "moss_ttsd", "--model", m, "--language", "English", "--request-option", samples,
            "--request-option", "reference_text=" + " ".join(f"[S{n[w]}] {REF[w]}" for w in n), "--text", " ".join(f"[S{n[w]}] {t}" for w, t in TURNS), "--seed", "7")
    else:
        m = get(MAIN, "VibeVoice-1.5B-GGUF/vibevoice-1.5b-q8_0.gguf") if which == "vibe15" else get("audio-cpp/VibeVoice-7B-GGUF", "vibevoice-7b-q8_0.gguf")
        run(out / f"{which}.wav", "--task", "tts", "--family", "vibevoice", "--model", m, "--text", "\n".join(f"Speaker {n[w]}: {t}" for w, t in TURNS), "--request-option", samples)
