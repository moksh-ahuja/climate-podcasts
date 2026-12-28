"""Report in, fact-checked episode scripts out. Every step is saved, so a run cut short by the
free daily allowance picks up where it stopped."""
from __future__ import annotations

import json

from . import prompts as P
from .grounding import Source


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
    lengths = [len(t["text"].split()) for t in turns_of(script)] or [0]
    words = sum(lengths)
    kabir = sum(len(t["text"].split()) for t in turns_of(script) if t["speaker"] == P.HOSTS[1])
    return words, (f"{words} words in {len(lengths)} turns, {words / len(lengths):.0f} words a turn on average (aim for 15 to 22), "
                   f"{sum(n > 45 for n in lengths)} turns over 45 words, {sum(n < 10 for n in lengths)} under 10. "
                   f"Kabir has {100 * kabir / max(1, words):.0f}% of the words (aim for 35 to 45).")


class Writer:
    def __init__(self, llm, cfg, source_name, report, pdf, pages, folder):
        self.llm, self.cfg, self.source_name, self.report = llm, cfg, source_name, report
        self.pdf, self.pages, self.dir = pdf, pages, folder
        self.source = Source(pages)

    def _ask(self, models, prompt, schema, **kw):
        return self.llm.ask(self.cfg[models], P.EDITORIAL, prompt, schema, pdf=self.pdf, pages=self.pages, **kw)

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
        self._check(script, path)
        return script

    def _write(self, plan, n):
        eps, ep = plan["episodes"], plan["episodes"][n - 1]
        low, high = self.cfg["words_per_episode"]
        ledger = {e["id"]: e for e in plan["evidence"]}
        items = [ledger[i] for i in ep["evidence_ids"] if i in ledger]
        previous = ""
        if n > 1:
            before = json.loads((self.dir / f"episode-{n - 1}.json").read_text(encoding="utf-8"))
            previous = ("Previous episode, for continuity. Do not repeat its explanations, and do not open with a recap "
                        "longer than one sentence:\n" + numbered(before))
        ending = P.ENDING_LAST if n == len(eps) else P.ENDING_MID.format(next=eps[n]["question"])
        prompt = P.WRITE.format(example=P.EXAMPLE, turn=ep.get("turn") or "(find one)",
            n=n, total=len(eps), title=self.report.title, source=self.source_name, date=self.report.date,
            outline="\n".join(f"{i}. {e['title']}: {e['question']}" for i, e in enumerate(eps, 1)),
            ep_title=ep["title"], question=ep["question"], hook=ep["hook"],
            evidence="\n".join(f"- [{e['kind']}{', core' if e['core'] else ''}] {e['statement']} (p. {', '.join(map(str, e['pages']))})" for e in items),
            terms="\n".join(f"- {t['term']}: {t['gloss']}" for t in plan["terms"]),
            previous=previous, low=low, high=high, ending=ending)
        script = self._ask("writer_models", prompt, P.SCRIPT_SCHEMA, temperature=0.9)
        words, metrics = measure(script)
        if words < low * 0.6:
            raise NeedsReview(f"episode {n} came back at only {words} words")
        # A second pass with one job, which is to make it sound like two people talking.
        polished = self._ask("writer_models", P.POLISH.format(metrics=metrics, low=low, high=high, example=P.EXAMPLE, script=numbered(script)),
                             P.SCRIPT_SCHEMA, temperature=1.0)
        return polished if measure(polished)[0] >= words * 0.7 else script

    def _figures(self, script, confirmed=()):
        """(turn number, problem) for each figure not found in the report's own text."""
        hard, soft = [], []
        for i, t in enumerate(turns_of(script), 1):
            missing, unit, t["pages"] = self.source.check_turn(t["text"], t["pages"])
            hard += [(i, m) for m in missing if not any(c["turn"] == i and c["figure"].strip(" %") in m for c in confirmed)]
            soft += [(i, m) for m in unit]
        return hard, soft

    def _check(self, script, path):
        problems = []
        for attempt in range(self.cfg["max_repairs"] + 1):
            hard, soft = self._figures(script)
            flags = "\n".join(f"- turn {i}: {m}" for i, m in hard + soft) or "(none)"
            verdict = self._ask("checker_models", P.CHECK.format(flags=flags, script=numbered(script)), P.CHECK_SCHEMA, temperature=0)
            valid = [c for c in verdict["confirmed"] if c["figure"].strip(" %") and 1 <= c["page"] <= len(self.pages)]
            hard, _ = self._figures(script, valid)
            problems = [(x["turn"], f"{x['problem']} The report says: {x['report_says']} (PDF page {x['page']})") for x in verdict["issues"]]
            problems += hard
            if not problems:
                script["checked"] = True
                save(path, script)
                return
            if attempt == self.cfg["max_repairs"]:
                break
            fixed = self._ask("writer_models", P.REPAIR.format(issues="\n".join(f"- turn {i}: {m}" for i, m in problems),
                              script=numbered(script)), P.REPAIR_SCHEMA, temperature=0.3)
            wanted, turns = {i for i, _m in problems}, turns_of(script)
            for f in fixed["turns"]:
                if f["turn"] in wanted and 1 <= f["turn"] <= len(turns) and f["text"].strip():
                    turns[f["turn"] - 1].update(text=f["text"], pages=f["pages"])
            save(path, script)
        path.unlink()            # the next attempt starts from a fresh script
        raise NeedsReview(f"{path.stem} still has {len(problems)} unsupported claims after {self.cfg['max_repairs']} repairs, such as: {problems[0][1][:200]}")
