"""Three takes of episode 1's opening with the introduction, by the model and settings that made the live one.
To run it, copy it over lab/run.py and push to trial after 08:00 UTC, when the voice allowance resets. Takes go to lab/takes."""
import json, os, shutil, sys
from pathlib import Path
sys.path.insert(0, ".")
import soundfile as sf
import yaml
from ceewcast import audio
from ceewcast.llm import Gemini, LLMError, QuotaExhausted

audio.WORDS_PER_REQUEST = 640
N, TAKES, MODEL = 1, 3, "gemini-3.8-flash-tts"       # episodes 2 and 3 went live in gemini-3.8-flash-lite-tts
voice = yaml.safe_load(open("config.yaml"))["voice"]
folder, out = Path("library/distributed-solar-performance-pm-kusum-india"), Path("lab/takes")
out.mkdir(exist_ok=True)
plan = json.loads((folder / "plan.json").read_text())
say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
turns = audio.parts_of(json.loads((folder / f"episode-{N}.json").read_text())["segments"][0])[0]
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=6)
for i in range(1, TAKES + 1):
    path = out / f"episode-{N}-take-{i}.flac"
    if path.exists():
        continue
    print("episode", N, "take", i, MODEL, flush=True)
    try:
        sound = audio._part(llm, MODEL, voice["listener"], turns, voice, say, Path(f"/tmp/parts-{N}-{i}"))
    except (QuotaExhausted, LLMError) as e:
        print(" stopped:", type(e).__name__, e, flush=True)
        break
    sf.write("/tmp/take.flac", sound, audio.RATE)
    shutil.move("/tmp/take.flac", path)
