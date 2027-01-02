"""Report in, one fact-checked episode script out. Every step is saved, so a run cut short by the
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


def caught(script, show=""):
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
    for i, t in enumerate(turns_of(script)[:8], 1):
        if show and show in t["text"] and "?" in t["text"].split(show)[0]:
            out.append(f"- [{i}] {t['speaker'].title()} asks the question that introduces the episode and answers it too. The other host should ask it")
    return "\n".join(out) or "(none)"


UNDATED = re.compile(r"\b(?:(?:this|last) (?:year|summer|winter|monsoon|January|February|March|April|May|June|July|August|September|October|November|December)|earlier this year|new (?:report|map|study))\b")


def undated(script):
    """An old report must not sound like this week's news."""
    return [(i, f'It says "{m.group()}", but the report is older than the episode and will be heard for years. Give the month or year from the report instead, or leave the time out.')
            for i, t in enumerate(turns_of(script), 1) for m in [UNDATED.search(t["text"])] if m]


def introduced(script, show):
    """Does one of the first turns name the show? Capitals count, as heat reports also say "above normal"."""
    return any(show in t["text"] for t in turns_of(script)[:8])


def introduce(script, show, question):
    """Every episode says early on what it is about. The writers are asked to, and this makes sure."""
    if introduced(script, show):
        return
    turns = turns_of(script)
    turn = next((t for t in turns[1:8] if t["speaker"] == P.HOSTS[0]), turns[0])
    segment = next(s["turns"] for s in script["segments"] if any(t is turn for t in s["turns"]))
    at = next(i for i, t in enumerate(segment) if t is turn) + 1
    segment[at:at] = [{**turn, "speaker": P.HOSTS[1], "text": question.strip(), "pages": []},
                      {**turn, "text": f"That's exactly what we'll talk about in this episode of {show}.", "pages": []}]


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


def shared(parts):
    """Figures given in more than one part, with their turns in the whole script."""
    places, turn = {}, 0
    for n, p in enumerate(parts, 1):
        for t in turns_of(p):
            turn += 1
            for _, value, unit in figures(t["text"]):
                if value > 10 or value % 1:
                    places.setdefault((value, unit), []).append((n, turn))
    return "\n".join(f"- {value.normalize():f} {unit or ''}: turns {', '.join(str(t) for _, t in at)}" for (value, unit), at in places.items() if len({n for n, _ in at}) > 1) or "(none)"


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
        low, high = self.cfg["words_per_part"]
        plan = self._ask("writer_models", P.PLAN.format(low=low, high=high, most=self.cfg["max_parts"],
                         title=self.report.title, kind=self.report.kind, date=self.report.date, pages=len(self.pages)), P.PLAN_SCHEMA)
        plan["parts"] = plan["parts"][:self.cfg["max_parts"]]
        if not plan["parts"] or not plan["evidence"]:
            raise NeedsReview("the plan came back empty")
        # Each finding is told once, so it belongs to the first part that claims it.
        used = set()
        for part in plan["parts"]:
            part["evidence_ids"] = [i for i in dict.fromkeys(part["evidence_ids"]) if i not in used]
            used.update(part["evidence_ids"])
        # A core finding no part claimed goes to the last one, instead of vanishing.
        plan["parts"][-1]["evidence_ids"] += [e["id"] for e in plan["evidence"] if e["core"] and e["id"] not in used]
        plan["parts"] = [p for p in plan["parts"] if p["evidence_ids"]]
        plan["short_title"] = plan["short_title"].strip()[:32] or self.report.title[:32]
        # The short title is added in front when the episode is published.
        plan["title"] = re.sub(rf"^{re.escape(plan['short_title'])}\s*[:–—-]\s*", "", plan["title"].strip(), flags=re.I) or plan["title"]
        save(path, plan)
        return plan

    def episode(self, plan):
        """The whole script: every part written and checked, then read once more as one conversation, for anything said twice."""
        path = self.dir / "script.json"
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
        parts = [self.part(plan, n) for n in range(1, len(plan["parts"]) + 1)]
        summary = self._once(parts, plan)
        script = {"summary": summary, "segments": [seg for p in parts for seg in p["segments"]], "checked": True}
        save(path, script)
        for n in range(1, len(parts) + 1):
            self._path(n).unlink()
        return script

    def _path(self, n):
        return self.dir / f"part-{n}.json"

    def part(self, plan, n):
        """Script for part n, counting from 1."""
        path = self._path(n)
        script = json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
        if script and script.get("checked"):
            return script
        if script is None:
            script = self._write(plan, n)
            save(path, script)
        self._check(script, plan, n)
        return script

    def _write(self, plan, n):
        parts, part = plan["parts"], plan["parts"][n - 1]
        low, high = self.cfg["words_per_part"]
        ledger = {e["id"]: e for e in plan["evidence"]}
        items = [ledger[i] for i in part["evidence_ids"] if i in ledger]
        kind = P.FIRST if n == 1 else P.LATER
        previous = ""
        if n > 1:
            before = [json.loads(self._path(i).read_text(encoding="utf-8")) for i in range(1, n)]
            previous = numbered({"segments": [seg for p in before for seg in p["segments"]]})
        heard = "The episode so far. Carry on from its last line:\n" + previous if previous else ""
        last = n == len(parts)
        ending = P.ENDING_LAST.format(hook=plan["hook"]) if last else P.ENDING_MID.format(next=parts[n]["question"])
        story = {"n": n, "total": len(parts), "title": self.report.title, "source": self.source_name, "date": self.report.date,
                 "ep_title": plan["title"], "previous": heard}
        treatment = self._kept(f"part-{n}.treatment.json", lambda: self._ask("writer_models", P.TREATMENT.format(
            **story, argument="\n".join(f"{i}. {a}" for i, a in enumerate(plan.get("argument", []), 1)), question=part["question"], turn=part.get("turn") or "(find one)",
            start=plan["hook"] if n == 1 else "from the last line of the part before", opening=kind["opening"], answer=kind["answer"],
            callback="how the opening of the episode returns at the end and means something different" if last else "(leave empty, the episode goes on)",
            outline="\n".join(f"{i}. {p['question']} Only here: {p.get('only_here', '')}" for i, p in enumerate(parts, 1)),
            evidence="\n".join(f"- [{e['kind']}{', core' if e['core'] else ''}] {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in items)),
            P.TREATMENT_SCHEMA, temperature=0.9))
        # Writing without the report in view stops the script from sounding like it.
        script = self._kept(f"part-{n}.draft.json", lambda: self._ask("writer_models", P.WRITE.format(
            **story, treatment=json.dumps(treatment, indent=1, ensure_ascii=False), low=low, high=high, seg=(low + high) // 2 // max(1, len(treatment.get("beats", []))), ending=ending, example=P.EXAMPLE,
            start=kind["write"].format(show=self.show), terms="\n".join(f"- {t['term']}: {t['gloss']}" for t in plan["terms"])), P.SCRIPT_SCHEMA, report=False, temperature=1.0))
        words, metrics = measure(script)
        if words >= low * 0.6:
            # Someone who did not write it reads it as a listener would, and the rewrite answers them.
            notes = NOTES.read_text(encoding="utf-8") if NOTES.exists() else "(nothing yet)"
            review = self._kept(f"part-{n}.review.json", lambda: self._ask("checker_models", P.REVIEW.format(
                naming=kind["review"].format(show=self.show), previous=previous or "(nothing, this is the start)", notes=notes, script=numbered(script)), P.REVIEW_SCHEMA, report=False))
            brief = "\n".join([f"- turns {x['turns']}: {x['problem']} Instead: {x['instead']}" for x in review["problems"]] + [f"- keep: {k}" for k in review["keep"]])
            rules = caught(script, self.show) + ("" if n > 1 or introduced(script, self.show) else f"\n- Naina never says early on what this episode of {self.show} is about. Add it after the opening")
            polished = self._ask("writer_models", P.POLISH.format(n=n, total=len(parts), previous=previous or "(nothing, this is the start)", keep=kind["polish"].format(show=self.show), review=brief,
                                 treatment=json.dumps(treatment, indent=1, ensure_ascii=False), metrics=metrics, caught=rules, low=low, high=high, example=P.EXAMPLE,
                                 script=numbered(script)), P.SCRIPT_SCHEMA, temperature=1.0)
            script = polished if measure(polished)[0] >= words * 0.7 else script
        for name in ("treatment", "draft", "review"):
            (self.dir / f"part-{n}.{name}.json").unlink(missing_ok=True)
        if words < low * 0.6:
            raise NeedsReview(f"part {n} came back at only {words} words")
        return tidy(script)

    def _once(self, parts, plan):
        """Makes sure that nothing is said twice in the episode. Returns the summary for the episode notes."""
        rounds = self.dir / "repeats.json"          # a day's allowance can end between two rounds, and the count has to survive that
        for attempt in range(json.loads(rounds.read_text(encoding="utf-8"))["round"] if rounds.exists() else 0, self.cfg["max_repairs"] + 1):
            whole = {"segments": [seg for p in parts for seg in p["segments"]]}
            verdict = self._ask("checker_models", P.REPEATS.format(shared=shared(parts), script=numbered(whole)), P.REPEATS_SCHEMA, report=False, temperature=0)
            turns = turns_of(whole)
            repeats = [x for x in verdict["repeats"] if 1 <= x["turn"] <= len(turns)]
            serious = [x for x in repeats if x.get("severity") != "minor"]
            if not (repeats if attempt == 0 else serious):        # small ones are worth one round, not more
                break
            owner = [n for n, p in enumerate(parts, 1) for _ in turns_of(p)]
            if attempt == self.cfg["max_repairs"]:
                worst = max({owner[x["turn"] - 1] for x in serious})
                rounds.unlink(missing_ok=True)
                self._path(worst).unlink()          # written again another day, with the parts before it at hand
                raise NeedsReview(f"part {worst} still repeats what was said before, such as: {serious[0]['what'][:200]}")
            print(f"  {len(repeats)} repeats across the episode, {len(serious)} of them serious", flush=True)
            fixed = self._ask("writer_models", P.CUT.format(issues="\n".join(f"- turn {x['turn']} (after turn {x['repeats_turn']}): {x['what']} {x['do']}" for x in repeats),
                              script=numbered(whole)), P.REPAIR_SCHEMA, report=False, temperature=0.3)
            near = {x["turn"] + d for x in repeats for d in (-1, 0, 1)}
            changed = set()
            for f in fixed["turns"]:
                if f["turn"] in near and 1 <= f["turn"] <= len(turns):
                    turns[f["turn"] - 1]["text"] = LABEL.sub("", f["text"]).strip()
                    changed.add(owner[f["turn"] - 1])
            for n in sorted(changed):
                script = parts[n - 1]
                for seg in script["segments"]:
                    seg["turns"] = [t for t in seg["turns"] if t["text"]]
                script["segments"] = [seg for seg in script["segments"] if seg["turns"]]
                script.update(checked=False, tries=2)   # a cut can change what a sentence claims. Small matters were dealt with before
                save(self._path(n), script)
            save(rounds, {"round": attempt + 1})
            for n in sorted(changed):
                self._check(parts[n - 1], plan, n)
        said = {(value, unit) for t in turns for _, value, unit in figures(t["text"])}
        rounds.unlink(missing_ok=True)
        summary = verdict["summary"].strip()
        if not summary or any((value, unit) not in said for _, value, unit in figures(summary)):
            summary = " ".join(p["question"] for p in plan["parts"])
        return summary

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

    def _check(self, script, plan, n):
        path, problems = self._path(n), []
        findings = "\n".join(f"- {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in plan["evidence"] if e["kind"] == "finding")
        for attempt in range(min(script.get("tries", 0), self.cfg["max_repairs"]), self.cfg["max_repairs"] + 1):       # goes on where the last run stopped
            calm(script)
            if n == 1:
                introduce(script, self.show, plan["parts"][0]["question"])
            hard, soft = self._figures(script)
            flags = "\n".join(f"- turn {i}: {m}" for i, m in hard + soft) or "(none)"
            verdict = self._ask("checker_models", P.CHECK.format(n=n, total=len(plan["parts"]), show=self.show, flags=flags, findings=findings, script=numbered(script)), P.CHECK_SCHEMA, temperature=0)
            valid = [c for c in verdict["confirmed"] if c["figure"].strip(" %") and 1 <= c["page"] <= len(self.pages)]
            hard, _ = self._figures(script, valid)
            # A model always finds another small thing. Those get two rounds, then only real mistakes count.
            small = attempt < min(2, self.cfg["max_repairs"])
            issues = [x for x in verdict["issues"] if small or x.get("severity") != "minor"]
            problems = [(x["turn"], f"{x['problem']} The report says: {x['report_says']} (PDF page {x['page']})") for x in issues]
            problems += hard + (undated(script) if small else [])
            if not problems:
                script.pop("tries", None)
                script["checked"] = True
                save(path, script)
                return
            if attempt == self.cfg["max_repairs"]:
                break
            if not attempt:                  # while turns are being rewritten anyway, stock phrases go too
                problems += [(int(m[1]), f"It {m[2]}. Say it plainly instead, and change no fact.") for m in re.finditer(r"^- \[(\d+)\] ((?:says|teases).*)$", caught(script), re.M)]
            again = P.TAKE_OUT if attempt else ""
            fixed = self._ask("writer_models", again + P.REPAIR.format(issues="\n".join(f"- turn {i}: {m}" for i, m in problems),
                              script=numbered(script)), P.REPAIR_SCHEMA, temperature=0.3)
            wanted, turns = {i for i, _m in problems}, turns_of(script)
            for f in fixed["turns"]:
                if f["turn"] in wanted and 1 <= f["turn"] <= len(turns) and f["text"].strip():
                    turns[f["turn"] - 1].update(text=LABEL.sub("", f["text"]).strip(), pages=f["pages"])
            script["tries"] = attempt + 1
            save(path, script)
        script.pop("tries", None)
        if script.get("failed"):
            path.unlink()            # twice is enough, so the next attempt starts from a fresh script
        else:
            script["failed"] = True  # nearly there, so the next attempt goes on from here
            save(path, script)
        raise NeedsReview(f"part {n} still has {len(problems)} unsupported claims after {self.cfg['max_repairs']} repairs, such as: {problems[0][1][:200]}")
