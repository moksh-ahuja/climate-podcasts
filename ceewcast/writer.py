"""Report in, fact-checked episode scripts out. Every step is saved, so a run cut short by the
free daily allowance picks up where it stopped."""
from __future__ import annotations

import json
import re

from pathlib import Path

from . import prompts as P
from .grounding import Source, figures


NOTES = Path("listener-notes.md")      # what listeners have asked for, open to anyone who runs the show


class NeedsReview(Exception):
    """A script still has claims that could not be traced to the report. It is not published."""


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def turns_of(script):
    return [t for seg in script["segments"] for t in seg["turns"]]


def numbered(script):
    lines, n = [], 0
    for seg in script["segments"]:
        lines.append(f"## {seg['heading']}")
        for t in seg["turns"]:
            n += 1
            lines.append(f"[{n}] {t['speaker']}: {t['text']}")
    return "\n".join(lines)


def measure(script):
    """Word count, and what the producer needs to know about the rhythm."""
    turns = turns_of(script)
    lengths = [len(t["text"].split()) for t in turns] or [0]
    words = sum(lengths)
    kabir = sum(n for n, t in zip(lengths, turns) if t["speaker"] == P.HOSTS[1])
    long = sum(n >= 60 for n in lengths)
    return words, (f"{words} words in {len(lengths)} turns, {words / len(lengths):.0f} words a turn on average (aim for 32 to 50), "
                   f"{long} full explanations of 60 words or more (aim for 10 to 16), {sum(n < 10 for n in lengths)} turns under 10 words (aim for fewer than 12). "
                   f"Kabir has {100 * kabir / max(1, words):.0f}% of the words (aim for 25 to 35).")


AGREEING = re.compile(r"^(?:exactly|absolutely|spot on|makes sense|right)[.!,]\s+(?=\S)", re.I)
GESTURE = re.compile(r"neutral|nod|shrug|lean|smil|gestur|matter-of-fact|composed|instruction|checking|curious$", re.I)


def tidy(script):
    """Fixes the two habits no prompt cures: opening on "Exactly", and a direction on every line."""
    for t in turns_of(script):
        rest = AGREEING.sub("", t["text"])
        t["text"] = rest[0].upper() + rest[1:]
        if GESTURE.search(t["style"]):
            t["style"] = ""
    return script


LABEL = re.compile(rf"^\s*(?:\[?\d+\]?\s*)?(?:{'|'.join(P.HOSTS)})\s*:\s*", re.I)      # a name in front of a line would be read aloud


def caught(script):
    """Lines that break the show's rules in ways code can see."""
    out = []
    short = 0
    for i, t in enumerate(turns_of(script), 1):
        spoken = re.sub(r"<[^>]*>|\|[^|]*\|", "", t["text"]).strip()
        if m := P.BANNED.search(spoken):
            out.append(f'- [{i}] says "{m.group()}"')
        count = sum(value > 10 or value % 1 != 0 for _, value, _ in figures(spoken))
        long = len(spoken.split()) >= 60
        if count > (4 if long else 2):
            out.append(f"- [{i}] has {count} figures in one turn")
        if len(spoken.split()) > 170:
            out.append(f"- [{i}] runs to {len(spoken.split())} words")
        if i > 8 and (m := P.TEASE.search(spoken)):
            out.append(f'- [{i}] teases ("{m.group()}") when it should just say it')
        short = short + 1 if len(spoken.split()) < 15 else 0
        if short == 6:
            out.append(f"- [{i - 5}] to [{i}] and maybe beyond are crumbs. Merge them into one or two proper turns")
        if t["speaker"] == P.HOSTS[1] and P.FEEDER.match(spoken):
            out.append(f"- [{i}] is an empty question")
    return "\n".join(out) or "(none)"


def introduced(script, show):
    """Does one of the first turns name the show? Capitals count, as heat reports also say "above normal"."""
    return any(show in t["text"] for t in turns_of(script)[:8])


def introduce(script, show, question):
    """Every episode says early on what it is about. The writers are asked to, and this makes sure."""
    if introduced(script, show):
        return
    turns = turns_of(script)
    turn = next((t for t in turns[1:8] if t["speaker"] == P.HOSTS[0]), turns[0])
    turn["text"] = f"{turn['text'].rstrip()} And that's what we'll talk about in this episode of {show}. {question.strip()}"


WAIT = re.compile(r"^((?:<[^>]*>\s*|\{[^}]*\}\s*)*)(?:wait|hold on|hang on)(?:,? (?:wait|stop|hold on|hang on|a (?:minute|second|sec)))?\s*[,.\u2014\u2013-]+\s*", re.I)


def calm(script):
    """The writers open far too many turns with "Wait" or "Hold on". One in every ten turns or so may stay."""
    last = -10
    for i, t in enumerate(turns_of(script)):
        if m := WAIT.match(t["text"]):
            if i - last < 10:
                rest = t["text"][m.end():]
                t["text"] = m[1] + rest[:1].upper() + rest[1:]
            else:
                last = i


class Writer:
    def __init__(self, llm, cfg, source_name, report, pdf, pages, folder):
        self.llm, self.cfg, self.source_name, self.report = llm, cfg, source_name, report
        self.pdf, self.pages, self.dir = pdf, pages, folder
        self.source = Source(pages)
        self.show = cfg["show"]

    def _ask(self, models, prompt, schema, report=True, **kw):
        attached = {"pdf": self.pdf, "pages": self.pages} if report else {}
        return self.llm.ask(self.cfg[models], P.EDITORIAL, prompt, schema, **attached, **kw)

    def plan(self):
        path = self.dir / "plan.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        low, high = self.cfg["words_per_episode"]
        plan = self._ask("writer_models", P.PLAN.format(low=low, high=high, most=self.cfg["max_episodes"],
                         title=self.report.title, kind=self.report.kind, date=self.report.date, pages=len(self.pages)), P.PLAN_SCHEMA)
        plan["episodes"] = plan["episodes"][:self.cfg["max_episodes"]]
        if not plan["episodes"] or not plan["evidence"]:
            raise NeedsReview("the plan came back empty")
        # A core finding no episode claimed goes to the last one, instead of vanishing.
        used = {i for e in plan["episodes"] for i in e["evidence_ids"]}
        plan["episodes"][-1]["evidence_ids"] += [e["id"] for e in plan["evidence"] if e["core"] and e["id"] not in used]
        plan["short_title"] = plan["short_title"].strip()[:32] or self.report.title[:32]
        for e in plan["episodes"]:         # the short title is added in front when the episode is published
            e["title"] = re.sub(rf"^{re.escape(plan['short_title'])}\s*[:–—-]\s*", "", e["title"].strip(), flags=re.I) or e["title"]
        save(path, plan)
        return plan

    def episode(self, plan, n):
        """Script for episode n, counting from 1."""
        path = self.dir / f"episode-{n}.json"
        script = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        if script and script.get("checked"):
            return script
        if script is None:
            script = self._write(plan, n)
            save(path, script)
        self._check(script, path, plan)
        return script

    def _write(self, plan, n):
        eps, ep = plan["episodes"], plan["episodes"][n - 1]
        low, high = self.cfg["words_per_episode"]
        ledger = {e["id"]: e for e in plan["evidence"]}
        items = [ledger[i] for i in ep["evidence_ids"] if i in ledger]
        previous = ""
        if n > 1:
            before = json.loads((self.dir / f"episode-{n - 1}.json").read_text(encoding="utf-8"))
            previous = ("The previous episode, for continuity. Kabir remembers it. Do not explain its terms again or recap it, and do not reuse its jokes:\n" + numbered(before))
        ending = P.ENDING_LAST if n == len(eps) else P.ENDING_MID.format(next=eps[n]["question"])
        story = {"n": n, "total": len(eps), "title": self.report.title, "source": self.source_name, "date": self.report.date,
                 "ep_title": ep["title"], "previous": previous, "show": self.show}
        treatment = self._kept(f"episode-{n}.treatment.json", lambda: self._ask("writer_models", P.TREATMENT.format(
            **story, argument="\n".join(f"{i}. {a}" for i, a in enumerate(plan.get("argument", []), 1)), question=ep["question"], hook=ep["hook"], turn=ep.get("turn") or "(find one)",
            outline="\n".join(f"{i}. {e['title']}: {e['question']}" for i, e in enumerate(eps, 1)),
            evidence="\n".join(f"- [{e['kind']}{', core' if e['core'] else ''}] {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in items)),
            P.TREATMENT_SCHEMA, temperature=0.9))
        # Writing without the report in view stops the script from sounding like it.
        script = self._kept(f"episode-{n}.draft.json", lambda: self._ask("writer_models", P.WRITE.format(
            **story, treatment=json.dumps(treatment, indent=1, ensure_ascii=False), low=low, high=high, seg=(low + high) // 2 // max(1, len(treatment.get("beats", []))), ending=ending, example=P.EXAMPLE,
            terms="\n".join(f"- {t['term']}: {t['gloss']}" for t in plan["terms"])), P.SCRIPT_SCHEMA, report=False, temperature=1.0))
        words, metrics = measure(script)
        if words >= low * 0.6:
            # Someone who did not write it reads it as a listener would, and the rewrite answers them.
            notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else "(nothing yet)"
            review = self._kept(f"episode-{n}.review.json", lambda: self._ask("checker_models", P.REVIEW.format(
                show=self.show, notes=notes, script=numbered(script)), P.REVIEW_SCHEMA, report=False))
            brief = "\n".join([f"- turns {x['turns']}: {x['problem']} Instead: {x['instead']}" for x in review["problems"]] + [f"- keep: {k}" for k in review["keep"]])
            rules = caught(script) + ("" if introduced(script, self.show) else f"\n- Naina never says early on what this episode of {self.show} is about. Add it after the opening")
            polished = self._ask("writer_models", P.POLISH.format(show=self.show, review=brief, treatment=json.dumps(treatment, indent=1, ensure_ascii=False), metrics=metrics, caught=rules, low=low, high=high, example=P.EXAMPLE,
                                 script=numbered(script)), P.SCRIPT_SCHEMA, temperature=1.0)
            script = polished if measure(polished)[0] >= words * 0.7 else script
        for name in ("treatment", "draft", "review"):
            (self.dir / f"episode-{n}.{name}.json").unlink(missing_ok=True)
        if words < low * 0.6:
            raise NeedsReview(f"episode {n} came back at only {words} words")
        return tidy(script)

    def _kept(self, name, make):
        """Saves each step, so a busy spell between two of them costs nothing."""
        path = self.dir / name
        if not path.exists():
            save(path, make())
        return json.loads(path.read_text(encoding="utf-8"))

    def _figures(self, script, confirmed=()):
        """(turn number, problem) for each figure not found in the report's own text."""
        hard, soft = [], []
        for i, t in enumerate(turns_of(script), 1):
            missing, unit, t["pages"] = self.source.check_turn(t["text"], t["pages"])
            hard += [(i, m) for m in missing if not any(c["turn"] == i and c["figure"].strip(" %") in m for c in confirmed)]
            soft += [(i, m) for m in unit]
        return hard, soft

    def _check(self, script, path, plan):
        problems = []
        findings = "\n".join(f"- {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in plan["evidence"] if e["kind"] == "finding")
        for attempt in range(self.cfg["max_repairs"] + 1):
            calm(script)
            introduce(script, self.show, plan["episodes"][int(path.stem.split("-")[1]) - 1]["question"])
            hard, soft = self._figures(script)
            flags = "\n".join(f"- turn {i}: {m}" for i, m in hard + soft) or "(none)"
            verdict = self._ask("checker_models", P.CHECK.format(show=self.show, flags=flags, findings=findings, script=numbered(script)), P.CHECK_SCHEMA, temperature=0)
            valid = [c for c in verdict["confirmed"] if c["figure"].strip(" %") and 1 <= c["page"] <= len(self.pages)]
            hard, _ = self._figures(script, valid)
            problems = [(x["turn"], f"{x['problem']} The report says: {x['report_says']} (PDF page {x['page']})") for x in verdict["issues"]]
            problems += hard
            if not problems:
                script["checked"] = True
                save(path, script)
                return
            if attempt == self.cfg["max_repairs"]:
                serious = {x["turn"] for x in verdict["issues"] if x.get("severity") != "minor"} | {i for i, _m in hard}
                problems = [p for p in problems if p[0] in serious]
                if problems:
                    break
                script["checked"] = True         # what is left is true in substance and only loosely put
                save(path, script)
                return
            if not attempt:                  # while turns are being rewritten anyway, stock phrases go too
                problems += [(int(m[1]), f"It {m[2]}. Say it plainly instead, and change no fact.") for m in re.finditer(r"^- \[(\d+)\] ((?:says|teases).*)$", caught(script), re.M)]
            again = P.TAKE_OUT if attempt else ""
            fixed = self._ask("writer_models", again + P.REPAIR.format(issues="\n".join(f"- turn {i}: {m}" for i, m in problems),
                              script=numbered(script)), P.REPAIR_SCHEMA, temperature=0.3)
            wanted, turns = {i for i, _m in problems}, turns_of(script)
            for f in fixed["turns"]:
                if f["turn"] in wanted and 1 <= f["turn"] <= len(turns) and f["text"].strip():
                    turns[f["turn"] - 1].update(text=LABEL.sub("", f["text"]).strip(), pages=f["pages"])
            save(path, script)
        if script.get("failed"):
            path.unlink()            # twice is enough, so the next attempt starts from a fresh script
        else:
            script["failed"] = True  # nearly there, so the next attempt goes on from here
            save(path, script)
        raise NeedsReview(f"{path.stem} still has {len(problems)} unsupported claims after {self.cfg['max_repairs']} repairs, such as: {problems[0][1][:200]}")
