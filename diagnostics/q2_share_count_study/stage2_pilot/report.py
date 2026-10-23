"""Q2 Stage 2 pilot: mechanical report from the execution artifacts (no model, no assessment).

    .venv/bin/python diagnostics/q2_share_count_study/stage2_pilot/report.py

Reads execution/ (ledger, freeze, checks, comparisons, summary) and writes execution/PILOT_REPORT.md. It tabulates
what the frozen checks recorded. It does not judge whether any interpretation is right, compare free texts, or
adjudicate anything.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXEC_DIR = HERE / "execution"
ROLES = ("INITIAL_READER", "BLINDED_VERIFIER")


def cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ") if text not in (None, "") else "—"


def main() -> None:
    summary = json.loads((EXEC_DIR / "summary.json").read_text())
    freeze = json.loads((EXEC_DIR / "freeze.json").read_text())
    events = [json.loads(l) for l in (EXEC_DIR / "ledger.jsonl").read_text().splitlines()]
    rules = json.loads((HERE / "pilot_rules.json").read_text())
    u = summary["usage"]
    L = ["# Q2 Stage 2 pilot report", "",
         "**Status:** generated mechanically from the execution artifacts. The free texts and interpretations below "
         "are model output, reproduced verbatim and **not assessed**. Nothing here adjudicates a reading, resolves "
         "a review item, or changes any measurement, record or gate.", "",
         f"**Harness:** `{freeze['harness_version']}`, frozen {freeze['frozen_at']}. Rules sha256 "
         f"`{freeze['rules_sha256'][:16]}…`; SDK `anthropic` {freeze['sdk']['version']} (pre-existing, verified "
         "against the PyPI wheel).", "", "## 1. Resource use", "",
         "| Item | Value |", "|---|---|",
         f"| Token-count attempts | {u['count_attempts']} of 6 |",
         f"| Messages attempts | {u['message_attempts']} of 6 |",
         f"| Ledger charge (conservative) | US${u['ledger_charged_usd']} (stop threshold US${u['stop_threshold_usd']}) |",
         f"| Reported input tokens | {u['reported_tokens']['input_tokens']:,} |",
         f"| Reported output tokens (thinking included) | {u['reported_tokens']['output_tokens']:,} |",
         f"| Run stopped | {cell(u['stopped'])} |", ""]
    L += ["| Request | Counted input | Upper estimate | Transport | Stop reason | Input | Output (thinking) | Charge | Basis |",
          "|---|---|---|---|---|---|---|---|---|"]
    reserves = {e["seq"]: e for e in events if e["event"] == "reserve" and e["kind"] == "message"}
    completes = {e["reservation"]: e for e in events if e["event"] == "complete" and e["kind"] == "message"}
    entries = {e["label"]: e for e in u["entries"]}
    for seq, r in reserves.items():
        c = completes.get(seq, {})
        us = c.get("usage") or {}
        th = (us.get("output_tokens_details") or {}).get("thinking_tokens")
        e = entries.get(f"{r['case']}/{r['role']}", {})
        L.append(f"| {r['case']} {r['role']} | {r['counted_input']:,} | ${r['upper_estimate_usd']} | "
                 f"{cell(c.get('transport', 'NO COMPLETION RECORD'))} | {cell(c.get('stop_reason'))} | "
                 f"{cell(us.get('input_tokens'))} | {cell(us.get('output_tokens'))} ({cell(th)}) | "
                 f"${e.get('charge_usd', '—')} | {cell(e.get('basis'))} |")
    for label, reason in u["not_run"].items():
        L.append(f"| {label.replace('_', ' ', 1)} | {cell(u['counted_input'].get(label))} | — | NOT RUN: {reason} | | | | | |")
    L += ["", "## 2. Response states and categorical agreement", ""]
    for case, cmp in summary["cases"].items():
        st = cmp["summary"]
        L += [f"### {case}", "",
              f"Response states: reader `{st['response_states'][0]}`, verifier `{st['response_states'][1]}`. "
              f"Categorical sub-questions with the same substantive value: **{st['categorical_same_substantive_value']} "
              f"of {st['categorical_sub_questions']}**. Free-text semantic agreement: **unassessed**.", "",
              "| Sub-question | Reader (checked) | Reader class | Verifier (checked) | Verifier class | Categorical agreement | Shared support families |",
              "|---|---|---|---|---|---|---|"]
        for qid, row in cmp["sub_questions"].items():
            r, v = row["reader"], row["verifier"]
            cls = lambda side: cell(side.get("reading_class")) + "".join(
                f" ({a})" for a in ((side.get("annotations") or {}).get("annotations") or [])
                if a != "QUALIFIED_UNVERIFIED_MAPPING")
            L.append(f"| {qid} | {cell(r['checked_value'])} | {cls(r)} | {cell(v['checked_value'])} | "
                     f"{cls(v)} | {row['categorical_agreement']} | "
                     f"{cell(row.get('shared_support_evidence_families'))} |")
        L.append("")
    L += ["## 3. Side by side (verbatim model output; semantic agreement unassessed)", ""]
    for case in summary["cases"]:
        chk = {role: json.loads((EXEC_DIR / "checks" / f"{case}_{role}.json").read_text()) for role in ROLES}
        for s in rules["cases"][case]["sub_questions"]:
            L += [f"### {s['id']}", "", f"> {s['text']}", ""]
            for role in ROLES:
                a = chk[role]["answers"][s["id"]]
                o = a.get("original") if isinstance(a.get("original"), dict) else None
                ann = chk[role].get("annotations", {}).get(s["id"])
                L.append(f"**{role}** — checked `{cell(a.get('checked_value'))}` ({cell(a.get('checked_kind'))})"
                         + (f"; reasons: {', '.join(a['reasons'])}" if a.get("reasons") else "")
                         + (f"; annotations: {', '.join(ann['annotations'])}" if ann and ann["annotations"] else ""))
                if o:
                    L += ["", f"- Original answer: `{cell(o['answer'])}`, status `{o['status']}`",
                          f"- Interpretation: {cell(o['interpretation'])}"]
                    if o["missing_evidence_explanation"]:
                        L.append(f"- Missing evidence: {cell(o['missing_evidence_explanation'])}")
                    for sid in o["supporting_statement_ids"] + o["counterevidence_statement_ids"]:
                        st = chk[role]["statements"].get(sid)
                        if st:
                            way = "support" if sid in o["supporting_statement_ids"] else "counter"
                            L.append(f"- {way} `{sid}` ({st['excerpt_id']}; D2 {'ok' if st['d2_exact'] else 'FAIL'}, "
                                     f"D5 {st['d5']}, {'survives' if st['survives'] else 'fails: ' + ', '.join(st['failures'])}): "
                                     f"\"{cell(st['quote'])}\"")
                L.append("")
    L += ["## 4. Questions each response left open (verbatim; not assessed)", ""]
    for case in summary["cases"]:
        for role in ROLES:
            chk = json.loads((EXEC_DIR / "checks" / f"{case}_{role}.json").read_text())
            for q in chk.get("unresolved_questions", []):
                L.append(f"- **{case} {role}**, {q['sub_question_id']}: {cell(q['what_is_unresolved'])} "
                         f"*Evidence needed:* {cell(q['evidence_needed'])}")
    L += ["", "## 5. For the owner's review", "",
          "- Every `SUPPORTED_BY_CHECKS` or `QUALIFIED` reading above is a *proposed* reading. Passing the checks "
          "shows faithful, bound quotation and matching literal metadata only, not correctness.",
          "- `QUALIFIED` readings rely on a label or presentation excerpt whose association with the concept is "
          "unverified (convention-based).",
          "- `SINGLE_SOURCE_SUPPORT` marks support resting on one evidence family or one tagged fact.",
          "- Reader and verifier share the model and the packet; agreement is not independent evidence.",
          "- All 153 Stage 1 review items remain pending. No reading is adopted.", ""]
    (EXEC_DIR / "PILOT_REPORT.md").write_text("\n".join(L) + "\n")
    print(f"wrote {EXEC_DIR / 'PILOT_REPORT.md'}")


if __name__ == "__main__":
    main()
