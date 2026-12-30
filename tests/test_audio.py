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


def test_an_episode_never_changes_voice_model_halfway(tmp_path):
    v = FakeVoices(quota=1)
    audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", v)
    assert [m for m, _ in v.asked] == ["one", "one", "two", "two"]


def test_garbled_audio_is_not_published(tmp_path):
    with pytest.raises(LLMError):
        audio.narrate(SCRIPT, VOICE, {}, tmp_path / "a.wav", FakeVoices(says="something else entirely"))


def test_long_segments_are_cut_without_stubs():
    turns = [{"speaker": "NAINA", "text": "word " * 100}] * 6
    assert [len(p) for p in audio.parts_of({"turns": turns})] == [6]
    assert [len(p) for p in audio.parts_of({"turns": turns * 2})] == [5, 7]


def test_parts_voiced_before_the_allowance_ran_out_are_not_voiced_again(tmp_path):
    one = {**VOICE, "models": ["one"]}
    with pytest.raises(QuotaExhausted):
        audio.narrate(SCRIPT, one, {}, tmp_path / "a.wav", FakeVoices(quota=1))
    tomorrow = FakeVoices()
    audio.narrate(SCRIPT, one, {}, tmp_path / "a.wav", tomorrow)
    assert len(tomorrow.asked) == 1
