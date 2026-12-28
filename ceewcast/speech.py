"""Turns written text into something a voice model reads correctly."""
from __future__ import annotations

import re

# Said as words, not spelled out letter by letter.
SAY = {
    "CEEW": "C E E W", "PM-KUSUM": "P M Koosum", "KUSUM": "Koosum", "NITI Aayog": "Neeti Aayog", "NITI": "Neeti",
    "UDAY": "Uday", "FAME": "fame", "BESS": "bess", "COP": "cop", "UNICEF": "Unicef", "NASA": "Nasa",
    "SAUBHAGYA": "Saubhagya", "TERI": "Terry", "GIZ": "G I Z", "AMRUT": "Amrut", "ASEAN": "Azeean", "OPEC": "Opec",
    "DISCOM": "discom", "DISCOMs": "discoms", "DISCOMS": "discoms", "MoU": "M O U", "EVs": "E Vs",
}

UNITS = [
    (r"µg/m3|μg/m3|µg/m³|μg/m³|ug/m3", "micrograms per cubic metre"),
    (r"MtCO2e?q?|MtCO₂e?q?", "million tonnes of C O 2 equivalent"),
    (r"GtCO2e?q?|GtCO₂e?q?", "billion tonnes of C O 2 equivalent"),
    (r"tCO2e?q?|tCO₂e?q?", "tonnes of C O 2 equivalent"),
    (r"kWh", "kilowatt hours"), (r"MWh", "megawatt hours"), (r"GWh", "gigawatt hours"), (r"TWh", "terawatt hours"),
    (r"kVArh", "kilovar hours"), (r"kVA", "kilo volt amperes"), (r"kV", "kilovolts"),
    (r"kWp?", "kilowatts"), (r"MWp?", "megawatts"), (r"GWp?", "gigawatts"), (r"TW", "terawatts"),
    (r"km²|km2|sq\.? ?km", "square kilometres"), (r"km", "kilometres"), (r"kg", "kilograms"),
    (r"°C|℃", "degrees Celsius"), (r"MMT", "million metric tonnes"), (r"mn", "million"), (r"bn", "billion"),
    (r"pp", "percentage points"), (r"ha", "hectares"),
]
MEASURE = r"((?:kilo|mega|giga|tera)(?:watt|volt)(?: hour)?|kilometre|kilogram|hectare)"
NOUNS = "plants?|projects?|substations?|systems?|solar|mains|feeders?|lines?|connections?|networks?|targets?|side|levels?|rating|batter(?:y|ies)|turbines?"
AMOUNT = r"\d[\d,]*(?:\.\d+)?(?:\s+to\s+\d[\d,]*(?:\.\d+)?)?(?:\s+(?:lakh crore|thousand|lakh|crore|million|billion|trillion|mn|bn))?"


def speakable(text, say_as=None):
    t = text.replace("’", "'").replace("“", '"').replace("”", '"').replace("\u00a0", " ")
    # Respellings such as "RAH-bee" would otherwise be spelled out as acronyms. The list above knows better than the model.
    say = {**{k: re.sub(r"[A-Z]{2,}", lambda m: m.group().title(), v) for k, v in (say_as or {}).items()}, **SAY}
    for written in sorted(say, key=len, reverse=True):
        t = re.sub(rf"(?<![\w-]){re.escape(written)}(?![\w])", say[written], t)
    t = re.sub(r"\b((?:19|20)\d\d)\s*[–—-]\s*(\d\d)\b(?!\d)", r"\1 to \2", t)       # 2023-24
    t = re.sub(r"\bFY\s?'?(\d\d(?:\d\d)?)\b", r"financial year \1", t)
    t = re.sub(r"(?<=\d)\s*[–—-]\s*(?=\d)", " to ", t)
    t = re.sub(r"(?<=\d)\s?%\s*(?= to\b)", " percent", t)
    t = re.sub(rf"(?:INR|₹|Rs\.?)\s?({AMOUNT})", r"\1 rupees", t)
    t = re.sub(rf"(?:USD|US\$|\$)\s?({AMOUNT})", r"\1 dollars", t)
    t = re.sub(rf"(?:EUR|€)\s?({AMOUNT})", r"\1 euros", t)
    for pattern, spoken in UNITS:
        t = re.sub(rf"(?<=\d)\s?(?:{pattern})(?![\w²³])", " " + spoken, t)
        if re.fullmatch(r"[kMGT]Wh|[MG]?W|GW", pattern):
            t = re.sub(rf"(?<![\w]){pattern}\b", spoken, t)
    t = re.sub(r"(million|billion|thousand|lakh|crore) (MtCO2e?|tCO2e?)\b", r"\1 tonnes of C O 2 equivalent", t)
    t = re.sub(r"\bPM\s?2\.5\b", "P M 2 point 5", t)
    t = re.sub(r"\bPM\s?10\b", "P M 10", t)
    t = re.sub(r"CO₂|CO2", "C O 2", t)
    t = re.sub(r"(rupees|dollars|euros)/(\w+)", r"\1 per \2", t)
    t = re.sub(r"(?<=\d)/(?=\d+ kilovolts)", " by ", t)                              # 33/11 kV
    # "a 1 megawatt plant", "per kilowatt hour"
    t = re.sub(rf"((?<![\d.,])1(?:\.0)? |\bper ){MEASURE}s\b", r"\1\2", t)
    t = re.sub(rf"(\d ){MEASURE}s(?= (?:{NOUNS})\b)", r"\1\2", t)
    t = re.sub(r"\s?%", " percent", t)
    t = re.sub(r"(?<=\d),(?=\d)", "", t)
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    t = t.replace("&", " and ").replace("~", "about ")
    # Any other capitals are read letter by letter, with a plural s kept.
    t = re.sub(r"\b([A-Z]{2,7})(s?)\b", lambda m: " ".join(m.group(1)) + ("s" if m.group(2) else ""), t)
    return re.sub(r"\s+", " ", t).strip()
