"""S0 data-blocker investigation, part C: parse the retrieved filing passages and trace each blocker.

Read-only diagnostic. Inputs:
- `baseline_inventory.json` (part A);
- the filing pages and concept responses recorded in `fetch_manifest.json` (part B), each re-verified
  against its SHA-256 before use.

    PYTHONPATH=src:. .venv/bin/python diagnostics/s0_net_debt_blockers/evidence.py

`parse_statement` reads one EDGAR-rendered statement page (R*.htm). It returns:
- the title and scale;
- the column headers;
- every row's label, us-gaap/custom element (from the page's own `defref_` anchor) and cell texts;
- the element definitions printed on the page.

Values are kept as printed, in the page's stated scale, and are never rescaled or reinterpreted here.
"""

from __future__ import annotations

import html
import re

_ROW = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S)
_TH = re.compile(r"<th([^>]*)>(.*?)</th>", re.S)
_TD = re.compile(r"<td([^>]*)>(.*?)</td>", re.S)
_DEFREF = re.compile(r"defref_([A-Za-z0-9-]+_[A-Za-z0-9]+)")
_DEFINITION = re.compile(
    r'class="authRefData"[^>]*id="defref_([A-Za-z0-9-]+_[A-Za-z0-9]+)".*?- Definition</a><div><p>(.*?)</p>', re.S)


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def parse_statement(raw: bytes) -> dict:
    page = raw.decode("utf-8", "replace")
    table = page[page.find('<table class="report"'):]
    table = table[: table.find("</table>")]
    title, header_rows, rows = None, [], []
    for row in _ROW.findall(table):
        ths = _TH.findall(row)
        if ths:
            cells = []
            for attrs, body in ths:
                if 'class="tl"' in attrs:
                    title = title or _text(body)
                    continue
                span = int((re.search(r'colspan="(\d+)"', attrs) or [None, "1"])[1])
                cells += [_text(body)] * span
            header_rows.append(cells)
            continue
        tds = _TD.findall(row)
        if not tds:
            continue
        element = (_DEFREF.search(tds[0][1]) or [None, None])[1]
        rows.append({"label": _text(tds[0][1]), "element": element, "cells": [_text(b) for _, b in tds[1:]]})
    columns: list[str] = []
    if header_rows:
        width = len(header_rows[-1])
        groups = [r for r in header_rows[:-1] if len(r) == width]
        columns = [" / ".join([g[i] for g in groups] + [header_rows[-1][i]]) for i in range(width)]
    return {
        "title": title, "columns": columns, "rows": rows,
        "definitions": {k: _text(v) for k, v in _DEFINITION.findall(page)},
    }
