"""The passage by Google's Live models, whose free limit is separate from the show's two voice models. Those two are never called here.
Each host has a session of their own, and hears what the other said before answering."""
import asyncio, base64, json, os, re, time, urllib.request, wave
from pathlib import Path
import websockets
from passage import TURNS
KEY = os.environ.pop("GEMINI_API_KEY"); HEAD = {"x-goog-api-key": KEY}
HOST = "generativelanguage.googleapis.com"
out = Path("out"); out.mkdir(exist_ok=True)
def say(*a): print(*(str(x).replace(KEY, "***") for x in a), flush=True)
def get(path): return json.load(urllib.request.urlopen(urllib.request.Request(f"https://{HOST}/v1beta/{path}", headers=HEAD), timeout=60))
try:
    models, page = [], ""
    while True:
        r = get("models?pageSize=200" + (f"&pageToken={page}" if page else "")); models += r.get("models", []); page = r.get("nextPageToken")
        if not page: break
    live = [m["name"].split("/")[1] for m in models if "bidiGenerateContent" in m.get("supportedGenerationMethods", [])]
    say("live models:", live); say("voice models:", [m["name"] for m in models if "tts" in m["name"]])
except Exception as e: say("models", type(e).__name__, e); live = []
try: say("Indian voices:", re.findall(r'"(en-in-[a-z0-9-]+)"', json.dumps(get("voices?region_code=IN&pageSize=200")))[:80])
except Exception as e: say("voices", type(e).__name__, e)
VOICE = {"NAINA": "en-in-podcaster-4", "KABIR": "en-in-podcaster-3"}
WHO = {"NAINA": "Naina, a curious, warm Indian woman who has read the study", "KABIR": "Kabir, a relaxed, sceptical Indian man who asks who pays"}
HOW = ["intrigued, telling a friend a puzzle", "surprised, then thinking aloud", "granting the point warmly, then explaining", "pushing back good-naturedly"]
def setup(model, who, shape):
    voice = {"voice": VOICE[who]} if shape == "voice" else {"prebuiltVoiceConfig": {"voiceName": VOICE[who]}}
    return {"setup": {"model": f"models/{model}", "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": voice}}, "outputAudioTranscription": {},
            "systemInstruction": {"parts": [{"text": f"You are {WHO[who]}, one of two hosts of a podcast in natural Indian English, chatting with the other host, a friend. You are recording from a script. "
                "Each message gives what the other host just said and your next line. Speak your line word for word, adding, dropping and changing nothing, as if it had just occurred to you: natural, quick, expressive conversation, never read aloud. Never say anything else."}]}}}
async def speak(ws, text):
    await ws.send(json.dumps({"clientContent": {"turns": [{"role": "user", "parts": [{"text": text}]}], "turnComplete": True}}))
    pcm, heard = b"", ""
    while True:
        m = json.loads(await asyncio.wait_for(ws.recv(), 90)); c = m.get("serverContent", {})
        for p in c.get("modelTurn", {}).get("parts", []):
            if "inlineData" in p: pcm += base64.b64decode(p["inlineData"]["data"])
        heard += c.get("outputTranscription", {}).get("text", "")
        if c.get("turnComplete"): return pcm, heard
async def join(model, who):
    for shape in ("prebuilt", "voice"):
        try:
            ws = await websockets.connect(f"wss://{HOST}/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent", additional_headers=HEAD, max_size=None)
            await ws.send(json.dumps(setup(model, who, shape))); r = json.loads(await asyncio.wait_for(ws.recv(), 30))
            if "setupComplete" in r: say(model, who, "voice accepted as", shape); return ws
            say(model, who, shape, r)
        except Exception as e: say(model, who, shape, type(e).__name__, e)
async def record(model):
    ws = {w: await join(model, w) for w in VOICE}
    if None in ws.values(): return
    last = "(the episode opens with you)"
    for i, (who, text) in enumerate(TURNS):
        try: pcm, heard = await speak(ws[who], f"The other host just said: {last}\n\nHow you feel: {HOW[i]}.\n\nYour line: {text}")
        except Exception as e: say(model, i, type(e).__name__, e); return
        last = text
        with wave.open(f"out/{model}-{i}.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
        words = lambda s: re.findall(r"[a-z']+", s.lower())
        say(f"{model} turn {i}: {len(pcm) / 48000:.1f} s, {'same words' if words(heard) == words(text) else 'heard: ' + heard}")
    for w in ws.values(): await w.close()
wanted = [m for m in live if not re.search("translate|2.5|duplex", m)] or ["gemini-4-live", "gemini-3.8-live", "gemini-live-1"]
for model in wanted[:6]:
    asyncio.run(record(model)); time.sleep(5)
