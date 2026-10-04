"""The frozen, deterministic HTML-to-text conversion for captured documents
(-004 F1).

It is non-semantic: tag stripping, entity decoding and block-boundary line
breaks only, with no language model and no content-dependent rule. The output
is exactly what the frozen extractor reads, and its sha256 is the document's
content hash.

**Decoding**, first match wins:

1. a byte-order mark;
2. the HTTP `Content-Type` charset;
3. a `<meta>` charset declared in the first 4096 bytes;
4. strict UTF-8;
5. Windows-1252 with replacement characters.

**Layout:**

- `script`, `style`, `head`, `title`, `noscript`, `template` and the hidden
  inline-XBRL header (`ix:header`) are dropped.
- Block elements and `<br>` end a line; table cells are separated by a single
  space.
- Non-breaking spaces become spaces, and zero-width characters are removed.
- Runs of spaces and tabs collapse to one space.
- Lines are stripped and empty lines dropped."""

from __future__ import annotations

import codecs
import re
from html.parser import HTMLParser
from typing import Optional

__all__ = ["CONVERTER_ID", "decode_html", "html_to_text"]

CONVERTER_ID = "CORPUS-V2-HTML-TEXT-1"

_BLOCK_TAGS = frozenset({
    "address", "article", "aside", "blockquote", "body", "br", "caption", "center", "dd", "div", "dl", "dt",
    "figcaption", "figure", "footer", "form", "h1", "h2", "h3", "h4", "h5", "h6", "header", "hr", "html", "li",
    "main", "nav", "ol", "p", "pre", "section", "table", "tbody", "tfoot", "thead", "tr", "ul",
})
_CELL_TAGS = frozenset({"td", "th"})
_SKIPPED_TAGS = frozenset({"head", "noscript", "script", "style", "template", "title", "ix:header"})
_META_CHARSET = re.compile(rb"""<meta[^>]+charset\s*=\s*["']?\s*([A-Za-z0-9_\-:.]+)""", re.IGNORECASE)
_HEADER_CHARSET = re.compile(r"charset\s*=\s*[\"']?\s*([A-Za-z0-9_\-:.]+)", re.IGNORECASE)
_SPACES = re.compile(r"[ \t\r\f\v]+")
_ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿"), None)


def _codec(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    try:
        return codecs.lookup(name.strip().strip("\"'")).name
    except LookupError:
        return None


def decode_html(raw: bytes, content_type: Optional[str] = None) -> str:
    if raw.startswith(codecs.BOM_UTF8):
        return raw[len(codecs.BOM_UTF8):].decode("utf-8", errors="replace")
    if raw.startswith(codecs.BOM_UTF16_LE) or raw.startswith(codecs.BOM_UTF16_BE):
        return raw.decode("utf-16", errors="replace")
    declared = []
    if content_type:
        match = _HEADER_CHARSET.search(content_type)
        declared.append(_codec(match.group(1)) if match else None)
    match = _META_CHARSET.search(raw[:4096])
    declared.append(_codec(match.group(1).decode("ascii", errors="ignore")) if match else None)
    for codec in declared:
        if codec is not None:
            return raw.decode(codec, errors="replace")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip_depth = 0

    def handle_starttag(self, tag, attrs) -> None:
        if tag in _SKIPPED_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        if tag in _BLOCK_TAGS:
            self.parts.append("\n")
        elif tag in _CELL_TAGS:
            self.parts.append(" ")

    def handle_startendtag(self, tag, attrs) -> None:
        if not self._skip_depth and tag in _BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag) -> None:
        if tag in _SKIPPED_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag in _BLOCK_TAGS:
            self.parts.append("\n")
        elif tag in _CELL_TAGS:
            self.parts.append(" ")

    def handle_data(self, data) -> None:
        if not self._skip_depth:
            self.parts.append(data)


def html_to_text(raw: bytes, content_type: Optional[str] = None) -> str:
    extractor = _TextExtractor()
    extractor.feed(decode_html(raw, content_type))
    extractor.close()
    text = "".join(extractor.parts).replace("\xa0", " ").translate(_ZERO_WIDTH)
    lines = (_SPACES.sub(" ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)
