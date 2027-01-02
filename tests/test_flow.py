import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from ceewcast import __main__ as app
from ceewcast import publish
from ceewcast.llm import Gemini, QuotaExhausted
from ceewcast.writer import NeedsReview, turns_of, Writer, caught, tidy

PAGES = ["Meters installed: 79 million. " * 20, "Efficiency rose 11 percentage points. " * 20]
CFG = {"words_per_part": [20, 40], "max_parts": 3, "writer_models": ["a"], "checker_models": ["b"], "max_repairs": 1, "show": "The Show"}


class Report:
    title, kind, date = "Smart meters", "report", "2026-12"


def plan(n=2):
    return {"thesis": "t", "short_title": "Meters", "terms": [], "evidence": [{"id": "e1", "kind": "finding", "statement": "79 million", "pages": [1], "core": True},
                                                      {"id": "e2", "kind": "finding", "statement": "79 million", "pages": [1], "core": True},
                                                      {"id": "lost", "kind": "finding", "statement": "11", "pages": [2], "core": True}],
            "title": "T", "hook": "H", "parts": [{"question": f"Q{i}", "evidence_ids": [f"e{i + 1}"]} for i in range(n)]}


def script(text):
    return {"segments": [{"heading": "h", "turns": [{"speaker": "NAINA", "style": "", "text": text + " word" * 30, "pages": [1]}]}]}


class FakeLLM:
    def __init__(self, *answers):
        self.answers, self.prompts, self.repeats = list(answers), [], []

    def ask(self, models, system, prompt, schema, **kw):
        if prompt.lstrip().startswith("Design part"):
            return {"opening": "o"}
        if prompt.startswith("You are the show's most demanding listener"):
            return {"problems": [{"turns": "1", "problem": "It drags.", "instead": "Cut it."}], "keep": ["the opening"]}
        if prompt.startswith("You are the producer"):
            self.producer = prompt
            return {"segments": []}         # too short, so the draft is kept
        if prompt.startswith("This is the complete script"):
            self.whole = getattr(self, "whole", None) or prompt
            return {"repeats": self.repeats.pop(0) if self.repeats else [], "summary": "In short."}
        self.prompts.append(prompt)
        a = self.answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a


OK = {"issues": [], "confirmed": []}


def writer(llm, tmp_path):
    return Writer(llm, CFG, "CEEW", Report, Path("x.pdf"), PAGES, tmp_path)


def test_wrong_figure_is_repaired_and_resume_costs_nothing(tmp_path):
    llm = FakeLLM(plan(1), script("There are 97 million meters."), OK, {"turns": [{"turn": 1, "text": "There are 79 million meters.", "pages": [1]}]}, OK)
    w = writer(llm, tmp_path)
    p = w.plan()
    assert "lost" in p["parts"][-1]["evidence_ids"]
    s = w.part(p, 1)
    assert s["checked"] and "79 million" in s["segments"][0]["turns"][0]["text"]
    assert "97 does not appear" in llm.prompts[2]
    again = writer(FakeLLM(), tmp_path)
    assert again.part(again.plan(), 1)["checked"]


def test_unsupported_figure_is_never_passed(tmp_path):
    bad = {"turns": [{"turn": 1, "text": "There are 98 million meters.", "pages": [1]}]}
    w = writer(FakeLLM(plan(1), script("There are 97 million meters."), OK, bad, OK), tmp_path)
    with pytest.raises(NeedsReview):
        w.part(w.plan(), 1)


def test_figure_read_from_a_chart_needs_the_checker(tmp_path):
    ok = {"issues": [], "confirmed": [{"turn": 1, "figure": "97", "page": 2}]}
    w = writer(FakeLLM(plan(1), script("There are 97 million meters."), ok), tmp_path)
    assert w.part(w.plan(), 1)["checked"]


class Reply:
    def __init__(self, code, body):
        self.status_code, self.text, self.ok = code, json.dumps(body), code == 200
        self.json = lambda: body


def test_daily_quota_moves_to_next_model_then_stops():
    g = Gemini("k", sleep=lambda s: None)
    day = Reply(429, {"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"})
    good = Reply(200, {"candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]})
    seen = []
    g.http.post = lambda url, **kw: (seen.append(url), good if "two" in url else day)[1]
    assert g.ask(["one", "two"], "", "", {}) == {"a": 1}
    assert g.ask(["one", "two"], "", "", {}) == {"a": 1} and sum("one" in u for u in seen) == 1
    with pytest.raises(QuotaExhausted):
        g.ask(["one"], "", "", {})


def test_new_reports_jump_the_queue():
    state = {"reports": {}}
    assert app.update_queue(state, {"b": "u", "a": "u"}) == []
    assert app.update_queue(state, {"new": "u", "b": "u", "a": "u"}) == ["new"]
    assert app.next_up(state, {"backlog": True}) == ["new", "b", "a"]
    assert app.next_up(state, {"backlog": False}) == ["new"]


class FakeSource:
    name = "CEEW"

    def resolve(self, key, url):
        return app.Report(key, url, "Smart meters", "Report", "2026-12", "http://x/a.pdf")

    def download(self, report, path):
        path.write_bytes(b"%PDF")


class FakeReleases:
    def __init__(self):
        self.up = []

    def upload(self, tag, title, notes, path):
        self.up.append(path.name)
        return f"https://x/{path.name}"


CC = "This work is licenced under the Creative Commons Attribution Noncommercial 4.0 licence. "


def setup(tmp_path, monkeypatch, pages=None):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(app, "page_texts", lambda p: pages or [CC + PAGES[0], PAGES[1]])
    monkeypatch.setattr(app.audio, "narrate", lambda s, v, a, wav, llm, closing: (wav.write_bytes(b""), [(0, "h"), (9, "i")])[1])
    monkeypatch.setattr(app.audio, "mp3", lambda w, out, t, s: (out.write_bytes(b"abc"), 60.0)[1])
    cfg = {"types": ["report"], "backlog": True, "backlog_since_year": 2024, "script": CFG, "voice": {}, "max_reports_per_run": 1,
           "minutes_per_run": 9, "show": {"title": "Show & Tell", "author": "a", "email": "", "description": "d"}}
    return cfg, {"reports": {"k": {"url": "http://x/k", "seen": "2026-12-22", "queue": "backlog", "status": "queued", "order": 0}}}


def test_interrupted_report_publishes_nothing_then_resumes(tmp_path, monkeypatch):
    cfg, state = setup(tmp_path, monkeypatch)
    good, rel = script("There are 79 million meters."), FakeReleases()
    assert app.run(cfg, state, FakeSource(), FakeLLM(plan(2), good, OK, QuotaExhausted()), rel, ["k"]) == 0
    assert state["reports"]["k"]["status"] == "queued" and rel.up == []
    app.run(cfg, state, FakeSource(), FakeLLM(good, OK), rel, ["k"])
    assert state["reports"]["k"]["status"] == "published" and rel.up == ["k.mp3"]
    xml = publish.feed(cfg["show"], "https://o.github.io/r", app.published(state))
    items = ET.fromstring(xml).findall("channel/item")
    assert items[-1].findtext("title") == "Meters: T" and items[0].find("enclosure").get("length") == "3"
    assert "AI-generated" in items[0].findtext("description")


def test_bad_script_is_retried_and_never_published(tmp_path, monkeypatch):
    cfg, state = setup(tmp_path, monkeypatch)
    bad, rel = script("There are 97 million meters."), FakeReleases()
    llm = FakeLLM(plan(1), bad, OK, {"turns": []}, OK)
    assert app.run(cfg, state, FakeSource(), llm, rel, ["k"]) == 0
    entry = state["reports"]["k"]
    assert entry["status"] == "queued" and entry["attempts"] == 1 and rel.up == [] and app.next_up(state, cfg) == []
    entry["tried"] = "2026-01-01"
    assert app.next_up(state, cfg) == ["k"]


def test_report_without_an_open_licence_is_left_out(tmp_path, monkeypatch):
    cfg, state = setup(tmp_path, monkeypatch, PAGES)
    app.run(cfg, state, FakeSource(), FakeLLM(), FakeReleases(), ["k"])
    assert state["reports"]["k"]["reason"].startswith("no licence")


def test_licence_wording():
    ok = publish.licence_allows_adaptation
    assert ok(["Creative Commons Attribution- Non\x02commercial 4.0"]) and ok(["under CC BY-NC 4.0"])
    assert not ok(["All rights reserved"]) and not ok(["Creative Commons Attribution-NonCommercial-NoDerivatives 4.0"]) and not ok(["CC BY-NC-ND 4.0"])


def test_robotic_lines_are_caught():
    lines = [("KABIR", "And the financial impact? What did they find?"), ("KABIR", "Which three?"), ("NAINA", "Exactly. It was massive."),
             ("NAINA", "It went from 9.7% to 23.7% in 2024."), ("KABIR", "Oh. He isn't choosing two o'clock."), ("NAINA", "There is a subsidy for exactly one thing.")]
    report = caught({"segments": [{"heading": "h", "turns": [{"speaker": s, "text": t} for s, t in lines]}]})
    assert [line[3] for line in report.splitlines()[:3]] == ["2", "3", "4"]
    assert "crumbs" in report                 # six short lines in a row


def test_teasing_after_the_opening_is_caught():
    turns = [{"speaker": "NAINA", "text": "The feeder sags every winter afternoon because the pumps all start together, and the plant then trips on low voltage."}] * 9
    turns = turns + [{"speaker": "NAINA", "text": "And it gets worse, because the plant trips again in the evening when the same pumps are switched off one after another."}]
    report = caught({"segments": [{"heading": "h", "turns": turns}]})
    assert report.startswith("- [10] teases") and "\n" not in report


def test_agreeing_noises_and_gestures_are_removed():
    turns = [{"speaker": "NAINA", "text": "Exactly. When it sags, it trips.", "style": "shrugging"}, {"speaker": "KABIR", "text": "Exactly.", "style": "amused"}]
    tidy({"segments": [{"turns": turns}]})
    assert [(t["text"], t["style"]) for t in turns] == [("When it sags, it trips.", ""), ("Exactly.", "amused")]


def test_busy_models_get_another_round_later():
    from ceewcast.llm import Busy
    waits, answers = [], [Busy("a"), Busy("b"), "ok"]
    g = Gemini("k", sleep=waits.append, rounds=3)

    def one_round(models, body, read):
        a = answers.pop(0)
        if isinstance(a, Exception):
            raise a
        return a
    g._round = one_round
    assert g.send(["m"], {}, None) == "ok" and waits == [300, 900]


def test_only_named_older_reports_are_made_when_the_backlog_is_off():
    class S:
        key = staticmethod(lambda url: url.rsplit("/", 1)[-1] if "/publications/" in url else None)
    state = {"reports": {}}
    app.update_queue(state, {"a": "u", "b": "u", "c": "u"})
    app.add_named(state, {"wanted": ["https://x/publications/c", "https://x/publications/a", "nonsense"]}, S)
    assert app.next_up(state, {"backlog": False}) == ["c", "a"]
    app.update_queue(state, {"new": "u", "a": "u"})
    assert app.next_up(state, {"backlog": False}) == ["new", "c", "a"]
    assert app.next_up(state, {"backlog": True}) == ["new", "c", "a", "b"]
    app.add_named(state, {"wanted": ["https://x/publications/a", "https://x/publications/c"], "first": ["https://x/publications/b"]}, S)      # rearranged later
    assert app.next_up(state, {"backlog": False}) == ["b"]         # nothing overtakes the reports under first
    state["reports"]["b"]["tried"] = app.date.today().isoformat()
    assert app.next_up(state, {"backlog": False}) == []
    state["reports"]["b"]["status"] = "failed"
    assert app.next_up(state, {"backlog": False}) == ["new", "a", "c"]


def test_a_report_stays_out_of_the_feed_until_it_is_published():
    state = {"reports": {"k": {"status": "queued", "episodes": {"1": {"title": "T"}}}}}
    assert app.published(state) == []
    state["reports"]["k"].update(status="published", published="2026-12-30")
    assert len(app.published(state)) == 1


def test_names_in_front_of_a_repaired_line_are_not_read_aloud():
    from ceewcast.writer import LABEL
    assert LABEL.sub("", "[12] NAINA: They can.") == "They can." and LABEL.sub("", "Kabir, 20% more: really?") == "Kabir, 20% more: really?"


def test_the_rewrite_answers_the_listeners_review(tmp_path):
    llm = FakeLLM(plan(1), script("There are 79 million meters."), OK)
    w = writer(llm, tmp_path)
    w.part(w.plan(), 1)
    assert "It drags. Instead: Cut it." in llm.producer and "keep: the opening" in llm.producer


def test_a_loosely_put_point_does_not_sink_an_episode_but_a_false_one_does(tmp_path):
    def issue(severity):
        return {"issues": [{"turn": 1, "problem": "p", "report_says": "r", "page": 1, "severity": severity}], "confirmed": []}
    fix = {"turns": [{"turn": 1, "text": "There are 79 million meters.", "pages": [1]}]}
    w = writer(FakeLLM(plan(1), script("There are 79 million meters."), issue("serious"), fix, issue("minor")), tmp_path / "a")
    assert w.part(w.plan(), 1)["checked"]
    w = writer(FakeLLM(plan(1), script("There are 79 million meters."), issue("minor"), fix, issue("serious")), tmp_path / "b")
    with pytest.raises(NeedsReview):
        w.part(w.plan(), 1)


def test_an_old_report_does_not_sound_like_news():
    from ceewcast.writer import undated
    said = ["CEEW published it this May.", "Before the next meeting, someone has to check.", "In May 2025, a year later."]
    assert [i for i, _ in undated({"segments": [{"turns": [{"text": x} for x in said]}]})] == [1]


def test_only_a_few_turns_may_open_with_wait():
    from ceewcast.writer import calm
    texts = ["Wait\u2014how steady is it?", "Waiting is dear.", "Hold on. why?", "<sigh> Wait, stop\u2014a link?", "Hang on a second, no."]
    s = {"segments": [{"turns": [{"text": x} for x in texts]}]}
    calm(s)
    assert [t["text"] for t in s["segments"][0]["turns"]] == ["Wait\u2014how steady is it?", "Waiting is dear.", "Why?", "<sigh> A link?", "No."]


def test_every_episode_says_early_what_it_is_about():
    from ceewcast.writer import introduce, introduced
    turns = [{"speaker": s, "text": t} for s, t in (("NAINA", "It was above normal in May."), ("KABIR", "How hot?"), ("NAINA", "Very hot."), ("KABIR", "I see."))]
    s = {"segments": [{"turns": turns}]}
    assert not introduced(s, "Above Normal")            # the weather is not the show
    introduce(s, "Above Normal", "Why do hot nights matter?")
    introduce(s, "Above Normal", "Why do hot nights matter?")
    assert [(t["speaker"], t["text"]) for t in turns[2:]] == [("NAINA", "Very hot."), ("KABIR", "Why do hot nights matter?"),
                                                              ("NAINA", "That's exactly what we'll talk about in this episode of Above Normal."), ("KABIR", "I see.")]
    assert "introduces the episode" not in caught(s, "Above Normal")


def test_nobody_answers_their_own_question_to_introduce_the_episode():
    turns = [{"speaker": "KABIR", "text": "The weather?"}, {"speaker": "NAINA", "text": "Not that. What is? That's what we'll talk about in this episode of Above Normal."}]
    assert "- [2] Naina asks the question" in caught({"segments": [{"turns": turns}]}, "Above Normal")


def two_parts(tmp_path, repeats, *more):
    good = script("There are 79 million meters.")
    llm = FakeLLM(plan(2), good, OK, script("Again, 79 million meters."), OK, *more)
    llm.repeats = repeats
    return llm, writer(llm, tmp_path)


def test_nothing_is_said_twice_in_an_episode(tmp_path):
    twice = [{"turn": 4, "repeats_turn": 1, "what": "The number of meters.", "do": "Cut it.", "severity": "serious"}]
    cut = {"turns": [{"turn": 4, "text": "NAINA: And they work.", "pages": []}, {"turn": 9, "text": "Stray.", "pages": []}]}
    llm, w = two_parts(tmp_path, [twice], cut, OK)
    s = w.episode(w.plan())
    assert [t["text"] for t in turns_of(s)][3] == "And they work." and s["summary"] == "In short."
    assert "- 79 million: turns 1, 4" in llm.whole
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plan.json", "script.json"]
    assert w.episode(w.plan()) == s and not llm.answers          # finished, so asking again costs nothing


def test_an_episode_that_keeps_repeating_itself_is_not_published(tmp_path):
    twice = [{"turn": 4, "repeats_turn": 1, "what": "The number of meters.", "do": "Cut it.", "severity": "serious"}]
    llm, w = two_parts(tmp_path, [twice, twice], {"turns": []})
    with pytest.raises(NeedsReview, match="repeats"):
        w.episode(w.plan())
    assert sorted(p.name for p in tmp_path.iterdir()) == ["part-1.json", "plan.json"]       # only the repeating part is written again


def test_rounds_are_counted_across_days_so_a_script_gets_finished(tmp_path, monkeypatch):
    """The allowance ran out after every round for two days, and each new run began counting, and polishing, again."""
    small = [{"turn": 4, "repeats_turn": 1, "what": "The number of meters.", "do": "Cut it.", "severity": "minor"}]
    cut = {"turns": [{"turn": 4, "text": "And they work.", "pages": []}]}
    llm, w = two_parts(tmp_path, [small], cut)
    check, calls = w._check, []

    def stop(script, plan, n):
        calls.append(n)
        if len(calls) == 3:
            raise QuotaExhausted
        check(script, plan, n)
    monkeypatch.setattr(w, "_check", stop)
    with pytest.raises(QuotaExhausted):
        w.episode(w.plan())
    assert json.loads((tmp_path / "repeats.json").read_text()) == {"round": 1}
    assert json.loads((tmp_path / "part-2.json").read_text())["tries"] == 2
    minor = {"issues": [{"turn": 1, "problem": "p", "report_says": "r", "page": 1, "severity": "minor"}], "confirmed": []}
    llm.answers, llm.repeats = [minor], [small]                 # only small things are left, so it is done
    s = w.episode(w.plan())
    assert turns_of(s)[3]["text"] == "And they work." and "tries" not in s
    assert sorted(p.name for p in tmp_path.iterdir()) == ["plan.json", "script.json"]


def test_later_parts_carry_on_instead_of_starting_again(tmp_path):
    llm, w = two_parts(tmp_path, [])
    w.episode(w.plan())
    first, second = [p for p in llm.prompts if p.startswith("Write part")]
    assert "names the show" in first and "names the show" not in second
    assert "[1] NAINA: There are 79 million meters." in second and "The first line follows directly" in second


def test_each_finding_belongs_to_one_part(tmp_path):
    p = plan(2)
    p["parts"][1]["evidence_ids"] = ["e1", "e2", "e2"]
    p["parts"].append({"question": "Q", "evidence_ids": ["e1"]})
    out = writer(FakeLLM(p), tmp_path).plan()
    assert [x["evidence_ids"] for x in out["parts"]] == [["e1"], ["e2"], ["lost"]]
