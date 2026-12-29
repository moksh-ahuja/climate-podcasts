"""Writes one whole episode with the real pipeline and voices it once lab/voice-it exists. Files go to lab/out4."""
import os, sys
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
cfg["script"]["writer_models"] = cfg["script"]["checker_models"] = ["mistral-large-4"]      # try Mistral on its own
src = SOURCES["ceew"]()
url = "https://www.ceew.in/publications/distributed-solar-performance-pm-kusum-india"
key = src.key(url)
rep = src.resolve(key, url)
out = Path("lab/out4"); out.mkdir(exist_ok=True)
pdf = Path("/tmp/r.pdf"); src.download(rep, pdf)
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=12, mistral_key=os.environ.get("MISTRAL_API_KEY"))
w = Writer(llm, cfg["script"], "CEEW", rep, pdf, page_texts(pdf), out)
plan = w.plan()
script = w.episode(plan, 1)
print(measure(script)[1], "spent", llm.spent, flush=True)
if VOICE:
    say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
    wav = Path("/tmp/e.wav")
    chapters = audio.narrate(script, cfg["voice"], say, wav, llm, closing=CLOSING.format(source="CEEW"))
    print(chapters, audio.mp3(wav, out / "episode-1.mp3", plan["episodes"][0]["title"], "Green Flag"))
