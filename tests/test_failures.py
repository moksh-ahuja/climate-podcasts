"""Things that will go wrong one day. Each test makes one of them happen."""
import json
from datetime import date, timedelta

import pytest
import requests

from ceewcast import __main__ as app, alerts, audio, publish
from ceewcast.llm import Gemini, KeyRefused, ModelsGone, QuotaExhausted
from ceewcast.sources import Ceew, SiteBlocked
from tests.test_audio import SCRIPT, VOICE, FakeVoices
from tests.test_flow import OK, FakeLLM, FakeReleases, FakeSource, plan, script, setup


class Page:
    def __init__(self, status=200, content=b"", headers=None, body=None):
        self.status_code, self.headers, self.ok = status, headers or {}, status < 400
        self.content = content if body is None else json.dumps(body).encode()
        self.text = self.content.decode()

    def json(self):
        return json.loads(self.content)

    def raise_for_status(self):
        if not self.ok:
            raise requests.HTTPError(self.status_code)


ANSWER = Page(body={"candidates": [{"content": {"parts": [{"text": '{"a": 1}'}]}}]})
GONE, NOT_FREE = Page(404, b"no longer available"), Page(429, b"Quota exceeded for metric: free_tier_requests, limit: 0, model: x PerDay")


def old(days):
    return (date.today() - timedelta(days=days)).isoformat()


@pytest.mark.parametrize("page", [Page(403, b"<title>Just a moment...</title>", {"cf-mitigated": "challenge"}),
                                  Page(200, b"<html><title>Just a moment...</title>"), Page(503), Page(429)])
def test_a_blocked_site_is_waited_for_and_never_misread(page, monkeypatch):
    s, waits = Ceew(), []
    s.crawl_delay, s.sleep, s.http.get = 0.01, waits.append, lambda *a, **k: page
    with pytest.raises(SiteBlocked):
        s.resolve("k", "https://www.ceew.in/publications/k")
    assert len(waits) == 2


def test_an_unreadable_page_is_not_taken_for_an_unwanted_type():
    s = Ceew()
    s.http.get = lambda *a, **k: Page(200, b"<html><h1>New design</h1></html>")
    with pytest.raises(RuntimeError, match="changed its design"):
        s.resolve("k", "https://www.ceew.in/publications/k")


def full(tmp_path, monkeypatch):
    cfg, state = setup(tmp_path, monkeypatch)
    llm = FakeLLM(plan(1), script("There are 79 million meters."), OK)
    llm.asked, llm.gone, llm.stand_ins = 5, {}, set()
    source = FakeSource()
    source.base, source.key = "https://x", lambda url: url.rsplit("/", 1)[-1]
    return cfg, state, llm, source


def test_reports_in_the_queue_are_made_even_if_the_site_cannot_be_searched(tmp_path, monkeypatch):
    cfg, state, llm, source = full(tmp_path, monkeypatch)

    def discover():
        raise SiteBlocked("challenge")
    source.discover = discover
    assert app.run(cfg, state, source, llm, FakeReleases()) == 0
    assert state["reports"]["k"]["status"] == "published"
    assert not alerts.due(state["problems"]["site"])          # one bad day is not worth an email
    state["problems"]["site"]["since"] = old(2)
    assert alerts.due(state["problems"]["site"])


def test_a_site_that_blocks_a_report_costs_it_no_attempt(tmp_path, monkeypatch):
    cfg, state, llm, source = full(tmp_path, monkeypatch)

    def resolve(*a):
        raise SiteBlocked("challenge")
    source.resolve, source.discover = resolve, lambda: {"k": "u"}
    app.run(cfg, state, source, llm, FakeReleases())
    assert state["reports"]["k"]["status"] == "queued" and "attempts" not in state["reports"]["k"] and app.next_up(state, cfg) == ["k"]


def gemini(post, listed=()):
    g = Gemini("k", sleep=lambda s: None)
    g.http.post = lambda url, **kw: post(url.split("models/")[-1].split(":")[0])
    g.http.get = lambda url, **kw: Page(body={"models": [{"name": f"models/{n}", "supportedGenerationMethods": ["generateContent"]} for n in listed]})
    return g


def test_a_withdrawn_model_is_passed_over_and_not_asked_twice():
    asked = []
    g = gemini(lambda m: (asked.append(m), {"old": GONE, "paid": NOT_FREE}.get(m, ANSWER))[1])
    for _ in range(2):
        assert g.ask(["old", "paid", "good"], "", "", {}) == {"a": 1}
    assert asked == ["old", "paid", "good", "good"] and not g.stand_ins


def test_when_every_model_has_gone_current_ones_stand_in():
    g = gemini(lambda m: ANSWER if m == "gemini-7-flash" else GONE, ["gemini-5-flash", "gemini-7-flash-image", "gemini-7-flash-tts", "gemini-7-flash", "text-embedding-9"])
    assert g.ask(["old"], "", "", {}) == {"a": 1} and "gemini-7-flash" in g.stand_ins
    with pytest.raises(ModelsGone):
        gemini(lambda m: GONE).ask(["old"], "", "", {})


def test_a_spent_allowance_is_not_mistaken_for_a_withdrawn_model():
    spent = Page(429, b'"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier" limit: 20')
    with pytest.raises(QuotaExhausted):
        gemini(lambda m: spent if m == "a" else GONE).ask(["a", "b"], "", "", {})


def test_one_model_refusing_a_request_is_not_a_bad_key():
    g = gemini(lambda m: Page(403, b"PERMISSION_DENIED for this model") if m == "a" else Page(400, b"INVALID_ARGUMENT") if m == "b" else ANSWER)
    assert g.ask(["a", "b", "c"], "", "", {}) == {"a": 1}
    with pytest.raises(KeyRefused):
        gemini(lambda m: Page(400, b"API_KEY_INVALID")).ask(["a"], "", "", {})
    with pytest.raises(KeyRefused):
        gemini(lambda m: Page(400, b"API key expired")).ask(["a"], "", "", {})


def test_voices_that_have_gone_are_replaced_for_the_whole_episode(tmp_path, monkeypatch):
    monkeypatch.setattr(audio, "PACE", (0, 99))
    v = FakeVoices()
    send = v.send

    def gone(models, body, read, stand_in=True):
        if models[0] in ("one", "two"):
            v.gone[models[0]] = "retired"
            raise ModelsGone(models[0])
        return send(models, body, read)
    v.send, v.alternatives = gone, lambda voices: ["three"]
    audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)
    assert {m for m, _ in v.asked} == {"three"} and v.stand_ins == {"three"}
    v.alternatives = lambda voices: []
    with pytest.raises(ModelsGone):
        audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)


def test_a_recording_of_an_impossible_length_is_rejected_without_a_listener(tmp_path):
    v = FakeVoices()                      # one second for a dozen words
    with pytest.raises(Exception, match="garbled"):
        audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)


def test_a_run_cut_short_between_episodes_leaves_the_feed_alone_and_repeats_nothing(tmp_path, monkeypatch):
    cfg, state = setup(tmp_path, monkeypatch)
    good, rel, done = script("There are 79 million meters."), FakeReleases(), []

    def narrate(s, v, a, wav, llm, closing):
        if len(done) == 1:
            done.append("cut")
            raise KeyboardInterrupt           # what a cancelled job looks like
        done.append("ok")
        wav.write_bytes(b"")
        return [(0, "h")]
    monkeypatch.setattr(app.audio, "narrate", narrate)
    with pytest.raises(KeyboardInterrupt):
        app.run(cfg, state, FakeSource(), FakeLLM(plan(2), good, OK, good, OK), rel, ["k"])
    state = app.load_state()                  # only what reached the disk
    assert list(state["reports"]["k"]["episodes"]) == ["1"] and app.published(state) == []
    app.run(cfg, state, FakeSource(), FakeLLM(), rel, ["k"])
    out = app.published(state)
    assert rel.up == ["k-1.mp3", "k-2.mp3"] and [e["number"] for e in out] == [1, 2] and out[0]["published"] < out[1]["published"]


def test_a_damaged_pdf_is_fetched_again(tmp_path, monkeypatch):
    cfg, state = setup(tmp_path, monkeypatch)

    def broken(p):
        raise ValueError("damaged")
    monkeypatch.setattr(app, "page_texts", broken)
    app.run(cfg, state, FakeSource(), FakeLLM(), FakeReleases(), ["k"])
    assert not (tmp_path / "work" / "k.pdf").exists() and state["reports"]["k"]["status"] == "queued"


class FakeGitHub:
    def __init__(self):
        self.headers, self.calls = {}, []

    def request(self, method, url, json, timeout):
        self.calls.append((method, url.split("/issues")[-1], json))
        return Page(body={"number": 7})


def test_each_problem_becomes_one_issue_that_closes_itself(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "someone/show")
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    hub, state = FakeGitHub(), {}
    for _ in range(3):                        # three runs in a row
        alerts.raised(state, "key", "The key is refused", "Replace it.")
        alerts.report(state, hub)
    assert len(hub.calls) == 1 and "@someone" in hub.calls[0][2]["body"]
    alerts.solved(state, "key")
    alerts.report(state, hub)
    assert [c[:2] for c in hub.calls[1:]] == [("POST", "/7/comments"), ("PATCH", "/7")] and state["problems"] == {}


def test_failed_left_out_and_stuck_reports_are_reported():
    llm = FakeLLM()
    llm.asked, llm.gone, llm.stand_ins = 1, {}, set()
    row = {"url": "u", "order": 0, "seen": old(30), "tried": old(1)}
    state = {"reports": {"a": {**row, "status": "failed", "queue": "new", "error": "E"}, "b": {**row, "status": "skipped", "queue": "first", "reason": "no licence"},
                         "c": {**row, "status": "skipped", "queue": "backlog", "reason": "type"}, "d": {**row, "status": "queued", "queue": "first"}}}
    app.look_after(state, {"backlog": False}, llm, False)
    assert set(state["problems"]) == {"report a", "report b", "stuck"} and not alerts.due(state["problems"]["stuck"])
    state["problems"]["stuck"]["since"] = old(10)
    assert alerts.due(state["problems"]["stuck"])
    state["reports"]["a"].update(status="published", published=date.today().isoformat())
    app.look_after(state, {"backlog": False}, llm, False)
    assert not alerts.due(state["problems"]["stuck"]) and state["problems"]["report a"]["solved"]


def test_the_public_feed_is_checked():
    e = {"guid": "k/1", "audio": "https://x/a.mp3", "bytes": 3, "published": "2026-12-30"}

    class Web:
        get = staticmethod(lambda url, **k: Page(200, b"<rss><channel><title>T</title><item><guid>k/1</guid></item></channel></rss>"))
        size, cover = 3, publish.Path("cover.jpg").stat().st_size

        def head(self, url, **k):
            return Page(200, headers={"Content-Length": str(self.cover if url.endswith(publish.COVER) else self.size)})
    web, no_wait = Web(), lambda s: None
    assert publish.verify("https://s", [e], "T", 2, web, no_wait) == 0
    assert publish.verify("https://s", [e], "New name", 2, web, no_wait) == 1
    web.cover = 0
    assert publish.verify("https://s", [e], "T", 2, web, no_wait) == 1
    web.size, web.cover = 0, Web.cover
    assert publish.verify("https://s", [e], "T", 2, web, no_wait) == 1
    assert publish.verify("https://s", [e, {**e, "guid": "k/2"}], "T", 2, web, no_wait) == 1


def test_a_script_that_nearly_passed_is_carried_on_once_and_then_written_afresh(tmp_path):
    from ceewcast.writer import NeedsReview
    from tests.test_flow import writer
    bad = script("There are 97 million meters.")
    for left in (True, False):
        with pytest.raises(NeedsReview):
            writer(FakeLLM(*([bad] if left else []), OK, {"turns": []}, OK), tmp_path).episode(plan(1), 1)
        assert (tmp_path / "episode-1.json").exists() == left


def test_a_show_that_fails_every_day_still_counts_as_stuck():
    llm = FakeLLM()
    llm.asked, llm.gone, llm.stand_ins = 1, {}, set()
    state = {"reports": {"a": {"url": "u", "order": 0, "status": "queued", "queue": "first", "tried": date.today().isoformat()}}}
    app.look_after(state, {"backlog": False}, llm, False)
    assert "solved" not in state["problems"]["stuck"]


def test_a_long_wait_is_told_apart_from_a_breakdown():
    llm = FakeLLM()
    llm.asked, llm.gone, llm.stand_ins = 1, {}, set()
    r = {"url": "u", "order": 0, "status": "queued", "queue": "first", "report": {"title": "Heat"}, "waiting": "the day's free allowance ran out"}
    state = {"reports": {"a": r}}
    app.look_after(state, {"backlog": False}, llm, False)
    assert not alerts.due(state["problems"]["slow"])              # two or three days are normal
    state["problems"]["slow"]["since"] = old(4)
    app.look_after(state, {"backlog": False}, llm, False)
    assert alerts.due(state["problems"]["slow"]) and "not a breakdown" in state["problems"]["slow"]["body"]
    r.update(status="published", published=date.today().isoformat())
    app.look_after(state, {"backlog": False}, llm, False)
    assert state["problems"]["slow"]["solved"]
