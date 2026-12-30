"""Tells the owner when something needs a person. Each problem is one GitHub issue, which GitHub emails to them.
An issue closes by itself once the problem has gone. All but "Still being made" mean there is something to do."""
from __future__ import annotations

import os
from datetime import date

import requests


def raised(state, name, title, body, days=0):
    """Notes a problem. It is reported once it has lasted this many days."""
    p = state.setdefault("problems", {}).setdefault(name, {"since": date.today().isoformat()})
    p.pop("solved", None)
    p.update(title=title, body=body, days=days, seen=date.today().isoformat())


def solved(state, name):
    if name in state.get("problems", {}):
        state["problems"][name]["solved"] = True


def due(p):
    return (date.today() - date.fromisoformat(p["since"])).days >= p["days"]


def report(state, http=None):
    """Opens and closes issues to match the problems. Never raises, as an alert must not stop the show."""
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    if not repo or not token:
        return
    http = http or requests.Session()
    http.headers.update({"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    api = f"https://api.github.com/repos/{repo}/issues"

    def call(method, url, body):
        r = http.request(method, url, json=body, timeout=60)
        r.raise_for_status()
        return r.json()

    for name, p in list(state.get("problems", {}).items()):
        try:
            if p.get("solved"):
                if p.get("issue"):
                    call("POST", f"{api}/{p['issue']}/comments", {"body": "This has sorted itself out. Nothing to do."})
                    call("PATCH", f"{api}/{p['issue']}", {"state": "closed"})
                del state["problems"][name]
            elif due(p) and not p.get("issue"):
                text = f"{p['body']}\n\nThis closes by itself once it is solved. @{repo.split('/')[0]}"
                p["issue"] = call("POST", api, {"title": p["title"], "body": text})["number"]
        except (requests.RequestException, KeyError, ValueError) as e:
            print(f"  could not update the alert '{name}': {type(e).__name__} {e}", flush=True)
