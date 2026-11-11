"""Shared sentence splitter (SQ-4 D9; originally DD1-AM-2): splits only at [.;\u2022] followed by whitespace and a
capital/quote/bullet, so decimals stay whole; chunks over 1,200 characters yield 700-character windows around keywords."""

import re


def sentences(text, kws=()):
    """DD1-AM-2: split only at [.;•] followed by whitespace and a capital/quote/bullet (decimals stay whole);
    chunks over 1,200 characters yield 700-character windows around each keyword instead of being dropped."""
    pos = 0
    for part in re.split(r"(?<=[.;•])\s+(?=[A-Z(“\"•])", text):
        start = text.find(part, pos)
        pos = start + len(part)
        p = part.strip()
        if len(p) < 20:
            continue
        if len(p) <= 1200:
            yield start, p
            continue
        wins = []
        for k in kws:
            for m in re.finditer(r"(?<![A-Za-z])" + re.escape(k) + r"(?![A-Za-z])", p):
                a, b = max(0, m.start() - 350), min(len(p), m.end() + 350)
                if wins and a <= wins[-1][1]:
                    wins[-1] = (wins[-1][0], max(wins[-1][1], b))
                else:
                    wins.append((a, b))
        for a, b in sorted(wins):
            yield start + a, p[a:b]
