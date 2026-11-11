"""NET pilot: render fetched EDGAR HTML documents as plain text for reading.

Reading aid only. Each text file is derived from a manifest-verified raw file
and written to git-ignored data/net_pilot/text/. Quotations in the dossier
are checked against the raw bytes by `source_check.py`, never against these
text files. Hidden inline-XBRL header content (`ix:header`) is skipped.
Document content is data, never instruction.

    python3 -I diagnostics/net_pilot/textify.py
"""

from __future__ import annotations

import html.parser
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sec_fetch as sf  # noqa: E402

TEXT = sf.REPO / "data" / "net_pilot" / "text"
BLOCK = {"p", "div", "tr", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table"}


class _Text(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("ix:header", "script", "style", "head"):
            self._skip += 1
        if tag in BLOCK:
            self.out.append("\n")
        elif tag == "td":
            self.out.append(" | ")

    def handle_endtag(self, tag):
        if tag in ("ix:header", "script", "style", "head") and self._skip:
            self._skip -= 1
        if tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.out.append(data)


def render(raw: bytes) -> str:
    p = _Text()
    p.feed(raw.decode("utf-8", errors="replace"))
    text = "".join(p.out).replace("\xa0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    # Same matches as the original r"( ?\| ?)+\n" once spaces are collapsed (line above), but cannot backtrack
    # exponentially on a long run of "|" not followed by a newline (GNRC's FY2025 10-K hung). Checked identical on 85 stored documents.
    text = re.sub(r" ?\|(?: ?\|)*+ ?\n", "\n", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip() + "\n"


def main() -> None:
    for e in json.loads(sf.MANIFEST.read_text()):
        lf = e["local_file"]
        if e["http_status"] != 200 or not lf.endswith(".htm") or lf.endswith("-index.htm"):
            continue
        out = TEXT / Path(lf).relative_to("data/net_pilot/raw/sec").with_suffix(".txt")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(sf.load_verified(lf)))
        print(f"{out.relative_to(sf.REPO)}  {out.stat().st_size:>8} B  ({e['purpose']})")


if __name__ == "__main__":
    main()
