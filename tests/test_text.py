import pytest

from ceewcast.grounding import Source
from ceewcast.speech import speakable

PAGES = ["India has installed 79 million smart meters. " * 8,
         "Billing efficiency rose by 5–11 percentage points. Discoms recovered INR 57 crore. The loss was 9.70% in FY24. " * 4,
         "A total of 1,24,000 consumers paid INR 1,250 each. " * 6]


@pytest.mark.parametrize("text,missing,unit,pages", [
    ("There are 79 million meters.", 0, 0, [1]),
    ("Efficiency rose 5 to 11 percentage points.", 0, 0, [2]),
    ("Efficiency rose 5 to 11 percent.", 0, 2, [2]),
    ("They recovered INR 57 lakh.", 0, 1, [2]),
    ("They recovered INR 58 crore.", 1, 0, []),
    ("The loss was 9.7%.", 0, 0, [2]),
    ("Some 124,000 consumers.", 0, 0, [3]),
    ("Sixty-five thousand consumers.", 1, 0, []),
    ("Across 3 of the 5 discoms.", 0, 0, []),
])
def test_figures_are_traced(text, missing, unit, pages):
    m, u, p = Source(PAGES).check_turn(text, [])
    assert (len(m), len(u), p) == (missing, unit, pages)


@pytest.mark.parametrize("text,spoken", [
    ("INR 57 crore", "57 crore rupees"),
    ("₹1,250 per kWh", "1250 rupees per kilowatt hour"),
    ("rose 5–11 percentage points", "rose 5 to 11 percentage points"),
    ("9.7% to 23.7%", "9.7 percent to 23.7 percent"),
    ("in 2023-24", "in 2023 to 24"),
    ("15.3 GW under PM-KUSUM", "15.3 gigawatts under P M Koosum"),
    ("the RDSS and AMISPs", "the R D S S and A M I S Ps"),
    ("PM2.5 at 60 µg/m3", "P M 2 point 5 at 60 micrograms per cubic metre"),
    ("40 MtCO2e", "40 million tonnes of C O 2 equivalent"),
    ("INR 2–3 lakh crore", "2 to 3 lakh crore rupees"),
    ("USD 1.5 billion", "1.5 billion dollars"),
    ("a 1 MW plant at the 33/11 kV substation, not 2.4 MW", "a 1 megawatt plant at the 33 by 11 kilovolt substation, not 2.4 megawatts"),
    ("the CUF is 19%", "the C U F is 19 percent"),
])
def test_speech(text, spoken):
    assert speakable(text) == spoken


def test_respellings_are_not_spelled_out():
    say = {"rabi": "RAH-bee", "PM-KUSUM": "P M KOO-soom", "CUF": "C U F"}
    assert speakable("The rabi CUF under PM-KUSUM", say) == "The Rah-bee C U F under P M Koosum"
