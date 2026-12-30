"""Can a model that hears two takes of the same passage tell the one a listener liked from the one they found flat?
Known: live1 is liked, new1 is disliked. Each pair is asked in both orders, as judges tend to favour a position."""
import base64, json, os, sys
sys.path.insert(0, ".")
from ceewcast.llm import Gemini, LLMError, QuotaExhausted

llm = Gemini(os.environ["GEMINI_API_KEY"])
S, N = {"type": "string"}, {"type": "number"}
SCHEMA = {"type": "object", "properties": {k: S if k in ("differences", "better") else N for k in ("differences", "first", "second", "better")},
          "required": ["differences", "first", "second", "better"]}
ASK = """Two recordings of nearly the same passage from a podcast, by the same two Indian English voices. Judge only the delivery, not the words or the sound quality.
Which would you rather listen to for twenty minutes? Listen for intonation that follows the meaning, stress on the word that matters, questions that sound asked, replies that sound like a
reaction, and natural changes of pace, against sing-song, flat, over-acted, hesitant or read-aloud delivery. Describe the differences with the moments you heard them.
Then score first and second from 0 to 10, and say which is better: "first" or "second"."""
clip = lambda n: {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(open(f"lab/pairs/{n}.mp3", "rb").read()).decode()}}
for models in (["gemini-3.6-flash"], ["gemini-3.5-flash"], ["gemini-3.8-flash"]):
    for a, b in (("live1", "new1"), ("new1", "live1"), ("live2", "lite2"), ("lite2", "live2"), ("main2", "lite2"), ("lite2", "main2")):
        body = {"contents": [{"role": "user", "parts": [{"text": "First:"}, clip(a), {"text": "Second:"}, clip(b), {"text": ASK}]}],
                "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": SCHEMA, "temperature": 0}}
        try:
            r = llm.send(models, body, lambda ps: json.loads("".join(p.get("text", "") for p in ps if not p.get("thought"))), stand_in=False)
            print(models[0], "first", a, r["first"], "second", b, r["second"], "BETTER", a if r["better"] == "first" else b, "|", r["differences"][:700], flush=True)
        except QuotaExhausted:
            print(models[0], "quota", flush=True); break
        except LLMError as e:
            print(models[0], a, b, str(e)[:150], flush=True)
