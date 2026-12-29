"""Gemini and Mistral over plain HTTPS, built around free tiers: small daily allowances and overloaded models."""
from __future__ import annotations

import json
import re
import time

import requests

BASE = "https://generativelanguage.googleapis.com"
MISTRAL = "https://api.mistral.ai/v1/chat/completions"
MAX_PDF = 48 * 1024 * 1024


class QuotaExhausted(Exception):
    """Every model's free allowance is used up for today. Carry on tomorrow."""


class LLMError(Exception):
    pass


class Busy(LLMError):
    """The free models are overloaded. Nothing is wrong with the report, so try again later."""


class KeyRefused(LLMError):
    """The Gemini key itself is the problem, so no report can work until it is replaced."""


class Gemini:
    def __init__(self, key, sleep=time.sleep, rounds=1, mistral_key=None):
        self.rounds = rounds              # how often to go round all the models when they are overloaded
        self.mistral_key = mistral_key    # models named mistral-... are skipped without it
        self.http = requests.Session()
        self.http.headers["x-goog-api-key"] = key
        self.sleep = sleep
        self.spent = set()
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
        done = self.http.post(start.headers["X-Goog-Upload-URL"], data=data, timeout=600,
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
        return info["uri"]

    @staticmethod
    def _ok(r):
        if r.status_code in (401, 403) or "API_KEY_INVALID" in r.text:
            raise KeyRefused(f"Gemini refused the key. Check the CLIMATE_PODCASTS secret. ({r.text[:200]})")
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
        text = [system, "\n\n".join(f"[PDF page {i}]\n{t}" for i, t in enumerate(pages, 1)) + "\n\n" + prompt if pdf is not None else prompt]
        other = {"messages": [{"role": role, "content": t} for role, t in zip(("system", "user"), text)],
                 "response_format": {"type": "json_schema", "json_schema": {"name": "answer", "schema": schema}}}
        if temperature is not None:
            other["temperature"] = min(temperature, 0.8)
        return self.send(models, body, lambda parts: json.loads("".join(p.get("text", "") for p in parts if not p.get("thought"))), other)

    def send(self, models, body, read, other=None):
        """One round of the models, and more after a quarter of an hour's wait each if they are overloaded.

        other is the same request in Mistral's form."""
        for left in reversed(range(self.rounds)):
            try:
                return self._round(models, body, read, other)
            except Busy as e:
                if not left:
                    raise
                print(f"  all busy ({e}), waiting", flush=True)
                self.sleep(900)

    def _round(self, models, body, read, other=None):
        """Tries each model in order, waiting out short limits. read turns the answer's parts into a result."""
        last = None
        models = [m for m in models if not m.startswith("mistral") or (self.mistral_key and other)]
        for model in models:
            if model in self.spent:
                continue
            ours = not model.startswith("mistral")
            for attempt in range(4):
                started = time.monotonic()
                try:
                    if ours:
                        r = self.http.post(f"{BASE}/v1beta/models/{model}:generateContent", json=body, timeout=300)
                    else:               # not through self.http, which carries the Gemini key
                        r = requests.post(MISTRAL, json={"model": model, **other}, timeout=600, headers={"Authorization": f"Bearer {self.mistral_key}"})
                except requests.RequestException as e:
                    print(f"  {model}: {type(e).__name__} after {time.monotonic() - started:.0f} s", flush=True)
                    last = Busy(f"{model}: {type(e).__name__}")
                    if attempt or isinstance(e, requests.Timeout):      # a model that hangs once will likely hang again
                        break
                    self.sleep(20 * (attempt + 1))
                    continue
                print(f"  {model}: {r.status_code} after {time.monotonic() - started:.0f} s", flush=True)
                if r.status_code == 429:
                    m = re.search(r'"retryDelay":\s*"(\d+)', r.text)
                    if re.search("PerDay|per day", r.text) or (m and int(m.group(1)) > 600):
                        self.spent.add(model)
                        break
                    self.sleep(min(int(m.group(1)) + 2 if m else 30 * (attempt + 1), 120))
                    last = Busy(f"{model}: rate limited")
                    continue
                if r.status_code == 404:
                    last = last or LLMError(f"{model} is not available to this key")
                    break
                if r.status_code >= 500:
                    last = Busy(f"{model} returned {r.status_code}")
                    break                  # Google counts refused requests against the daily allowance, so do not insist
                if not ours and not r.ok:
                    print(f"  {model}: {r.text[:300]}", flush=True)
                    last = LLMError(f"Mistral returned {r.status_code}: {r.text[:300]}")
                    self.spent.add(model)       # a refused key or request will not get better during this run
                    break
                if ours:
                    self._ok(r)
                try:
                    if not ours:
                        said = r.json()["choices"][0]["message"]["content"]
                        return read([{"text": said}] if isinstance(said, str) else [c for c in said if c.get("type") == "text"])
                    cand = r.json()["candidates"][0]
                    return read(cand["content"]["parts"])
                except (KeyError, IndexError, ValueError) as e:
                    last = LLMError(f"{model} sent an unusable answer ({type(e).__name__})")
        if all(m in self.spent for m in models) and not (last and not isinstance(last, Busy)):
            raise QuotaExhausted
        raise last or QuotaExhausted()
