"""Puts PM-KUSUM's one episode in place of its three. Run from a checkout of lab: python swap.py <folder with script.json and episode.json>.
The three recordings stay in the GitHub release."""
import json, sys
from datetime import date
from pathlib import Path
sys.path.insert(0, ".")
from ceewcast import publish
KEY = "distributed-solar-performance-pm-kusum-india"
src, lib = Path(sys.argv[1]), Path("library") / KEY
script, made = (json.loads((src / f).read_text()) for f in ("script.json", "episode.json"))
state = json.loads(Path("state.json").read_text())
entry = state["reports"][KEY]
heard = {"The midday tug-of-war on a rural wire": 611, "Idle inverters, winter-only capacitors, and broken switches": 912, "What the meter can't see behind the fence": 1341}
chapters = [[heard.get(h, s), h] for s, h in made["chapters"]]
used = sorted({p for g in script["segments"] for t in g["turns"] for p in t["pages"]})
entry["episodes"] = {"1": {"title": "PM-KUSUM solar grids: Same scheme, tenfold gap in lost solar income", "guid": KEY, "published": publish.now().isoformat(),
    "link": entry["url"], "audio": made["audio"], "bytes": made["bytes"], "seconds": made["seconds"], "number": 1, "chapters": chapters,
    "notes": publish.notes("CEEW", entry["report"], script["summary"], chapters, used)}}
entry.pop("season", None)
entry["published"] = date.today().isoformat()
Path("state.json").write_text(json.dumps(state, indent=1, ensure_ascii=False))
for f in lib.glob("episode-*.json"):
    f.unlink()
(lib / "script.json").write_text(json.dumps(script, indent=1, ensure_ascii=False))
print(entry["episodes"]["1"]["notes"])
