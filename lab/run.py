"""Checks what the key, the voices and CEEW's site allow from GitHub's machines."""
import json, os
import requests
B = "https://generativelanguage.googleapis.com/v1beta"
s = requests.Session()
key = os.environ.get("GEMINI_API_KEY", "")
print("key present:", bool(key))
s.headers["x-goog-api-key"] = key
r = s.get(f"{B}/models", params={"pageSize": 1000}, timeout=60)
print("models", r.status_code)
if r.ok:
    print([m["name"][7:] for m in r.json()["models"] if any(w in m["name"] for w in ("flash", "tts", "transcribe"))])
else:
    print(r.text[:400])
for q in ({"region_code": "IN", "page_size": 1000}, {"accent": "Indian", "page_size": 1000}):
    r = s.get(f"{B}/voices", params=q, timeout=60)
    print("voices", q, r.status_code, r.text[:300] if not r.ok else len(r.json().get("voices", [])))
    if r.ok:
        json.dump(r.json(), open(f"lab/voices-{'region' if 'region_code' in q else 'accent'}.json", "w"), indent=1, ensure_ascii=False)
for u in ("https://www.ceew.in/sitemap.xml", "https://www.ceew.in/publications"):
    r = requests.get(u, headers={"User-Agent": "Mozilla/5.0 (podcast feed builder)"}, timeout=60)
    print(u, r.status_code, len(r.content))
