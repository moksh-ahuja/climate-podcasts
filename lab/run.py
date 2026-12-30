"""Writes and voices one whole episode with the real pipeline. Files go to lab/out5."""
import os, shutil, sys
from pathlib import Path
sys.path.insert(0, ".")
import yaml
from ceewcast import audio
from ceewcast.llm import Gemini
from ceewcast.pdf import page_texts
from ceewcast.prompts import CLOSING
from ceewcast.sources import SOURCES
from ceewcast.writer import Writer, measure

VOICE = os.path.exists("lab/voice-it")      # added once the script has been read and approved
cfg = yaml.safe_load(open("config.yaml"))
src = SOURCES["ceew"]()
url = "https://www.ceew.in/publications/distributed-solar-performance-pm-kusum-india"
key = src.key(url)
print("start", flush=True)
rep = src.resolve(key, url)
print("page read", flush=True)
out = Path("lab/out5"); out.mkdir(exist_ok=True)
pdf = Path("/tmp/r.pdf"); src.download(rep, pdf)
print("PDF downloaded", flush=True)
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=12)
w = Writer(llm, cfg["script"], "CEEW", rep, pdf, page_texts(pdf), out)
plan = w.plan()
# does the stricter check catch the faults a listener's question exposed in the earlier version?
import json
from ceewcast import prompts as P
from ceewcast.writer import numbered
found = "\n".join(f"- {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in plan["evidence"] if e["kind"] == "finding")
old = json.load(open(out / "episode-1-v2.json"))
seen = w._ask("checker_models", P.CHECK.format(flags="(none)", findings=found, script=numbered(old)), P.CHECK_SCHEMA, temperature=0)
json.dump(seen, open(out / "check-of-v2.json", "w"), ensure_ascii=False, indent=1)
print("old version:", len(seen["issues"]), "issues", flush=True)
script = w.episode(plan, 1)
print(plan["argument"], measure(script)[1], "spent", llm.spent, flush=True)
if VOICE:
    say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
    wav = Path("/tmp/e.wav")
    chapters = audio.narrate(script, cfg["voice"], say, wav, llm, closing=CLOSING.format(source="CEEW"))
    print(chapters, audio.mp3(wav, Path("/tmp/e.mp3"), plan["episodes"][0]["title"], "Green Flag"))
    shutil.move("/tmp/e.mp3", out / "episode-1.mp3")      # only once finished, as the log saver commits whatever it sees
# rewrite with the report at hand
# check again with simpler corrections, then voice
