"""QD-5 scale-extraction RFC, diagnostic, Revision 7 (PROPOSED -- UNAPPROVED).

Revision 7 makes two bounded corrections to Revision 6 (scale_check_r6.py at 5cd06bc, preserved unchanged):
R7-1 detects duplicate context and unit identifiers before resolving references, keeps every definition, and
refuses an affected candidate whatever the document order; R7-2 corrects the alternative lexical option so that an
omitted integer part (".5"), which TR4's pattern and its Appendix F permit, is accepted, and scopes that option to
the one supported transformation (num-dot-decimal) and, separately, to xs:integer scale forms. It is not full
registry or processor support. SD-11 stands; SD-12 stays undecided. S1-S47 are kept; S48-S49 are added.

Revision 6 follows the owner's SD-11 decision (2026-10-24): the design target is MARKUP-LEVEL declaration
consistency. "Eligible" below means source-text eligible under the extraction policy (not excluded by a recognized
hiding construct, and not of undetermined eligibility). It never means seen, displayed or legible; no rendering is
performed and nothing here observes rendering. It also aligns numeric extraction with the cited specifications
within an explicitly limited supported subset (R6-1 to R6-5): XML parsing with case-sensitive names and namespace
scopes; the ix:nonFraction content model; nested-fact checks; XML whitespace kept distinct from TR4 separators;
spec-valid forms distinguished from the proposed narrower subset. This is NOT a conformant general XBRL or Inline
XBRL processor: an Inline XBRL Document Set of several documents, ix:continuation/ix:exclude, xsi:nil facts, comments
and entities beyond XML's are not supported, and anything unsupported is reported, not guessed.
Revision 5 is preserved unchanged in scale_check_r5.py (ced47f4). S1-S42d are kept (expectations updated only where
R6 changes them, listed in the RFC); S43-S47 are added.

Revision 5 makes two bounded corrections to Revision 4 (scale_check_r4.py at 2bc4daa, preserved unchanged):
R5-1 applies visibility eligibility before declaration precedence, so undetermined evidence blocks under P0 and
P1 alike; R5-2 corrects the script-provenance inference: a matching size difference is consistent with delivery
insertion but establishes neither insertion nor that the remaining bytes equal the filed document. The styling
subset is not expanded. S1-S40 are kept; S41-S42 are added.

Revision 4 applies the visibility boundary to all presentation evidence (R4-1): the fact and each of its numeral
fragments, every heading, caption, label, footnote and adjacent scale word. Every text fragment is VISIBLE,
HIDDEN or UNDETERMINED under an explicit supported-styling subset; only VISIBLE text is presentation evidence,
known-hidden text neither supports nor contradicts, and UNDETERMINED text blocks. Revision 3 is preserved
unchanged in scale_check_r3.py (4efb37d); its repairs and Revision 2's are kept. S1-S34 are kept; S35-S40 added.

Revision 3 repairs two further gaps the owner reproduced in Revision 2 (scale_check_r2.py at 6d6b91d, preserved
unchanged): visibility that depended on where a hiding style sat (R3-1), and a transformation boundary that was
not enforced -- signs, formats recognized by prefix spelling, and separator stripping (R3-2). Elements, concepts,
units and formats are now identified by namespace URI plus local name. Cases S1-S28 are kept; S30-S34 are added.
Revision 2's four repairs (R2-1 to R2-4) are unchanged.

Revision 2 repairs four gaps the owner reproduced in Revision 1 (scale_check.py at 57d44be, preserved
unchanged): precision-dependent arithmetic (R2-1), last-assignment-wins phrase parsing (R2-2), ignored
prose declarations (R2-3) and crashes on malformed or missing metadata (R2-4). Revision 1 cases S1-S20
are kept unchanged; S22-S29 are appended.

Illustrates the proposed presentation-consistency rules (SV-A) of
docs/METHOD_CHANGE_RFC_QD5_SCALE_EXTRACTION.md. Standard library only.

- Part S: synthetic counterexamples. Their expected outcomes are PROPOSED;
  passing them shows only that this sketch does what the RFC text says.
- Part W: worked examples on existing, hash-verified local Q2 study files.
  Nothing is fetched. The facts used are not P-1 candidates (no local inline
  document contains one), and the outputs are rule outputs on markup: they
  classify no review item and infer no cause.

Not production code, not a schema, not a proof that the rules are complete.
Run from the repository root:  python3 -I diagnostics/qd5_scale_extraction/scale_check_r7.py
"""
import csv
import hashlib
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal, localcontext

# ----------------------------------------------------------------------------------------------
# A minimal document tree (html.parser lowercases tag names, e.g. "ix:nonfraction").
XH = "http://www.w3.org/1999/xhtml"
XSI_NIL = "{http://www.w3.org/2001/XMLSchema-instance}nil"
BLOCK = {"div", "p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "td", "th", "tr", "table", "body"}


class Node:
    """R6-1: an element of a well-formed XML document. `uri` and `local` are its namespace name and local name,
    compared case-sensitively; `tag` is the local name for XHTML elements and "{uri}local" otherwise, so HTML
    structure (tables, cells, blocks) is recognized only in the XHTML namespace. `ns` holds the in-scope
    prefix bindings ("" for the default namespace)."""
    __slots__ = ("tag", "uri", "local", "attrs", "children", "parent", "ns")

    def __init__(self, uri, local, attrs, parent, ns):
        self.uri, self.local, self.attrs, self.children, self.parent, self.ns = uri, local, attrs, [], parent, ns
        self.tag = local if uri == XH else "{%s}%s" % (uri or "", local)


class Document(Node):
    __slots__ = ("error", "pis")


def parse(src):
    """Parse with a namespace-aware XML parser (an Inline XBRL Document is a well-formed XML document, S1 §3).
    A document that is not well-formed gives a root with `error` set, and nothing in it is evaluated."""
    data = src.encode("utf-8") if isinstance(src, str) else src
    root = Document(None, "#document", {}, None, {})
    root.error, root.pis = None, []
    p = ET.XMLPullParser(events=("start", "end", "start-ns", "pi"))
    try:
        p.feed(data)
        p.close()
    except ET.ParseError as e:
        root.error = f"DOCUMENT_NOT_WELL_FORMED ({e})"
        return root
    stack, pending, nsmap, top = [{}], [], {}, None
    for ev, obj in p.read_events():
        if ev == "start-ns":
            pending.append(obj)
        elif ev == "start":
            m = dict(stack[-1])
            m.update(dict(pending))
            pending = []
            nsmap[id(obj)] = m
            stack.append(m)
            top = top if top is not None else obj
        elif ev == "end":
            stack.pop()
        elif ev == "pi":
            root.pis.append((obj.text or "").strip())
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))

    def conv(el, parent):
        uri, local = (el.tag[1:].split("}", 1) if el.tag.startswith("{") else (None, el.tag))
        attrs = dict(el.attrib)
        n = Node(uri, local, attrs, parent, nsmap.get(id(el), {}))
        if el.text:
            n.children.append(el.text)
        for c in el:
            n.children.append(conv(c, n))
            if c.tail:
                n.children.append(c.tail)
        return n
    if top is not None:
        root.children.append(conv(top, root))
    return root


def walk(n):
    yield n
    for c in n.children:
        if isinstance(c, Node):
            yield from walk(c)


def text(n):
    return "".join(c if isinstance(c, str) else text(c) for c in n.children)


def ancestors(n):
    p = n.parent
    while p is not None:
        yield p
        p = p.parent


def nearest(n, tags):
    return next((a for a in ancestors(n) if a.tag in tags), None)


def has_fact(n):
    return any(is_el(x, IX, "nonFraction") for x in walk(n))


def xml_collapse(s):
    """XML Schema whiteSpace 'collapse' (S4 §4.3.6): only #x9, #xA, #xD and #x20 are white space."""
    return re.sub(" +", " ", s.translate({9: 32, 10: 32, 13: 32})).strip(" ")


IX = "http://www.xbrl.org/2013/inlineXBRL"                               # observed in the three local filings
XBRLI_NS = "http://www.xbrl.org/2003/instance"
TR_2020 = "http://www.xbrl.org/inlineXBRL/transformation/2020-02-12"     # observed binding of the ixt prefix
SUPPORTED_TRANSFORMS = {(TR_2020, "num-dot-decimal")}                     # R3-2: namespace plus local name


def is_el(n, uri, local):
    """R6-1: element identity by namespace name and local name, both case-sensitive (S3 §2.3, §6.1)."""
    return isinstance(n, Node) and n.uri == uri and n.local == local


def resolve_qname(n, value):
    """(uri, local, error) for a prefixed QName in an attribute value or text, resolved through the in-scope
    bindings at node n, case-sensitively. An unprefixed QName is not supported (a narrower subset; the
    default-namespace case is not settled by the sections read)."""
    if value is None:
        return None, None, "ABSENT"
    v = xml_collapse(value)
    if re.fullmatch(r"[A-Za-z_][\w.\-]*", v):
        return None, v, f"QNAME_UNPREFIXED_UNSUPPORTED ({value!r})"
    if not re.fullmatch(r"[A-Za-z_][\w.\-]*:[A-Za-z_][\w.\-]*", v):
        return None, None, f"QNAME_MALFORMED ({value!r})"
    prefix, local = v.split(":", 1)
    uri = n.ns.get(prefix)
    if uri is None:
        return None, local, f"PREFIX_UNBOUND ({prefix!r})"
    return uri, local, None


def norm(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


# ----------------------------------------------------------------------------------------------
# Header: contexts and units (ix:resources).
def header(root):
    """Contexts and units (R6-5, XBRL 2.1 §4.7, §4.8), identified by namespace. R7-1: every definition is kept per
    identifier, as a list in document order; an identifier with more than one definition (identical or not) cannot
    establish an unambiguous binding, and evaluate_candidate refuses any occurrence that refers to it. Supported
    subset otherwise as in Revision 6. No general schema validation is performed."""
    ctx, units = {}, {}
    for n in walk(root):
        if is_el(n, XBRLI_NS, "context"):
            ident = next((x for x in walk(n) if is_el(x, XBRLI_NS, "identifier")), None)
            per = tuple(xml_collapse(text(x)) for x in walk(n) if any(is_el(x, XBRLI_NS, k)
                                                                      for k in ("instant", "startDate", "endDate")))
            seg = any(is_el(x, XBRLI_NS, "segment") or is_el(x, XBRLI_NS, "scenario") for x in walk(n))
            ctx.setdefault(n.attrs.get("id"), []).append({
                "entity": (ident.attrs.get("scheme"), xml_collapse(text(ident))) if ident else None,
                "period": per,
                "dimensional": seg,
            })
        elif is_el(n, XBRLI_NS, "unit"):
            m = []
            for x in walk(n):
                if is_el(x, XBRLI_NS, "divide"):
                    m.append(("DIVIDE", None))
                if is_el(x, XBRLI_NS, "measure"):
                    uri, local, err = resolve_qname(x, text(x))
                    m.append((uri, local) if not err else ("UNRESOLVED", xml_collapse(text(x))))
            units.setdefault(n.attrs.get("id"), []).append(tuple(m))
    return ctx, units


# ----------------------------------------------------------------------------------------------
# XBRL value transformation (format, scale, sign). Distinct from presentation and from decimals.
# R7-2 (corrects R6-3): the alternative is named for what it covers. numdot_policy "TR4_NUM_DOT_DECIMAL" accepts every
# input valid for TR4's numDotDecimalType, including an omitted integer part when the point and fractional part are
# present (".5": the pattern's integer part may be empty, S2 §4.1; Appendix F, non-normative: "The integer part is now
# optional if the dot and fractional part are present"). scale_policy "XS_INTEGER" accepts every xs:integer form.
# Neither is full registry or processor support. Revision 6's name "TR4_FULL" is kept only as an alias for both.
# R6-3: two layers, kept apart. (1) The specification: TR4's numDotDecimalType is xs:string with whiteSpace
# 'collapse' and pattern [, \u00A00-9]*(\.[ \u00A00-9]+)? (S2 §4.1); comma, space and no-break space are digit
# separators, allowed anywhere in the non-fractional part (S2 §4.2, entry 4.95). (2) The proposed narrower subset
# (R3-2, a policy restriction, not a specification finding): ASCII digits, commas only in groups of three, no space
# separators. lexical_policy="R3_SUBSET" (default) applies (2); "TR4_FULL" accepts every TR4-valid form. Neither is
# approved. With no format, S1 §10.1.2 requires only "a non-negative number" (undefined): the plain-digits rule is an
# assumption under both policies, applied to the raw text (no white-space processing is specified).
TR4_PATTERN = re.compile("[, \u00a00-9]*(?:\\.[ \u00a00-9]+)?")
LEX_PLAIN = re.compile(r"[0-9]+(?:\.[0-9]+)?")
LEX_NUM_DOT_DECIMAL = re.compile(r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?")  # the R3-2 subset
SCALE_SPEC = re.compile(r"[+-]?[0-9]+")          # xs:integer lexical form after collapse (S4 §3.3.13.1)
SCALE_SUBSET = re.compile(r"-?[0-9]+")           # the R2-4 subset (policy)


def fact_content(fact):
    """R6-2: the {value} source under S1 §10.1, §10.1.1. Exactly one child: a non-empty text node, or a nested
    ix:nonFraction whose {value} is used. Anything else is non-conformant and unsupported. xsi:nil is unsupported."""
    if fact.attrs.get(XSI_NIL) in ("true", "1"):
        return None, "NIL_FACT_UNSUPPORTED"
    elems = [c for c in fact.children if isinstance(c, Node)]
    texts = [c for c in fact.children if isinstance(c, str)]
    if not elems:
        t = "".join(texts)
        return (t, None) if t != "" else (None, "CONTENT_EMPTY (S1 §10.1.1: the text node MUST be non-empty)")
    if len(elems) == 1 and not texts and is_el(elems[0], IX, "nonFraction"):
        return fact_content(elems[0])
    return None, ("CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an "
                  "ix:nonFraction)")


def _policies(lexical_policy):
    """(numdot_policy, scale_policy) from the lexical_policy argument (R7-2)."""
    if lexical_policy in ("TR4_FULL", "SPEC_FORMS"):          # Revision 6's name, kept as an alias for both
        return "TR4_NUM_DOT_DECIMAL", "XS_INTEGER"
    if isinstance(lexical_policy, tuple):
        return lexical_policy
    return {"R3_SUBSET": ("R3_SUBSET", "R2_SUBSET"), "TR4_NUM_DOT_DECIMAL": ("TR4_NUM_DOT_DECIMAL", "R2_SUBSET"),
            "XS_INTEGER": ("R3_SUBSET", "XS_INTEGER")}[lexical_policy]


def scale_value(fact, lexical_policy="R3_SUBSET"):
    """(int or None, error). Spec: xs:integer after collapse. Policy subset: -?[0-9]+ on the raw attribute."""
    raw = fact.attrs.get("scale")
    if raw is None:
        return 0, None
    c = xml_collapse(raw)
    if not SCALE_SPEC.fullmatch(c):
        return None, f"SCALE_INVALID ({raw!r}; not an xs:integer)"
    if _policies(lexical_policy)[1] == "R2_SUBSET" and not SCALE_SUBSET.fullmatch(raw):
        return None, f"SCALE_OUTSIDE_SUPPORTED_SUBSET ({raw!r}; a valid xs:integer refused by the proposed subset)"
    return int(c), None


def format_name(fact):
    fmt = fact.attrs.get("format")
    if fmt is None:
        return None, None
    uri, local, err = resolve_qname(fact, fmt)
    return ((uri, local) if not err else None), (f"FORMAT_{err}" if err else None)


def nested_check(fact):
    """R6-2: S1 §10.1.1-§10.1.2: {format}, {scale} and {unit reference} must match any ancestor or descendant
    ix:nonFraction. Returns a list of reasons (empty if consistent or not nested)."""
    out, chain = [], []
    a = fact.parent
    while a is not None:
        if is_el(a, IX, "nonFraction"):
            chain.append(a)
        a = a.parent
    d = fact
    while True:
        kids = [c for c in d.children if isinstance(c, Node)]
        if len(kids) == 1 and is_el(kids[0], IX, "nonFraction"):
            d = kids[0]
            chain.append(d)
        else:
            break
    mine = (format_name(fact), scale_value(fact, "TR4_FULL"), fact.attrs.get("unitRef"))
    for o in chain:
        if o is not fact and fact_content(o)[1] and o in ancestors(fact):
            out.append(f"NESTED_STRUCTURE_NONCONFORMANT {o.attrs.get('id')} (an enclosing ix:nonFraction does not have "
                       "exactly one child, S1 §10.1.1)")
            continue
        theirs = (format_name(o), scale_value(o, "TR4_FULL"), o.attrs.get("unitRef"))
        if any(x[1] for x in (mine[0], mine[1], theirs[0], theirs[1])):
            out.append(f"NESTED_FACT_UNVERIFIABLE {o.attrs.get('id')} (a format or scale is not resolvable)")
        elif (mine[0][0], mine[1][0], mine[2]) != (theirs[0][0], theirs[1][0], theirs[2]):
            out.append(f"NESTED_FACT_MISMATCH {o.attrs.get('id')} (S1 §10.1.1: format, scale and unitRef must match)")
    return out


def transformed_value(fact, lexical_policy="R3_SUBSET"):
    """(Decimal or None, error) for one fact, exactly, independent of the ambient decimal context (R2-1).
    Every failure names whether it is a specification finding or a proposed restriction."""
    raw, err = fact_content(fact)
    if err:
        return None, err
    nest = nested_check(fact)
    if nest:
        return None, "; ".join(nest)
    fq, ferr = format_name(fact)
    if ferr:
        return None, ferr
    if fq is None:
        if not LEX_PLAIN.fullmatch(raw):
            return None, (f"OUTSIDE_SUPPORTED_SUBSET ({raw!r}; no format: 'non-negative number' is undefined in "
                          "S1 §10.1.2, so the plain-digits rule is an assumption)")
        digits = raw
    else:
        if fq not in SUPPORTED_TRANSFORMS:
            return None, f"UNSUPPORTED_FORMAT ({{{fq[0]}}}{fq[1]})"
        c = xml_collapse(raw)
        if not TR4_PATTERN.fullmatch(c):
            return None, f"TR4_INPUT_INVALID ({raw!r}; does not match numDotDecimalType, S2 §4.1)"
        digits = re.sub("[, \u00a0]", "", c)
        if not re.fullmatch(r"[0-9]*\.[0-9]+|[0-9]+(?:\.[0-9]+)?", digits):    # R7-2: ".5" is a decimal
            return None, f"TR4_OUTPUT_NOT_ESTABLISHED ({raw!r}; no non-negative decimal results)"
        if _policies(lexical_policy)[0] == "R3_SUBSET" and not LEX_NUM_DOT_DECIMAL.fullmatch(c):
            return None, (f"OUTSIDE_SUPPORTED_SUBSET ({raw!r}; TR4-valid input refused by the proposed R3-2 "
                          "restriction, not a specification finding)")
    sign = fact.attrs.get("sign")
    if sign not in (None, "-"):
        return None, f"SIGN_INVALID ({sign!r}; S1 §10.1.1 requires '-')"
    sc, serr = scale_value(fact, lexical_policy)
    if serr:
        return None, serr
    t = Decimal(digits).as_tuple()
    v = Decimal((t.sign, t.digits, t.exponent + sc))
    if sign == "-":
        v = v.copy_negate()
    return v, None


def scale_of(fact):
    """The scale as an integer if it is a valid xs:integer (whatever the lexical policy), else None."""
    return scale_value(fact, "TR4_FULL")[0]


SCALE_WORDS = {"thousand": 3, "thousands": 3, "million": 6, "millions": 6, "billion": 9, "billions": 9}
SCALE_TOKEN = re.compile(r"\b(thousands?|millions?|billions?|000s|000's|\$000)\b", re.I)
NOUN_SHARES = {"shares", "number of shares"}
NOUN_MONETARY = {"dollars", "$", "us dollars", "u.s. dollars"}
PER_SHARE = {"per share", "per share data", "per share amounts", "per share information", "per-share data",
             "per-share amounts", "per share amount"}
SHARE_COUNTS = {"share", "shares", "share data", "share amounts", "share information", "number of shares"}


def noun_class(noun):
    if not noun:
        return "GENERAL"
    if noun in NOUN_SHARES:
        return "SHARES"
    if noun in NOUN_MONETARY:
        return "MONETARY"
    if re.search(r"\bshares?\b", noun):
        return "QUALIFIED_SHARES"
    return "UNRESOLVED_NOUN"


ASSIGN = re.compile(r"^(?:(?P<noun>[a-z$.\- ]+?) )?in (?P<scale>thousands|millions|billions)(?: of (?P<of>shares))?$")


def parse_assignment(s):
    m = ASSIGN.match(s)
    if not m:
        return None
    noun = "shares" if m.group("of") else (m.group("noun") or "").strip()
    return noun_class(noun), SCALE_WORDS[m.group("scale")]


def parse_declaration(raw, v_ex=True):
    """Return (kind, scale, detail) for share counts, or None if the phrase is not a declaration.
    kind: APPLIES | LITERAL | NOT_APPLICABLE | AMBIGUOUS."""
    s = norm(raw).lower().strip()
    s = re.sub(r"\s*\(notes? [0-9a-z ,and]+\)$", "", s)
    while s.startswith("(") and s.endswith(")"):
        s = s[1:-1].strip()
    s = s.rstrip(".")
    head, exc = (re.split(r",? except ", s, maxsplit=1) + [""])[:2]
    main = parse_assignment(head.strip())
    if main is None:
        return None
    cls, scale = main
    effect = {"GENERAL": ("APPLIES", scale), "SHARES": ("APPLIES", scale), "MONETARY": ("NOT_APPLICABLE", None),
              "QUALIFIED_SHARES": ("AMBIGUOUS", "QUALIFIED_SHARE_NOUN"),
              "UNRESOLVED_NOUN": ("AMBIGUOUS", "UNRESOLVED_NOUN")}[cls]
    if exc:
        items = [i.strip() for i in re.split(r",\s*(?:and\s+)?|\s+and\s+", exc) if i.strip()]
        # "share and per share amounts": the shared trailing noun is restored on the first item
        # R2-2: every item is kept; no item is chosen by its position or by agreement with a tag
        excluded, assigned, problems = False, [], []
        for it in items:
            if it in PER_SHARE:
                continue
            if it in SHARE_COUNTS:
                excluded = True
                continue
            sub = parse_assignment(it)
            if sub is None:
                problems.append("UNRESOLVED_EXCEPTION")
            elif sub[0] == "SHARES":
                assigned.append(sub[1])
            elif sub[0] in ("QUALIFIED_SHARES", "UNRESOLVED_NOUN"):
                problems.append("QUALIFIED_SHARE_NOUN" if sub[0] == "QUALIFIED_SHARES" else "UNRESOLVED_NOUN")
        if len(set(assigned)) > 1:
            problems.append(f"CONFLICTING_ASSIGNMENTS {sorted(set(assigned))}")
        if problems:
            return ("AMBIGUOUS", "+".join(sorted(set(problems))), s)
        if assigned:                      # one distinct scale; identical repeats collapse
            return ("APPLIES", assigned[0], s)
        if excluded:
            if cls == "SHARES":
                return ("AMBIGUOUS", "SELF_CONTRADICTORY_PHRASE", s)
            return ("LITERAL", 0, s) if v_ex else ("NOT_APPLICABLE", None, s)
    if effect[0] == "AMBIGUOUS":
        return ("AMBIGUOUS", effect[1], s)
    return (effect[0], effect[1], s)


def unit_declarations(raw, pure_text, v_ex):
    """Declarations carried by one text unit. Parenthesized segments are always examined; a pure-text
    unit is also examined whole, and any leftover scale token is UNRECOGNIZED."""
    out = []
    whole = parse_declaration(raw, v_ex) if pure_text else None
    if whole:
        return [whole]
    rest = norm(raw)
    for seg in re.findall(r"\(([^()]*)\)", rest):
        d = parse_declaration(seg, v_ex)
        if d:
            out.append(d)
        elif SCALE_TOKEN.search(seg):
            out.append(("AMBIGUOUS", "UNRECOGNIZED_DECLARATION", norm(seg)))
    if pure_text and SCALE_TOKEN.search(re.sub(r"\([^()]*\)", "", rest)):
        out.append(("AMBIGUOUS", "UNRECOGNIZED_DECLARATION", rest[:80]))
    return out


NUMERAL_BEFORE = re.compile(r"\d[\d,.]*\s*$")


def own_unit_declarations(unit_text, v_ex):
    """R2-3: declarations in the occurrence's own cell or prose block, which also holds facts. Parenthesized
    segments are parsed as declarations. Any other scale word not immediately preceded by a numeral (tagged or
    not) is unresolved scale wording. Words attached to a numeral are that numeral's own (IN) words.
    R4-1: `unit_text` is the unit's VISIBLE text only."""
    out = unit_declarations(unit_text, False, v_ex)
    rest = re.sub(r"\([^()]*\)", " ", norm(unit_text))
    for m in SCALE_TOKEN.finditer(rest):
        if not NUMERAL_BEFORE.search(rest[:m.start()]):
            out.append(("AMBIGUOUS", "UNRESOLVED_SCALE_WORDING", norm(rest[max(0, m.start() - 30):m.end()])))
    return out


# ----------------------------------------------------------------------------------------------
# Occurrence evaluation (RFC §4.4 to §4.6).
# R6-4 (SD-11): SOURCE-TEXT ELIGIBILITY, not visibility. A fragment is ELIGIBLE when no recognized construct excludes
# it and nothing makes its eligibility undetermined; EXCLUDED when a construct whose effect the cited specifications
# establish for inline-only styling removes it (ix:hidden, S1 §9.1; display:none, S5 §9.2.4; an inherited
# visibility:hidden or collapse that no descendant overrides, S5 §11.2); UNDETERMINED otherwise. Not a renderer.
VISIBLE, HIDDEN, UNDETERMINED = "ELIGIBLE", "EXCLUDED", "UNDETERMINED"     # names kept from R4/R5; meanings narrowed
NON_RENDERED = {"head", "title", "noscript", "template"}     # R6-4: their exclusion rests on unread HTML rules
DISPLAY_OK = {"block", "inline", "inline-block", "inline-table", "table", "table-row", "table-cell", "list-item",
              "table-row-group", "table-header-group", "table-footer-group"}
ANY_VALUE = {"font-family", "font-weight", "font-style", "text-align", "vertical-align", "text-decoration",
             "border", "border-top", "border-bottom", "border-left", "border-right", "border-collapse",
             "page-break-after", "page-break-before", "color", "background-color"}
NONNEG_LENGTHS = {"padding", "padding-top", "padding-bottom", "padding-left", "padding-right", "margin",
                  "margin-top", "margin-bottom", "margin-left", "margin-right", "width", "min-width", "max-width",
                  "height", "min-height", "max-height", "line-height", "text-indent", "top", "bottom"}
LENGTH = re.compile(r"(?:0|[0-9]*\.?[0-9]+(?:pt|px|em|rem|%|in|cm|mm|pc|ex|ch)?|auto|normal)", re.I)
_VIS_CACHE = {}


def style_state(style):
    """(state, reason, props) for one inline style attribute under the supported subset (unchanged allowlist;
    not broadened). R6-4: any !important makes eligibility undetermined (the cascade is not evaluated, S5 §6.4.2);
    within one attribute the latter declaration wins (S5 §6.4.1). display:none excludes; visibility is returned in
    props and resolved by inheritance in visibility_map. font-size and colour values are allowlisted as styling,
    not as assumptions about legibility or visibility (SD-9's assumptions are not adopted)."""
    if not style:
        return VISIBLE, None, {}
    props = {}
    for decl in style.split(";"):
        if not decl.strip():
            continue
        if ":" not in decl:
            return UNDETERMINED, f"STYLE_UNPARSEABLE ({decl.strip()!r})", props
        k, v = (x.strip().lower() for x in decl.split(":", 1))
        if "!important" in v.replace(" ", ""):
            return UNDETERMINED, f"IMPORTANT_DECLARATION ({k}:{v}; cascade not evaluated)", props
        props[k] = v
    for k, v in props.items():
        if k == "display":
            if v == "none":
                return HIDDEN, "display:none", props
            if v not in DISPLAY_OK:
                return UNDETERMINED, f"UNSUPPORTED_STYLE display:{v}", props
        elif k == "visibility":
            if v not in ("visible", "hidden", "collapse"):
                return UNDETERMINED, f"UNSUPPORTED_STYLE visibility:{v}", props
        elif k == "position":
            if v not in ("static", "relative"):
                return UNDETERMINED, f"UNSUPPORTED_STYLE position:{v}", props
        elif k == "font-size":
            if not re.fullmatch(r"[0-9]*\.?[0-9]+(?:pt|px|em|rem|%)", v) or float(re.match(r"[0-9.]+", v).group()) == 0:
                return UNDETERMINED, f"UNSUPPORTED_STYLE font-size:{v}", props
        elif k in NONNEG_LENGTHS:
            if not all(LENGTH.fullmatch(t) for t in v.split()):
                return UNDETERMINED, f"UNSUPPORTED_STYLE {k}:{v} (negative or unrecognized length)", props
        elif k not in ANY_VALUE:
            return UNDETERMINED, f"UNSUPPORTED_STYLE {k}", props
    return VISIBLE, None, props


def _doc_state(root, delivery_scripts):
    """Document-level boundary: an XHTML stylesheet (style, or link rel=stylesheet), an xml-stylesheet processing
    instruction, a script or an event-handler attribute makes every fragment UNDETERMINED, because their effect is
    not evaluated. A script whose src is in `delivery_scripts` is disregarded only under the unapproved modelling
    assumption A-SCRIPT (SD-10), never as a finding (R5-2)."""
    if any(pi.startswith("xml-stylesheet") for pi in getattr(root, "pis", [])):
        return "STYLESHEET_PROCESSING_INSTRUCTION_PRESENT"
    for n in walk(root):
        if not isinstance(n, Node):
            continue
        if n.tag == "style" or (n.tag == "link" and "stylesheet" in (n.attrs.get("rel") or "").lower()):
            return "STYLESHEET_PRESENT"
        if n.tag == "script" and n.attrs.get("src") not in delivery_scripts:
            return "SCRIPT_PRESENT"
        if any(k.startswith("on") for k in n.attrs):
            return "EVENT_HANDLER_ATTRIBUTE_PRESENT"
    return None


def visibility_map(root, delivery_scripts=frozenset()):
    """Node -> (state, reason): source-text eligibility, top-down, once per document and option (R6-4)."""
    key = (id(root), frozenset(delivery_scripts))
    hit = _VIS_CACHE.get(key)
    if hit is not None and hit[0] is root:      # identity check: ids can be reused after garbage collection
        return hit[1]
    doc = _doc_state(root, frozenset(delivery_scripts))
    out = {}

    def rec(n, disp, und, vis, color, bg):
        # disp: a display-type exclusion (not overridable by descendants); und: an undetermined reason;
        # vis: the inherited computed 'visibility' value (overridable by a descendant, S5 §11.2)
        if doc:
            here = (UNDETERMINED, doc)
        else:
            st, why, props = style_state(n.attrs.get("style", ""))
            if disp:
                here = (HIDDEN, disp)
            elif is_el(n, IX, "hidden"):
                disp, here = "ix:hidden", (HIDDEN, "ix:hidden")
            elif st == HIDDEN:
                disp, here = why, (HIDDEN, why)
            else:
                if und is None:
                    if n.tag in NON_RENDERED:
                        und = f"NON_RENDERED_ELEMENT {n.tag} (HTML rendering rules not read)"
                    elif n.uri == XH and "hidden" in n.attrs:
                        und = "HIDDEN_ATTRIBUTE (can be overridden by CSS, S7 §6.1; exclusion not established)"
                    elif st == UNDETERMINED:
                        und = why
                vis = props.get("visibility", vis)
                color = props.get("color", color)
                bg = props.get("background-color", bg)
                if und is not None:
                    here = (UNDETERMINED, und)
                elif vis in ("hidden", "collapse"):
                    here = (HIDDEN, f"visibility:{vis} (inherited; not overridden)")
                elif color and bg and color.replace(" ", "") == bg.replace(" ", ""):
                    here = (UNDETERMINED, f"COLOR_EQUALS_BACKGROUND ({color}; a conservative refusal, not a test)")
                else:
                    here = (VISIBLE, None)
        out[id(n)] = here
        for c in n.children:
            if isinstance(c, Node):
                rec(c, disp, und, vis, color, bg)
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 20000))
    rec(root, None, None, "visible", None, None)
    _VIS_CACHE[key] = (root, out)
    return out


def frags(n, vmap, skip=None):
    """(text, state, reason) for every text node under n, in document order; `skip` excludes a subtree."""
    out = []

    def rec(x):
        for c in x.children:
            if isinstance(c, str):
                st = vmap[id(x)]
                out.append((c, st[0], st[1]))
            elif c is not skip:
                rec(c)
    rec(n)
    return out


def visible_text(fs):
    return "".join(t for t, st, _ in fs if st == VISIBLE)


def evidence_flags(fs, scope):
    """Declarations-level records for fragments that are not VISIBLE: known-hidden scale wording is recorded and
    excluded; any non-blank undetermined text blocks (it could be, or hide, a declaration)."""
    out = []
    for t, st, why in fs:
        if st == HIDDEN and SCALE_TOKEN.search(t):
            out.append((scope, "EXCLUDED_BY_MARKUP", None, f"{norm(t)[:40]} [{why}]"))
        elif st == UNDETERMINED and t.strip():
            out.append((scope, "AMBIGUOUS", "ELIGIBILITY_UNDETERMINED", f"{norm(t)[:40]} [{why}]"))
    return out


def visibility(fact, delivery_scripts=frozenset()):
    root = fact
    while root.parent is not None:
        root = root.parent
    return visibility_map(root, delivery_scripts)[id(fact)][0]


def is_hidden(fact):
    return visibility(fact) == HIDDEN


def text_after(unit, fact, vmap, limit=40):
    """R4-1: the VISIBLE text that immediately follows `fact` inside `unit`, and whether undetermined text was met
    first. Known-hidden text is skipped: it is not presentation."""
    buf, seen, und = [], [False], [False]

    def rec(n):
        for c in n.children:
            if len("".join(buf)) >= limit or und[0]:
                return
            if isinstance(c, str):
                if seen[0]:
                    st = vmap[id(n)][0]
                    if st == VISIBLE:
                        buf.append(c)
                    elif st == UNDETERMINED and c.strip():
                        und[0] = True
            elif c is fact:
                seen[0] = True
            else:
                rec(c)
    rec(unit)
    return norm("".join(buf))[:limit], und[0]


def block_units(nodes):
    """Innermost block elements (or table cells) that carry text."""
    for n in nodes:
        if n.tag in BLOCK and not any(isinstance(c, Node) and c.tag in BLOCK for c in walk(n) if c is not n):
            if norm(text(n)):
                yield n


def caption_units(root, table):
    """Pure-text units after the nearer of the previous table end or page break, and before `table`."""
    order = list(walk(root))
    start = order.index(table)
    i = start - 1
    region = []
    while i >= 0:
        n = order[i]
        if n.tag == "table" and n not in ancestors(table):
            break
        if re.search(r"page-break-(after|before)\s*:\s*always", n.attrs.get("style", "")):
            break
        region.append(n)
        i -= 1
    region = [n for n in region if table not in walk(n) and nearest(n, {"table"}) is None]
    return [u for u in block_units(reversed(region)) if not has_fact(u)]


def evaluate_occurrence(root, fact, policy="P0", v_ex=True, v_prose=True, delivery_scripts=frozenset()):
    vmap = visibility_map(root, delivery_scripts)
    ffr = frags(fact, vmap)
    # R6-4: transformation text (the {value} source) and eligible source text are kept distinct; neither is
    # "displayed" text, because nothing here observes rendering
    raw, _ = fact_content(fact)
    rec = {"id": fact.attrs.get("id"), "scale_attr": scale_of(fact),
           "decimals": fact.attrs.get("decimals", "ABSENT"), "transformation_text": raw,
           "eligible_text": None, "declarations": []}
    st, why = vmap[id(fact)]
    if st == HIDDEN:
        rec.update(zone="EXCLUDED", status="EXCLUDED_BY_MARKUP", reasons=[f"FACT_EXCLUDED [{why}]"])
        return rec
    if st == UNDETERMINED:
        rec.update(zone="UNDETERMINED", status="ELIGIBILITY_UNDETERMINED",
                   reasons=[f"ELIGIBILITY_UNDETERMINED [{why}]"])
        return rec
    bad = sorted({f"NUMERAL_FRAGMENT_{s_} [{w}]" for _, s_, w in ffr if s_ != VISIBLE})
    if bad:                                   # never strip a fragment and treat the remainder as the value
        rec.update(zone="NUMERAL_NOT_ESTABLISHED", status="NUMERAL_NOT_ESTABLISHED", reasons=bad)
        return rec
    rec["eligible_text"] = norm(visible_text(ffr))
    cell = nearest(fact, {"td", "th"})
    table = nearest(fact, {"table"})
    flags = []                                # (scope, kind, reason, detail) for non-VISIBLE evidence
    if cell is None:
        unit = nearest(fact, BLOCK - {"tr", "table", "body"}) or fact.parent
        zone = "PROSE"
    else:
        unit = cell
        residual = norm(visible_text(frags(cell, vmap, skip=fact)))
        zone = "TABLE_TEXT" if re.search(r"[A-Za-z]", re.sub(r"\([a-z0-9]\)|\bnote \d+\b", "", residual)) else "DATA_CELL"
    rec["zone"] = zone
    scopes = {"IN": [], "ROW": [], "BLOCK": [], "TABLE": []}
    if zone in ("TABLE_TEXT", "PROSE"):
        after, und = text_after(unit, fact, vmap)
        m = re.match(r"(thousands?|millions?|billions?)\b", after.lower())
        if und and not m:
            scopes["IN"].append(("AMBIGUOUS", "ELIGIBILITY_UNDETERMINED", "text after the numeral"))
        elif m:
            scopes["IN"].append(("APPLIES", SCALE_WORDS[m.group(1)], m.group(1)))
    own_fs = frags(unit, vmap, skip=fact)
    if zone == "PROSE":                       # R2-3: the prose block is the occurrence's own unit
        scopes["BLOCK"] += own_unit_declarations(visible_text(frags(unit, vmap)), v_ex)
        flags += evidence_flags(own_fs, "BLOCK")
    if table is not None:
        row = nearest(fact, {"tr"})
        for c in (x for x in walk(table) if x.tag in ("td", "th")):
            if nearest(c, {"table"}) is not table:
                continue
            scope = "ROW" if nearest(c, {"tr"}) is row else "TABLE"
            if c is cell and zone == "TABLE_TEXT":   # R2-3: own cell, also checked for unresolved wording
                scopes["ROW"] += own_unit_declarations(visible_text(frags(c, vmap)), v_ex)
                flags += evidence_flags(own_fs, "ROW")
                continue
            cf = frags(c, vmap, skip=fact if c is cell else None)
            for d in unit_declarations(visible_text(cf), not has_fact(c), v_ex):
                scopes[scope].append(d)
            flags += evidence_flags(cf, scope)
        for u in caption_units(root, table):
            uf = frags(u, vmap)
            for d in unit_declarations(visible_text(uf), True, v_ex):
                scopes["TABLE"].append(d)
            flags += evidence_flags(uf, "TABLE")
    for sc, kind, reason, detail in flags:
        if kind == "AMBIGUOUS":
            scopes[sc].append((kind, reason, detail))
    rec["excluded_by_markup"] = [(sc, detail) for sc, kind, _, detail in flags if kind == "EXCLUDED_BY_MARKUP"]
    rec["declarations"] = [(sc, *d) for sc, ds in scopes.items() for d in ds]
    # R5-1: visibility eligibility comes before precedence. Undetermined evidence in any scope blocks under P0 and
    # P1 alike; P1 then resolves precedence only among the remaining, eligible (VISIBLE) declarations.
    undetermined = [d for ds in scopes.values() for d in ds if d[0] == "AMBIGUOUS" and d[1] == "ELIGIBILITY_UNDETERMINED"]
    if undetermined:
        rec.update(status="AMBIGUOUS", reasons=["ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)"])
        if rec["scale_attr"] is None:
            rec["reasons"].append(f"SCALE_INVALID ({fact.attrs.get('scale')!r})")
        return rec
    if policy == "P1":  # fixed specificity order, decided before any comparison
        governing = next((sc for sc in ("IN", "ROW", "BLOCK", "TABLE")
                          if any(d[0] in ("APPLIES", "LITERAL", "AMBIGUOUS") for d in scopes[sc])), None)
        considered = scopes[governing] if governing else []
    else:               # P0: every applicable scope counts; any disagreement blocks
        considered = [d for ds in scopes.values() for d in ds]
    if rec["scale_attr"] is None:            # R2-4: recorded as a limitation; no comparison is possible
        rec.update(status="UNSUPPORTED", reasons=[f"SCALE_INVALID ({fact.attrs.get('scale')!r})"])
        return rec
    amb = sorted({d[1] for d in considered if d[0] == "AMBIGUOUS"})
    scales = sorted({d[1] for d in considered if d[0] in ("APPLIES", "LITERAL")})
    if amb:
        rec.update(status="AMBIGUOUS", reasons=amb)
    elif len(scales) > 1:
        rec.update(status="AMBIGUOUS", reasons=[f"CONFLICTING_DECLARATIONS {scales}"])
    elif not scales:
        if zone == "PROSE" and v_prose:
            rec.update(status="CONSISTENT" if rec["scale_attr"] == 0 else "CONTRADICTED", declared=0,
                       reasons=["PROSE_NUMERAL_LITERAL (V-PROSE)"])
        else:
            rec.update(status="NOT_DECLARED", reasons=["PRESENTATION_SCALE_NOT_DECLARED"])
    else:
        rec["declared"] = scales[0]
        rec["status"] = "CONSISTENT" if scales[0] == rec["scale_attr"] else "CONTRADICTED"
    return rec


# ----------------------------------------------------------------------------------------------
# Candidate binding and aggregation (RFC §3, §5).
def evaluate_candidate(root, cand, policy="P0", v_ex=True, v_prose=True, delivery_scripts=frozenset(),
                       lexical_policy="R3_SUBSET"):
    """cand: {concept, concept_qn:(uri, local), entity:(scheme, id), period:(instant,) or (start, end),
    unit:(uri, local), value(Decimal), id or None}. Concept, element and unit are compared by namespace (R3-2).
    A P-1 candidate always has an instant period (E); the duration form serves one worked example only."""
    if getattr(root, "error", None):
        return {"result": "UNKNOWN", "reasons": [root.error], "notes": [], "occurrences": []}
    ctx, units = header(root)
    reasons, occ = [], []
    facts = []
    for n in walk(root):
        if not (isinstance(n, Node) and n.local == "nonFraction"):
            continue
        bound = cand.get("id") is not None and n.attrs.get("id") == cand["id"]
        if not is_el(n, IX, "nonFraction"):
            if bound:
                reasons.append(f"BINDING_MISMATCH {cand['id']}: element namespace {n.uri!r} is not Inline XBRL ({IX})")
            continue
        uri, local, err = resolve_qname(n, n.attrs.get("name"))
        if err or (uri, local) != cand["concept_qn"]:
            if bound:
                reasons.append(f"BINDING_MISMATCH {cand['id']}: concept {{{uri}}}{local} {err or ''}".rstrip())
            continue
        facts.append(n)
    for f in facts:
        cid, uid = f.attrs.get("contextRef"), f.attrs.get("unitRef")
        cdefs, udefs = ctx.get(cid, []), units.get(uid, [])
        bound = cand.get("id") is not None and f.attrs.get("id") == cand["id"]
        could = [c for c in cdefs if c["period"] == cand["period"] and c["entity"] == cand["entity"]]
        # R7-1: a duplicated identifier is refused before any definition is used, so order cannot decide
        if len(cdefs) > 1 and (could or bound):
            reasons.append(f"DUPLICATE_CONTEXT_ID {cid!r}: {len(cdefs)} definitions ({f.attrs.get('id')}); "
                           "the reference is ambiguous")
            continue
        if len(udefs) > 1 and (could or bound) and any(u == (cand["unit"],) for u in udefs):
            reasons.append(f"DUPLICATE_UNIT_ID {uid!r}: {len(udefs)} definitions ({f.attrs.get('id')}); "
                           "the reference is ambiguous")
            continue
        if len(udefs) > 1 and bound:
            reasons.append(f"DUPLICATE_UNIT_ID {uid!r}: {len(udefs)} definitions ({f.attrs.get('id')}); "
                           "the reference is ambiguous")
            continue
        c = cdefs[0] if len(cdefs) == 1 else None
        if not c or c["period"] != cand["period"] or c["entity"] != cand["entity"]:
            continue
        if udefs != [(cand["unit"],)]:
            continue
        if c["dimensional"]:
            if cand.get("id") == f.attrs.get("id"):
                reasons.append(f"BINDING_MISMATCH {f.attrs.get('id')}: inline context is dimensional")
            continue
        occ.append(f)
    if cand.get("id") and not any(f.attrs.get("id") == cand["id"] for f in occ):
        reasons.append(f"BINDING_FAILED: no equivalent inline fact with id {cand['id']}")
    if any(x.startswith(("DUPLICATE_CONTEXT_ID", "DUPLICATE_UNIT_ID")) for x in reasons):
        return {"result": "UNKNOWN", "reasons": reasons + (["NO_INLINE_OCCURRENCE"] if not occ else []), "notes": [],
                "occurrences": []}
    if not occ:
        reasons.append("NO_INLINE_OCCURRENCE")
        return {"result": "UNKNOWN", "reasons": reasons, "occurrences": []}
    recs = []
    for f in occ:
        v, err = transformed_value(f, lexical_policy)
        r = evaluate_occurrence(root, f, policy, v_ex, v_prose, delivery_scripts)
        if err:
            r.update(status="UNSUPPORTED", reasons=[err])
        elif v != cand["value"]:
            tag = "TRANSFORMATION_MISMATCH" if f.attrs.get("id") == cand.get("id") else "DUPLICATE_VALUE_CONFLICT"
            reasons.append(f"{tag} {f.attrs.get('id')}: inline {v:f} vs candidate {cand['value']:f}")
        recs.append(r)
    # R2-4: each occurrence's declaration is kept as given ("ABSENT" if missing); validity is QD-4's (IS-13Cb)
    decs = sorted((str(r["id"]), r["decimals"]) for r in recs)
    notes = ["DIFFERING_PRECISION_DECLARATIONS " + str(decs)] if len({d for _, d in decs}) > 1 else []
    notes += [f"PRECISION_ABSENT {i} (a QD-4 matter; no effect on scale)" for i, d in decs if d == "ABSENT"]
    notes += [f"{r['id']}: EXCLUDED_BY_MARKUP {r['excluded_by_markup']} (excluded source text; neither supports nor "
              "contradicts)" for r in recs if r.get("excluded_by_markup")]
    shown = [r for r in recs if r["status"] != "EXCLUDED_BY_MARKUP"]
    if any(x.startswith(("BINDING", "TRANSFORMATION", "DUPLICATE")) for x in reasons):  # includes DUPLICATE_*_ID
        result = "UNKNOWN"
    elif any(r["status"] == "CONTRADICTED" for r in shown):
        result = "CONTRADICTED"
    elif not shown:
        result, reasons = "UNKNOWN", reasons + ["NO_ELIGIBLE_OCCURRENCE"]
    elif all(r["status"] == "CONSISTENT" for r in shown):
        result = "VERIFIED"
    else:
        result = "UNKNOWN"
    for r in recs:
        if r["status"] not in ("CONSISTENT",):
            reasons += [f"{r['id']}: {r['status']} {r.get('reasons', [])}"]
    return {"result": result, "reasons": reasons, "notes": notes, "occurrences": recs}


IS13CD = {"VERIFIED": "PASS", "CONTRADICTED": "FAIL", "UNKNOWN": "UNKNOWN"}   # FAIL mapping: owner decision SD-6


def is13cd(candidate_results, contradiction_maps_to="FAIL"):
    """IS-13Cd over every bound candidate in K(E, T): PASS only if every one is VERIFIED."""
    rs = [r["result"] for r in candidate_results]
    if not rs:
        return "UNKNOWN"
    if "CONTRADICTED" in rs:
        return contradiction_maps_to
    return "PASS" if all(x == "VERIFIED" for x in rs) else "UNKNOWN"


# ----------------------------------------------------------------------------------------------
# Part S: synthetic counterexamples (expected outcomes are PROPOSED).
ENT = ("http://www.sec.gov/CIK", "0000000001")
HDR = ("<ix:header><ix:resources>"
       "<xbrli:context id='cE'><xbrli:entity><xbrli:identifier scheme='http://www.sec.gov/CIK'>0000000001"
       "</xbrli:identifier></xbrli:entity><xbrli:period><xbrli:instant>2025-12-31</xbrli:instant></xbrli:period>"
       "</xbrli:context>"
       "<xbrli:context id='cD'><xbrli:entity><xbrli:identifier scheme='http://www.sec.gov/CIK'>0000000001"
       "</xbrli:identifier><xbrli:segment><xbrldi:explicitMember dimension='a'>m</xbrldi:explicitMember>"
       "</xbrli:segment></xbrli:entity><xbrli:period><xbrli:instant>2025-12-31</xbrli:instant></xbrli:period>"
       "</xbrli:context>"
       "<xbrli:unit id='shares'><xbrli:measure>xbrli:shares</xbrli:measure></xbrli:unit>"
       "</ix:resources></ix:header>")


def fact(content, scale=None, fid="f1", ctx="cE", fmt="ixt:num-dot-decimal", dec="-5", sign=None):
    a = f" scale='{scale}'" if scale is not None else ""
    f = f" format='{fmt}'" if fmt else ""
    d = f" decimals='{dec}'" if dec is not None else ""      # dec=None omits the attribute
    g = f" sign='{sign}'" if sign else ""
    return (f"<ix:nonFraction name='us-gaap:CommonStockSharesOutstanding' contextRef='{ctx}' unitRef='shares'"
            f"{d}{a}{f}{g} id='{fid}'>{content}</ix:nonFraction>")


NSDECL = ("xmlns='http://www.w3.org/1999/xhtml' xmlns:ix='http://www.xbrl.org/2013/inlineXBRL' "
          "xmlns:ixt='http://www.xbrl.org/inlineXBRL/transformation/2020-02-12' "
          "xmlns:ixt-sec='http://www.sec.gov/inlineXBRL/transformation/2015-08-31' "
          "xmlns:xbrli='http://www.xbrl.org/2003/instance' xmlns:xbrldi='http://xbrl.org/2006/xbrldi' "
          "xmlns:us-gaap='http://fasb.org/us-gaap/2025'")          # the bindings the three local filings use


def doc(body, ns=NSDECL):
    return f"<html {ns}><body>{HDR}{body}</body></html>"


def table(heading, cell, stub="Common shares outstanding"):
    head = f"<tr><td>{heading}</td><td>2025</td></tr>" if heading else "<tr><td></td><td>2025</td></tr>"
    return f"<table>{head}<tr><td>{stub}</td><td>{cell}</td></tr></table>"


USGAAP_2025 = "http://fasb.org/us-gaap/2025"


def cand(value, fid="f1"):
    return {"concept": "us-gaap:CommonStockSharesOutstanding",
            "concept_qn": (USGAAP_2025, "CommonStockSharesOutstanding"), "entity": ENT, "period": ("2025-12-31",),
            "unit": (XBRLI_NS, "shares"), "value": Decimal(value), "id": fid}


S = [  # (name, document, candidate, kwargs, proposed result)
    ("S1 data cell; '(In millions, except per share data)'; scale 6",
     doc(table("(In millions, except per share data)", fact("1,234.5", 6))), cand("1234500000"), {}, "VERIFIED"),
    ("S2 same heading; tag carries the displayed number unscaled (scale absent)",
     doc(table("(In millions, except per share data)", fact("1,234.5"))), cand("1234.5"), {}, "CONTRADICTED"),
    ("S3 '(Amounts in millions)': the noun 'amounts' is not resolved",
     doc(table("(Amounts in millions)", fact("1,234.5", 6))), cand("1234500000"), {}, "UNKNOWN"),
    ("S4 '(Dollars in millions)' only: no declaration covers share counts",
     doc(table("(Dollars in millions)", fact("1,234.5", 6))), cand("1234500000"), {}, "UNKNOWN"),
    ("S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)",
     doc(table("(Dollars in millions, except share data)", fact("1,234,500,000", 0))), cand("1234500000"), {},
     "VERIFIED"),
    ("S5b the same with V-EX not approved",
     doc(table("(Dollars in millions, except share data)", fact("1,234,500,000", 0))), cand("1234500000"),
     {"v_ex": False}, "UNKNOWN"),
    ("S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0",
     doc(table("(In millions)", fact("1,234,500", 3), "Shares outstanding (in thousands)")), cand("1234500000"), {},
     "UNKNOWN"),
    ("S6b the same under P1 (row governs)",
     doc(table("(In millions)", fact("1,234,500", 3), "Shares outstanding (in thousands)")), cand("1234500000"),
     {"policy": "P1"}, "VERIFIED"),
    ("S7 stub text '1,234.5 million shares' under 'In millions'; scale 6",
     doc(table("In millions, except per share data", "",
               "Common stock; issued " + fact("1,234.5", 6) + " million shares")), cand("1234500000"), {}, "VERIFIED"),
    ("S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0",
     doc(table("In millions", "", "Issued " + fact("1.2345", 9) + " billion shares")), cand("1234500000"), {},
     "UNKNOWN"),
    ("S7c the same under P1 (in-text word governs)",
     doc(table("In millions", "", "Issued " + fact("1.2345", 9) + " billion shares")), cand("1234500000"),
     {"policy": "P1"}, "VERIFIED"),
    ("S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)",
     doc("<p>There were " + fact("1,234,500,000", 0) + " shares outstanding.</p>"), cand("1234500000"), {},
     "VERIFIED"),
    ("S8b prose, no scale word, but scale 6",
     doc("<p>There were " + fact("1,234.5", 6) + " shares outstanding.</p>"), cand("1234500000"), {},
     "CONTRADICTED"),
    ("S8c prose with V-PROSE not approved",
     doc("<p>There were " + fact("1,234,500,000", 0) + " shares outstanding.</p>"), cand("1234500000"),
     {"v_prose": False}, "UNKNOWN"),
    ("S9 the only occurrence is hidden (ix:hidden)",
     doc("<ix:hidden>" + fact("1234500000", 0, fmt=None) + "</ix:hidden>"), cand("1234500000"), {}, "UNKNOWN"),
    ("S10 two occurrences: one consistent, one contradicted",
     doc(table("(In millions)", fact("1,234.5", 6)) + table("(In millions)", fact("1,234.5", fid="f2"))),
     cand("1234500000"), {}, "UNKNOWN"),   # values differ (1234.5 vs 1234500000): duplicate conflict
    ("S10b two occurrences, equal values: one consistent, one contradicted",
     doc(table("(In millions)", fact("1,234.5", 6)) + table("(In thousands)", fact("1,234.5", 6, fid="f2"))),
     cand("1234500000"), {}, "CONTRADICTED"),
    ("S11 two occurrences: one consistent, one under an ambiguous heading",
     doc(table("(In millions)", fact("1,234.5", 6)) + table("(Amounts in millions)", fact("1,234.5", 6, fid="f2"))),
     cand("1234500000"), {}, "UNKNOWN"),
    ("S12 unsupported transformation format",
     doc(table("(In millions)", fact("one thousand", 6, fmt="ixt-sec:numwordsen"))), cand("1000000000"), {},
     "UNKNOWN"),
    ("S13 candidate value differs from the inline transformation",
     doc(table("(In millions)", fact("1,234.5", 6))), cand("1234.5"), {}, "UNKNOWN"),
    ("S14 the candidate's id is bound to a dimensional inline context",
     doc(table("(In millions)", fact("1,234.5", 6, ctx="cD"))), cand("1234500000"), {}, "UNKNOWN"),
    ("S15 unrecognized heading '(000s omitted)'",
     doc(table("(000s omitted)", fact("1,234,500", 3))), cand("1234500000"), {}, "UNKNOWN"),
    ("S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0",
     doc("<div>Balance sheet (Dollars in millions except share amounts)</div>"
         + table("", "", "Common stock, issued " + fact("1,234,500,000", 0) + " shares")), cand("1234500000"), {},
     "VERIFIED"),
    ("S17 a heading before a page break does not reach the next page's table",
     doc("<div>(In millions)</div><div style='page-break-after:always'></div>" + table("", fact("1,234.5", 6))),
     cand("1234500000"), {}, "UNKNOWN"),
    ("S18 precision differs across consistent occurrences; decimals never decides",
     doc(table("(In millions)", fact("1,234.5", 6, dec="-5")) + table("(In millions)", fact("1,234.5", 6, fid="f2",
                                                                                           dec="INF"))),
     cand("1234500000"), {}, "VERIFIED"),
    ("S19 qualified noun '(Shares of treasury stock in thousands)'",
     doc(table("(Shares of treasury stock in thousands)", fact("1,234,500", 3))), cand("1234500000"), {}, "UNKNOWN"),
    ("S20 two table headings, one agreeing with the tag: never picked",
     doc("<table><tr><td>(In millions)</td><td>(Shares in thousands)</td></tr><tr><td>Shares</td><td>"
         + fact("1,234,500", 3) + "</td></tr></table>"), cand("1234500000"), {"policy": "P1"}, "UNKNOWN"),
]


BIG = "12345678901234567890123456789"   # 29 digits: beyond the default 28-digit context
S += [  # Revision 2 cases (expected outcomes are PROPOSED)
    ("S22 29-digit coefficient, scale 6, exact candidate",
     doc(table("(In millions)", fact(BIG, 6, fmt=None))), cand(BIG + "000000"), {}, "VERIFIED"),
    ("S22b the same, candidate equal only after rounding to 28 digits",
     doc(table("(In millions)", fact(BIG, 6, fmt=None))), cand("12345678901234567890123456790000000"), {}, "UNKNOWN"),
    ("S23 negative scale -2, exact candidate (no vocabulary declares -2)",
     doc(table("(In millions)", fact(BIG, -2, fmt=None))), cand("123456789012345678901234567.89"), {}, "CONTRADICTED"),
    ("S23b negative scale -2, rounded candidate",
     doc(table("(In millions)", fact(BIG, -2, fmt=None))), cand("123456789012345678901234567.9"), {}, "UNKNOWN"),
    ("S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's)",
     doc(table("(In millions)", fact(BIG, 6, fmt=None, sign="-"))), cand("-" + BIG + "000000"), {}, "VERIFIED"),
    ("S24b sign='-', candidate without the sign",
     doc(table("(In millions)", fact(BIG, 6, fmt=None, sign="-"))), cand(BIG + "000000"), {}, "UNKNOWN"),
    ("S25 'dollars in millions except shares in thousands and shares in millions'; scale 6",
     doc(table("(Dollars in millions except shares in thousands and shares in millions)", fact("100", 6))),
     cand("100000000"), {}, "UNKNOWN"),
    ("S25b the assignments reversed; scale 6",
     doc(table("(Dollars in millions except shares in millions and shares in thousands)", fact("100", 6))),
     cand("100000000"), {}, "UNKNOWN"),
    ("S25c the conflicting phrase under P1 (one phrase: still ambiguous)",
     doc(table("(Dollars in millions except shares in thousands and shares in millions)", fact("100", 6))),
     cand("100000000"), {"policy": "P1"}, "UNKNOWN"),
    ("S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3",
     doc(table("(Dollars in millions except shares in thousands and shares in thousands)", fact("100", 3))),
     cand("100000"), {}, "VERIFIED"),
    ("S25e the identical repeated assignment; scale 6",
     doc(table("(Dollars in millions except shares in thousands and shares in thousands)", fact("100", 6))),
     cand("100000000"), {}, "CONTRADICTED"),
    ("S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0",
     doc("<p>Shares outstanding (in millions): " + fact("100", 0) + " shares</p>"), cand("100"), {}, "CONTRADICTED"),
    ("S26b the same paragraph; scale 6",
     doc("<p>Shares outstanding (in millions): " + fact("100", 6) + " shares</p>"), cand("100000000"), {}, "VERIFIED"),
    ("S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0",
     doc("<p>Shares outstanding, in millions: " + fact("100", 0) + "</p>"), cand("100"), {}, "UNKNOWN"),
    ("S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0",
     doc("<p>We paid $5 million. There were " + fact("1,234,500,000", 0) + " shares.</p>"), cand("1234500000"), {},
     "VERIFIED"),
    ("S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6",
     doc(table("", "", "Shares, in millions, issued " + fact("1,234.5", 6))), cand("1234500000"), {}, "UNKNOWN"),
    ("S27 scale='bad': recorded, no crash",
     doc(table("(In millions)", fact("100", "bad"))), cand("100000000"), {}, "UNKNOWN"),
    ("S28 equal occurrences: decimals INF and decimals absent",
     doc(table("(In millions)", fact("100", 6, dec="INF")) + table("(In millions)", fact("100", 6, fid="f2", dec=None))),
     cand("100000000"), {}, "VERIFIED"),
    ("S28b a single occurrence without decimals (QD-4 governs; scale unaffected)",
     doc(table("(In millions)", fact("100", 6, dec=None))), cand("100000000"), {}, "VERIFIED"),
]


def styled(style, content="100", scale=6, fid="f1"):
    """A fact carrying `style` on itself."""
    return fact(content, scale, fid=fid).replace("<ix:nonFraction ", f"<ix:nonFraction style='{style}' ", 1)


def attr(extra, content="100", scale=6, fmt="ixt:num-dot-decimal", fid="f1"):
    return fact(content, scale, fid=fid, fmt=fmt).replace("<ix:nonFraction ", f"<ix:nonFraction {extra} ", 1)


S += [  # Revision 3 cases (expected outcomes are PROPOSED)
    # R3-1 visibility: the fact itself counts, not only its ancestors
    ("S30 display:none on the fact itself (only occurrence)",
     doc(table("In millions", styled("display:none"))), cand("100000000"), {}, "UNKNOWN"),
    ("S30b display:none on the enclosing span (only occurrence)",
     doc(table("In millions", "<span style='display:none'>" + fact("100", 6) + "</span>")), cand("100000000"), {},
     "UNKNOWN"),
    ("S30c visibility:hidden on the fact itself",
     doc(table("In millions", styled("visibility: hidden"))), cand("100000000"), {}, "UNKNOWN"),
    ("S30d the HTML hidden attribute on the fact's cell",
     doc("<table><tr><td>In millions</td></tr><tr><td>Shares</td><td hidden='hidden'>" + fact("100", 6) + "</td></tr></table>"),
     cand("100000000"), {}, "UNKNOWN"),
    ("S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence",
     doc(table("In millions", fact("100", 6)) + table("(In thousands)", styled("display:none", fid="f2"))),
     cand("100000000"), {}, "VERIFIED"),
    ("S30f visible consistent + hidden-on-fact with another value: still transformation-checked",
     doc(table("In millions", fact("100", 6)) + table("In millions", styled("display:none", "101", fid="f2"))),
     cand("100000000"), {}, "UNKNOWN"),
    ("S30g visible ambiguous + hidden consistent: hidden cannot rescue",
     doc(table("(Amounts in millions)", fact("100", 6)) + table("In millions", styled("display:none", fid="f2"))),
     cand("100000000"), {}, "UNKNOWN"),
    ("S30h a stylesheet plus a class on the fact's cell: visibility undetermined",
     doc("<style>.x{display:none}</style><table><tr><td>In millions</td></tr><tr><td>Shares</td>"
         "<td class='x'>" + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "UNKNOWN"),
    # R3-2 sign
    ("S31 sign='bogus' on a positive fact", doc(table("In millions", attr("sign='bogus'"))), cand("100000000"), {},
     "UNKNOWN"),
    ("S31b sign='' (empty)", doc(table("In millions", attr("sign=''"))), cand("100000000"), {}, "UNKNOWN"),
    ("S31c sign='-' with the exact negative candidate (negativity is IS-13Cb's)",
     doc(table("In millions", attr("sign='-'"))), cand("-100000000"), {}, "VERIFIED"),
    # R3-2 format identity: namespace plus local name
    ("S32 'ixt' bound to an unrelated namespace",
     doc(table("In millions", fact("100", 6)), NSDECL.replace(TR_2020, "http://example.com/not-a-registry")),
     cand("100000000"), {}, "UNKNOWN"),
    ("S32b the 'ixt' prefix unbound",
     doc(table("In millions", fact("100", 6)), NSDECL.replace("xmlns:ixt='" + TR_2020 + "' ", "")),
     cand("100000000"), {}, "UNKNOWN"),
    ("S32c another prefix spelling bound to the supported namespace",
     doc(table("In millions", fact("100", 6, fmt="tr:num-dot-decimal")), NSDECL + f" xmlns:tr='{TR_2020}'"),
     cand("100000000"), {}, "VERIFIED"),
    ("S32d format without a prefix", doc(table("In millions", fact("100", 6, fmt="num-dot-decimal"))),
     cand("100000000"), {}, "UNKNOWN"),
    ("S32e 'ixt:numdotdecimal' (supported by name in Revisions 1-2; not in the local bindings)",
     doc(table("In millions", fact("100", 6, fmt="ixt:numdotdecimal"))), cand("100000000"), {}, "UNKNOWN"),
    ("S32f 'ixt:fixed-zero' (supported in Revisions 1-2; its content rules are not established)",
     doc(table("In millions", fact("-", 6, fmt="ixt:fixed-zero"))), cand("0"), {}, "UNKNOWN"),
    ("S32g the 'ix' prefix bound to an unrelated namespace: not an Inline XBRL fact",
     doc(table("In millions", fact("100", 6)), NSDECL.replace(IX, "http://example.com/other")),
     cand("100000000"), {}, "UNKNOWN"),
    ("S32h the concept prefix bound to another taxonomy namespace",
     doc(table("In millions", fact("100", 6)), NSDECL.replace(USGAAP_2025, "http://fasb.org/us-gaap/2024")),
     cand("100000000"), {}, "UNKNOWN"),
    # R3-2 lexical subset, refused before any separator is removed
    ("S33 '1,2,3' (not comma groups of three)", doc(table("(Dollars in millions, except share data)",
                                                        fact("1,2,3", 0))), cand("123"), {}, "UNKNOWN"),
    ("S33b '12,34'", doc(table("In millions", fact("12,34", 6))), cand("1234000000"), {}, "UNKNOWN"),
    ("S33c '1 234' (space separator)", doc(table("In thousands", fact("1 234", 3))), cand("1234000"), {}, "UNKNOWN"),
    ("S33d '1,234.' (trailing point)", doc(table("In thousands", fact("1,234.", 3))), cand("1234000"), {}, "UNKNOWN"),
    ("S33e non-ASCII digits", doc(table("In thousands", fact("\u0661\u0662\u0663", 3))), cand("123000"), {},
     "UNKNOWN"),
    ("S33f '1,234,567.5' and '1234567.5' are both in the subset",
     doc(table("In thousands", fact("1,234,567.5", 3)) + table("In thousands", fact("1234567.5", 3, fid="f2"))),
     cand("1234567500"), {}, "VERIFIED"),
    ("S33g no format attribute with grouped digits '1,234'", doc(table("In thousands", fact("1,234", 3, fmt=None))),
     cand("1234000"), {}, "UNKNOWN"),
    ("S34 a malformed format value ('ixt:')", doc(table("In millions", fact("100", 6, fmt="ixt:"))),
     cand("100000000"), {}, "UNKNOWN"),
]


S += [  # Revision 4 cases: the presentation-evidence contract (expected outcomes are PROPOSED)
    ("S35 control: a visible heading cell 'In millions'; scale 6",
     doc("<table><tr><td>In millions</td><td>2025</td></tr><tr><td>Shares</td><td>" + fact("100", 6)
         + "</td></tr></table>"), cand("100000000"), {}, "VERIFIED"),
    ("S35b the heading cell hidden (display:none on the cell): no visible declaration",
     doc("<table><tr><td style='display:none'>In millions</td><td>2025</td></tr><tr><td>Shares</td><td>"
         + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "UNKNOWN"),
    ("S35c the heading in a hidden caption block",
     doc("<div style='display:none'>(In millions)</div><table><tr><td></td><td>2025</td></tr><tr><td>Shares</td><td>"
         + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "UNKNOWN"),
    ("S35d the heading in a hidden span inside a visible cell",
     doc("<table><tr><td><span style='display:none'>In millions</span></td><td>2025</td></tr><tr><td>Shares</td><td>"
         + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "UNKNOWN"),
    ("S36 visible 'In millions' + hidden '(In thousands)': the hidden one cannot contradict",
     doc("<table><tr><td>In millions</td><td style='display:none'>(In thousands)</td></tr><tr><td>Shares</td><td>"
         + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "VERIFIED"),
    ("S36b visible '(In thousands)' + hidden 'In millions': the hidden one cannot support",
     doc("<table><tr><td>(In thousands)</td><td style='display:none'>In millions</td></tr><tr><td>Shares</td><td>"
         + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "CONTRADICTED"),
    ("S36c prose with a hidden '(in millions)'; scale 0: the reader sees a bare numeral (V-PROSE)",
     doc("<p>Shares outstanding <span style='display:none'>(in millions)</span>: " + fact("100", 0) + "</p>"),
     cand("100"), {}, "VERIFIED"),
    ("S36d the same with the span's visibility undetermined: no fall-through to V-PROSE",
     doc("<p>Shares outstanding <span style='opacity:0'>(in millions)</span>: " + fact("100", 0) + "</p>"),
     cand("100"), {}, "UNKNOWN"),
    ("S36e a hidden scale word after the numeral is not an IN word; the visible heading decides",
     doc(table("In millions", "", "Issued " + fact("1,234.5", 6) + "<span style='display:none'> billion</span>"
               " shares")), cand("1234500000"), {}, "VERIFIED"),
    ("S37 numeral '1<hidden>00</hidden>', candidate 100000000 (transformation text)",
     doc(table("In millions", fact("1<span style='display:none'>00</span>", 6))), cand("100000000"), {}, "UNKNOWN"),
    ("S37b the same, candidate 1000000 (the visible remainder): never stripped",
     doc(table("In millions", fact("1<span style='display:none'>00</span>", 6))), cand("1000000"), {}, "UNKNOWN"),
    ("S37c control: '1<span>00</span>' with every fragment visible",
     doc(table("In millions", fact("1<span>00</span>", 6))), cand("100000000"), {}, "VERIFIED"),
    ("S37d a numeral fragment with undetermined visibility",
     doc(table("In millions", fact("1<span style='font-size:0'>00</span>", 6))), cand("100000000"), {}, "UNKNOWN"),
    ("S38 stylesheet rule '#f1{display:none}' and no class attribute",
     doc("<style>#f1{display:none}</style>" + table("In millions", fact("100", 6))), cand("100000000"), {}, "UNKNOWN"),
    ("S38b any stylesheet, even one with no matching rule",
     doc("<style>p{color:#000}</style>" + table("In millions", fact("100", 6))), cand("100000000"), {}, "UNKNOWN"),
    ("S38c a script element", doc(table("In millions", fact("100", 6)) + "<script src='/x.js'></script>"),
     cand("100000000"), {}, "UNKNOWN"),
    ("S38d the same script excluded under the unapproved option A-SCRIPT (mechanism only)",
     doc(table("In millions", fact("100", 6)) + "<script src='/x.js'></script>"), cand("100000000"),
     {"delivery_scripts": frozenset({"/x.js"})}, "VERIFIED"),
    ("S38e an event-handler attribute", doc(table("In millions", fact("100", 6)).replace("<table>", "<table onclick='f()'>")),
     cand("100000000"), {}, "UNKNOWN"),
    ("S39 supported inline styling on the chain (font, colour, padding, border)",
     doc("<div style='font-family:Arial;font-size:9pt;color:#000000;padding:2px 1pt'>" + table("In millions",
         fact("100", 6)).replace("<td>", "<td style='border-top:1pt solid #000;text-align:right'>") + "</div>"),
     cand("100000000"), {}, "VERIFIED"),
    ("S39b position:absolute on an ancestor", doc("<div style='position:absolute;left:-9999px'>"
         + table("In millions", fact("100", 6)) + "</div>"), cand("100000000"), {}, "UNKNOWN"),
    ("S39c opacity on an ancestor", doc("<div style='opacity:0'>" + table("In millions", fact("100", 6)) + "</div>"),
     cand("100000000"), {}, "UNKNOWN"),
    ("S39d a negative text-indent on the fact's own stub cell (TABLE_TEXT)",
     doc(table("In millions", "", "Issued " + fact("1,234.5", 6) + " million shares").replace(
         "<td>Issued", "<td style='text-indent:-18pt'>Issued")), cand("1234500000"), {}, "UNKNOWN"),
    ("S39e text colour equal to the background colour",
     doc("<div style='background-color:#ffffff'>" + table("In millions", fact("100", 6)).replace(
         "<td><ix", "<td style='color:#ffffff'><ix") + "</div>"), cand("100000000"), {}, "UNKNOWN"),
    ("S40 an unparseable inline style on the fact", doc(table("In millions", styled("display"))), cand("100000000"),
     {}, "UNKNOWN"),
]


def opq_heading(heading, style, cell):
    return doc(f"<table><tr><td style='{style}'>{heading}</td><td>2025</td></tr><tr><td>{cell}</td><td></td></tr>"
               "</table>")


ISSUED = "Issued " + fact("100", 6) + " million shares"
S += [  # Revision 5 cases (expected outcomes are PROPOSED)
    ("S41 owner's case: heading 'In thousands' with opacity:0; visible IN 'million'; P0",
     opq_heading("In thousands", "opacity:0", ISSUED), cand("100000000"), {}, "UNKNOWN"),
    ("S41b the same under P1: undetermined evidence blocks before precedence",
     opq_heading("In thousands", "opacity:0", ISSUED), cand("100000000"), {"policy": "P1"}, "UNKNOWN"),
    ("S41c reversed: visible heading 'In millions', IN word with opacity:0; P0",
     opq_heading("In millions", "", "Issued " + fact("100", 6) + "<span style='opacity:0'> thousand</span> shares"),
     cand("100000000"), {}, "UNKNOWN"),
    ("S41d the reversed case under P1",
     opq_heading("In millions", "", "Issued " + fact("100", 6) + "<span style='opacity:0'> thousand</span> shares"),
     cand("100000000"), {"policy": "P1"}, "UNKNOWN"),
    ("S41e undetermined ROW cell '(in thousands)', visible IN 'million'; P1",
     doc("<table><tr><td>2025</td></tr><tr><td>" + ISSUED + "</td><td style='opacity:0'>(in thousands)</td></tr>"
         "</table>"), cand("100000000"), {"policy": "P1"}, "UNKNOWN"),
    ("S42 control: visible heading 'In thousands' + visible IN 'million'; P0 (conflict)",
     opq_heading("In thousands", "", ISSUED), cand("100000000"), {}, "UNKNOWN"),
    ("S42b the visible control under P1 (IN governs among eligible evidence)",
     opq_heading("In thousands", "", ISSUED), cand("100000000"), {"policy": "P1"}, "VERIFIED"),
    ("S42c control: known-hidden heading (display:none) + visible IN 'million'; P0",
     opq_heading("In thousands", "display:none", ISSUED), cand("100000000"), {}, "VERIFIED"),
    ("S42d the known-hidden control under P1",
     opq_heading("In thousands", "display:none", ISSUED), cand("100000000"), {"policy": "P1"}, "VERIFIED"),
]


# ----------------------------------------------------------------------------------------------
# Revision 6. Inherited expectations that R6 changes, each with its reason (also listed in the RFC, §15).
R6_CHANGED = {
    "S37c control: '1<span>00</span>' with every fragment visible":
        ("UNKNOWN", "an element child other than ix:nonFraction is non-conformant (S1 §10.1.1)"),
    "S30h a stylesheet plus a class on the fact's cell: visibility undetermined": None,
}
S = [(n, h, c, kw, (R6_CHANGED[n][0] if R6_CHANGED.get(n) else e)) for n, h, c, kw, e in S]
X = "http://www.xbrl.org/2013/inlineXBRL"


def nested(outer_scale, inner_scale, outer_fmt="ixt:num-dot-decimal", inner_fmt="ixt:num-dot-decimal",
           inner_unit="shares", content="1,660.6"):
    of = f" format='{outer_fmt}'" if outer_fmt else ""
    inf = f" format='{inner_fmt}'" if inner_fmt else ""
    return (f"<ix:nonFraction name='us-gaap:CommonStockSharesOutstanding' contextRef='cD' unitRef='shares'"
            f" decimals='-5' scale='{outer_scale}'{of} id='f0'>"
            f"<ix:nonFraction name='us-gaap:CommonStockSharesOutstanding' contextRef='cE' unitRef='{inner_unit}'"
            f" decimals='-5' scale='{inner_scale}'{inf} id='f1'>{content}</ix:nonFraction></ix:nonFraction>")


S += [  # Revision 6 cases (expected outcomes are PROPOSED; synthetic only)
    # R6-2 content structure and nested facts
    ("S43 element child inside ix:nonFraction ('1<span>00</span>', all eligible): non-conformant",
     doc(table("In millions", fact("1<span>00</span>", 6))), cand("100000000"), {}, "UNKNOWN"),
    ("S43b conforming nested facts (same format, scale and unit; outer in another context)",
     doc(table("In millions", "", "Issued " + nested(6, 6) + " million shares")), cand("1660600000"), {}, "VERIFIED"),
    ("S43c nested facts with different scales (6 around 3)",
     doc(table("In millions", "", "Issued " + nested(6, 3) + " million shares")), cand("1660600"), {}, "UNKNOWN"),
    ("S43d nested facts with different formats (absent around num-dot-decimal)",
     doc(table("In millions", "", "Issued " + nested(6, 6, outer_fmt=None) + " million shares")),
     cand("1660600000"), {}, "UNKNOWN"),
    ("S43e text beside a nested fact (two children): non-conformant",
     doc(table("In millions", nested(6, 6).replace("><ix:nonFraction name", ">x<ix:nonFraction name", 1))),
     cand("1660600000"), {}, "UNKNOWN"),
    ("S43f an xsi:nil fact is unsupported",
     doc(table("In millions", fact("100", 6).replace("<ix:nonFraction ", "<ix:nonFraction xsi:nil='true' "
         "xmlns:xsi='http://www.w3.org/2001/XMLSchema-instance' ", 1))), cand("100000000"), {}, "UNKNOWN"),
    # R6-3 white space versus separators; specification validity versus the proposed subset
    ("S44 no format, an em space before '100' (not XML white space)",
     doc(table("In millions", fact("\u2003100", 6, fmt=None))), cand("100000000"), {}, "UNKNOWN"),
    ("S44b num-dot-decimal with XML white space around '1,234.5' (collapsed per TR4's type)",
     doc(table("In millions", fact("\n 1,234.5 \t", 6))), cand("1234500000"), {}, "VERIFIED"),
    ("S44c '1\u00a0234.5' (no-break space separator): TR4-valid, outside the proposed subset",
     doc(table("In thousands", fact("1\u00a0234.5", 3))), cand("1234500"), {}, "UNKNOWN"),
    ("S44d the same under lexical_policy TR4_FULL (an unapproved option)",
     doc(table("In thousands", fact("1\u00a0234.5", 3))), cand("1234500"), {"lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}, "VERIFIED"),
    ("S44e '1,2,3': TR4-valid, refused only by the proposed subset",
     doc(table("(Dollars in millions, except share data)", fact("1,2,3", 0))), cand("123"), {}, "UNKNOWN"),
    ("S44f '1,2,3' under TR4_FULL (an unapproved option)",
     doc(table("(Dollars in millions, except share data)", fact("1,2,3", 0))), cand("123"),
     {"lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}, "VERIFIED"),
    ("S44g '1.2.3': invalid TR4 input under both policies",
     doc(table("In millions", fact("1.2.3", 6))), cand("123000000"), {"lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}, "UNKNOWN"),
    ("S44h ',' alone: matches the pattern but yields no decimal",
     doc(table("In millions", fact(",", 6))), cand("0"), {"lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}, "UNKNOWN"),
    ("S44i scale '+6': a valid xs:integer, outside the proposed subset",
     doc(table("In millions", fact("100", "+6"))), cand("100000000"), {}, "UNKNOWN"),
    ("S44j scale '+6' under TR4_FULL (an unapproved option)",
     doc(table("In millions", fact("100", "+6"))), cand("100000000"), {"lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}, "VERIFIED"),
    # R6-1 case-sensitive names
    ("S45 prefixes 'ix' (unrelated) and 'IX' (Inline XBRL): IX:nonFraction binds by namespace, case-sensitively",
     doc(table("In millions", fact("100", 6).replace("<ix:nonFraction ", "<IX:nonFraction ").replace(
         "</ix:nonFraction>", "</IX:nonFraction>")), NSDECL.replace("xmlns:ix='" + X + "'",
         "xmlns:ix='http://example.com/other' xmlns:IX='" + X + "'").replace(
         "<ix:header", "<IX:header")).replace("<ix:header><ix:resources>", "<IX:header><IX:resources>").replace(
         "</ix:resources></ix:header>", "</IX:resources></IX:header>"), cand("100000000"), {}, "VERIFIED"),
    ("S45b attribute 'CONTEXTREF' is not 'contextRef' (XML names are case-sensitive)",
     doc(table("In millions", fact("100", 6).replace("contextRef=", "CONTEXTREF="))), cand("100000000"), {}, "UNKNOWN"),
    # R6-4 hiding constructs handled conservatively
    ("S46 visibility:hidden container with a visibility:visible '(In thousands)' inside, plus 'In millions'",
     doc("<table><tr><td>In millions</td><td style='visibility:hidden'><span style='visibility:visible'>"
         "(In thousands)</span></td></tr><tr><td>Shares</td><td>" + fact("100", 6) + "</td></tr></table>"),
     cand("100000000"), {}, "UNKNOWN"),
    ("S46b the same container without the override: '(In thousands)' is excluded source text",
     doc("<table><tr><td>In millions</td><td style='visibility:hidden'><span>(In thousands)</span></td></tr>"
         "<tr><td>Shares</td><td>" + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "VERIFIED"),
    ("S46c hidden attribute plus inline display:block on '(In thousands)'",
     doc("<table><tr><td>In millions</td><td hidden='hidden' style='display:block'>(In thousands)</td></tr>"
         "<tr><td>Shares</td><td>" + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "UNKNOWN"),
    ("S46d hidden attribute alone on '(In thousands)': exclusion not established",
     doc("<table><tr><td>In millions</td><td hidden='hidden'>(In thousands)</td></tr>"
         "<tr><td>Shares</td><td>" + fact("100", 6) + "</td></tr></table>"), cand("100000000"), {}, "UNKNOWN"),
    ("S46e a fact styled 'display:none !important; display:block'",
     doc(table("In millions", styled("display:none !important; display:block"))), cand("100000000"), {}, "UNKNOWN"),
    ("S46f an xml-stylesheet processing instruction",
     "<?xml-stylesheet type='text/css' href='x.css'?>" + doc(table("In millions", fact("100", 6))),
     cand("100000000"), {}, "UNKNOWN"),
    # R6-1 well-formedness
    ("S47 a document that is not well-formed XML", doc(table("In millions", fact("100", 6))).replace("</table>", "", 1),
     cand("100000000"), {}, "UNKNOWN"),
]


# ----------------------------------------------------------------------------------------------
CTX_E = ("<xbrli:context id='{id}'><xbrli:entity><xbrli:identifier scheme='http://www.sec.gov/CIK'>0000000001"
         "</xbrli:identifier></xbrli:entity><xbrli:period><xbrli:instant>{d}</xbrli:instant></xbrli:period>"
         "</xbrli:context>")
UNIT = "<xbrli:unit id='{id}'><xbrli:measure>xbrli:{m}</xbrli:measure></xbrli:unit>"


def with_header(contexts, units, body):
    """A document whose ix:resources hold exactly the given contexts and units (plus the dimensional cD)."""
    d = doc(body)
    i = d.index("<xbrli:context id='cE'>")
    j = d.index("</xbrli:context>", i) + len("</xbrli:context>")
    d = d[:i] + "".join(contexts) + d[j:]
    k = d.index("<xbrli:unit id='shares'>")
    m = d.index("</xbrli:unit>", k) + len("</xbrli:unit>")
    return d[:k] + "".join(units) + d[m:]


C25, C24 = CTX_E.format(id="cE", d="2025-12-31"), CTX_E.format(id="cE", d="2024-12-31")
U_SH, U_PU = UNIT.format(id="shares", m="shares"), UNIT.format(id="shares", m="pure")
BODY = table("In millions", fact("100", 6))
TWO = (table("In millions", fact("100", 6)) + table("In millions", fact("100", 6, fid="f2", ctx="cE2")))
NUMDOT = {"lexical_policy": "TR4_NUM_DOT_DECIMAL"}
S += [  # Revision 7 cases (expected outcomes are PROPOSED; synthetic only)
    # R7-1 duplicate identifiers
    ("S48 two contexts 'cE' (2024 first, the matching 2025 last)", with_header([C24, C25], [U_SH], BODY),
     cand("100000000"), {}, "UNKNOWN"),
    ("S48b the same, reversed (the matching 2025 first)", with_header([C25, C24], [U_SH], BODY), cand("100000000"), {},
     "UNKNOWN"),
    ("S48c two identical contexts 'cE'", with_header([C25, C25], [U_SH], BODY), cand("100000000"), {}, "UNKNOWN"),
    ("S48d two units 'shares' (pure first, shares last)", with_header([C25], [U_PU, U_SH], BODY), cand("100000000"),
     {}, "UNKNOWN"),
    ("S48e the same, reversed (shares first)", with_header([C25], [U_SH, U_PU], BODY), cand("100000000"), {},
     "UNKNOWN"),
    ("S48f two identical units 'shares'", with_header([C25], [U_SH, U_SH], BODY), cand("100000000"), {}, "UNKNOWN"),
    ("S48g control: distinct context ids cE and cE2 with equivalent definitions, one fact each",
     with_header([C25, CTX_E.format(id="cE2", d="2025-12-31")], [U_SH], TWO), cand("100000000"), {}, "VERIFIED"),
    ("S48h control: distinct unit ids with equivalent definitions",
     with_header([C25], [U_SH, UNIT.format(id="sh2", m="shares")],
                 table("In millions", fact("100", 6)) + table("In millions", fact("100", 6, fid="f2").replace(
                     "unitRef='shares'", "unitRef='sh2'"))), cand("100000000"), {}, "VERIFIED"),
    ("S48i control: a duplicated context id that no candidate occurrence refers to",
     with_header([C25, CTX_E.format(id="cX", d="2023-12-31"), CTX_E.format(id="cX", d="2022-12-31")], [U_SH], BODY),
     cand("100000000"), {}, "VERIFIED"),
    # R7-2 an omitted integer part under the num-dot-decimal alternative; exact arithmetic
    ("S49 '.5', scale 6, under TR4_NUM_DOT_DECIMAL", doc(table("In millions", fact(".5", 6))), cand("500000"),
     NUMDOT, "VERIFIED"),
    ("S49b ' .5 ' (XML white space collapsed first)", doc(table("In millions", fact(" .5 ", 6))), cand("500000"),
     NUMDOT, "VERIFIED"),
    ("S49c control: '0.5'", doc(table("In millions", fact("0.5", 6))), cand("500000"), NUMDOT, "VERIFIED"),
    ("S49d '.5' under the default subset: refused as a proposed restriction",
     doc(table("In millions", fact(".5", 6))), cand("500000"), {}, "UNKNOWN"),
    ("S49e '.' alone: invalid TR4 input", doc(table("In millions", fact(".", 6))), cand("0"), NUMDOT, "UNKNOWN"),
    ("S49f '.' then a no-break space: TR4-valid input but no decimal", doc(table("In millions", fact(".\u00a0", 6))),
     cand("0"), NUMDOT, "UNKNOWN"),
    ("S49g '5.': invalid TR4 input (a point needs fractional digits)", doc(table("In millions", fact("5.", 6))),
     cand("5000000"), NUMDOT, "UNKNOWN"),
    ("S49h '.000000000000000000000000000001', scale 30: transformation exactly 1 (heading contradicts)",
     doc(table("(In millions)", fact(".000000000000000000000000000001", 30))), cand("1"), NUMDOT, "CONTRADICTED"),
    ("S49i '.5', scale -3: transformation exactly 0.0005 (heading contradicts)", doc(table("(Dollars in millions, except share data)", fact(".5", -3))),
     cand("0.0005"), NUMDOT, "CONTRADICTED"),
    ("S49j '.5', scale 6, a candidate one order of magnitude off", doc(table("In millions", fact(".5", 6))),
     cand("50000"), NUMDOT, "UNKNOWN"),
    ("S49k '.5' with a scale of '+6' needs both alternatives", doc(table("In millions", fact(".5", "+6"))),
     cand("500000"), {"lexical_policy": ("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")}, "VERIFIED"),
]


def run_synthetic():
    print("Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing; 'eligible' means\n"
          "        source-text eligible under the extraction policy, never seen or displayed)")
    for name, html, c, kw, expected in S:
        r = evaluate_candidate(parse(html), c, **kw)
        assert r["result"] == expected, (name, r)
        print(f"  {name:78s} {r['result']:12s} proposed mapping {IS13CD[r['result']]} (not an IS-13Cd status)")
        for x in r["reasons"]:
            print(f"      {x}")
        for x in r.get("notes", []):
            print(f"      note: {x}")
    # candidate-set level: every bound candidate in K(E, T) must be VERIFIED
    ok = {"result": "VERIFIED"}
    assert is13cd([ok, {"result": "UNKNOWN"}]) == "UNKNOWN"          # e.g. a 10-Q comparative without its inline document
    assert is13cd([ok, {"result": "CONTRADICTED"}]) == "FAIL"
    assert is13cd([ok, {"result": "CONTRADICTED"}], "UNKNOWN") == "UNKNOWN"
    assert is13cd([ok, ok]) == "PASS" and is13cd([]) == "UNKNOWN"
    print("  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)")
    # the grammar on the exact local heading strings (no document needed)
    for h, exp in (("In millions, except per share data", ("APPLIES", 6)),
                   ("(Amounts in millions)", ("AMBIGUOUS", "UNRESOLVED_NOUN")),
                   ("(Dollars in Millions Except Share and Per Share Amounts)", ("LITERAL", 0)),
                   ("(Amounts in Millions Except Treasury Stock Shares in Thousands)",
                    ("AMBIGUOUS", "QUALIFIED_SHARE_NOUN")),
                   ("(Shares in Millions)", ("APPLIES", 6))):
        d = parse_declaration(h)
        assert d[:2] == exp, (h, d)
    print("  grammar: five local heading strings parse as RFC §4.3 states")
    print(f"  {len(S)} synthetic cases and the set-level checks hold")
    # R2-1: every case gives the same result under any ambient decimal precision
    for prec in (5, 28, 50, 200):
        with localcontext() as c:
            c.prec = prec
            got = [evaluate_candidate(parse(h), cd, **kw)["result"] for _, h, cd, kw, _ in S]
        assert got == [e for *_, e in S], prec
    print("  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200")


# ----------------------------------------------------------------------------------------------
# Part W: worked examples on hash-verified local files. Nothing is fetched.
ROOT = os.getcwd()
STAGE2 = "diagnostics/q2_share_count_study/stage2_pilot/collection_manifest.json"
STAGE1 = "diagnostics/q2_share_count_study/retrieval_manifest.json"
FACTS = "diagnostics/q2_share_count_study/corrected/facts.csv"
XBRLI = "{http://www.xbrl.org/2003/instance}"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def verified(path, expected):
    if not os.path.exists(path):
        return False, "absent"
    got = sha(path)
    return got == expected, ("verified" if got == expected else f"HASH MISMATCH {got[:12]}")


def instance_prefixes(path):
    """Document-level namespace declarations of an instance (prefix -> URI)."""
    out = {}
    for ev, (prefix, uri) in ET.iterparse(path, events=("start-ns",)):
        out.setdefault(prefix, uri)
    return out


def instance_fact(path, concept, fid):
    ns, local = concept.split(":")
    tree = ET.parse(path)
    r = tree.getroot()
    pre = instance_prefixes(path)
    for el in r.iter():
        if el.get("id") == fid and el.tag.endswith("}" + local):
            ctx = r.find(f"{XBRLI}context[@id='{el.get('contextRef')}']")
            ident = ctx.find(f"{XBRLI}entity/{XBRLI}identifier")
            per = ctx.find(f"{XBRLI}period")
            unit = r.find(f"{XBRLI}unit[@id='{el.get('unitRef')}']")
            mt = unit.find(f"{XBRLI}measure").text.strip()
            mp, ml = mt.split(":", 1) if ":" in mt else ("", mt)   # unprefixed: the default namespace
            return {"concept": concept, "concept_qn": tuple(el.tag[1:].split("}")),
                    "entity": (ident.get("scheme"), ident.text.strip()),
                    "period": tuple(x.text.strip() for x in per), "unit": (pre.get(mp), ml),
                    "value": Decimal(el.text.strip()), "id": fid, "decimals": el.get("decimals"),
                    "dimensional": ctx.find(f".//{XBRLI}segment") is not None}
    return None


WORKED = [  # (case, inline file, instance key, concept, instance fact id, why it is not a P-1 candidate)
    ("MCD", "mcd-20251231.htm", "mcd-20251231_htm.xml", "us-gaap:CommonStockSharesIssued", "f-228",
     "issued, not outstanding (concept)"),
    ("MCD", "mcd-20251231.htm", "mcd-20251231_htm.xml", "us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding",
     "f-113", "a weighted average over a period (D-1's accepted observation)"),
    ("WMT", "wmt-20260131.htm", "wmt-20260131_htm.xml", "us-gaap:CommonStockSharesOutstanding", "f-367",
     "dimensional (P-2; D-3's accepted observation)"),
    ("JNJ", "jnj-20251228.htm", "jnj-20251228_htm.xml", "us-gaap:CommonStockSharesIssued", "f-145",
     "issued, not outstanding (concept)"),
    ("JNJ", "jnj-20251228.htm", "jnj-20251228_htm.xml", "us-gaap:TreasuryStockCommonShares", "f-152",
     "treasury shares (concept)"),
]


def delivery_script_evidence(path, manifest_entry):
    """A-SCRIPT's size precondition (the option itself is unapproved): exactly one script element, immediately
    before </body>, whose byte length equals the excess of the collected file over the filing index's document
    size. Returns (src or None, explanation).

    R5-2: meeting it is CONSISTENT WITH delivery insertion. It does not establish that insertion occurred, that the
    remaining bytes equal the filed document, the script's origin or harmlessness, or historical public
    availability, and it gives no permission to ignore executable content. No independently verified original is
    available. Under A-SCRIPT the artifact analyzed is the collected document as hashed, with that one script
    element assumed to have no effect on presentation; it is not the filed document."""
    raw = open(path, "rb").read()
    if raw.count(b"<script") != 1:
        return None, f"{raw.count(b'<script')} script elements"
    i = raw.find(b"<script")
    j = raw.find(b"</script>", i)
    if j < 0:
        return None, "unterminated script"
    tag = raw[i:j + len(b"</script>")]
    excess = manifest_entry["bytes"] - manifest_entry["index_bytes"]
    rest = raw[j + len(b"</script>"):].strip()
    if len(tag) != excess or not rest.startswith(b"</body>"):
        return None, f"script {len(tag)} bytes vs index excess {excess}; followed by {rest[:12]!r}"
    src = re.search(rb'src="([^"]*)"', tag)
    return (src.group(1).decode() if src else None), (
        f"size precondition met: one script of {len(tag)} bytes before </body> = collected "
        f"{manifest_entry['bytes']} - index {manifest_entry['index_bytes']} (consistent with delivery insertion; "
        f"not proof of it, and not proof that the remaining bytes equal the filed document)")


def run_worked():
    print("\nPart W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;"
          "\n        no review item classified; none of these facts is a P-1 candidate)")
    s2 = {d["file"]: d["sha256"] for d in json.load(open(STAGE2))["documents"]}
    m2 = {d["file"]: d for d in json.load(open(STAGE2))["documents"]}
    s1 = {os.path.basename(d["raw_path"]).split("_", 1)[1]: (d["raw_path"], d["sha256"])
          for d in json.load(open(STAGE1)) if d.get("raw_path")}
    roots = {}
    for case, ihtml, ikey, concept, fid, why in WORKED:
        ip = f"data/q2_share_count_study/stage2_raw/{ihtml}"
        okh, mh = verified(ip, s2.get(ihtml, ""))
        xp, xs = s1.get(ikey, (None, None))
        okx, mx = verified(xp, xs) if xp else (False, "not in manifest")
        print(f"  {case} {concept.split(':')[1]} {fid} ({why})")
        print(f"      inline {ihtml}: {mh}; instance {os.path.basename(xp or ikey)}: {mx}")
        if not (okh and okx):
            print("      LIMITATION: required local evidence unavailable or unverified; not evaluated")
            continue
        if ihtml not in roots:
            roots[ihtml] = parse(open(ip, encoding="utf-8").read())
        root = roots[ihtml]
        src, expl = delivery_script_evidence(ip, m2[ihtml])
        print(f"      A-SCRIPT precondition: {expl}" + ("" if src else " (not met)"))
        settings = [("strict", frozenset())] + ([("A-SCRIPT, unapproved assumption", frozenset({src}))] if src else [])
        c = instance_fact(xp, concept, fid)
        if c["dimensional"]:
            # P-2 facts are outside K(E, T); the presentation rules are shown on the occurrence alone
            f = next(n for n in walk(root) if is_el(n, IX, "nonFraction") and n.attrs.get("id") == fid)
            v, err = transformed_value(f)
            print(f"      candidate path: refused before Cd (dimensional context; P-2 excluded)")
            for label, ds in settings:
                r = evaluate_occurrence(root, f, delivery_scripts=ds)
                print(f"      [{label}] occurrence {fid}: value {v:f} = instance {c['value']}: {v == c['value']}; "
                      f"zone {r['zone']}; scale {r['scale_attr']}; decimals {r['decimals']}; {r['status']} "
                      f"{r.get('reasons', [])}")
                for d in r["declarations"]:
                    print(f"          declaration {d}")
            continue
        for (label, ds), pol in ((x, p) for x in settings for p in ("P0", "P1")):
            r = evaluate_candidate(root, c, policy=pol, delivery_scripts=ds)
            print(f"      [{label}] {pol}: rule output {r['result']:12s} (not an IS-13Cd status: not a P-1 candidate)"
                  f"  instance value {c['value']}, decimals {c['decimals']}")
            if pol == "P0":
                for o in r["occurrences"]:
                    print(f"          {o['id']}: zone {o['zone']}; eligible text {o['eligible_text']!r}; scale "
                          f"{o['scale_attr']}; decimals {o['decimals']}; declared {o.get('declared')}; "
                          f"{o['status']} {o.get('reasons', [])}")
                    for d in o["declarations"]:
                        print(f"              declaration {d}")
                for n in r.get("notes", []):
                    print(f"          note: {n}")

    # issuers whose study instances carry an entity-level, non-dimensional count at the fiscal year end
    print("\n  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K")
    rows = [r for r in csv.DictReader(open(FACTS)) if r["element"] == "us-gaap:CommonStockSharesOutstanding"
            and r["entity_level"] == "True" and not r["dims"] and r["form"] == "10-K"]
    latest = {}
    for r in rows:
        k = (r["case"], r["accession"])
        if k not in latest or r["instant"] > latest[k]["instant"]:
            latest[k] = r
    local_inline = set(s2)
    for (case, acc), r in sorted(latest.items()):
        have = any(fn.startswith(case.lower() + "-") and fn.endswith(".htm") for fn in local_inline)
        status = "inline document present" if have else "no inline document in local evidence"
        print(f"    {case:5s} {acc}  instant {r['instant']}  decimals {r['decimals']:>3s}  value {r['value']:>12s}"
              f"  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: {status})")
    print(f"  {len(latest)} issuers: SV-A cannot run on any of them from local evidence; nothing was fetched")


if __name__ == "__main__":
    run_synthetic()
    run_worked()
    print("\nall proposed Revision 7 checks hold (illustrative only; they do not validate the methodology; no "
          "result satisfies IS-13Cd while the method's operational rules are unapproved)")
