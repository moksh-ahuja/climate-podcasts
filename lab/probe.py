"""Finds out which free models answer, and voices a short passage with several pairs of voices."""
import base64, json, os, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, ".")
import requests, yaml
from ceewcast import audio
from ceewcast.llm import Gemini
B = "https://generativelanguage.googleapis.com/v1beta/models"
H = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
def ask(m):
    t = time.time()
    try:
        r = requests.post(f"{B}/{m}:generateContent", headers=H, timeout=120, json={"contents": [{"role": "user", "parts": [{"text": "Say hello in five words."}]}]})
        return f"{m}: {r.status_code} {time.time()-t:.0f}s {'' if r.ok else ' '.join(r.text.split())[:700]}"
    except Exception as e:
        return f"{m}: {type(e).__name__}"
with ThreadPoolExecutor(4) as ex:
    for line in ex.map(ask, ["gemini-3.8-flash", "gemini-3.7-flash", "gemini-3.6-flash", "gemini-3.5-flash", "gemini-3-flash-preview", "gemini-3.5-flash-lite", "gemini-flash-latest", "gemini-2.5-flash"]):
        print(line, flush=True)
out = Path("lab/out"); out.mkdir(exist_ok=True)
cfg = yaml.safe_load(open("config.yaml"))
script = json.load(open("lab/passage.json"))
llm = Gemini(os.environ["GEMINI_API_KEY"])
for name, n, k in (("p1", "en-in-podcaster-11", "en-in-podcaster-7"), ("p2", "en-in-podcaster-4", "en-in-podcaster-3")):
    for model in cfg["voice"]["models"]:
        try:
            wav = Path(f"/tmp/{name}.wav")
            audio.narrate(script, {**cfg["voice"], "NAINA": n, "KABIR": k, "models": [model]}, {}, wav, llm)
            print(name, model, audio.mp3(wav, out / f"{name}-{'lite' if 'lite' in model else 'flash'}.mp3", "Sample", "Green Flag"), flush=True)
            break
        except Exception:
            traceback.print_exc()
# 2
