"""Checks that every figure spoken in a script is really in the report.

This runs without a language model, so a model cannot talk its way past it.
"""
from __future__ import annotations

import re
from decimal import Decimal

NUM = re.compile(r"(?<![\w.,])\d[\d,]*(?:\.\d+)?|(?<=[A-Za-z₹$€(])\d[\d,]*(?:\.\d+)?")
SCALES = {
    "%": "percent", "percent": "percent", "per cent": "percent",
    "percentage point": "pp", "percentage points": "pp", "pp": "pp",
    "lakh": "lakh", "lakhs": "lakh", "crore": "crore", "crores": "crore",
    "thousand": "thousand", "million": "million", "mn": "million", "billion": "billion", "bn": "billion",
    "trillion": "trillion", "tn": "trillion",
    "kw": "kw", "mw": "mw", "gw": "gw", "tw": "tw", "kwh": "kwh", "mwh": "mwh", "gwh": "gwh", "twh": "twh",
}
SCALE_RE = re.compile(r"[\s-]*(?:%|(?:percentage points?|per ?cent|lakhs?|crores?|thousand|million|mn|billion|bn|"
                      r"trillion|tn|[kmgt]wh?|pp)\b)", re.I)
WORDY = re.compile(r"\b(?:eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|"
                   r"(?:twen|thir|for|fif|six|seven|eigh|nine)ty(?:-\w+)?)\b", re.I)


def _value(token):
    return Decimal(token.replace(",", "")).normalize()


def figures(text):
    """[(as written, value, scale or None)]"""
    text = re.sub(r"(?<=\d)\s*[–—]\s*(?=\d)", " to ", text)
    text = re.sub(r"(?<=\d)-(?=\d)", " to ", text)
    out = []
    for m in NUM.finditer(text):
        s = SCALE_RE.match(text, m.end())
        scale = SCALES.get(re.sub(r"\s+", " ", s.group().strip(" -\n").lower())) if s else None
        if scale is None:      # "3 to 24 percentage points": the unit belongs to both ends
            r = re.match(r"\s+(?:to|and|or)\s+\d[\d,]*(?:\.\d+)?", text[m.end():])
            if r and (s := SCALE_RE.match(text, m.end() + r.end())):
                scale = SCALES.get(re.sub(r"\s+", " ", s.group().strip(" -\n").lower()))
        out.append((m.group().rstrip(","), _value(m.group()), scale))
    return out


class Source:
    def __init__(self, pages):
        self.pages = pages
        self.by_page = [{} for _ in pages]
        for i, text in enumerate(pages):
            for _, value, scale in figures(text):
                self.by_page[i].setdefault(value, set()).add(scale)
            # Footnote markers get glued to figures ("79 million12", "35.75"); split decimals are kept as they are.
        self.has_text = sum(map(len, pages)) > 200 * max(1, len(pages))

    def check_turn(self, text, cited):
        """Problems in one spoken turn, plus the page list corrected to where its figures were found."""
        missing, unit, pages = [], [], set(p for p in cited if 1 <= p <= len(self.pages))
        for word in WORDY.findall(text):
            missing.append(f'"{word}" is spelled out; write figures in digits')
        for raw, value, scale in figures(text):
            if value == value.to_integral() and value <= 10 and scale is None:
                continue       # "3 of the 5 discoms": left to the checker model
            where = [i + 1 for i, d in enumerate(self.by_page) if value in d]
            if not where:
                missing.append(f"{raw} does not appear anywhere in the report")
                continue
            if scale and not any(scale in self.by_page[p - 1][value] for p in where):
                unit.append(f"{raw} is in the report, but not next to the unit '{scale}'")
            near = [p for p in where if any(abs(p - c) <= 1 for c in pages)]
            if not near:
                same_unit = [p for p in where if scale in self.by_page[p - 1][value]]
                pages.add((same_unit or where)[0])
        return missing, unit, sorted(pages)
