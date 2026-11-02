"""Fixture integrity checks for the Economic Inflections demo (standard library only; reads local files only).

Run from the repository root:
  python3 -I demos/economic_inflections/checks/check_fixtures.py
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)

STATUSES = {"SOURCED", "HYPOTHESIS", "UNKNOWN", "CONTRADICTED", "NONE_FOUND"}
SURVIVAL = {"PASS", "WATCH", "FAIL", "UNKNOWN"}
COMPARISONS = {"UNAVAILABLE", "NOT_ASSESSED", "MODEL_INAPPLICABLE", "ILLUSTRATIVE_SOLVE"}
# ENGINE_SPEC §35.3 vocabulary, minus VALIDATED_ASYMMETRY, which no fixture may award
ALLOWED_CLASSES = {None, "EMERGING_VALIDATION", "UNVALIDATED_OPTIONALITY", "LOTTERY_NARRATIVE", "BROKEN_OR_UNDERMINED"}
SCORE_KEYS = re.compile(r"(score|rank|priority|rating|weight)", re.I)


def load():
    with open(os.path.join(DEMO, "fixtures.js"), encoding="utf-8") as f:
        src = f.read()
    prefix = "window.INFLECTION_FIXTURES = "
    assert src.startswith(prefix), "fixtures.js must assign window.INFLECTION_FIXTURES"
    return json.loads(src[len(prefix):].rstrip().rstrip(";"))


def walk(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield path + "." + k, k, v
            yield from walk(v, path + "." + k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk(v, f"{path}[{i}]")


def run(F, texts):
    problems, n = [], 0

    def check(name, ok, detail=""):
        nonlocal n
        n += 1
        if not ok:
            problems.append(f"{name}{': ' + detail if detail else ''}")

    ev = F["evidence"]
    companies = F["companies"]
    infs = F["inflections"]
    as_of = {i["id"]: i["as_of"] for i in infs}

    # 1 every referenced evidence id exists, and no evidence postdates the fixture that cites it
    late, missing = [], []
    for scope_id, scope_as_of, obj in ([(i["id"], i["as_of"], i) for i in infs] +
                                       [(cid, c["as_of"], c) for cid, c in companies.items()]):
        for path, key, val in walk(obj):
            if key in ("evidence_ids", "connection_evidence"):
                for e in val:
                    if e not in ev:
                        missing.append(f"{scope_id}{path}:{e}")
                    elif ev[e]["public_date"] > scope_as_of:
                        late.append(f"{scope_id}:{e} {ev[e]['public_date']} > {scope_as_of}")
    check("C1 every cited evidence id exists", not missing, ", ".join(missing))
    check("C2 no cited evidence is dated after its fixture's as-of date", not late, ", ".join(late))
    cited = {e for _, k, v in walk(F) if k in ("evidence_ids", "connection_evidence") for e in v}
    check("C3 every evidence excerpt is cited somewhere (reachable in the UI)", set(ev) <= cited,
          ", ".join(sorted(set(ev) - cited)))

    # 2 statuses and vocabularies
    bad = [p for p, k, v in walk({"inflections": infs, "companies": companies}) if k in ("status", "link_status", "link_to_position", "link_to_financials",
                                              "link_to_expectations") and v is not None and v not in STATUSES | SURVIVAL]
    check("C4 every status uses the declared vocabulary", not bad, ", ".join(bad))
    labels = {cid: c["classification"]["label"] for cid, c in companies.items()}
    check("C5 no fixture awards VALIDATED_ASYMMETRY; labels are approved vocabulary only",
          all(l in ALLOWED_CLASSES for l in labels.values()), str(labels))
    check("C6 a failed survival gate never carries a class other than BROKEN_OR_UNDERMINED",
          all(labels[cid] in (None, "BROKEN_OR_UNDERMINED") for cid, c in companies.items()
              if c["survival"]["status"] == "FAIL"))
    check("C7 survival statuses valid", all(c["survival"]["status"] in SURVIVAL for c in companies.values()))
    scorey = [p for p, k, _ in walk(F) if SCORE_KEYS.search(k)]
    check("C8 no score, rank, priority, rating or weight field anywhere", not scorey, ", ".join(scorey))

    # 3 expectations honesty
    for cid, c in companies.items():
        x = c["expectations"]
        check(f"C9 {cid}: comparison state is declared", x["comparison"] in COMPARISONS, x["comparison"])
        if x["comparison"] == "ILLUSTRATIVE_SOLVE":
            check(f"C10 {cid}: illustrative solve is labelled as not an observed expectation and cites provenance",
                  "not an observed market expectation" in x["explanation"] and "Example C" in x.get("provenance", ""))
        else:
            check(f"C11 {cid}: unavailable comparison lists its missing inputs", len(x["missing_inputs"]) > 0)
        if x.get("illustrative_price"):
            check(f"C12 {cid}: prices are marked synthetic", "synthetic" in x["illustrative_price"])
        s = c["scenarios"]
        if s:
            check(f"C13 {cid}: scenario probabilities unassigned and completeness not claimed",
                  s["probabilities"].startswith("Not assigned") and s["completeness"].startswith("Not assessed"))
            check(f"C14 {cid}: bull, base and bear with horizon and assumptions",
                  [i["name"] for i in s["items"]] == ["Bull", "Base", "Bear"] and s["horizon"] and
                  all(i["assumptions"] for i in s["items"]))
        a = c["assessments"]
        check(f"C15 {cid}: confidence, asymmetry and urgency are three separate fields",
              set(a) == {"evidence_confidence", "payoff_asymmetry", "action_urgency"})

    # 4 structure and accessibility of every fixture
    placed = [c["company_id"] for i in infs for c in i["candidates"]]
    check("C16 every company appears exactly once as a candidate of its own inflection",
          sorted(placed) == sorted(companies) and all(companies[c["company_id"]]["inflection_id"] == i["id"]
                                                      for i in infs for c in i["candidates"]))
    for i in infs:
        check(f"C17 {i['id']}: overview fields present",
              all(i.get(k) for k in ("what_changed", "baseline", "mechanism", "horizon", "main_uncertainty", "as_of",
                                     "price_note", "evidence_ids")))
        kinds = [p["kind"] for p in i["parties"]]
        check(f"C18 {i['id']}: has non-company parties, an unidentified party, and unsupported links or searches",
              any(k.startswith("Group") for k in kinds) and "Unidentified party" in kinds and
              (i["unsupported_links"] or i["searches"]))
        check(f"C19 {i['id']}: a cost-absorbing party is shown",
              any((p["roles"].get("absorbs") or {}).get("status") for p in i["parties"]))
    check("C20 at least one inflection has no supported asymmetric candidate",
          any(i["candidate_note"].startswith("No supported asymmetric candidate") for i in infs))
    contrasts = {c["contrast"] for c in companies.values()}
    for needed in ("A plausible beneficiary with incomplete validation",
                   "A real beneficiary whose upside is already reflected in the illustrative price",
                   "A large-upside narrative constrained by survival and financing"):
        check(f"C21 contrasting example present: {needed}", needed in contrasts)
    check("C22 inflections are not established by a price move: market data is never an inflection's evidence",
          all(ev[e]["source_type"] != "Market data" for i in infs for e in i["evidence_ids"] + i["chain"]["change"]["evidence_ids"]))

    # 5 fictional and local only
    check("C23 every company carries a synthetic identifier", all(c["fictional_id"].startswith("SYN-") for c in companies.values()))
    check("C24 every publisher is marked fictional or synthetic",
          all(("fictional" in e["publisher"].lower()) or ("synthetic" in e["publisher"].lower()) for e in ev.values()))
    remote = [n for n, t in texts if re.search(r"https?://|//[a-z0-9.-]+\.[a-z]{2,}/", t, re.I)]
    check("C25 no remote URL in the demo files (no external citations, no remote loads)", not remote, ", ".join(remote))
    storage = [n for n, t in texts if re.search(r"localStorage|sessionStorage|indexedDB|fetch\(|XMLHttpRequest", t)]
    check("C26 no storage or network APIs used", not storage, ", ".join(storage))

    return n, problems


def _set(path, value):
    def apply(F):
        obj = F
        for k in path[:-1]:
            obj = obj[k]
        obj[path[-1]] = value(obj[path[-1]]) if callable(value) else value
    return apply


# Each control breaks one rule in a copy of the fixtures; the named check must then fail.
CONTROLS = [
    ("NC1 a fixture awards VALIDATED_ASYMMETRY", _set(["companies", "halvard", "classification", "label"], "VALIDATED_ASYMMETRY"), "C5"),
    ("NC2 cited evidence dated after the fixture's as-of", _set(["evidence", "E-G9", "public_date"], "2027-08-19"), "C2"),
    ("NC3 an unavailable comparison without its missing inputs", _set(["companies", "arvenna", "expectations", "missing_inputs"], []), "C11"),
    ("NC4 an aggregate score field", _set(["companies", "halvard", "opportunity_score"], 7), "C8"),
    ("NC5 a price move used as inflection evidence", _set(["inflections", 2, "evidence_ids"], lambda v: v + ["E-R8"]), "C22"),
    ("NC6 scenario probabilities assigned", _set(["companies", "halvard", "scenarios", "probabilities"], "Bull 30%, base 50%, bear 20%"), "C13"),
    ("NC7 the no-candidate inflection removed", _set(["inflections", 1, "candidate_note"], "One candidate."), "C20"),
]


def main():
    F = load()
    texts = []
    for name in ("fixtures.js", "index.html", "app.js", "styles.css"):
        with open(os.path.join(DEMO, name), encoding="utf-8") as f:
            texts.append((name, f.read()))
    n, problems = run(F, texts)
    lines = []
    for label, mutate, intended in CONTROLS:
        G = json.loads(json.dumps(F))
        mutate(G)
        _, p = run(G, texts)
        caught = any(x.startswith(intended + " ") for x in p)
        lines.append(f"  {label}: {'caught by ' + intended if caught else 'NOT CAUGHT'}")
        if not caught:
            problems.append(f"control {label} not caught by {intended}")
    out = ["Economic Inflections fixture checks (local files only).",
           f"Fixtures: {len(F['inflections'])} inflections, {len(F['companies'])} companies, {len(F['evidence'])} evidence excerpts.",
           f"Checks: {n}; failing: {len(problems)}"] + [f"  FAILS {p}" for p in problems]
    out += ["Negative controls (each breaks one rule in a copy; its check must fail):"] + lines
    out.append("All fixture checks hold and every control is caught." if not problems else "FIXTURE CHECKS FAIL.")
    sys.stdout.write("\n".join(out) + "\n")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
