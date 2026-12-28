"""Writes one episode with the real pipeline and voices its opening."""
import json, os, sys, traceback
from pathlib import Path
sys.path.insert(0, ".")
import yaml
from ceewcast import audio
from ceewcast.llm import Gemini
from ceewcast.pdf import page_texts
from ceewcast.sources import SOURCES
from ceewcast.writer import Writer, measure, numbered

cfg = yaml.safe_load(open("config.yaml"))
src = SOURCES["ceew"]()
url = "https://www.ceew.in/publications/distributed-solar-performance-pm-kusum-india"
key = src.key(url)
rep = src.resolve(key, url)
out = Path("lab/out"); out.mkdir(exist_ok=True)
pdf = Path("/tmp/r.pdf"); src.download(rep, pdf)
llm = Gemini(os.environ["GEMINI_API_KEY"])
w = Writer(llm, cfg["script"], "CEEW", rep, pdf, page_texts(pdf), out)
plan = w.plan()
print(json.dumps(plan["episodes"], indent=1))
try:
    script = w.episode(plan, 1)
except Exception:
    traceback.print_exc(); print("spent", llm.spent); raise
print(measure(script)[1], "spent", llm.spent)
(out / "episode-1.txt").write_text(numbered(script))
say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
print(say)
first = {"segments": script["segments"][:1]}
for name, n, k in (("a", "en-in-podcaster-11", "en-in-podcaster-7"), ("b", "en-in-podcaster-4", "en-in-podcaster-3")):
    try:
        wav = Path(f"/tmp/{name}.wav")
        audio.narrate(first, {**cfg["voice"], "NAINA": n, "KABIR": k}, say, wav, llm)
        print(name, audio.mp3(wav, out / f"{name}.mp3", "Sample", cfg["show"]["title"]))
    except Exception:
        traceback.print_exc()
# run 3
# run 4
