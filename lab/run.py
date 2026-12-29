"""Voices the last part of the episode again and joins it to the good part of the recording."""
import json, os, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, ".")
import imageio_ffmpeg, numpy as np, soundfile as sf, yaml
from ceewcast import audio
from ceewcast.llm import Gemini
from ceewcast.prompts import CLOSING

cfg = yaml.safe_load(open("config.yaml")); out = Path("lab/out4")
plan, script = (json.load(open(out / f)) for f in ("plan.json", "episode-1.json"))
say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=12)
cfg["voice"]["models"] = cfg["voice"]["models"][:1]      # the same voice model as the rest
end = Path("/tmp/end.wav")
audio.narrate({"segments": script["segments"][-1:]}, cfg["voice"], say, end, llm, closing=CLOSING.format(source="CEEW"))
ff = imageio_ffmpeg.get_ffmpeg_exe()
for src, dst, cut in ((out / "episode-1.mp3", "/tmp/a.wav", ["-t", "582.0"]), (end, "/tmp/b.wav", [])):
    subprocess.run([ff, "-y", "-loglevel", "error", "-i", str(src), *cut, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-ac", "1", dst], check=True)
a, b = (sf.read(f, dtype="float32")[0] for f in ("/tmp/a.wav", "/tmp/b.wav"))
sf.write("/tmp/e.wav", np.concatenate([a, b]), 44100)
print(audio.mp3(Path("/tmp/e.wav"), Path("/tmp/e.mp3"), plan["episodes"][0]["title"], "Green Flag"), flush=True)
shutil.move("/tmp/e.mp3", out / "episode-1-full.mp3")
