"""Gemini over plain HTTPS, built around the free tier: small daily allowances and overloaded models."""
from __future__ import annotations

import json
import re
import time

import requests

BASE = "https://generativelanguage.googleapis.com"
MAX_PDF = 48 * 1024 * 1024


class QuotaExhausted(Exception):
    """Every model's free allowance is used up for today. Carry on tomorrow."""


class LLMError(Exception):
    pass


class Busy(LLMError):
    """The free models are overloaded. Nothing is wrong with the report, so try again later."""


class KeyRefused(LLMError):
    """The Gemini key itself is the problem, so no report can work until it is replaced."""


class ModelsGone(LLMError):
    """None of the named models can be used with this key any more: retired, renamed or no longer free."""


def newest_first(name):
    m = re.search(r"-(\d+(?:\.\d+)?)", name)
    return (-float(m[1]) if m else 0, "preview" in name, "lite" in name)      # a name without a number is usually a new line


class Gemini:
    def __init__(self, key, sleep=time.sleep, rounds=1):
        self.rounds = rounds              # how often to go round all the models when they are overloaded
        self.http = requests.Session()
        self.http.headers["x-goog-api-key"] = key
        self.sleep = sleep
        self.spent = set()
        self.asked = 0
        self.gone = {}                    # models that cannot be used any more, and why
        self.stand_ins = set()            # models used although they are not in config.yaml
        self.uploads = {}

    def upload(self, path):
        """Uploads a PDF once per run. Google keeps it for 48 hours."""
        if path in self.uploads:
            return self.uploads[path]
        data = path.read_bytes()
        if len(data) > MAX_PDF:
            return None
        start = self.http.post(f"{BASE}/upload/v1beta/files", timeout=60, json={"file": {"display_name": "report"}},
                               headers={"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                                        "X-Goog-Upload-Header-Content-Length": str(len(data)),
                                        "X-Goog-Upload-Header-Content-Type": "application/pdf"})
        self._ok(start)
        done = self.http.post(start.headers["X-Goog-Upload-URL"], data=data, timeout=180,
                              headers={"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"})
        self._ok(done)
        info = done.json()["file"]
        for _ in range(60):
            if info.get("state") != "PROCESSING":
                break
            self.sleep(5)
            r = self.http.get(f"{BASE}/v1beta/{info['name']}", timeout=60)
            self._ok(r)
            info = r.json()
        if info.get("state") != "ACTIVE":
            raise LLMError(f"Google could not process the PDF (state {info.get('state')})")
        self.uploads[path] = info["uri"]
        print(f"  report uploaded, {len(data) / 1e6:.1f} MB", flush=True)
        return info["uri"]

    @staticmethod
    def _ok(r):
        if r.status_code in (401, 403) or "API_KEY_INVALID" in r.text or "API key expired" in r.text:
            said = re.search(r'"message":\s*"([^"]*)', r.text)
            raise KeyRefused(f"Gemini refused the key: {said[1] if said else r.status_code}")
        if not r.ok:
            raise LLMError(f"Gemini returned {r.status_code}: {r.text[:500]}")

    def ask(self, models, system, prompt, schema, pdf=None, pages=None, temperature=None):
        """Returns parsed JSON matching schema."""
        parts = []
        if pdf is not None:
            uri = self.upload(pdf)
            if uri:
                parts.append({"file_data": {"mime_type": "application/pdf", "file_uri": uri}})
            else:
                parts.append({"text": "\n\n".join(f"[PDF page {i}]\n{t}" for i, t in enumerate(pages, 1))})
        parts.append({"text": prompt})
        body = {"system_instruction": {"parts": [{"text": system}]}, "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema,
                                     "maxOutputTokens": 60000}}
        if temperature is not None:
            body["generationConfig"]["temperature"] = temperature
        return self.send(models, body, lambda parts: json.loads("".join(p.get("text", "") for p in parts if not p.get("thought"))))

    def send(self, models, body, read, stand_in=True):
        """One round of the models, and more after a wait if they are overloaded: 5 minutes, then 15 each."""
        for left in reversed(range(self.rounds)):
            try:
                return self._round(models, body, read)
            except ModelsGone:
                others = self.alternatives() if stand_in else []       # audio.py chooses other voices itself
                if not others:
                    raise
                print(f"  no model in the list works any more, trying {', '.join(others)}", flush=True)
                return self._round(others, body, read, stand_in=True)
            except Busy as e:
                if not left:
                    raise
                print(f"  all busy ({e}), waiting", flush=True)
                self.sleep(300 if left == self.rounds - 1 else 900)

    def alternatives(self, voices=False):
        """Google's current models of the same sort, for when every one named in config.yaml has gone."""
        r = self.http.get(f"{BASE}/v1beta/models", params={"pageSize": 1000}, timeout=60)
        self._ok(r)
        names = [m["name"].split("/")[-1] for m in r.json().get("models", []) if "generateContent" in m.get("supportedGenerationMethods", [])]
        if voices:
            names = [n for n in names if n.startswith("gemini-") and "tts" in n]
        else:
            names = [n for n in names if n.startswith("gemini-") and not re.search("tts|image|audio|live|embed|robot|computer|transcribe|customtools|omni|latest", n)]
        return [n for n in sorted(names, key=newest_first) if n not in self.gone][:8]

    def _round(self, models, body, read, stand_in=False):
        """Tries each model in order, waiting out short limits. read turns the answer's parts into a result."""
        last = None
        for model in models:
            if model in self.spent or model in self.gone:
                continue
            for attempt in range(4):
                started = time.monotonic()
                self.asked += 1
                try:
                    r = self.http.post(f"{BASE}/v1beta/models/{model}:generateContent", json=body, timeout=540)
                except requests.RequestException as e:
                    print(f"  {model}: {type(e).__name__} after {time.monotonic() - started:.0f} s", flush=True)
                    last = Busy(f"{model}: {type(e).__name__}")
                    if attempt or isinstance(e, requests.Timeout):      # a model that hangs once will likely hang again
                        break
                    self.sleep(20 * (attempt + 1))
                    continue
                print(f"  {model}: {r.status_code} after {time.monotonic() - started:.0f} s", flush=True)
                if r.status_code == 429 and re.search(r"limit: 0\b", r.text):
                    self.gone[model] = "no longer free"
                    break
                if r.status_code == 429:
                    print("   ", "; ".join(sorted(set(re.findall(r'"quota(?:Id|Value)":\s*"([^"]*)', r.text)))) or r.text[:200].replace("\n", " "), flush=True)
                    m = re.search(r'"retryDelay":\s*"(\d+)', r.text)
                    if re.search("PerDay|per day", r.text) or (m and int(m.group(1)) > 600):
                        self.spent.add(model)
                        break
                    self.sleep(min(int(m.group(1)) + 2 if m else 30 * (attempt + 1), 120))
                    last = Busy(f"{model}: rate limited")
                    continue
                if r.status_code == 404:
                    self.gone[model] = "retired or renamed"
                    break
                if r.status_code >= 500:
                    last = Busy(f"{model} returned {r.status_code}")
                    break                  # Google counts refused requests against the daily allowance, so do not insist
                if r.status_code in (400, 403) and not re.search("API_KEY|API key", r.text):
                    last = LLMError(f"{model} returned {r.status_code}: {r.text[:300]}")
                    break                  # the model does not accept this kind of request, so ask the next one
                self._ok(r)
                try:
                    cand = r.json()["candidates"][0]
                    result = read(cand["content"]["parts"])
                    if stand_in:
                        self.stand_ins.add(model)
                    return result
                except (KeyError, IndexError, ValueError) as e:
                    last = LLMError(f"{model} sent an unusable answer ({type(e).__name__})")
        if all(m in self.gone for m in models):
            raise ModelsGone(", ".join(f"{m} ({self.gone[m]})" for m in models))
        if all(m in self.spent or m in self.gone for m in models):
            raise QuotaExhausted
        raise last or QuotaExhausted()
