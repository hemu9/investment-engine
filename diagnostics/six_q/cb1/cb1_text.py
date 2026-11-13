"""CB-1: rendered text of the Cerebras documents (whitespace collapsed), shared by extraction and the verbatim check."""

import functools
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SQ = HERE.parent
sys.path[:0] = [str(SQ), str(SQ.parent / "net_pilot")]
import sixq as s1  # noqa: E402
import textify  # noqa: E402

DOCS = {"10q": "data/six_q/raw/sec/filings/cb1/CBRS_10q_2026-11-12.htm", "424b4": "data/six_q/raw/sec/filings/cb1/CBRS_424b4_2026-05-14.htm"}


@functools.lru_cache(maxsize=None)
def text(doc):
    return re.sub(r"\s+", " ", textify.render(s1.load_verified(DOCS[doc])))


def grep(doc, pat, n=3, before=150, after=500):
    t = text(doc)
    out = []
    for m in re.finditer(pat, t):
        out.append(t[max(0, m.start() - before): m.start() + after])
        if len(out) >= n:
            break
    return out
