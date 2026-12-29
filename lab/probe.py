"""Which text models can the Gemini key still use today? One tiny request each, except the ones known to be used up."""
import os, re, requests
H = {"x-goog-api-key": os.environ["GEMINI_API_KEY"]}
B = "https://generativelanguage.googleapis.com/v1beta/"
ms = requests.get(B + "models?pageSize=1000", headers=H, timeout=60).json()["models"]
print("all:", " ".join(m["name"][7:] for m in ms), flush=True)
for m in ms:
    n = m["name"][7:]
    if "generateContent" not in m.get("supportedGenerationMethods", []) or re.search("tts|image|audio|live|embed|robot|computer|transcribe|lyria|veo|banana|research|3.8-flash|3.6-flash|3.5-flash$|flash-latest$|3.7", n):
        continue
    try:
        r = requests.post(B + f"models/{n}:generateContent", headers=H, timeout=60, json={"contents": [{"parts": [{"text": "Say hi."}]}]})
        print(n, m.get("inputTokenLimit"), m.get("outputTokenLimit"), r.status_code, "" if r.ok else re.sub(r"\s+", " ", r.text)[60:200], re.findall(r'"quota(?:Id|Value)": "([^"]*)', r.text), flush=True)
    except requests.RequestException as e:
        print(n, type(e).__name__, flush=True)
