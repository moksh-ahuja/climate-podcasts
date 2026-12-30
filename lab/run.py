"""Voices the openings of the three PM-KUSUM episodes again, now that they name the show. Files go to lab/out6."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, ".")
import soundfile as sf
import yaml
from ceewcast import audio
from ceewcast.llm import Gemini

audio.WORDS_PER_REQUEST = 640      # keeps each opening in one piece, as it was
cfg = yaml.safe_load(open("config.yaml"))
voice, model = cfg["voice"], cfg["voice"]["models"][1]
folder, out = Path("library/distributed-solar-performance-pm-kusum-india"), Path("lab/out6")
out.mkdir(exist_ok=True)
plan = json.loads((folder / "plan.json").read_text())
say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=6)
for n in (2, 3):         # these two were voiced by the second model on the day
    path = out / f"opening-{n}.flac"
    if path.exists():
        continue
    print("episode", n, model, flush=True)
    seg = json.loads((folder / f"episode-{n}.json").read_text())["segments"][0]
    parts = audio.parts_of(seg)
    assert len(parts) == 1, len(parts)
    sound = audio._part(llm, model, voice["listener"], parts[0], voice, say, Path("/tmp/parts"))
    sf.write("/tmp/o.flac", sound, audio.RATE)
    os.replace("/tmp/o.flac", path) if os.stat("/tmp").st_dev == os.stat("lab").st_dev else __import__("shutil").move("/tmp/o.flac", path)
# go
