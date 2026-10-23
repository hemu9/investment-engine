"""Q2 Stage 2 pilot: deterministic response checks (D1-D6) and comparison (standard library only).

Nothing here calls a model. A response record is what the orchestrator would store for one invocation:

    {"case_id", "role", "transport": "RETURNED" | "ERROR" | "TIMEOUT", "stop_reason", "text", "usage"}

The checks establish structure, quotation fidelity, source binding and literal-metadata agreement only. They do
not assess whether an interpretation is correct, and they never assess semantic agreement between free texts.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from packets import collapse, verify_binding

MISSING_FORM_VALUES = ("UNRESOLVED", "NOT_FOUND_IN_PACKET")
NOT_STATED = "not stated in excerpt"


# --- D1: structure ------------------------------------------------------------------------------------

def schema_errors(value: Any, schema: dict, path: str = "$") -> list[str]:
    """The subset of JSON Schema used by the frozen output schemas."""
    t = schema.get("type")
    kinds = {"object": dict, "array": list, "string": str, "boolean": bool}
    if t and not (isinstance(value, kinds[t]) and not (t != "boolean" and isinstance(value, bool))):
        return [f"{path}: expected {t}"]
    errs = []
    if "enum" in schema and value not in schema["enum"]:
        errs.append(f"{path}: {value!r} not in enum")
    if t == "object":
        props = schema.get("properties", {})
        errs += [f"{path}: missing {k}" for k in schema.get("required", []) if k not in value]
        if schema.get("additionalProperties") is False:
            errs += [f"{path}: unexpected {k}" for k in value if k not in props]
        for k, v in value.items():
            if k in props:
                errs += schema_errors(v, props[k], f"{path}.{k}")
    if t == "array":
        for i, v in enumerate(value):
            errs += schema_errors(v, schema["items"], f"{path}[{i}]")
    return errs


def response_state(rec: dict, schema: dict, case: str, role: str) -> tuple[str, str, Optional[dict]]:
    """COMPLETE, TRUNCATED, REFUSED, UNEXPECTED_STOP, MALFORMED or NO_RESPONSE. Only COMPLETE is parsed further;
    every other state is retained as returned and yields no checked answer."""
    if rec.get("transport") != "RETURNED":
        return "NO_RESPONSE", f"transport {rec.get('transport')}", None
    stop = rec.get("stop_reason")
    if stop == "refusal":
        return "REFUSED", "stop_reason refusal", None
    if stop == "max_tokens":
        return "TRUNCATED", "stop_reason max_tokens", None
    if stop != "end_turn":
        return "UNEXPECTED_STOP", f"stop_reason {stop!r}", None
    try:
        parsed = json.loads(rec.get("text") or "")
    except json.JSONDecodeError as e:
        return "MALFORMED", f"not JSON: {e}", None
    errs = schema_errors(parsed, schema)
    if errs:
        return "MALFORMED", "; ".join(errs[:10]), None
    if parsed["case_id"] != case or parsed["role"] != role:
        return "MALFORMED", f"identity {parsed['case_id']}/{parsed['role']} != {case}/{role}", None
    return "COMPLETE", "ok", parsed


# --- D2, D3, D5: statements ---------------------------------------------------------------------------

def check_statements(parsed: dict, packet: dict, files: dict[str, Path]) -> dict[str, dict]:
    by_id = {x["id"]: x for x in packet["excerpts"]}
    counts: dict[str, int] = {}
    for s in parsed["source_statements"]:
        counts[s["statement_id"]] = counts.get(s["statement_id"], 0) + 1
    out: dict[str, dict] = {}
    cache: dict = {}
    binding: dict[str, tuple[bool, str]] = {}
    for n, s in enumerate(parsed["source_statements"]):
        sid = s["statement_id"]
        x = by_id.get(s["excerpt_id"])
        r = {"statement_id": sid, "excerpt_id": s["excerpt_id"], "quote": s["quote"],
             "reviewer_metadata_as_read": s["source_metadata_as_read"],
             "reviewer_reading": s["reviewer_reading"], "reviewer_reading_assessed": False,
             "literal_source_metadata": x.get("metadata") if x else None, "failures": []}
        if counts[sid] > 1:
            r["failures"].append("DUPLICATE_STATEMENT_ID")
        if x is None:
            r["failures"].append("D3_UNKNOWN_EXCERPT")
            r.update({"d2_exact": False, "d2_whitespace_normalized": False, "d5": "NOT_CHECKABLE"})
        else:
            if x["id"] not in binding:
                binding[x["id"]] = verify_binding(x, files, cache)
            ok, why = binding[x["id"]]
            r["d3"] = why
            if not ok:
                r["failures"].append(f"D3_{why.split()[0]}")
            r["d2_exact"] = bool(s["quote"]) and s["quote"] in x["text"]
            r["d2_whitespace_normalized"] = bool(collapse(s["quote"])) and collapse(s["quote"]) in collapse(x["text"])
            if not r["d2_exact"]:
                r["failures"].append("D2_QUOTE_NOT_EXACT")
            meta = x.get("metadata")
            if meta is None:
                r["d5"] = "NOT_CHECKABLE"
            else:
                bad = [k for k in ("period", "unit", "dimensions")
                       if collapse(s["source_metadata_as_read"][k]) != collapse(meta[k])]
                r["d5"] = "MATCH" if not bad else "MISMATCH"
                r["d5_fields_mismatched"] = bad
                if bad:
                    r["failures"].append("D5_METADATA_MISMATCH")
        r["survives"] = not r["failures"]
        key = sid if counts[sid] == 1 else f"{sid}#{n}"
        out[key] = r
    return out


# --- D4, D6: answers ----------------------------------------------------------------------------------

def check_answers(parsed: dict, statements: dict[str, dict], case_cfg: dict, free: str) -> dict[str, dict]:
    sub = {s["id"]: s for s in case_cfg["sub_questions"]}
    grouped: dict[str, list] = {k: [] for k in sub}
    for a in parsed["answers"]:
        grouped.setdefault(a["sub_question_id"], []).append(a)
    valid_ids = {k for k, v in statements.items() if "#" not in k}
    out: dict[str, dict] = {}
    for qid, answers in grouped.items():
        if qid not in sub:
            continue
        if len(answers) != 1:
            out[qid] = {"checked_kind": "CHECK_FAILED", "checked_value": None, "original": answers,
                        "reasons": ["MISSING_ANSWER" if not answers else "DUPLICATE_ANSWER"]}
            continue
        a = answers[0]
        permitted = sub[qid]["permitted_answers"]
        is_free = permitted == [free]
        reasons: list[str] = []
        cited = a["supporting_statement_ids"] + a["counterevidence_statement_ids"]
        if any(i not in valid_ids for i in cited):
            reasons.append("INVALID_REFERENCE")
        if set(a["supporting_statement_ids"]) & set(a["counterevidence_statement_ids"]):
            reasons.append("STATEMENT_CITED_BOTH_WAYS")
        value = a["answer"]
        if is_free:
            if not value.strip():
                reasons.append("VALUE_NOT_PERMITTED")
        elif value not in permitted:
            reasons.append("VALUE_NOT_PERMITTED")
        if value == "NOT_FOUND_IN_PACKET" and a["status"] != "NOT_FOUND_IN_PACKET":
            reasons.append("STATUS_VALUE_INCONSISTENT")
        missing_form = a["status"] == "NOT_FOUND_IN_PACKET"
        if missing_form:
            if value not in MISSING_FORM_VALUES:
                reasons.append("STATUS_VALUE_INCONSISTENT")
            if a["supporting_statement_ids"]:
                reasons.append("MISSING_EVIDENCE_WITH_SUPPORT")
            if not a["missing_evidence_explanation"].strip():
                reasons.append("MISSING_EVIDENCE_UNEXPLAINED")
        elif value == "UNRESOLVED" and not cited:
            reasons.append("UNRESOLVED_WITHOUT_BASIS")
        surviving = [i for i in a["supporting_statement_ids"] if i in valid_ids and statements[i]["survives"]]
        rec = {"original": a, "interpretation": a["interpretation"], "interpretation_assessed": False,
               "missing_evidence_explanation": a["missing_evidence_explanation"],
               "surviving_support": surviving,
               "cited_statements": {i: {k: statements[i][k] for k in ("excerpt_id", "literal_source_metadata",
                                                                     "reviewer_metadata_as_read", "reviewer_reading",
                                                                     "d5", "survives")}
                                    for i in cited if i in valid_ids}}
        if reasons:
            rec.update({"checked_kind": "CHECK_FAILED", "checked_value": None, "reasons": reasons})
        elif missing_form:
            rec.update({"checked_kind": "MISSING_EVIDENCE", "checked_value": value,
                        "reasons": ["packet-level absence; not a source statement"]})
        elif value == "UNRESOLVED":
            rec.update({"checked_kind": "UNRESOLVED", "checked_value": "UNRESOLVED", "reasons": []})
        else:
            why = []
            if a["uses_outside_knowledge"]:
                why.append("USES_OUTSIDE_KNOWLEDGE")
            if a["status"] != "SUPPORTED_BY_PACKET":
                why.append(f"STATUS_{a['status']}")
            if not surviving:
                why.append("NO_SURVIVING_SUPPORT")
            rec.update({"checked_kind": "UNSUPPORTED" if why else "SUBSTANTIVE",
                        "checked_value": "UNSUPPORTED" if why else value, "reasons": why})
        out[qid] = rec
    return out


def check_response(rec: dict, rules: dict, packet: dict, files: dict[str, Path]) -> dict:
    case, role = rec["case_id"], rec["role"]
    cfg = rules["cases"][case]
    state, detail, parsed = response_state(rec, rules["output_schemas"][case], case, role)
    result = {"case_id": case, "role": role, "response_state": state, "state_detail": detail,
              "usage": rec.get("usage"), "statements": {}, "answers": {}, "unresolved_questions": []}
    if parsed is None:
        result["answers"] = {s["id"]: {"checked_kind": "NO_CHECKED_ANSWER", "checked_value": None,
                                       "reasons": [f"RESPONSE_{state}"]} for s in cfg["sub_questions"]}
        return result
    result["statements"] = check_statements(parsed, packet, files)
    result["answers"] = check_answers(parsed, result["statements"], cfg, rules["validation"]["free_text_answer_id"])
    ids = {s["id"] for s in cfg["sub_questions"]}
    result["unresolved_questions"] = [dict(u, valid_sub_question=u["sub_question_id"] in ids)
                                      for u in parsed["unresolved_questions"]]
    return result


# --- comparison -------------------------------------------------------------------------------------------

def _families(chk: dict, packet: dict, ids: list[str]) -> set:
    fam = {x["id"]: x["family"] for x in packet["excerpts"]}
    return {fam.get(chk["statements"][i]["excerpt_id"]) for i in ids if i in chk["statements"]} - {None}


def compare(reader: dict, verifier: dict, rules: dict, packet: dict) -> dict:
    """Categorical agreement per sub-question; free text side by side and never assessed for semantic agreement.
    There is no case-level reading label, adjudication, majority or tie-break."""
    case = reader["case_id"]
    free = rules["validation"]["free_text_answer_id"]
    rows, same, total = {}, 0, 0
    for s in rules["cases"][case]["sub_questions"]:
        r, v = reader["answers"][s["id"]], verifier["answers"][s["id"]]
        row = {"reader": {k: r.get(k) for k in ("checked_kind", "checked_value", "interpretation",
                                                "missing_evidence_explanation", "reasons")},
               "verifier": {k: v.get(k) for k in ("checked_kind", "checked_value", "interpretation",
                                                  "missing_evidence_explanation", "reasons")},
               "free_text_semantic_agreement": "UNASSESSED"}
        is_free = s["permitted_answers"] == [free]
        if reader["response_state"] != "COMPLETE" or verifier["response_state"] != "COMPLETE":
            cat = "NOT_COMPARED_RESPONSE_STATE"
        elif "CHECK_FAILED" in (r["checked_kind"], v["checked_kind"]):
            cat = "NOT_COMPARED_CHECK_FAILED"
        elif is_free:
            cat = "NOT_APPLICABLE_FREE_TEXT"
        else:
            rs, vs = r["checked_kind"] == "SUBSTANTIVE", v["checked_kind"] == "SUBSTANTIVE"
            if rs and vs:
                cat = "SAME_SUBSTANTIVE_VALUE" if r["checked_value"] == v["checked_value"] else "DIFFERENT_SUBSTANTIVE_VALUES"
            else:
                cat = "ONE_SUBSTANTIVE" if rs or vs else "NEITHER_SUBSTANTIVE"
        if not is_free:
            total += 1
            same += cat == "SAME_SUBSTANTIVE_VALUE"
        row["categorical_agreement"] = cat
        if "surviving_support" in r and "surviving_support" in v:
            fr = _families(reader, packet, r["surviving_support"])
            fv = _families(verifier, packet, v["surviving_support"])
            row["shared_support_evidence_families"] = len(fr & fv)
        rows[s["id"]] = row
    return {"case_id": case, "sub_questions": rows,
            "summary": {"categorical_same_substantive_value": same, "categorical_sub_questions": total,
                        "free_text_semantic_agreement": "UNASSESSED", "case_level_reading_label": None,
                        "response_states": [reader["response_state"], verifier["response_state"]]},
            "caveat": "The verifier is blinded and separately invoked. Both roles use the same model and the same "
                      "packet, so matching answers are not independent evidence. Matching categorical values do not "
                      "show that the free-text interpretations describe the same quantity."}
