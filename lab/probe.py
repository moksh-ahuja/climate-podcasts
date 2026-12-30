"""Fire drill on GitHub itself: a refused key and withdrawn models, with real alerts."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
import yaml
from ceewcast import __main__ as app, alerts
from ceewcast.llm import Gemini

print(subprocess.run([sys.executable, "-m", "pytest", "-q", "tests"], capture_output=True, text=True).stdout[-300:], flush=True)
key = os.environ["GEMINI_API_KEY"]

print("--- 1. refused key, whole program", flush=True)
real = Path.cwd()
work = Path(tempfile.mkdtemp())
subprocess.run(["cp", "-r", "ceewcast", "config.yaml", "listener-notes.md", str(work)], check=True)
for i in (1, 2):
    r = subprocess.run([sys.executable, "-m", "ceewcast", "run"], cwd=work, env={**os.environ, "GEMINI_API_KEY": "not-a-key"}, capture_output=True, text=True)
    print("exit", r.returncode, r.stdout[-700:], r.stderr[-300:], flush=True)
    state = json.loads((work / "state.json").read_text())
    print("problems", json.dumps(state["problems"])[:900], flush=True)

print("--- 2. key back: the issue closes", flush=True)
alerts.solved(state, "key")
alerts.report(state)
print("problems", state["problems"], flush=True)

print("--- 3. every named model has gone", flush=True)
llm = Gemini(key)
print(llm.alternatives(), llm.alternatives(voices=True), flush=True)
try:
    print(llm.ask(["gemini-1.0-gone", "gemini-2.5-flash"], "", "Answer with a word.", {"type": "object", "properties": {"word": {"type": "string"}}, "required": ["word"]}))
except Exception as e:
    print(type(e).__name__, e)
print("gone", llm.gone, "stand-ins", llm.stand_ins, flush=True)
