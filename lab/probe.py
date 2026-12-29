"""Which Mistral models does the free plan really serve? One tiny request each, with the limits it reports."""
import os, time, requests
H = {"Authorization": "Bearer " + os.environ["MISTRAL_API_KEY"]}
B = "https://api.mistral.ai/v1/"
r = requests.get(B + "models", headers=H, timeout=60)
print("models", r.status_code, flush=True)
ms = {m["id"]: m for m in r.json().get("data", [])}
seen = set()
for i, m in sorted(ms.items()):
    if not m.get("capabilities", {}).get("completion_chat") or m.get("name", i) in seen:
        continue
    seen.add(m.get("name", i))
    r = requests.post(B + "chat/completions", headers=H, timeout=90, json={"model": i, "max_tokens": 20, "messages": [{"role": "user", "content": "Say hi."}]})
    lim = {k.lower(): v for k, v in r.headers.items() if "limit" in k.lower()}
    print(i, m.get("name"), m.get("max_context_length"), r.status_code, "" if r.ok else r.text[:160], lim, flush=True)
    time.sleep(1.5)
