"""Q2 Stage 2 pilot: deterministic packet construction and source-binding verification (standard library only).

    python3 diagnostics/q2_share_count_study/stage2_pilot/packets.py build

Builds one packet per case from hash-verified files only, following the frozen rules in pilot_rules.json
(docs/Q2_STAGE2_PILOT_PROTOCOL.md §3). Rendered packets go to the git-ignored data/q2_share_count_study/
stage2_packets/; only the manifest (ids, ranges, hashes, sizes, limitations, no excerpt text) is written here.

Every excerpt is rendered by one rule from the bytes of its contributing ranges alone, so re-rendering those
ranges from the hashed files must reproduce the excerpt text exactly (check D3). Unsupported extraction produces
a limitation, never a guessed excerpt. Nothing here reads or interprets what the excerpts say.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import xml.parsers.expat
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Optional

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from study import _family as study_family  # noqa: E402  (Stage 1 namespace-to-family rule, read-only)

REPO = HERE.parents[2]
RULES_PATH = HERE / "pilot_rules.json"
STAGE2_RAW = REPO / "data" / "q2_share_count_study" / "stage2_raw"
PACKET_DIR = REPO / "data" / "q2_share_count_study" / "stage2_packets"
MANIFEST_PATH = HERE / "packet_manifest.json"

PART_ORDER = ("A", "B1F", "B1T", "B2", "B3", "B4", "CL", "CP")
IX_NS = "http://www.xbrl.org/2013/inlineXBRL"
WS = re.compile(r"\s+")


class BindingError(Exception):
    """A contributing range cannot be rendered by its rule."""


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_rules(path: Path = RULES_PATH) -> tuple[dict, str]:
    data = path.read_bytes()
    return json.loads(data), sha256_bytes(data)


def collapse(text: str) -> str:
    return WS.sub(" ", text).strip()


def local(name: str) -> str:
    return name.split(":")[-1]


# --- byte-exact element scan ------------------------------------------------------------------------

def tag_end(data: bytes, i: int) -> int:
    """Offset just past the '>' closing the tag that starts at i, ignoring '>' inside quoted attribute values."""
    quote = None
    n = len(data)
    while i < n:
        c = data[i]
        if quote:
            if c == quote:
                quote = None
        elif c in (0x22, 0x27):
            quote = c
        elif c == 0x3E:
            return i + 1
        i += 1
    raise BindingError("unterminated tag")


def scan(data: bytes) -> list[dict]:
    """Every element of a well-formed XML document with its exact byte range [start, end) and parent index.
    Namespace processing is off: tags and attribute names are the literal qualified names."""
    p = xml.parsers.expat.ParserCreate()
    els: list[dict] = []
    stack: list[int] = []

    def start(tag: str, attrs: dict) -> None:
        s = p.CurrentByteIndex
        stag_end = tag_end(data, s)
        els.append({"tag": tag, "attrs": attrs, "start": s, "stag_end": stag_end,
                    "empty": data[stag_end - 2:stag_end] == b"/>", "end": None,
                    "parent": stack[-1] if stack else None})
        stack.append(len(els) - 1)

    def end(tag: str) -> None:
        i = stack.pop()
        e = els[i]
        e["end"] = e["stag_end"] if e["empty"] else tag_end(data, p.CurrentByteIndex)

    p.StartElementHandler, p.EndElementHandler = start, end
    p.Parse(data, True)
    return els


def ancestors(els: list[dict], i: int):
    j = els[i]["parent"]
    while j is not None:
        yield j
        j = els[j]["parent"]


def prefix_map(attrs: dict) -> dict[str, str]:
    return {k[6:]: v for k, v in attrs.items() if k.startswith("xmlns:")}


# --- fragment parsing (one well-formed element from its own bytes) ----------------------------------

def parse_fragment(b: bytes) -> dict:
    p = xml.parsers.expat.ParserCreate()
    root: dict = {}
    stack: list[dict] = []

    def start(tag: str, attrs: dict) -> None:
        node = {"tag": tag, "attrs": attrs, "children": [], "text": []}
        if stack:
            stack[-1]["children"].append(node)
            stack[-1]["text"].append(node)
        else:
            root.update(node)
            node = root
        stack.append(node)

    def end(tag: str) -> None:
        stack.pop()

    def chars(t: str) -> None:
        if stack:
            stack[-1]["text"].append(t)

    p.StartElementHandler, p.EndElementHandler, p.CharacterDataHandler = start, end, chars
    try:
        p.Parse(b, True)
    except xml.parsers.expat.ExpatError as e:
        raise BindingError(f"fragment does not parse: {e}") from None
    return root


def parse_start_tag(b: bytes) -> dict:
    b = b.rstrip()
    if not b.endswith(b"/>"):
        b = b[:-1].rstrip() + b"/>"
    return parse_fragment(b)


def all_text(node: dict) -> str:
    return "".join(t if isinstance(t, str) else all_text(t) for t in node["text"])


def child(node: dict, name: str) -> Optional[dict]:
    return next((c for c in node["children"] if local(c["tag"]) == name), None)


def descendants(node: dict):
    for c in node["children"]:
        yield c
        yield from descendants(c)


# --- HTML rendering -----------------------------------------------------------------------------------

BLOCK_TAGS = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "section", "ul", "ol",
              "thead", "tbody", "tfoot", "caption", "hr"}
SKIP_TAGS = {"ix:header", "script", "style", "head"}


class _Renderer(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self.cur: list[str] = []
        self.row: Optional[list[str]] = None
        self.cell: Optional[list[str]] = None
        self.inner = 0     # tables nested inside the current cell
        self.skip = 0

    def _flush(self) -> None:
        line = collapse("".join(self.cur))
        if line:
            self.lines.append(line)
        self.cur = []

    def _close_cell(self) -> None:
        if self.cell is not None:
            self.row.append(collapse("".join(self.cell)))
            self.cell, self.inner = None, 0

    def _end_row(self) -> None:
        self._close_cell()
        if self.row is not None:
            line = " | ".join(c for c in self.row if c)
            if line:
                self.lines.append(line)
        self.row = None

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if self.skip or tag in SKIP_TAGS:
            self.skip += tag in SKIP_TAGS
            return
        if self.cell is not None:
            self.inner += tag == "table"
            if tag in BLOCK_TAGS or tag in ("tr", "td", "th"):
                self.cell.append(" ")
            return
        if tag == "tr":
            self._end_row()
            self._flush()
            self.row = []
        elif tag in ("td", "th"):
            if self.row is None:
                self._flush()
                self.row = []
            self.cell = []
        elif tag in BLOCK_TAGS and self.row is None:
            self._flush()

    def handle_endtag(self, tag: str) -> None:
        if self.skip:
            self.skip -= tag in SKIP_TAGS
            return
        if self.cell is not None and self.inner:
            self.inner -= tag == "table"
            self.cell.append(" ")
            return
        if tag in ("td", "th"):
            self._close_cell()
        elif tag == "tr":
            self._end_row()
        elif tag == "table":
            self._end_row()
            self._flush()
        elif tag in BLOCK_TAGS:
            if self.cell is not None:
                self.cell.append(" ")
            elif self.row is None:
                self._flush()

    def handle_data(self, data: str) -> None:
        if self.skip:
            return
        if self.cell is not None:
            self.cell.append(data)
        elif self.row is not None:
            if data.strip():
                self.row.append(collapse(data))
        else:
            self.cur.append(data)

    def result(self) -> str:
        self.close()
        self._end_row()
        self._flush()
        return "\n".join(self.lines)


def render_html(b: bytes) -> str:
    try:
        text = b.decode("utf-8")
    except UnicodeDecodeError as e:
        raise BindingError(f"DECODE_ERROR: {e}") from None
    r = _Renderer()
    r.feed(text)
    return r.result()


def suffix_lines(text: str, cap: int) -> str:
    out: list[str] = []
    total = 0
    for line in reversed(text.split("\n") if text else []):
        add = len(line) + (1 if out else 0)
        if total + add > cap:
            break
        out.append(line)
        total += add
    return "\n".join(reversed(out))


# --- line renderers for facts, labels and presentation arcs -----------------------------------------

def context_parts(node: dict) -> tuple[str, str, str]:
    """(context id, period, dimensions) exactly as the context element states them."""
    per = child(node, "period")
    if per is None:
        raise BindingError("context without period")
    inst, start, end = child(per, "instant"), child(per, "startDate"), child(per, "endDate")
    if inst is not None:
        period = f"instant {collapse(all_text(inst))}"
    elif start is not None and end is not None:
        period = f"{collapse(all_text(start))}..{collapse(all_text(end))}"
    else:
        raise BindingError("unrecognized period")
    dims = []
    for d in descendants(node):
        if local(d["tag"]) == "explicitMember":
            dims.append(f"{d['attrs'].get('dimension', '')}={collapse(all_text(d))}")
        elif local(d["tag"]) == "typedMember":
            dims.append(f"{d['attrs'].get('dimension', '')}=typed:{collapse(all_text(d))}")
    return node["attrs"].get("id", ""), period, "; ".join(sorted(dims)) or "none"


def unit_text(node: Optional[dict]) -> str:
    if node is None:
        return "none"
    div = child(node, "divide")
    measures = lambda n: "*".join(collapse(all_text(m)) for m in descendants(n) if local(m["tag"]) == "measure")
    if div is not None:
        num, den = child(div, "unitNumerator"), child(div, "unitDenominator")
        if num is None or den is None:
            raise BindingError("malformed divide")
        return f"{measures(num)}/{measures(den)}"
    return measures(node)


def _fact_common(parts: dict[str, bytes], ref_attr: str) -> tuple[dict, dict, str, str, str, str]:
    fact = parse_fragment(parts["fact"])
    ctx = parse_fragment(parts["context"])
    unit = parse_fragment(parts["unit"]) if "unit" in parts else None
    ctx_id, period, dims = context_parts(ctx)
    if fact["attrs"].get(ref_attr) != ctx_id:
        raise BindingError("context range does not match the fact's contextRef")
    if unit is not None and fact["attrs"].get("unitRef") != unit["attrs"].get("id"):
        raise BindingError("unit range does not match the fact's unitRef")
    if unit is None and fact["attrs"].get("unitRef"):
        raise BindingError("fact has a unitRef but no unit range")
    return fact, ctx, ctx_id, period, dims, unit_text(unit)


def render_a(parts: dict[str, bytes]) -> tuple[str, dict]:
    fact, _, ctx_id, period, dims, unit = _fact_common(parts, "contextRef")
    nil = fact["attrs"].get("xsi:nil") == "true"
    value = "nil" if nil else collapse(all_text(fact))
    line = (f"FACT {fact['tag']} | context {ctx_id} | {period} | dimensions {dims} | unit {unit} | "
            f"decimals {fact['attrs'].get('decimals', 'none')} | value {value}")
    return line, {"period": period, "unit": unit, "dimensions": dims}


def render_b1f(parts: dict[str, bytes]) -> tuple[str, dict]:
    fact, _, ctx_id, period, dims, unit = _fact_common(parts, "contextRef")
    a = fact["attrs"]
    line = (f"INLINE FACT {a.get('name', '')} | context {ctx_id} | {period} | dimensions {dims} | unit {unit} | "
            f"decimals {a.get('decimals', 'none')} | scale {a.get('scale', 'none')} | "
            f"format {a.get('format', 'none')} | sign {a.get('sign', 'none')} | displayed {collapse(all_text(fact))}")
    if "hidden" in parts:
        line += f" | placement inside {parse_start_tag(parts['hidden'])['tag']}"
    return line, {"period": period, "unit": unit, "dimensions": dims}


def href_fragment(node: dict) -> str:
    href = node["attrs"].get("xlink:href", "")
    if "#" not in href:
        raise BindingError("loc without fragment")
    return href.split("#", 1)[1]


def render_cl(parts: dict[str, bytes]) -> tuple[str, None]:
    loc, arc, lab = (parse_fragment(parts[k]) for k in ("loc", "arc", "label"))
    if (arc["attrs"].get("xlink:from") != loc["attrs"].get("xlink:label")
            or arc["attrs"].get("xlink:to") != lab["attrs"].get("xlink:label")):
        raise BindingError("label arc does not connect these loc and label resources")
    line = (f"LABEL {href_fragment(loc)} | role {lab['attrs'].get('xlink:role', 'none')} | "
            f"lang {lab['attrs'].get('xml:lang', 'none')} | {collapse(all_text(lab))}")
    return line, None


def render_cp(parts: dict[str, bytes]) -> tuple[str, None]:
    link = parse_start_tag(parts["link"])
    arc, frm, to = (parse_fragment(parts[k]) for k in ("arc", "from", "to"))
    if (arc["attrs"].get("xlink:from") != frm["attrs"].get("xlink:label")
            or arc["attrs"].get("xlink:to") != to["attrs"].get("xlink:label")):
        raise BindingError("presentation arc does not connect these locs")
    a = arc["attrs"]
    line = (f"PRESENTATION role {link['attrs'].get('xlink:role', 'none')} | {href_fragment(frm)} -> "
            f"{href_fragment(to)} | order {a.get('order', 'none')} | preferredLabel {a.get('preferredLabel', 'none')}")
    return line, None


def render_excerpt(rule: str, ranges: list[dict], blobs: list[bytes], params: dict) -> tuple[str, Optional[dict]]:
    """Render one excerpt from the bytes of its contributing ranges, in order. Used by the builder and by D3."""
    parts = {r["role"]: b for r, b in zip(ranges, blobs)}
    if rule == "A_FACT_LINE":
        return render_a(parts)
    if rule == "B1F_INLINE_FACT_LINE":
        return render_b1f(parts)
    if rule in ("B1T_TABLE_RENDER", "B4_BLOCK_RENDER"):
        return render_html(blobs[0]), None
    if rule == "B2_PRECEDING_RENDER_SUFFIX":
        return suffix_lines(render_html(blobs[0]), params["suffix_chars"]), None
    if rule == "B3_TEXT_BLOCK_CHAIN_RENDER":
        return "\n".join(t for t in (render_html(b) for b in blobs) if t), None
    if rule == "C_LABEL_LINE":
        return render_cl(parts)
    if rule == "C_PRESENTATION_LINE":
        return render_cp(parts)
    raise BindingError(f"unknown rule {rule}")


# --- packet construction ------------------------------------------------------------------------------

class Doc:
    def __init__(self, name: str, path: Path, expected_sha: Optional[str] = None) -> None:
        self.name, self.path = name, path
        self.data = path.read_bytes()
        self.sha256 = sha256_bytes(self.data)
        if expected_sha and expected_sha != self.sha256:
            raise BindingError(f"HASH_MISMATCH {name}")
        self.els = scan(self.data)

    def rng(self, i: int, role: str, start_tag_only: bool = False) -> dict:
        e = self.els[i]
        return {"file": self.name, "sha256": self.sha256, "role": role, "start": e["start"],
                "end": e["stag_end"] if start_tag_only else e["end"]}


class Builder:
    def __init__(self, case: str, rules: dict) -> None:
        self.case, self.rules, self.sel = case, rules, rules["selection"]
        self.excerpts: list[dict] = []
        self.limitations: list[dict] = []
        self.files: dict[str, Doc] = {}
        self._seen: dict[tuple, dict] = {}

    def limit(self, part: str, code: str, detail: str) -> None:
        self.limitations.append({"case": self.case, "part": part, "code": code, "detail": detail})

    def add(self, part: str, rule: str, ranges: list[dict], params: Optional[dict] = None,
            cap_key: Optional[str] = None, origin_key: Optional[str] = None, extra: Optional[dict] = None) -> Optional[dict]:
        key = (rule, tuple((r["file"], r["role"], r["start"], r["end"]) for r in ranges))
        if key in self._seen:
            return self._seen[key]
        blobs = [self.files[r["file"]].data[r["start"]:r["end"]] for r in ranges]
        try:
            text, meta = render_excerpt(rule, ranges, blobs, params or {})
        except BindingError as e:
            code = "DECODE_ERROR" if str(e).startswith("DECODE_ERROR") else "PARSE_ERROR"
            self.limit(part, code, f"{rule} at {ranges[0]['file']} bytes {ranges[0]['start']}-{ranges[0]['end']}: {e}")
            return None
        cap = self.sel["size_caps_rendered_chars"].get(cap_key or part)
        if cap is not None and len(text) > cap:
            self.limit(part, "EXCERPT_TOO_LARGE", f"{rule} at {ranges[0]['file']} bytes {ranges[0]['start']}-"
                       f"{ranges[0]['end']}: {len(text)} rendered characters > {cap}")
            self._seen[key] = None
            return None
        ex = {"part": part, "rule": rule, "sources": ranges, "params": params or {}, "metadata": meta,
              "origin_key": origin_key, "family": sha256_bytes(text.encode("utf-8")), "text": text, **(extra or {})}
        self.excerpts.append(ex)
        self._seen[key] = ex
        return ex

    # Part A: the extracted instance
    def part_a(self, inst: Doc) -> tuple[set, set]:
        cfg = self.rules["cases"][self.case]
        root = inst.els[0]
        pm = prefix_map(root["attrs"])
        contexts = {e["attrs"].get("id"): i for i, e in enumerate(inst.els)
                    if local(e["tag"]) == "context" and e["parent"] == 0}
        units = {e["attrs"].get("id"): i for i, e in enumerate(inst.els)
                 if local(e["tag"]) == "unit" and e["parent"] == 0}
        instant_e = set()
        for cid, i in contexts.items():
            _, period, _ = context_parts(parse_fragment(inst.data[inst.els[i]["start"]:inst.els[i]["end"]]))
            if period == f"instant {cfg['E']}":
                instant_e.add(cid)
        focus_ctx = {c for _, c in cfg["focus_facts"]}
        elements = set(self.rules["stage1_element_list"])
        found_focus, keys, concepts = set(), set(), set()
        for i, e in enumerate(inst.els):
            if e["parent"] != 0 or ":" not in e["tag"]:
                continue
            pre, loc_name = e["tag"].split(":", 1)
            fam = study_family(pm.get(pre, ""))
            if fam is None:
                continue
            name = f"{fam}:{loc_name}"
            ctx = e["attrs"].get("contextRef")
            if name not in elements:
                continue
            if not (ctx in focus_ctx or ctx in instant_e or name in cfg["extra_all_contexts_elements"]):
                continue
            if ctx not in contexts:
                self.limit("A", "PARSE_ERROR", f"{name} {ctx}: context not found in instance")
                continue
            ranges = [inst.rng(i, "fact"), inst.rng(contexts[ctx], "context")]
            if e["attrs"].get("unitRef"):
                if e["attrs"]["unitRef"] not in units:
                    self.limit("A", "PARSE_ERROR", f"{name} {ctx}: unit not found in instance")
                    continue
                ranges.append(inst.rng(units[e["attrs"]["unitRef"]], "unit"))
            ex = self.add("A", "A_FACT_LINE", ranges, origin_key=f"fact:{name}|{ctx}")
            if ex is None:
                continue
            keys.add((e["tag"], ctx))
            found_focus.add((name, ctx))
            concepts.add(e["tag"])
            dims = ex["metadata"]["dimensions"]
            if dims != "none":
                for d in dims.split("; "):
                    axis, member = d.split("=", 1)
                    concepts.add(axis)
                    if not member.startswith("typed:"):
                        concepts.add(member)
        for name, ctx in cfg["focus_facts"]:
            if (name, ctx) not in found_focus:
                self.limit("A", "FOCUS_FACT_NOT_FOUND", f"{name} {ctx}")
        return keys, concepts

    # Part B: the inline document
    def part_b(self, doc: Doc, keys: set) -> None:
        sel = self.sel
        root = doc.els[0]
        ix = next((p for p, u in prefix_map(root["attrs"]).items() if u == IX_NS), "ix")
        tag_of = lambda i: doc.els[i]["tag"]
        is_ix = lambda i, name: tag_of(i) == f"{ix}:{name}"
        contexts = {e["attrs"].get("id"): i for i, e in enumerate(doc.els) if local(e["tag"]) == "context"}
        units = {e["attrs"].get("id"): i for i, e in enumerate(doc.els) if local(e["tag"]) == "unit"}
        continuations = {e["attrs"].get("id"): i for i, e in enumerate(doc.els) if is_ix(i, "continuation")}
        headers = [i for i, e in enumerate(doc.els) if is_ix(i, "header")]
        body_start = next((e["stag_end"] for e in doc.els if local(e["tag"]) == "body"), 0)

        matched: set = set()
        tables: dict[int, list] = {}
        blocks: dict[int, list] = {}
        for i, e in enumerate(doc.els):
            if not (is_ix(i, "nonFraction") or is_ix(i, "nonNumeric")):
                continue
            key = (e["attrs"].get("name"), e["attrs"].get("contextRef"))
            if key not in keys:
                continue
            matched.add(key)
            anc = list(ancestors(doc.els, i))
            hidden = next((j for j in anc if is_ix(j, "hidden") or is_ix(j, "header")), None)
            ctx = e["attrs"].get("contextRef")
            if ctx not in contexts:
                self.limit("B1F", "PARSE_ERROR", f"{key}: context not found in inline document")
                continue
            ranges = [doc.rng(i, "fact"), doc.rng(contexts[ctx], "context")]
            if e["attrs"].get("unitRef"):
                if e["attrs"]["unitRef"] not in units:
                    self.limit("B1F", "PARSE_ERROR", f"{key}: unit not found in inline document")
                    continue
                ranges.append(doc.rng(units[e["attrs"]["unitRef"]], "unit"))
            if hidden is not None:
                ranges.append(doc.rng(hidden, "hidden", start_tag_only=True))
            fx = self.add("B1F", "B1F_INLINE_FACT_LINE", ranges, origin_key=f"fact:{key[0]}|{key[1]}")
            if fx is None:
                continue
            if hidden is not None:
                self.limit("B1", "FACT_HIDDEN", f"{key[0]} {key[1]} at {doc.name} bytes {e['start']}-{e['end']}: "
                           f"inside {tag_of(hidden)}; no presented excerpt")
                continue
            table_anc = [j for j in anc if local(tag_of(j)) == "table"]
            if table_anc:
                tables.setdefault(table_anc[0], []).append((fx, len(table_anc)))
                continue
            block = next((j for j in anc if local(tag_of(j)) in ("p", "li", "div")), None)
            if block is None:
                self.limit("B4", "NO_ENCLOSING_BLOCK", f"{key[0]} {key[1]} at {doc.name} bytes {e['start']}-{e['end']}")
                continue
            blocks.setdefault(block, []).append(fx)

        for key in sorted(keys - matched):
            self.limit("B1F", "FACT_NOT_FOUND_IN_INLINE", f"{key[0]} {key[1]}")

        win = sel["b2_window_bytes"]
        for t in sorted(tables):
            facts = tables[t]
            tx = self.add("B1T", "B1T_TABLE_RENDER", [doc.rng(t, "table")], cap_key="B1T",
                          extra={"contains": [id(f) for f, _ in facts], "table_depth": max(d for _, d in facts)})
            start = doc.els[t]["start"]
            floor = max([body_start] + [doc.els[h]["end"] for h in headers if doc.els[h]["end"] <= start])
            ws = max(start - win, floor)
            lt = doc.data.find(b"<", ws, start)
            if lt < 0:
                self.limit("B2", "PRECEDING_TEXT_EMPTY", f"before table at {doc.name} bytes {start}")
                continue
            rng = {"file": doc.name, "sha256": doc.sha256, "role": "window", "start": lt, "end": start}
            params = {"suffix_chars": sel["b2_suffix_chars"]}
            blob = doc.data[lt:start]
            try:
                full = render_html(blob)
            except BindingError as e:
                self.limit("B2", "DECODE_ERROR", f"before table at {doc.name} bytes {start}: {e}")
                continue
            if not full:
                self.limit("B2", "PRECEDING_TEXT_EMPTY", f"before table at {doc.name} bytes {start}")
                continue
            if not suffix_lines(full, params["suffix_chars"]):
                self.limit("B2", "PRECEDING_LINE_TOO_LONG", f"before table at {doc.name} bytes {start}: "
                           f"last rendered line exceeds {params['suffix_chars']} characters")
                continue
            self.add("B2", "B2_PRECEDING_RENDER_SUFFIX", [rng], params=params,
                     extra={"precedes": id(tx) if tx else None})

        for b in sorted(blocks):
            self.add("B4", "B4_BLOCK_RENDER", [doc.rng(b, "block")], extra={"contains": [id(f) for f in blocks[b]]})

        names = sel["text_block_names"]
        seen_names = set()
        for i, e in enumerate(doc.els):
            if not is_ix(i, "nonNumeric") or e["attrs"].get("name") not in names:
                continue
            seen_names.add(e["attrs"]["name"])
            chain, nxt, visited = [doc.rng(i, "block")], e["attrs"].get("continuedAt"), set()
            ok = True
            while nxt:
                if nxt in visited or nxt not in continuations:
                    self.limit("B3", "CONTINUATION_MISSING", f"{e['attrs']['name']} at {doc.name} bytes {e['start']}: "
                               f"continuation {nxt!r} {'repeats' if nxt in visited else 'not found'}")
                    ok = False
                    break
                visited.add(nxt)
                j = continuations[nxt]
                chain.append(doc.rng(j, "continuation"))
                nxt = doc.els[j]["attrs"].get("continuedAt")
            if ok:
                self.add("B3", "B3_TEXT_BLOCK_CHAIN_RENDER", chain, extra={"text_block": e["attrs"]["name"]})
        for n in names:
            if n not in seen_names:
                self.limit("B3", "TEXT_BLOCK_ABSENT", f"{n} not tagged in {doc.name}")

    # Part C: labels and presentation
    def part_c(self, lab: Optional[Doc], pre: Optional[Doc], concepts: set) -> None:
        frags = {c.replace(":", "_", 1): c for c in concepts}
        if lab is not None:
            reached = set()
            for link_i, link in enumerate(lab.els):
                if local(link["tag"]) != "labelLink":
                    continue
                kids = [i for i, e in enumerate(lab.els) if e["parent"] == link_i]
                locs = {}
                for i in kids:
                    if local(lab.els[i]["tag"]) == "loc":
                        href = lab.els[i]["attrs"].get("xlink:href", "")
                        frag = href.split("#", 1)[1] if "#" in href else None
                        if frag in frags:
                            locs.setdefault(lab.els[i]["attrs"].get("xlink:label"), []).append((i, frag))
                labels = {}
                for i in kids:
                    if local(lab.els[i]["tag"]) == "label":
                        labels.setdefault(lab.els[i]["attrs"].get("xlink:label"), []).append(i)
                for i in kids:
                    if local(lab.els[i]["tag"]) != "labelArc":
                        continue
                    a = lab.els[i]["attrs"]
                    for li, frag in locs.get(a.get("xlink:from"), []):
                        for ri in labels.get(a.get("xlink:to"), []):
                            if self.add("CL", "C_LABEL_LINE", [lab.rng(li, "loc"), lab.rng(i, "arc"),
                                                               lab.rng(ri, "label")]):
                                reached.add(frag)
            for frag in sorted(set(frags) - reached):
                self.limit("CL", "LABEL_ABSENT", f"{frags[frag]} (loc fragment {frag}) in {lab.name}")
        if pre is not None:
            reached = set()
            for link_i, link in enumerate(pre.els):
                if local(link["tag"]) != "presentationLink":
                    continue
                kids = [i for i, e in enumerate(pre.els) if e["parent"] == link_i]
                locs = {}
                for i in kids:
                    if local(pre.els[i]["tag"]) == "loc":
                        href = pre.els[i]["attrs"].get("xlink:href", "")
                        locs.setdefault(pre.els[i]["attrs"].get("xlink:label"), []).append(
                            (i, href.split("#", 1)[1] if "#" in href else None))
                for i in kids:
                    if local(pre.els[i]["tag"]) != "presentationArc":
                        continue
                    a = pre.els[i]["attrs"]
                    for fi, ff in locs.get(a.get("xlink:from"), []):
                        for ti, tf in locs.get(a.get("xlink:to"), []):
                            hit = {f for f in (ff, tf) if f in frags}
                            if hit and self.add("CP", "C_PRESENTATION_LINE",
                                                [pre.rng(link_i, "link", start_tag_only=True), pre.rng(i, "arc"),
                                                 pre.rng(fi, "from"), pre.rng(ti, "to")]):
                                reached |= hit
            for frag in sorted(set(frags) - reached):
                self.limit("CP", "PRESENTATION_ABSENT", f"{frags[frag]} (loc fragment {frag}) in {pre.name}")
            self.limit("CP", "ROLE_TITLE_UNAVAILABLE", "presentation role definitions are in the taxonomy schema "
                       "(.xsd), which is not among the collected documents; roles are shown by URI only")

    def finish(self) -> dict:
        rank = {p: k for k, p in enumerate(PART_ORDER)}
        self.excerpts.sort(key=lambda x: (rank[x["part"]], x["sources"][0]["start"], x["sources"][0]["file"], x["text"]))
        counters: dict[str, int] = {}
        ids = {}
        for x in self.excerpts:
            counters[x["part"]] = counters.get(x["part"], 0) + 1
            x["id"] = f"{self.case}-{x['part']}-{counters[x['part']]:03d}"
            ids[id(x)] = x["id"]
        for x in self.excerpts:
            if "contains" in x:
                x["contains"] = [ids[k] for k in x["contains"] if k in ids]
            if "precedes" in x:
                x["precedes"] = ids.get(x["precedes"])
        self.limitations.sort(key=lambda l: (l["part"], l["code"], l["detail"]))
        return {"case": self.case, "excerpts": self.excerpts, "limitations": self.limitations}


def build_case(case: str, rules: dict, paths: dict[str, Optional[Path]], expected: dict[str, str]) -> dict:
    """paths: instance/inline/labels/presentation -> file path or None (not collected). expected: name -> sha256."""
    b = Builder(case, rules)

    def open_doc(kind: str) -> Optional[Doc]:
        p = paths.get(kind)
        if p is None or not p.exists():
            b.limit(kind, "DOCUMENT_MISSING", f"{kind} document not available")
            return None
        try:
            d = Doc(p.name, p, expected.get(p.name))
        except BindingError as e:
            b.limit(kind, "HASH_MISMATCH", str(e))
            return None
        except xml.parsers.expat.ExpatError as e:
            b.limit(kind, "PARSE_ERROR", f"{p.name}: {e}")
            return None
        b.files[d.name] = d
        return d

    inst = open_doc("instance")
    if inst is None:
        return b.finish()
    keys, concepts = b.part_a(inst)
    inline = open_doc("inline")
    if inline is not None:
        b.part_b(inline, keys)
    b.part_c(open_doc("labels"), open_doc("presentation"), concepts)
    return b.finish()


# --- packet text and requests -------------------------------------------------------------------------

def excerpt_block(x: dict) -> str:
    src = "; ".join(f"{s['file']} bytes {s['start']}-{s['end']} ({s['role']})" for s in x["sources"])
    first = f"=== EXCERPT {x['id']} | part {x['part']} | rule {x['rule']} | evidence family {x['family'][:16]}"
    if x.get("origin_key"):
        first += f" | origin {x['origin_key']}"
    head = [first, f"SOURCES: {src}"]
    m = x.get("metadata")
    head.append(f"METADATA: period {m['period']} | unit {m['unit']} | dimensions {m['dimensions']}" if m
                else "METADATA: none")
    if x.get("contains"):
        head.append("CONTAINS: " + ", ".join(x["contains"]))
    if x.get("precedes"):
        head.append(f"PRECEDES: {x['precedes']}")
    return "\n".join(head + ["TEXT:", x["text"], f"=== END {x['id']}"])


def packet_text(built: dict, rules_sha: str) -> str:
    lines = [f"PACKET {built['case']} | rules {rules_sha[:16]} | excerpts {len(built['excerpts'])}",
             "NOTE: This packet is a selection of excerpts from one filing, not the complete filing. All excerpts "
             "come from the same filing and are not independent of one another. Excerpts with the same evidence "
             "family repeat the same rendered source text; excerpts with the same origin are the same tagged fact "
             "(the extracted instance is generated from the inline document).", ""]
    lines += [excerpt_block(x) + "\n" for x in built["excerpts"]]
    lines.append("PACKET CONSTRUCTION NOTES (mechanical; not source statements):")
    lines += [f"- {l['part']} {l['code']}: {l['detail']}" for l in built["limitations"]] or ["- none"]
    return "\n".join(lines) + "\n"


def format_sub_questions(case_cfg: dict, free: str) -> str:
    out = []
    for s in case_cfg["sub_questions"]:
        allowed = ("free text bound to quotations, or UNRESOLVED" if s["permitted_answers"] == [free]
                   else ", ".join(s["permitted_answers"]))
        out.append(f"{s['id']}. {s['text']}\n    Permitted answers: {allowed}")
    return "\n".join(out)


def build_request(rules: dict, case: str, role: str, packet: str) -> dict:
    """The complete eventual request content (no transport, no credentials). Its token count is never taken here."""
    c = rules["cases"][case]
    user = rules["prompts"]["user_template"].format(
        case=case, accession=c["accession"], form=c["form"], period=c["period"], question=c["question"],
        sub_questions=format_sub_questions(c, rules["validation"]["free_text_answer_id"]), packet=packet)
    m = rules["model"]
    return {"model": m["model"], "max_tokens": m["max_tokens"], "thinking": m["thinking"],
            "output_config": {"effort": m["effort"],
                              "format": {"type": "json_schema", "schema": rules["output_schemas"][case]}},
            "system": rules["prompts"][role], "messages": [{"role": "user", "content": user}]}


# --- D3: source-binding verification --------------------------------------------------------------------

def verify_binding(x: dict, files: dict[str, Path], cache: Optional[dict] = None) -> tuple[bool, str]:
    """Re-read every contributing range from the hashed file and re-render it with the excerpt's rule.
    files maps each source file name to its local path."""
    cache = {} if cache is None else cache
    blobs = []
    for s in x["sources"]:
        if s["file"] not in cache:
            p = files.get(s["file"])
            cache[s["file"]] = p.read_bytes() if p is not None and p.exists() else None
        data = cache[s["file"]]
        if data is None:
            return False, f"SOURCE_MISSING {s['file']}"
        if sha256_bytes(data) != s["sha256"]:
            return False, f"HASH_MISMATCH {s['file']}"
        if not (0 <= s["start"] < s["end"] <= len(data)):
            return False, f"RANGE_OUTSIDE_FILE {s['file']} {s['start']}-{s['end']}"
        blobs.append(data[s["start"]:s["end"]])
    try:
        text, meta = render_excerpt(x["rule"], x["sources"], blobs, x.get("params") or {})
    except BindingError as e:
        return False, f"RENDER_FAILED {e}"
    if text != x["text"]:
        return False, "RERENDER_MISMATCH"
    if meta != x.get("metadata"):
        return False, "METADATA_MISMATCH"
    return True, "OK"


# --- command line -------------------------------------------------------------------------------------

def build_all() -> None:
    rules, rules_sha = load_rules()
    coll = json.loads((HERE / "collection_manifest.json").read_text())
    expected = {d["file"]: d["sha256"] for d in coll["documents"] if d.get("sha256")}
    PACKET_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, Any] = {"rules_sha256": rules_sha, "rules_version": rules["rules_version"], "cases": {}}
    for case, cfg in rules["cases"].items():
        expected[Path(cfg["instance"]["raw_path"]).name] = cfg["instance"]["sha256"]
        paths = {"instance": REPO / cfg["instance"]["raw_path"]}
        for kind, (name, _) in cfg["documents"].items():
            paths[kind] = STAGE2_RAW / name if name in expected else None
        built = build_case(case, rules, paths, expected)
        files = {p.name: p for p in paths.values() if p is not None}
        cache: dict = {}
        for x in built["excerpts"]:
            ok, why = verify_binding(x, files, cache)
            if not ok:
                raise SystemExit(f"self-check failed for {x['id']}: {why}")
        text = packet_text(built, rules_sha)
        enc = text.encode("utf-8")
        used = sorted({s["file"] for x in built["excerpts"] for s in x["sources"]})
        built.update({"rules_sha256": rules_sha, "packet_sha256": sha256_bytes(enc),
                      "source_files": {n: str(files[n].relative_to(REPO)) for n in used}})
        (PACKET_DIR / f"{case}_packet.txt").write_bytes(enc)
        (PACKET_DIR / f"{case}_packet.json").write_text(json.dumps(built, indent=2, sort_keys=True) + "\n")
        requests = {}
        for role in rules["model"]["roles"]:
            req = build_request(rules, case, role, text)
            blob = json.dumps(req, sort_keys=True, ensure_ascii=False).encode("utf-8")
            requests[role] = {"request_json_sha256": sha256_bytes(blob), "request_json_bytes": len(blob),
                              "system_chars": len(req["system"]), "user_chars": len(req["messages"][0]["content"]),
                              "schema_json_chars": len(json.dumps(req["output_config"]["format"]["schema"],
                                                                  sort_keys=True))}
        counts: dict[str, int] = {}
        for x in built["excerpts"]:
            counts[x["part"]] = counts.get(x["part"], 0) + 1
        families: dict[str, int] = {}
        for x in built["excerpts"]:
            families[x["family"]] = families.get(x["family"], 0) + 1
        manifest["cases"][case] = {
            "packet_sha256": built["packet_sha256"], "packet_chars": len(text), "packet_bytes": len(enc),
            "excerpt_counts": dict(sorted(counts.items())), "excerpts_total": len(built["excerpts"]),
            "repeated_evidence_families": sum(1 for v in families.values() if v > 1),
            "source_files": {n: sha256_bytes(files[n].read_bytes()) for n in used},
            "excerpts": [{k: x.get(k) for k in ("id", "part", "rule", "family", "origin_key", "metadata", "contains",
                                                "precedes", "params")} | {
                             "sources": [{k: s[k] for k in ("file", "role", "start", "end")} for s in x["sources"]],
                             "text_sha256": sha256_bytes(x["text"].encode("utf-8")), "text_chars": len(x["text"])}
                         for x in built["excerpts"]],
            "limitations": built["limitations"], "requests": requests}
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(json.dumps({c: {k: v[k] for k in ("packet_sha256", "packet_chars", "packet_bytes", "excerpt_counts")}
                      | {"limitations": len(v["limitations"])} for c, v in manifest["cases"].items()}, indent=2))


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build_all()
    else:
        raise SystemExit("usage: packets.py build")
