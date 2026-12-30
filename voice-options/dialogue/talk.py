"""Both hosts in one take, by a model made for dialogue."""
import os, re, subprocess, sys, time, wave
from pathlib import Path
Path("out").mkdir(exist_ok=True)
import numpy as np, soundfile as sf
from huggingface_hub import hf_hub_download
from passage import TURNS
which = sys.argv[1]
def arctic(v):
    """About 14 seconds of one ARCTIC speaker, and what is said."""
    home = Path(f"/tmp/refs/cmu_us_{v}_arctic")
    lines = dict(re.findall(r'\(\s*(\S+)\s+"(.*?)"\s*\)', (home / "etc/txt.done.data").read_text()))
    sound, said, rate = [], [], 16000
    for name in sorted(lines)[2:]:
        s, rate = sf.read(home / "wav" / f"{name}.wav", dtype="float32")
        sound += [s, np.zeros(rate // 5, np.float32)]; said.append(lines[name])
        if sum(map(len, sound)) > 14 * rate: break
    sf.write(f"/tmp/refs/{v}.wav", np.concatenate(sound), rate)
    return f"/tmp/refs/{v}.wav", " ".join(said)
woman, woman_says = arctic("slp"); man, man_says = arctic("ksp")
n = {"NAINA": 1, "KABIR": 2}
cli = next(p for p in Path("/tmp/a/build").rglob("audiocpp_cli") if p.is_file())
if which == "moss":
    m = hf_hub_download("christopherthompson81/MOSS-TTSD-GGUF", "moss_ttsd_q8_0_codec_f16.gguf", local_dir="/tmp/m")
    args = ["--task", "clon", "--family", "moss_ttsd", "--language", "English", "--seed", "7", "--request-option", f"voice_samples={woman},{man}",
            "--request-option", f"reference_text=[S1] {woman_says} [S2] {man_says}", "--text", " ".join(f"[S{n[w]}] {t}" for w, t in TURNS)]
else:
    m = hf_hub_download("audio-cpp/audio.cpp-gguf", "VibeVoice-1.5B-GGUF/vibevoice-1.5b-q8_0.gguf", local_dir="/tmp/m") if which == "vibe15" else hf_hub_download("audio-cpp/VibeVoice-7B-GGUF", "vibevoice-7b-q8_0.gguf", local_dir="/tmp/m")
    args = ["--task", "tts", "--family", "vibevoice", "--request-option", f"voice_samples={woman},/tmp/refs/samuel.wav", "--text", "\n".join(f"Speaker {n[w]}: {t}" for w, t in TURNS)]
out, t = Path(f"out/{which}-0.wav"), time.time()
r = subprocess.run([str(cli), "--backend", "cpu", "--threads", str(os.cpu_count()), "--model", m, *args, "--out", str(out)], capture_output=True, text=True)
if r.returncode or not out.exists():
    print("FAILED", r.returncode, r.stdout[-2000:], r.stderr[-3000:]); sys.exit(1)
s = sf.info(str(out)).duration
print(f"{which}: {s:.1f} s of speech in {time.time() - t:.0f} s, {(time.time() - t) / s:.1f} s per second", flush=True)
