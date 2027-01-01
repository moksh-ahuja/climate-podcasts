"""PM-KUSUM as one episode. Checks the script against the report and for repeats, and records it if nothing serious is found.
To run it, copy it over lab/run.py and push to trial. Results go to lab/single, the audio to the report's release. The feed does not change."""
import json, os, sys
from pathlib import Path
sys.path.insert(0, ".")
import yaml
from ceewcast import audio, prompts as P, publish
from ceewcast.llm import Gemini, LLMError, QuotaExhausted
from ceewcast.pdf import page_texts
from ceewcast.sources import SOURCES
from ceewcast.writer import Writer, numbered, shared, turns_of

KEY, cfg = "distributed-solar-performance-pm-kusum-india", yaml.safe_load(open("config.yaml"))
out, work = Path("lab/single"), Path("rerecord")
work.mkdir(exist_ok=True)
script = json.loads((out / "script.json").read_text())
plan = json.loads((Path("library") / KEY / "plan.json").read_text())
llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=8)
verdict = out / "verdict.json"
if not verdict.exists():
    source = SOURCES["ceew"]()
    report = source.resolve(KEY, f"https://www.ceew.in/publications/{KEY}")
    pdf = Path("/tmp/r.pdf")
    source.download(report, pdf)
    w = Writer(llm, {**cfg["script"], "show": "Above Normal"}, "CEEW", report, pdf, page_texts(pdf), out)
    findings = "\n".join(f"- {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in plan["evidence"] if e["kind"] == "finding")
    parts = [{"segments": script["segments"][a:b]} for a, b in ((0, 4), (4, 7), (7, 12))]
    issues, first = [], 0
    for n, part in enumerate(parts, 1):
        hard, soft = w._figures(part)
        v = w._ask("checker_models", P.CHECK.format(n=n, total=3, show="Above Normal", flags="\n".join(f"- turn {i}: {m}" for i, m in hard + soft) or "(none)",
                   findings=findings, script=numbered(part)), P.CHECK_SCHEMA, temperature=0)
        issues += [{**x, "turn": x["turn"] + first, "text": turns_of(part)[x["turn"] - 1]["text"]} for x in v["issues"]]
        first += len(turns_of(part))
    v = w._ask("checker_models", P.REPEATS.format(shared=shared(parts), script=numbered(script)), P.REPEATS_SCHEMA, report=False, temperature=0)
    verdict.write_text(json.dumps({"issues": issues, **v}, indent=1, ensure_ascii=False))
v = json.loads(verdict.read_text())
serious = [x for x in v["issues"] + v["repeats"] if x["severity"] != "minor"]
print(len(v["issues"]), "issues,", len(v["repeats"]), "repeats,", len(serious), "serious", flush=True)
if serious and not (out / "approved").exists():
    sys.exit("not recorded")
say = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
wav, mp3 = work / "k.wav", work / f"{KEY}.mp3"
try:
    chapters = audio.narrate(script, cfg["voice"], say, wav, llm, closing=P.CLOSING.format(source="CEEW"))
except (QuotaExhausted, LLMError) as e:
    sys.exit(f"stopped: {type(e).__name__} {e}, {len(list((work / 'parts').glob('*.flac')))} recordings kept")
seconds = audio.mp3(wav, mp3, "PM-KUSUM solar grids: Same scheme, tenfold gap in lost solar income", cfg["show"]["title"])
address = publish.Releases(os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]).upload(KEY, KEY, "", mp3)
(out / "episode.json").write_text(json.dumps({"audio": address, "bytes": mp3.stat().st_size, "seconds": seconds, "chapters": chapters}, indent=1))
print("finished", address, seconds, flush=True)
# 1 January: the corrected parts and the last one
