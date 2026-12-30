"""Records the three PM-KUSUM episodes again, from their published scripts, now that each says what it is about.
Parts are kept in the Actions cache, so a run that uses up the day's free recordings is carried on by the next one.
Finished episodes go to the report's release under a new name. The feed does not change."""
import hashlib, json, os, shutil, sys
from pathlib import Path
sys.path.insert(0, ".")
import yaml
from ceewcast import audio, publish
from ceewcast.llm import Gemini, LLMError, QuotaExhausted
from ceewcast.prompts import CLOSING

audio.WORDS_PER_REQUEST = 640
KEY, cfg = "distributed-solar-performance-pm-kusum-india", yaml.safe_load(open("config.yaml"))
folder, out, work = Path("library") / KEY, Path("lab/out6"), Path("rerecord")
(work / "parts").mkdir(parents=True, exist_ok=True)
plan = json.loads((folder / "plan.json").read_text())
say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
main, lite = cfg["voice"]["models"]
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=6)
releases = publish.Releases(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"])
for n, model in ((2, lite), (3, lite), (1, main)):            # each by the model that voiced it the first time
    done = out / f"episode-{n}.json"
    if done.exists():
        continue
    voice = {**cfg["voice"], "models": [model]}
    script = json.loads((folder / f"episode-{n}.json").read_text())
    opening = out / f"opening-{n}.flac"
    if opening.exists():                                       # recorded earlier the same evening
        request = audio.speech_request(audio.parts_of(script["segments"][0])[0], voice, say)
        name = hashlib.sha256(json.dumps([model, request], sort_keys=True).encode()).hexdigest()[:20]
        shutil.copy(opening, work / "parts" / f"{name}.flac")
    print("episode", n, model, flush=True)
    wav, mp3 = work / f"{n}.wav", work / f"{KEY}-{n}-v2.mp3"
    try:
        chapters = audio.narrate(script, voice, say, wav, llm, closing=CLOSING.format(source="CEEW"))
    except (QuotaExhausted, LLMError) as e:
        print(" stopped:", type(e).__name__, e, len(list((work / "parts").iterdir())), "parts kept", flush=True)
        continue
    title = f"{plan['short_title']} {n}/3: {plan['episodes'][n - 1]['title']}"
    seconds = audio.mp3(wav, mp3, title, cfg["show"]["title"])
    address = releases.upload(KEY, KEY, "", mp3)
    done.write_text(json.dumps({"audio": address, "bytes": mp3.stat().st_size, "seconds": seconds, "chapters": chapters}))
    wav.unlink(); mp3.unlink()
    print(" finished", address, seconds, flush=True)
# go
