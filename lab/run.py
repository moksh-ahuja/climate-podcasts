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
script = w.episode(plan, 1)
for n in range(2, len(plan['episodes']) + 1):
    print('episode', n, measure(w.episode(plan, n))[1], 'spent', llm.spent, flush=True)
print(plan["argument"], measure(script)[1], "spent", llm.spent, flush=True)
if VOICE:
    say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
    wav = Path("/tmp/e.wav")
    chapters = audio.narrate(script, cfg["voice"], say, wav, llm, closing=CLOSING.format(source="CEEW"))
    print(chapters, audio.mp3(wav, Path("/tmp/e.mp3"), plan["episodes"][0]["title"], "Green Flag"))
    shutil.move("/tmp/e.mp3", out / "episode-1.mp3")      # only once finished, as the log saver commits whatever it sees
# rewrite with the report at hand
# check again with simpler corrections, then voice
