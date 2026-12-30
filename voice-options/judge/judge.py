"""Can an open model that hears audio tell the live episode from samples a listener rejected? If so, it can screen new samples."""
import subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from huggingface_hub import hf_hub_download
cli = next(p for p in Path("/tmp/a/build").rglob("audiocpp_cli") if p.is_file())
model = hf_hub_download("audio-cpp/Audio-Flamingo-GGUF", "audio-flamingo-next-q8_0.gguf", local_dir="/tmp/m")
ASK = ("Two podcast hosts are talking. Judge only the delivery, not the words or the sound quality. Listen for intonation that follows the meaning, stress on the word that matters, "
       "questions that sound asked, and replies that sound like a reaction, against flat, sing-song, robotic or read-aloud delivery. "
       "Describe what you hear in two sentences, then end with one line: SCORE: a number from 0 (robotic) to 10 (two real people talking).")
clips = Path("/tmp/clips"); clips.mkdir()
for n in sys.argv[1:]:
    parts = [n] if n.endswith(".mp3") else sorted(map(str, Path("voice-options/results").glob(f"{n}-[0-9].wav")))
    if not parts: print(n, "missing"); continue
    name = Path(n).stem; sound = []
    for p in parts:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-t", "72", "-ac", "1", "-ar", "16000", "/tmp/one.wav"], check=True)
        sound += [sf.read("/tmp/one.wav")[0], np.zeros(5600)]
    x = np.concatenate(sound); sf.write(clips / f"{name}.wav", x * 0.7 / np.abs(x).max(), 16000)
    for seed in ("1", "2"):
        r = subprocess.run([str(cli), "--task", "asr", "--family", "audio_flamingo", "--model", model, "--backend", "cpu", "--threads", "4", "--audio", str(clips / f"{name}.wav"), "--seed", seed,
                            "--request-option", "instruct=" + ASK, "--request-option", "max_tokens=200", "--text-out", "/tmp/a.txt"], capture_output=True, text=True)
        print(name, seed, "|", Path("/tmp/a.txt").read_text().strip().replace("\n", " ") if r.returncode == 0 else (r.stdout + r.stderr)[-800:], flush=True)
