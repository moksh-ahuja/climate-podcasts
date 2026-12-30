"""python -m ceewcast run | make URL_OR_KEY | site | status"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import yaml

from . import audio, publish
from .llm import Busy, Gemini, KeyRefused, QuotaExhausted
from .pdf import page_texts
from .sources import SOURCES, Report
from .writer import NeedsReview, Writer, save, turns_of
from .prompts import CLOSING

STATE, LIBRARY, WORK = Path("state.json"), Path("library"), Path("work")
MAX_ATTEMPTS = 3


def load_state():
    return json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {"reports": {}}


def summary(line):
    print(line, flush=True)
    if p := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(p, "a", encoding="utf-8") as f:
            f.write(line + "\n\n")


def update_queue(state, found):
    """Anything unseen joins the queue. On the very first run everything is backlog; after that, unseen means new."""
    first = not state["reports"]
    fresh = [k for k in found if k not in state["reports"]]
    for i, k in enumerate(fresh):
        state["reports"][k] = {"url": found[k], "status": "queued", "queue": "backlog" if first else "new",
                               "seen": date.today().isoformat(), "order": i}
    return [] if first else fresh


def add_named(state, cfg, source):
    """Older reports asked for by name in config.yaml: `first` goes ahead of new ones, `wanted` behind them."""
    named = [(q, i, url) for q in ("wanted", "first") for i, url in enumerate(cfg.get(q) or [])]
    for queue, i, url in named:
        key = source.key(url)
        if not key:
            summary(f"`{url}` under `{queue}` is not the address of a publication page.")
            continue
        r = state["reports"].setdefault(key, {"url": url, "status": "queued", "queue": queue, "seen": date.today().isoformat()})
        if r["status"] == "skipped" and "too old" in r.get("reason", ""):
            r["status"] = "queued"
        if queue == "first" or r["queue"] != "new":
            r.update(queue=queue, order=i)               # the lists can be rearranged at any time


def next_up(state, cfg):
    def ready(r):
        if r["queue"] == "backlog" and not cfg["backlog"]:
            return False
        if r["status"] == "failed":      # give it another go each week, in case the cause has gone
            return (date.today() - date.fromisoformat(r["tried"])).days >= 7
        return r["status"] == "queued" and r.get("tried") != date.today().isoformat()

    waiting = [(k, r) for k, r in state["reports"].items() if ready(r)]
    # Part-finished ones lead their group.
    waiting.sort(key=lambda kr: (["first", "new", "wanted", "backlog"].index(kr[1]["queue"]), "report" not in kr[1], kr[1]["order"]))
    return [k for k, _ in waiting]


def published(state):
    """The episodes in the feed. A report's episodes all come out together, once the last one is ready."""
    return [e for r in state["reports"].values() if r.get("published") for e in r.get("episodes", {}).values()]


def make(key, entry, source, cfg, llm, releases, state):
    """Takes one report as far as it will go. Returns False if it was skipped as out of scope."""
    if "report" not in entry:
        report = source.resolve(key, entry["url"])
        waiting = (date.today() - date.fromisoformat(entry["seen"])).days < 14
        if entry["queue"] == "new" and not report.pdf_url and waiting:
            return False           # the page can go up before its PDF; look again tomorrow
        since = cfg.get("backlog_since_year")
        old = since and entry["queue"] == "backlog" and (not report.date or int(report.date[:4]) < since)
        if report.kind.lower() not in cfg["types"] or not report.pdf_url or old:
            entry.update(status="skipped", reason="too old or undated" if old else "no PDF" if not report.pdf_url else f"type: {report.kind or 'unknown'}")
            return False
        entry["report"] = report.as_dict()
    report = Report(**entry["report"])
    WORK.mkdir(exist_ok=True)
    pdf, folder = WORK / f"{key}.pdf", LIBRARY / key
    if not pdf.exists():
        source.download(report, pdf)
    pages = page_texts(pdf)
    if not publish.licence_allows_adaptation(pages):
        entry.update(status="skipped", reason="no licence for adaptations found in the PDF")
        return False
    writer = Writer(llm, cfg["script"], source.name, report, pdf, pages, folder)
    plan = writer.plan()
    total = len(plan["episodes"])
    say_as = {t["term"]: t["say_as"] for t in plan["terms"] if t["say_as"].strip() and t["term"].isascii() and len(t["term"]) < 40}
    done = entry.setdefault("episodes", {})
    # Every report is a season, numbered in the order the seasons begin.
    entry.setdefault("season", 1 + max((r.get("season", 0) for r in state["reports"].values()), default=0))
    # Every script has to pass its checks before any episode goes out, so a series is never left half published.
    scripts = [writer.episode(plan, n) for n in range(1, total + 1)]
    for n, (ep, script) in enumerate(zip(plan["episodes"], scripts), 1):
        if str(n) in done:
            continue
        name = f"{plan['short_title']} {n}/{total}: {ep['title']}"
        wav, out = WORK / f"{key}-{n}.wav", WORK / f"{key}-{n}.mp3"
        chapters = audio.narrate(script, cfg["voice"], say_as, wav, llm, closing=CLOSING.format(source=source.name))
        seconds = audio.mp3(wav, out, name, cfg["show"]["title"])
        wav.unlink()
        if releases is None:
            continue
        used = sorted({p for t in turns_of(script) for p in t["pages"]})
        address = releases.upload(key, report.title, f"Adapted from {report.url}\n\n{publish.NOTICE.format(source=source.name)}", out)
        done[str(n)] = {"title": name, "guid": f"{key}/{n}", "published": publish.now().isoformat(), "link": report.url, "audio": address,
                        "bytes": out.stat().st_size, "seconds": seconds, "season": entry["season"], "number": n, "chapters": chapters,
                        "notes": publish.notes(source.name, entry["report"], script["summary"], chapters, used)}
        save(STATE, state)
        out.unlink()
        shutil.rmtree(WORK / "parts", ignore_errors=True)
    if releases:
        out_at = publish.now()
        for n, e in done.items():          # a minute apart, so that apps keep them in order
            e["published"] = (out_at - timedelta(minutes=total - int(n))).isoformat()
        entry.update(status="published", published=date.today().isoformat())
        entry.pop("error", None)
        summary(f"Published **{report.title}** in {total} episodes.")
    return True


def run(cfg, state, source, llm, releases, only=None):
    """Works through the queue. Returns the number of problems worth an email."""
    started, made, errors = time.monotonic(), 0, 0
    state["last_run"] = publish.now().isoformat()     # also gives GitHub a daily commit, so it keeps the schedule on
    if only is None:
        fresh = update_queue(state, source.discover())
        add_named(state, cfg, source)
        save(STATE, state)
        summary(f"{len(fresh)} new on {source.name}'s site. {len(next_up(state, cfg))} waiting.")
    for key in only or next_up(state, cfg):
        if only is None and (made >= cfg["max_reports_per_run"] or time.monotonic() - started > cfg["minutes_per_run"] * 60):
            break
        entry = state["reports"][key]
        try:
            made += make(key, entry, source, cfg, llm, releases, state)
            if entry["status"] == "skipped" and entry["queue"] in ("first", "wanted"):
                summary(f"Left out `{key}`, asked for by name: {entry['reason']}")
        except QuotaExhausted:
            summary("The free allowances are used up for today. The next run carries on from here.")
            break
        except Busy as e:
            summary(f"The free models are overloaded ({e}). The next run carries on from here.")
            break
        except KeyRefused:
            save(STATE, state)
            raise
        except Exception as e:
            entry.update(attempts=entry.get("attempts", 0) + 1, tried=date.today().isoformat(), error=f"{type(e).__name__}: {e}"[:500])
            if entry["attempts"] >= MAX_ATTEMPTS:
                entry["status"] = "failed"
            summary(f"Problem with `{key}` (attempt {entry['attempts']}): {entry['error']}")
            errors += not isinstance(e, NeedsReview)
            if errors >= 3:
                break
        finally:
            save(STATE, state)
    return errors if not made else 0


def main():
    ap = argparse.ArgumentParser(prog="ceewcast")
    ap.add_argument("command", choices=["run", "make", "status", "site"])
    ap.add_argument("report", nargs="?", help="for make: a publication's address or key")
    ap.add_argument("--no-publish", action="store_true", help="leave the MP3s in work/")
    args = ap.parse_args()
    state = load_state()
    if args.command == "status":
        for k, r in state["reports"].items():
            if r["status"] != "queued" or r["queue"] == "new":
                print(f"{r['status']:10} {k}  {r.get('reason') or r.get('error') or ''}")
        print(sum(r["status"] == "queued" for r in state["reports"].values()), "waiting")
        return 0
    cfg = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    if args.command == "site":
        _, site = publish.from_environment()
        publish.write_site(Path("docs"), cfg["show"], site, published(state))
        return 0
    source = SOURCES[cfg["source"]]()
    llm = Gemini(os.environ["GEMINI_API_KEY"], rounds=4)
    releases = None if args.no_publish else publish.from_environment()[0]
    only = None
    if args.command == "make":
        key = source.key(args.report) if "/" in (args.report or "") else args.report
        if not key:
            ap.error("make needs the address of a publication page")
        entry = state["reports"].setdefault(key, {"url": args.report, "queue": "wanted", "seen": date.today().isoformat(), "order": -1})
        # "wanted", so that later runs finish it if this one is cut short
        entry.update(status="queued", attempts=0, queue=entry["queue"] if entry["queue"] in ("first", "new") else "wanted")
        only = [key]
    return 1 if run(cfg, state, source, llm, releases, only) else 0


if __name__ == "__main__":
    sys.exit(main())
