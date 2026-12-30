import base64

import numpy as np
import pytest

from ceewcast import audio
from ceewcast.llm import LLMError, QuotaExhausted

VOICE = {"NAINA": "n", "KABIR": "k", "models": ["one", "two"], "listener": ["ear"]}
SCRIPT = {"segments": [{"heading": h, "turns": [{"speaker": "NAINA", "text": f"{h}. Solar plants <laugh> tripping |right| again at 9.7%", "style": "dry"},
                                                {"speaker": "KABIR", "text": "Because the feeder failed", "style": ""}]} for h in ("A", "B")]}


@pytest.fixture(autouse=True)
def any_pace(monkeypatch):
    monkeypatch.setattr(audio, "PACE", (0, 99))
    monkeypatch.setattr(audio, "WORDS_PER_REQUEST", 15)          # one request for each of the two chapters


class FakeVoices:
    """Speaks one second for each request. says maps a model to what the listener hears."""

    def __init__(self, says="solar plants tripping again at nine percent because the feeder failed", quota=99):
        self.gone, self.stand_ins = {}, set()
        self.spent, self.says, self.quota, self.asked = set(), says, quota, []

    def send(self, models, body, read, stand_in=True):
        if models == ["ear"]:
            return read([{"text": self.says}])
        self.asked.append((models[0], body))
        if models[0] == "one" and len(self.asked) > self.quota:
            self.spent.add("one")
            raise QuotaExhausted
        pcm = (np.sin(np.arange(audio.RATE) / 20) * 9000).astype("<i2").tobytes()
        return read([{"inlineData": {"data": base64.b64encode(pcm).decode()}}])


def test_chapters_follow_the_sound(tmp_path):
    v = FakeVoices()
    chapters = audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)
    assert [(round(s, 2), h) for s, h in chapters] == [(0.3, "A"), (1.65, "B")]
    parts = v.asked[0][1]["contents"][0]["parts"]
    assert parts[0]["speechMetadata"] == {"speaker": "Naina", "style": "dry"} and "9.7 percent" in parts[0]["text"]


def test_an_episode_never_changes_voice_model_even_over_days(tmp_path):
    v = FakeVoices(quota=1)
    with pytest.raises(QuotaExhausted):
        audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)
    assert [m for m, _ in v.asked] == ["one", "one"]              # begun in "one", so "two" is not used
    tomorrow = FakeVoices()
    audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", tomorrow)
    assert [m for m, _ in tomorrow.asked] == ["one"]


def test_an_episode_not_yet_begun_goes_to_the_model_with_allowance_left(tmp_path):
    v = FakeVoices(quota=0)
    audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)
    assert [m for m, _ in v.asked] == ["one", "two", "two"]


def test_garbled_audio_is_not_published(tmp_path):
    with pytest.raises(LLMError):
        audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", FakeVoices(says="something else entirely"))


def test_the_script_is_cut_into_few_even_requests(monkeypatch):
    monkeypatch.setattr(audio, "WORDS_PER_REQUEST", 520)
    turn = {"speaker": "NAINA", "text": "word " * 100}
    cut = lambda *chapters: [len(p) for p in audio.parts_of([{"heading": "h", "turns": [turn] * n} for n in chapters])]
    assert cut(6) == [3, 3] and cut(12) == [4, 4, 4]              # no stubs
    assert cut(2, 2) == [4] and cut(3, 4) == [3, 4]               # short chapters share one, and a break falls between chapters if it can
    assert cut(1, 1, 1, 1, 1, 1) == [3, 3]


def test_a_chapter_inside_a_recording_starts_at_the_pause():
    talk = np.sin(np.arange(audio.RATE * 10) / 20).astype(np.float32)
    sound = np.concatenate([talk, np.zeros(audio.RATE // 2, np.float32), talk])
    turn = {"text": "word " * 50}
    starts = audio.chapter_starts([("A", turn), (None, turn), ("B", {"text": "word " * 80})], sound)
    assert starts[0] == ("A", 0.0) and abs(starts[1][1] - 10.4) < 0.1


def test_parts_voiced_before_the_allowance_ran_out_are_not_voiced_again(tmp_path):
    one = {**VOICE, "models": ["one"]}
    with pytest.raises(QuotaExhausted):
        audio.narrate(SCRIPT, one, {}, tmp_path / "a.wav", FakeVoices(quota=1))
    tomorrow = FakeVoices()
    audio.narrate(SCRIPT, one, {}, tmp_path / "a.wav", tomorrow)
    assert len(tomorrow.asked) == 1
