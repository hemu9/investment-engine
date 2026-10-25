# METHOD CHANGE RFC — QD-5 Scale Extraction: Presentation-Consistency Rules for the Comparison Share Count

**Status: DESIGN DECIDED BY THE OWNER (2026-10-25 UTC; §17) — not certified, not implemented.** Revision 7, 2026-10-25 UTC; the decision was recorded against its reviewed head `c783237`. *(Status before §17: PROPOSED — UNAPPROVED; a design proposal only.)* Revision 7 (§16) makes two bounded corrections to Revision 6.
- **Merge status:** this design and research record was merged into `master` as `f3941e4` (PR #49) on 2026-10-25 UTC. Merging accepts the design and record only: it does not certify the prototype, establish an operational IS-13Cd `PASS` or demonstrate coverage on eligible real P-1 candidates. See §18 below and [`IMPLEMENTATION_PLAN.md` §10.16](IMPLEMENTATION_PLAN.md#1016-qd-5-scale-extraction-sv-a-extraction-rules-owner-design-decision-2026-10-25-utc-bounded-design-and-research-record-merged-2026-10-25-utc).
- **Incorporation status (2026-10-25 UTC, at the owner's request; no new decision):** the decided design (§15.1, §17) is incorporated into [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc), in the "Precision and scale" row ([`IMPLEMENTATION_PLAN.md` §10.16](IMPLEMENTATION_PLAN.md#1016-qd-5-scale-extraction-sv-a-extraction-rules-owner-design-decision-2026-10-25-utc-bounded-design-and-research-record-merged-2026-10-25-utc)). This RFC's decisions, limitations and historical artifacts are unchanged. The statements in §17.4 and §18 that incorporation is unauthorized describe the position before that request.
- **Current status (§17, which supersedes the status lines below where they differ):**
  - SD-11 stands.
  - Approved: SD-1, SD-2, SD-7, SD-8 (subject to SD-12) and SD-9 (as source-text eligibility only).
  - Not adopted: SD-3 (V-EX), SD-4 (V-PROSE) and SD-10 (A-SCRIPT).
  - Decided: SD-5 is P0, SD-6 is `FAIL`, SD-12 is `TR4_NUM_DOT_DECIMAL` and `XS_INTEGER`.
  - This is a design approval only. It does not certify the diagnostic, and it authorizes no implementation.
  - The prototype's defaults differ from the selected configuration (§17.3).
  - No diagnostic success establishes an operational IS-13Cd `PASS` (§17.4).
- *(Superseded by §17:)* **SD-11 is decided** (owner, 2026-10-24; §15.1): the design target is markup-level declaration consistency.
- *(Superseded by §17:)* **No other SD decision is approved:** SD-12 stays undecided, and A-SCRIPT stays unapproved.
- **No diagnostic result satisfies IS-13Cd** (§17.4).
- **Revision history:** Revision 1 (`57d44be`, draft PR #49) is preserved in git. Its diagnostic `scale_check.py` and recorded `output.txt` are kept unchanged as historical artifacts. Revision 2 (`6d6b91d`) repairs four gaps the owner reproduced against Revision 1; they are listed in §0.1, and its evidence is in Appendix A.2 and A.3. Revision 3 repairs two further gaps the owner reproduced against Revision 2, listed in §0.2, with its evidence appended in Appendix A.4 and A.5. Revision 4 applies the visibility boundary to all presentation evidence, after four cases the owner reproduced against Revision 3 (`4efb37d`). They are listed in §0.3, with the evidence appended in Appendix A.6 and A.7. Revision 5 makes two bounded corrections to Revision 4 (`2bc4daa`), listed in §0.4, with the evidence appended in Appendix A.8 and A.9. A source-backed decision addendum follows (§14). Revision 6 (§15) records SD-11 and aligns route A with the cited specifications; its evidence is in Appendix A.10 and A.11. The scripts and outputs of Revisions 1 to 5 are kept unchanged as history, and their repairs are preserved.
- **Authorized:** design and local diagnostic work. Not implementation, adoption, data acquisition, schemas, production records, authority-document amendments or gate changes.
- **What it changes:** nothing. No authority document, code, schema, stored record or frozen research artifact is edited. Every rule below is a proposal; the approved text it names stays in force until a separate owner decision.
- **Base:** `master` at `10fb2eaa6389bc3ea4275262c9d9d0bac1c22512`, verified live before work began. Since the valuation-time decision's merge (`e84dd1b`), `master` has changed only by documentation: the merge record for it (PR #46), the comparison-contract reconciliation (PR #47) and that reconciliation's merge record (PR #48). Neither changes QD-5, which is incorporated unchanged in [`ENGINE_SPEC.md` §25.1](ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc).
- **Sources:** repository text, and existing local, hash-verified Q2 study files only. Nothing was fetched, no model participant was used, and no record was created. *(The §14 addendum alone also read the official technical documentation the owner authorized, listed in §14.0. No issuer filing, price, model participant, dependency or executable remote content was collected or run.)*
- **Gates: all unchanged.** Outputs remain `SHADOW_ONLY`, TTM valuation stays disabled, `methodology_v2.5` is inactive, Q2 is unresolved for standalone valuation and P2's per-share return, S0c, S0d and S1–S8 stay gated, and the S0 gate is not passed.
- **Primary-source disclosure.** The Inline XBRL specification, the transformation registries, SEC EDGAR Filer Manual text and FASB or SEC staff guidance were not read in this session. No rule here is presented as established by any of them. The rules use only markup features observed in the local files, and treat everything else as unsupported.

## 0. What this RFC is, and is not

**The approved position it builds on.** The owner approved QD-5 on 2026-10-23 "as a direction only: presentation consistency (`SV-A`) for scale verification. The extraction rules are unapproved, and this does not establish scale for any real count" ([share-denominator RFC §9.1](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#91-decisions)). `SV-A` was proposed as: "The count's inline `scale` attribute agrees with the stated presentation unit of the statement in which it is displayed, and displayed value × 10^scale equals the tagged value. It is deterministic, has no tolerance, and verifies declarations, not truth" ([§8.1](METHOD_CHANGE_RFC_Q2_SHARE_DENOMINATOR.md#81-methodology-decisions-requested)). `SV-B`, a magnitude bound, was rejected. Until extraction rules are approved, IS-13Cd is `UNKNOWN` for every count.

**What this RFC proposes:** those extraction rules, and nothing else.

**Scope kept unchanged:**
- comparisons only (QD-3). Standalone valuation, U6 and P2's per-share return are out of scope;
- the NC-E contract (d = E; valuation-time RFC §10.1). Scale verification is a property of the count at E, so NC-E needs no change and this RFC proposes none;
- every other IS-13C sub-condition, IS-11, IS-12C, the source boundaries (QD-8) and the precision rule (QD-4).

### 0.1 Revision 2 corrections

The owner reproduced each gap at `57d44be`. This session reproduced all four against the pinned Revision 1 code (its hash is checked) before repairing them. The reproduction is in Appendix A.3, Part 1.

| # | Revision 1 gap | Revision 2 repair |
|---|---|---|
| R2-1 | **Exact arithmetic depended on the ambient decimal context.** `scaleb` and unary minus round to the context precision. A 29-digit displayed coefficient at scale 6 gave `UNKNOWN` against the exact candidate at precision 28, and `VERIFIED` at precision 50. An unequal candidate, 12345678901234567890123456790000000, gave `VERIFIED` at precision 28 | The transformation shifts the exponent of the exactly parsed coefficient, and negates with an exact sign flip. It never rounds, whatever the context (§3, B5). New cases: long coefficients, negative scales and `sign="-"`, each with correct and incorrect candidates (S22 to S24). Every case gives identical results at ambient precisions 5, 28, 50 and 200 (S29) |
| R2-2 | **Conflicting assignments silently used the last one.** "Dollars in millions except shares in thousands and shares in millions" gave `VERIFIED` for displayed 100 at scale 6; reversing the assignments gave `CONTRADICTED` | Every assignment in a phrase is kept. Distinct scales make the phrase ambiguous (`CONFLICTING_ASSIGNMENTS`) under P0 and P1, because it is one declaration. Neither textual order nor agreement with the tag chooses. Identical repeated assignments collapse to one, tested separately (S25 to S25e; §4.3) |
| R2-3 | **Prose declarations were ignored.** In a paragraph reading "Shares outstanding (in millions): 100 shares", with the fact at scale 0, the explicit declaration was not considered and V-PROSE returned `VERIFIED` | A prose occurrence's own block is now a declaration scope (BLOCK). Its parenthesized declarations, and any scale word not attached to a numeral, are considered before any literal default. The same unresolved-wording check applies to a `TABLE_TEXT` occurrence's own cell. V-PROSE applies only when nothing applicable remains, and it stays an unapproved choice (S26 to S26e; §4.2, §4.3) |
| R2-4 | **Invalid or missing metadata crashed.** `scale="bad"` raised `ValueError` before the transformation failure was recorded. Equal occurrences with `decimals="INF"` and no `decimals` raised `TypeError` while sorting | A malformed `scale` is recorded as `SCALE_MALFORMED` (`UNKNOWN`) without failing (S27). Each occurrence's precision declaration is kept individually, as given or as `ABSENT`. Differing and absent precision are noted and never affect the scale result; their validity stays the separate QD-4 condition (S28, S28b; §3, B7) |

**What Revision 2 does not change:** the claim, the vocabulary's wording, the P0 and P1 options, V-EX, V-PROSE, the mapping and every SD decision. All remain proposals. The vocabulary is not broadened.

**Effect on earlier outcomes.** Of the 27 Revision 1 synthetic cases, none changes result. One record changes: S18's precision note now names each occurrence's declaration with its id. None of the hash-verified local worked examples changes, under P0 or P1, in result or in any recorded occurrence (Appendix A.3, Parts 2 and 3).

### 0.2 Revision 3 corrections

The owner reproduced both gaps in Revision 2's committed diagnostic. This session reproduced them again against the pinned Revision 2 file (hash checked) before repairing them; see Appendix A.5, Part 1.

| # | Revision 2 gap | Revision 3 repair |
|---|---|---|
| R3-1 | **Visibility depended on where the hiding style sat.** A fact styled `display:none` on itself gave `VERIFIED` under "In millions"; the same style on its enclosing span gave `UNKNOWN` (`NOT_DISPLAYED`) | The fact itself and every ancestor are checked (§4.1). A hidden occurrence keeps its transformation check but is never presentation evidence. New cases: hidden-only (on the fact, on a parent, `visibility:hidden`, the `hidden` attribute) and mixed visible and hidden occurrences (S30 to S30h) |
| R3-2 | **The transformation boundary was not enforced.** `sign="bogus"` was treated as positive. `ixt:num-dot-decimal` was recognized by prefix spelling, even with `ixt` bound to an unrelated namespace. "1,2,3" became 123 once commas were stripped | Namespace bindings are retained. Formats, the fact element, concepts, contexts and units are identified by namespace URI plus local name. The supported boundary is explicit (§3, B5): one namespace-qualified format and two lexical subsets, refused before any normalization. `sign` must be absent or `-`. Anything else is a recorded limitation, never a verification (S31 to S34) |

**A dependency, stated rather than filled in.** The Inline XBRL transformation registry and specification were not read, and nothing was fetched. So nothing is attributed to a format beyond what the local filings show. The supported subset is corroborated only on observed forms: in the three local filings, every supported numeric fact present in the SEC-generated instance transforms to exactly the instance's value (5,056 of 5,056; Appendix A.5, Part 4). That is consistency with observed markup, not the registry's definition. Two formats supported in Revisions 1 and 2 are now unsupported: `ixt:numdotdecimal`, which is absent from the local bindings, and `ixt:fixed-zero`, whose content rules are not established. A zero count could not pass IS-13Cb in any case.

**What Revision 3 does not change:** Revision 2's four repairs, the claim, the vocabulary, P0 and P1, V-EX, V-PROSE, the mapping and every SD decision. All remain proposals.

**Effect on earlier outcomes.** Of the 46 Revision 2 synthetic cases, run with the namespace bindings the local filings use, none changes result. One record changes: S12's unsupported-format reason now names the format's namespace. Without any bindings, every fixture is `UNKNOWN`, because nothing binds. None of the hash-verified local worked examples changes, under P0 or P1, in result or in any recorded occurrence (Appendix A.5, Parts 2 and 3).

### 0.3 Revision 4 corrections

> **Corrected 2026-10-24 (SD-11, Revision 6; §15).** This section's "VISIBLE", "visible" and "presentation evidence" mean source-text eligibility under the extraction policy. They never established that text was displayed (§15.2).

The owner reproduced four cases against Revision 3. This session reproduced them again against the pinned `scale_check_r3.py` (hash checked) before repairing them; see Appendix A.7, Part 1.

| # | Revision 3 behaviour | Revision 4 |
|---|---|---|
| V1 | A heading cell "In millions" styled `display:none`, above a visible fact at scale 6, gave `VERIFIED` | Known-hidden text is not presentation evidence: `UNKNOWN` (`NOT_DECLARED`), with the hidden heading recorded as excluded |
| V2 | The same heading in a hidden caption gave `VERIFIED` | The same: `UNKNOWN` |
| V3 | A fact containing `1<span style="display:none">00</span>` was treated as displaying "100" and gave `VERIFIED` | The transformation text ("100") and the displayed text ("1") are kept distinct. A non-visible numeral fragment gives `NUMERAL_NOT_ESTABLISHED` (`UNKNOWN`). The hidden fragment is never stripped to treat the remainder as the value (S37, S37b) |
| V4 | A stylesheet rule `#f1{display:none}`, with no class attribute, left `f1` `VERIFIED` | Any stylesheet, script or event-handler attribute makes every fragment's visibility undetermined (`UNKNOWN`), whatever its selectors (S38 to S38e) |

**The shared defect, and the repair (R4-1).** In each case, "not detected as hidden" was being used as established presentation. Revision 4 replaces it with a bounded presentation-evidence contract (§4.1). Every text fragment that could be presentation evidence is `VISIBLE`, `HIDDEN` or `UNDETERMINED` under an explicit supported-styling subset:
- the fact and each of its numeral fragments;
- headings, captions, labels, footnotes and in-text scale words.

Only `VISIBLE` text is presentation evidence. Known-hidden text neither supports nor contradicts a visible occurrence. `UNDETERMINED` text blocks `VERIFIED`, including any fall-through to V-PROSE. Revision 3's `VISIBILITY_UNDETERMINED` rule, which applied only to class attributes, is superseded.

**A consequence for the local evidence.** Each of the three local inline filings ends with one `<script>` element. Under the strict contract, every local occurrence is therefore `UNDETERMINED` (`SCRIPT_PRESENT`), and every worked example becomes `UNKNOWN`. The committed collection manifest records each collected file as exactly 117 bytes larger than the filing index's document size, and the script element is exactly those 117 bytes, immediately before `</body>`. These facts are consistent with delivery insertion. *(Corrected in Revision 5, §0.4: Revision 4 called them "byte evidence that the script was added in delivery". They do not establish that insertion occurred, or that the remaining bytes equal the filed document.)* Setting such a script aside is an **unapproved modelling assumption, A-SCRIPT (SD-10)**. Under it, every inline style on the local evidence chains is within the supported subset, and every worked example gives Revision 3's result.

**What Revision 4 does not change:** the repairs of Revisions 2 and 3, the claim's other parts, the vocabulary, P0 and P1, V-EX, V-PROSE, the mapping, and every SD decision. All remain proposals.

**Effect on earlier outcomes:**
- **Revision 3 synthetic cases:** none of the 73 changes result. Nine records change. Hidden facts now carry an explicit reason (`FACT_HIDDEN`) and no displayed text, and S30h's reason is now `STYLESHEET_PRESENT`.
- **Worked examples, strict default:** 7 of 9 comparisons change. MCD `f-228`, MCD `f-113` and JNJ `f-145`, under P0 and P1, and the WMT occurrence change to `UNKNOWN` (`VISIBILITY_UNDETERMINED`, `SCRIPT_PRESENT`). JNJ `f-152` stays `UNKNOWN`.
- **Worked examples, A-SCRIPT:** none of the 9 changes (Appendix A.7).

### 0.4 Revision 5 corrections

| # | Revision 4 | Revision 5 |
|---|---|---|
| R5-1 | **P1 bypassed the visibility safeguard.** The owner's case at `2bc4daa`: a table heading "In thousands" styled `opacity:0`, a visible row "Issued [fact 100, scale 6] million shares", candidate 100000000. P0 gave `UNKNOWN`. P1 gave `VERIFIED`, although the recorded declarations included `VISIBILITY_UNDETERMINED`, because P1 chose the IN declaration and ignored the TABLE scope. This contradicted §4.1 | **Visibility eligibility is applied before precedence.** Undetermined evidence in any scope blocks under P0 and P1 alike (`VISIBILITY_UNDETERMINED`). P1 then resolves scope precedence only among eligible, visible declarations. Tested under P0 and P1, with the declarations reversed, in a ROW cell, and with visible and known-hidden controls (S41 to S42d). Reproduced against the pinned Revision 4 file (hash checked) before repair (Appendix A.9, Part 1) |
| R5-2 | **The script-provenance inference overreached.** Revision 4 described a 117-byte script, a 117-byte excess over the filing index's document size, and its placement before `</body>` as "byte evidence that the script was added in delivery", and wrote that the byte evidence "holds" | **Corrected throughout** (§0.3, §4.1, §9, §11, SD-10, A.6 and A.7, the diagnostic and the PR description). These facts are *consistent with* delivery insertion. Without an independently verified original or equivalent provenance evidence, they do not establish that insertion occurred, or that the remaining bytes equal the filed document. Revision 4's outputs keep the old wording as history |

**A-SCRIPT, restated (SD-10; still unapproved).** It is an explicit modelling assumption, not a provenance finding:
- **The artifact analyzed:** the collected document exactly as hashed in the pilot's collection manifest, with one script element assumed to have no effect on presentation. Nothing is stripped. It is not the filed document, and results under it describe only that collected artifact under that assumption.
- **The precondition**, a necessary condition for applying the assumption and never evidence for it: exactly one script element, immediately before `</body>`, whose byte length equals the collected file's excess over the filing index's document size.
- **What the precondition does not establish:** the script's origin or harmlessness; that the remaining bytes equal the filed document; historical public availability; or any permission to ignore executable content generally.

**What Revision 5 does not change:**
- the strict default, under which all three local filings are `UNDETERMINED` (`SCRIPT_PRESENT`) and every worked example is `UNKNOWN`;
- the styling subset, which is not expanded;
- the accepted source observations;
- every other rule and every SD decision, all of which remain proposals.

No script is stripped and coverage is not repaired.

**Changed results:**
- **The new cases (S41 to S42d):** Revision 4 gave `VERIFIED` for S41b and S41e under P1; Revision 5 gives `UNKNOWN`.
- **Revision 4 synthetic cases:** none of the 97 changes result. One record changes: S36d's reason now says the undetermined evidence blocked before precedence.
- **Hash-verified worked examples:** none of the 18 comparisons (strict and A-SCRIPT, P0 and P1) changes, in result or record (Appendix A.9).
- **Real candidates:** no eligible real candidate has been tested.

## 1. The question, and the exact claim

**The question.** What evidence and deterministic rules would establish that a candidate period-end common-share count has been interpreted at the scale the issuer actually presented?

> **Corrected 2026-10-24 (SD-11, Revision 6; §15).** The current proposed claim is the narrowed C-SV of §15.2: markup-level declaration consistency, with "eligible" meaning source-text eligible. The Revision 4 wording below is preserved as history. Its "displayed" and `VISIBLE` never established visibility.

**The claim the check establishes (C-SV), for one candidate fact k** (Revision 4 wording, superseded by §15.2). All of the following hold:
1. **Binding:** k is bound to one or more inline facts in the same filing's inline document, with the same concept, entity, period, dimensions (none) and unit (§3).
2. **Transformation:** for every bound inline occurrence, the value obtained from its transformation text (all of its content), its transformation format, its `scale` and its `sign` equals k's value exactly (§3, B5).
3. **Presentation:** at least one occurrence is displayed, and for every displayed occurrence (R4-1):
   - its visibility, and that of every one of its numeral fragments, is established as `VISIBLE` under the supported subset of §4.1, so its displayed numeral is its transformation text;
   - the presentation declarations that apply to it under §4, using only `VISIBLE` text and selected before any comparison, state exactly one scale;
   - no applicable evidence has undetermined visibility;
   - that scale equals the occurrence's `scale` attribute.

**In plain terms** (Revision 1 wording, preserved): the number the engine would read is the number the issuer's own presentation tells a reader, at the magnitude that presentation states. *(Corrected by SD-11: the check establishes agreement with declarations selected from the identified source artifact, not what a reader is told or sees; §15.2.)*

**What the check cannot establish:**
- **How a page renders.** The visibility contract (§4.1) is a stated subset, not a rendering. Outside the subset the result is `UNKNOWN`, never established presentation.
- **That the presentation is accurate.** If the issuer's heading and its `scale` attribute are both wrong in the same way, the check still passes. It verifies declarations, not truth (QD-5).
- **That the count is the right quantity.** The concept, the entity binding to the issuer and the priced security (IS-13Ca), the single class (IS-12C), and whether the count is the common-equity claim being valued (IS-11, IS-5, IS-9, IS-10, C5, C6) are separate conditions.
- **Agreement, split basis or events.** Agreement among candidates (IS-13Cc), split-basis compatibility (IS-13Ce) and events in (E, d] (IS-13Cf, QD-6) are not tested.
- **Precision.** Precision is governed by QD-4 and never enters this check (§3, B7).
- **Suitability.** It establishes nothing about the count's economic suitability, timeliness or dilution. It is not a `SUITABLE` determination of any kind.
- **The issuer's intent, or why a contradiction exists.** A contradicted result says which declarations disagree, never which magnitude is correct.

## 2. Where the check sits in the approved contract

| Approved element | Relation to this RFC |
|---|---|
| IS-13Cd (share-denominator RFC §3.1) | `PASS` "verified by the approved method (QD-5)"; `FAIL` "a scale contradiction is established"; `UNKNOWN` "no approved method, or its inputs are absent". This RFC proposes the method and the mapping (§7) |
| P-1, the only candidate path (QD-8) | Candidates are non-dimensional `us-gaap:CommonStockSharesOutstanding` facts at instant E in 10-K, 10-K/A, 10-Q or 10-Q/A filings, visible at T. This RFC adds a required input: the inline document of each candidate's filing |
| P-4, rescaling not admissible (QD-8) | Preserved. The scale a presentation states is compared with the tag; it is never used to compute, correct or replace a value |
| QD-4, precision | Preserved. `decimals` stays a QD-4 matter (IS-13Cb). It is recorded here, never tested or used to infer scale |
| "The scale attribute, presentation units and declared unit are never inferred from one another (D-1)" (share-denominator RFC §3.3) | Preserved. Each is read from its own markup; the check only compares them |
| IS-15, `RESEARCH_AS_OF(T)` | Preserved (§8) |
| AC-9 outcomes | IS-13Cd is an IS condition, so its reasons belong to O-2's accounting category. No new status or category is introduced |

## 3. Binding the candidate to its filing and presentation

**Three different things, kept apart:**

| Thing | Where it is in the markup | What it means | Role here |
|---|---|---|---|
| **XBRL value transformation** | The inline fact's displayed content, its `format` (a QName resolved through the in-scope namespace bindings), and its `scale` and `sign` attributes | How the tagged value is computed from what is displayed: value = sign × parse(content) × 10^scale | Recomputed within the supported boundary only, and compared with the candidate's value exactly (B5) |
| **Presentation declaration** | Headings, captions, row labels, column headers, footnotes and in-text words such as "million" | What the issuer tells a reader about the magnitude of the displayed numbers | Selected by §4 and compared with `scale` |
| **Reported precision** | `decimals` (or a `precision` attribute) | How accurate the issuer says the value is | Recorded only. Governed by QD-4; never a scale signal. MCD's `decimals="1"` on a fact under a "millions" heading (D-1) shows that the two can diverge |

**Why the transformation check is not trivial.** Within an inline document, the tagged value *is* the transformation of the displayed content, by construction. The check has content when the candidate comes from another representation: an XBRL instance, or an API record without fact ids or `decimals`. It then establishes that the candidate's value is the transformation of a specific displayed occurrence.

**Binding steps, all required:**
- **B1 Document.** The inline document (or every document of the inline document set) of the candidate's own accession, with its content hash recorded. A different filing, a later amendment or an earlier year is never substituted. Unavailable → `INLINE_PRESENTATION_UNAVAILABLE`.
- **B2 Fact.** When the candidate carries a fact id (as SEC-generated instances do), the inline fact with that id must exist, be a `nonFraction` element in the Inline XBRL namespace observed locally (`http://www.xbrl.org/2013/inlineXBRL`), carry the candidate's concept as a namespace URI plus local name, and be an occurrence under B3 and B4. Elements and concepts are never identified by prefix spelling (R3-2): an `ix` prefix bound elsewhere, or a concept prefix bound to another taxonomy namespace, does not bind. Otherwise → `BINDING_FAILED`. Without an id, every inline fact matching B3 and B4 is an occurrence, and the binding is recorded as by key only.
- **B3 Context.** The inline context has the same entity identifier and scheme, the instant E and no segment or scenario. A dimensional context → `BINDING_MISMATCH`. Entity binding to the issuer's CIK and the priced security stays IS-13Ca's; B3 checks only that the two representations describe the same context. *(Revision 7, R7-1: a `contextRef` identifier with more than one definition in the document, identical or not, cannot establish an unambiguous binding. Every definition is kept, and an occurrence that refers to it is refused (`DUPLICATE_CONTEXT_ID`) before any definition is used, whatever the document order; §16.2.)*
- **B4 Unit.** The `unitRef` resolves to a unit whose single measure, resolved through its namespace bindings, is `shares` in the XBRL instance namespace. Contexts and units are likewise identified by namespace (R3-2). *(Revision 7, R7-1: a duplicated unit identifier is refused in the same way (`DUPLICATE_UNIT_ID`). Distinct identifiers with equivalent definitions remain usable; §16.2.)*
- **B5 Transformation.** For every occurrence, recompute the value from its content, `format`, `scale` and `sign`, and compare it with the candidate's value. The arithmetic is exact and independent of any ambient precision setting (R2-1): the parsed coefficient's decimal exponent is shifted by `scale`, which may be negative, and `sign="-"` flips the sign without rounding. A `scale` that is not an integer is `SCALE_MALFORMED`, recorded as a limitation (`UNKNOWN`), never a failure of the check itself (R2-4). Unequal for the bound occurrence → `TRANSFORMATION_MISMATCH`; unequal for another occurrence → `DUPLICATE_VALUE_CONFLICT`, which also bears on IS-13Cc. **The supported transformation boundary (R3-2), checked in this order before any normalization:**
  - **Format.** Absent, or exactly the namespace-qualified pair (`http://www.xbrl.org/inlineXBRL/transformation/2020-02-12`, `num-dot-decimal`), the binding the three local filings use. The prefix spelling is irrelevant. A format that is not a prefixed QName → `FORMAT_QNAME_MALFORMED`. An unbound prefix → `FORMAT_PREFIX_UNBOUND`. Any other namespace or local name → `UNSUPPORTED_FORMAT`, including `ixt:numdotdecimal` and `ixt:fixed-zero`, which Revisions 1 and 2 accepted.
  - **Lexical form.** With no format: ASCII digits with an optional `.` and digits. With `num-dot-decimal`: the same, or digits in comma groups of three (a first group of one to three digits), with an optional `.` and digits. The form is tested on the displayed text before any separator is removed, so "1,2,3", "12,34", "1 234", "1,234." and non-ASCII digits are `UNSUPPORTED_LEXICAL_FORM`. Only a supported form has its commas removed.
  - **Sign.** Absent or exactly `-`. Anything else, including an empty value → `SIGN_MALFORMED`.
  - **Scale.** An optional `-` and ASCII digits; otherwise `SCALE_MALFORMED` (R2-4).

  Each failure makes that occurrence unsupported and the candidate `UNKNOWN`, with the reason kept. **The registry dependency.** The transformation registry was not read. So this boundary is defined by observed local markup, and the survey in Appendix A.5 (Part 4) corroborates it on observed forms only. Supporting any further format or form needs the registry text, or an explicit owner decision. No tolerance applies.
- **B6 Occurrences.** All inline facts with the same concept, an equivalent context and the same unit form the candidate's occurrence set. Repeated facts within one filing are one evidence family, never corroboration (as in share-denominator RFC §3.1).
- **B7 Precision.** Every occurrence's `decimals` is recorded individually with its identity, as given or as `ABSENT` (R2-4). Differing declarations are noted (`DIFFERING_PRECISION_DECLARATIONS`), and absent ones are noted (`PRECISION_ABSENT`). Neither is resolved here: precision's validity is the separate QD-4 condition (IS-13Cb). Precision never changes the scale outcome.

**Presentation evidence is the inline document only.** Label and presentation linkbases exist locally for three filings, but this proposal does not use them: label semantics would be an interpretation that QD-5 did not approve. Using them is an alternative for the owner (§10).

## 4. Presentation declarations: select, then validate

**The anti-agreement rule.** Which declarations apply to an occurrence is decided from document structure and a closed vocabulary only, before the occurrence's `scale` or value is looked at. The comparison never chooses among declarations. When applicable declarations disagree, the result is a conflict, never "the one that agrees". No magnitude plausibility test is used (`SV-B` stays rejected).

### 4.1 The presentation-evidence contract (R4-1) and display zones

> **Corrected 2026-10-24 (SD-11, Revision 6; §15).** The Revision 4–5 wording below is preserved as history. Read `VISIBLE` as *source-text eligible*: not excluded by a recognized construct, and not of undetermined eligibility. It never means displayed. The element rules are revised by R6-4 (§15.4):
- `visibility:hidden` is inherited and can be overridden by a descendant;
- the `hidden` attribute, `!important`, an `xml-stylesheet` processing instruction and the non-rendered elements make eligibility undetermined;
- SD-9's font-size and colour assumptions are **not adopted**.

**Scope.** The contract governs every text fragment that could be presentation evidence:
- the occurrence and each of its numeral fragments;
- every heading, caption, label, row stub, column header and footnote in the occurrence's scopes (§4.2);
- every in-text scale word.

Each fragment has the visibility of its nearest element, under the rules below.

**Document boundary.** A document containing a stylesheet (a `style` element, or a `link` with `rel="stylesheet"`), a `script` element, or any event-handler attribute (`on…`) is outside the supported subset. Every fragment in it is `UNDETERMINED`, whatever the selectors or code, because their effect on rendering is not evaluated. The one exception is the unapproved modelling assumption A-SCRIPT (SD-10). It disregards one script under a stated assumption, and never establishes that the script is harmless or absent from the filed document (R5-2).

**Element rules**, from the root down. A fragment is `HIDDEN` if it, or any ancestor:
- is `ix:hidden` (by namespace);
- is a non-rendered element (`head`, `title`, `script`, `style`, `noscript` or `template`);
- has the `hidden` attribute;
- carries an inline `display:none`, `visibility:hidden` or `visibility:collapse`.

Otherwise it is `UNDETERMINED` if any element on its chain carries an inline style outside the **supported styling subset**:
- **any value:** `font-family`, `font-weight`, `font-style`, `text-align`, `vertical-align`, `text-decoration`, the `border` properties, `border-collapse`, `page-break-before` and `-after`, `color` and `background-color`;
- **constrained:**
  - `display` only with a listed rendering value (`block`, `inline`, `inline-block`, the `table` family, `list-item`);
  - `visibility:visible`;
  - `position` only `static` or `relative`;
  - `font-size` a positive length;
  - the `padding`, `margin`, `width`, `height`, `line-height`, `text-indent`, `top` and `bottom` families only with non-negative, recognized lengths;
- **every other property or value**, and any unparseable style, is outside the subset. That includes `opacity`, `overflow`, `clip`, `transform`, absolute positioning, negative lengths, zero font size and SEC extension properties.

A fragment whose nearest text colour equals its nearest background colour, exactly as written, is also `UNDETERMINED`. Otherwise it is `VISIBLE`.

**What the subset assumes, stated rather than hidden (SD-9):**
- a positive font size is legible;
- a text colour that differs from the background colour as written is visible.

Neither is a rendering judgement. The subset is a proposal, chosen to admit the inline styling observed in the three local filings while refusing styling that can move, shrink or conceal text.

**How visibility is used:**
- **Fact `HIDDEN`:** zone `HIDDEN`, `NOT_DISPLAYED`. Its value is still checked under B5, and it is never presentation evidence.
- **Fact `UNDETERMINED`:** `VISIBILITY_UNDETERMINED`. It blocks `VERIFIED` and is never presentation evidence.
- **Fact `VISIBLE`, but any numeral fragment `HIDDEN` or `UNDETERMINED`:** `NUMERAL_NOT_ESTABLISHED`. The transformation text and the displayed text are kept distinct, and a hidden fragment is never stripped to treat the remainder as the value.
- **Evidence text.** Declarations, zones, IN words and unresolved scale wording are read from `VISIBLE` text only. Known-hidden scale wording is recorded as excluded (`EXCLUDED_HIDDEN`) and neither supports nor contradicts. Any non-blank `UNDETERMINED` text in an occurrence's scopes makes the occurrence ambiguous (`VISIBILITY_UNDETERMINED`). It is never skipped, and so never lets selection fall through to `NOT_DECLARED` or V-PROSE. **This eligibility test runs before any precedence rule, under P0 and P1 alike (R5-1).**

Each occurrence is placed in exactly one zone:

| Zone | Definition |
|---|---|
| `HIDDEN` | The fact is `HIDDEN` under the contract above |
| `UNDETERMINED` | The fact is `UNDETERMINED` under the contract above |
| `NUMERAL_NOT_ESTABLISHED` | The fact is `VISIBLE`, but a numeral fragment is not |
| `DATA_CELL` | In a table cell whose other `VISIBLE` text, once the occurrence's own text is removed, has no letters (only signs, parentheses, currency symbols, dashes and footnote markers) |
| `TABLE_TEXT` | In a table cell with other words, for example a balance-sheet stub such as "issued – 1,660.6 million shares" |
| `PROSE` | Outside any table |

### 4.2 Declaration sources and scopes

| Scope | Source | Applies to |
|---|---|---|
| **IN** | A scale word ("thousand(s)", "million(s)", "billion(s)") immediately following the occurrence's numeral, in the same cell or block | `TABLE_TEXT` and `PROSE` |
| **ROW** | A declaration in another cell of the occurrence's own table row, or in a parenthesized segment of the occurrence's own cell. The own cell is also checked for unresolved scale wording (R2-3) | Occurrences in that row |
| **BLOCK** | For a `PROSE` occurrence, its own innermost block (paragraph): its parenthesized declarations, and any unresolved scale wording (R2-3) | That prose occurrence |
| **TABLE** | A declaration in any other cell of the same table, at any position, and any declaration in the table's caption region | Occurrences in that table |

**The caption region** is the text between the nearer of the previous table's end and the previous page-break element, and the table's start. Only pure-text units count: innermost block elements outside tables that contain no inline facts.

**What counts as a declaration.** A text unit, or a parenthesized segment within it, whose whole normalized text parses under §4.3. A parenthesized segment, or the rest of a pure-text unit, that contains a scale token but does not parse → `UNRECOGNIZED_DECLARATION`, which makes the occurrence ambiguous. Footnote text is treated the same way: a footnote inside the table is a TABLE-scope declaration whether or not a marker links it, so an unlinked footnote can only add a conflict, never be silently ignored.

**Attached and unresolved scale words (R2-3).** In an occurrence's own cell or prose block, a scale word immediately preceded by a numeral, tagged or not, belongs to that numeral: it is that numeral's IN word, and for any other numeral it is not a declaration ("$5 million"). Any other scale word outside a parsed parenthesized declaration is `UNRESOLVED_SCALE_WORDING`, for example "Shares outstanding, in millions: …". It makes the occurrence ambiguous, and is never skipped to reach a literal default.

### 4.3 The closed vocabulary (proposed)

Text is lower-cased and whitespace-normalized. One layer of outer parentheses and a trailing "(Note n)" are removed.

**Grammar:** `[noun] in <thousands | millions | billions> [of shares] [, except <items>]`.

**Main noun:**

| Noun | Class | Effect on a share count |
|---|---|---|
| none ("In millions") | `GENERAL` | Applies, at its scale |
| "shares", "number of shares", or "… of shares" | `SHARES` | Applies |
| "dollars", "$" | `MONETARY` | Does not apply |
| a noun containing "share(s)" with a qualifier, e.g. "treasury stock shares" | `QUALIFIED_SHARES` | Ambiguous (`QUALIFIED_SHARE_NOUN`). Whether a qualified noun covers a given concept is a label interpretation |
| any other noun, e.g. "amounts" | `UNRESOLVED_NOUN` | Ambiguous. "Amounts" may or may not include share counts |

**Exception items:**

| Item | Effect |
|---|---|
| "per share", "per share data / amounts / information" | Excludes per-share amounts only. Share counts are unaffected (**V-PS**) |
| "share", "shares", "share data", "share amounts", "share information", "number of shares" | Excludes share counts from the main scale. Without its own assignment, the excluded share counts are read as presented in full, at scale 0 (**V-EX**). With a `SHARES` main noun, the phrase contradicts itself → ambiguous |
| "<noun> in <scale>" | An assignment, classed by its noun as above. A `SHARES` assignment governs share counts within this phrase; a qualified or unresolved noun is ambiguous. **Every item is kept (R2-2).** Two `SHARES` assignments with different scales make the phrase ambiguous (`CONFLICTING_ASSIGNMENTS`), whatever their order and whichever agrees with the tag. Identical repeated assignments collapse to one. Every problem in a phrase is reported, not only the first |
| anything else | `UNRESOLVED_EXCEPTION` → ambiguous |

**V-PROSE (an unapproved choice, SD-4).** A prose numeral with no adjacent scale word, no applicable declaration in its own block, and no unresolved scale wording there, is read at scale 0. A declaration or unresolved wording in the block is always considered first (R2-3).

**Unlisted wording**, such as "(000s omitted)", "$000" or "in 000's", is `UNRECOGNIZED_DECLARATION`, never guessed. Extending the vocabulary would need a decision.

### 4.4 Selection

For each displayed occurrence:
1. Collect the declarations of every scope that applies to its zone (§4.2), each with its source text and scope.
2. Drop `MONETARY`-only declarations (they do not apply to share counts). Keep them in the record.
3. If any remaining declaration is ambiguous or unrecognized → `AMBIGUOUS`, with every reason.
4. Take the set of declared scales. More than one → `AMBIGUOUS (CONFLICTING_DECLARATIONS)`.
5. None → `NOT_DECLARED` (`PRESENTATION_SCALE_NOT_DECLARED`). The exception is `PROSE` under V-PROSE, which reads scale 0, and only after steps 1 to 4 found nothing in its IN and BLOCK scopes.

### 4.5 Precedence between scopes: P0 (recommended) or P1

- **P0, no precedence (recommended).** Steps 3 and 4 run over every applicable scope. A row stub "(in thousands)" under a table heading "(In millions)" is a conflict (synthetic S6), and so is an in-text "billion" under an "In millions" heading (S7b). This follows the approved practice that "a conflict is never resolved by recency, precision, document order or source rank" (share-denominator RFC §3.3). Its cost is coverage.
- **P1, a fixed specificity order.** IN governs, then ROW (or, for prose, BLOCK), then TABLE. The first scope with an applicable declaration decides, and less specific scopes are recorded but not applied (S6b, S7c). The order is fixed in advance and never chosen per case. Two disagreeing declarations in the governing scope still conflict (S20). It relies on a drafting convention that no source read here establishes. **P1 resolves precedence only among eligible evidence (R5-1):** undetermined evidence in any scope, including a less specific one, blocks before the governing scope is chosen (S41b, S41e). Known-hidden evidence is excluded before precedence, so it can never govern (S42d).

### 4.6 Validation

Only after selection: the declared scale is compared with the occurrence's `scale` attribute (absent means 0). Equal → `CONSISTENT`; unequal → `CONTRADICTED`. Nothing else is compared, and nothing is adjusted.

## 5. Missing, ambiguous and contradictory evidence; repeats; precision; multiple presentations

**Every reason is kept.** Each occurrence keeps its own record: identity, zone, displayed text, `scale`, `decimals`, every declaration with its scope and source text, its status and its reasons. Records are never keyed by filing alone, and the report does not depend on document order (as in share-denominator RFC §3.1). This is diagnostic bookkeeping, not a schema.

**Candidate result (proposed, strict):**

| Condition, checked in order | Result |
|---|---|
| Any binding, transformation or duplicate-value failure (B2 to B5) | `UNKNOWN` |
| Any displayed occurrence `CONTRADICTED` | `CONTRADICTED`. A consistent occurrence never overrides a contradicted one (S10b) |
| No displayed occurrence (all `HIDDEN`) | `UNKNOWN` (`NOT_DISPLAYED`; S9, S30 to S30d) |
| Every displayed occurrence `CONSISTENT`, with no `VISIBILITY_UNDETERMINED` or `NUMERAL_NOT_ESTABLISHED` occurrence | `VERIFIED`. Hidden occurrences are recorded; they carry no presentation, and their values are already bound by B5, so a hidden duplicate with another value still blocks (S30f), and a hidden occurrence can neither contradict (S30e) nor rescue (S30g) |
| Otherwise (any `AMBIGUOUS`, `NOT_DECLARED`, `VISIBILITY_UNDETERMINED`, `NUMERAL_NOT_ESTABLISHED` or unsupported occurrence) | `UNKNOWN`, naming each occurrence and reason (S11, S37, S38) |

**Particular cases:**
- **Missing presentation evidence.** No inline document → `UNKNOWN`. A hidden-only fact → `UNKNOWN`. No applicable declaration → `UNKNOWN`. None of these is treated as evidence of scale 0, except V-EX and V-PROSE where approved.
- **Ambiguous or contradictory presentation evidence.** Conflicting declarations, unresolved nouns and unrecognized wording → `UNKNOWN`. A contradiction between the selected declaration and the tag → `CONTRADICTED`.
- **Repeated facts.** Each occurrence is evaluated in its own display context. Equal values are one evidence family. Unequal values are `DUPLICATE_VALUE_CONFLICT` and stay visible to IS-13Cc.
- **Differing or absent precision.** Recorded per occurrence and not resolved (S18, S28, S28b). It never changes the result; its validity is QD-4's.
- **Malformed metadata.** A malformed `scale` makes that occurrence `UNSUPPORTED` (`SCALE_MALFORMED`) and the candidate `UNKNOWN`, with the reason kept (S27).
- **Multiple presentations at different scales** (for example a balance-sheet stub in full and a note table in thousands) are not a defect. Each is checked against its own declarations, and both must be consistent.
- **Multiple candidates in K(E, T)** (for example a 10-K and a later 10-Q comparative). Each candidate is checked against its own filing's inline document. IS-13Cd is `PASS` only if every bound candidate is `VERIFIED`; `FAIL` (if SD-6 is approved as recommended) if any is `CONTRADICTED`; otherwise `UNKNOWN`. A candidate whose inline document is unavailable keeps IS-13Cd `UNKNOWN`. It is never dropped to let the others pass.

## 6. Separation from other conditions; what is never done

**Not part of this check, and unchanged:**
- split-basis compatibility and the presentation basis date b (IS-13Ce);
- events in (E, d], the absence-of-event standard and NC-2's `EMPTY_WINDOW` (IS-13Cf, QD-6);
- agreement among candidates (IS-13Cc);
- entity binding to the issuer and the priced security (IS-13Ca);
- class (IS-12C), instruments outstanding at E (IS-11) and dilution;
- the bridge (IS-9, IS-10, C5, C6) and economic suitability.

A `VERIFIED` result waives none of them.

**Never done, under any outcome:**
- no rescaling of the valuation denominator, and no "corrected" value from a contradicted tag (P-4);
- no fallback to another fact, concept, date, filing, dimensional member, cover-page count or the weighted-average proxy;
- no tolerance: comparisons are exact;
- no magnitude bound or plausibility judgement (`SV-B`);
- no inference of scale from `decimals`, from other quantities, or from what would make numbers agree;
- no inference of the issuer's intent, or of the cause of any contradiction.

## 7. Outcomes and their mapping to the approved contract

| Check result | IS-13Cd | Comparison (AC-9) | Needs a further owner decision? |
|---|---|---|---|
| `VERIFIED` for every bound candidate | `PASS` | IS-13Cd satisfied. O-1 still needs every other condition | Yes: approval of these rules as "the approved method" (SD-1 to SD-5, SD-7, SD-8) |
| `CONTRADICTED` for any bound candidate | **`FAIL`, proposed:** the IS-13Cd row's "a scale contradiction is established" | O-2, accounting category, reason `SCALE_CONTRADICTION_ESTABLISHED`, with every declaration kept | **Yes (SD-6).** The alternative is `UNKNOWN`, by analogy with IS-13Cb, where defective evidence "is not an established wrong count". `FAIL` here asserts only that the filer's own declarations contradict the tag, not which magnitude is right |
| Ambiguous (including conflicting assignments, unresolved scale wording and undetermined evidence text), not declared, not displayed, visibility undetermined (including a stylesheet, script or event handler, or styling outside the subset), a numeral not established, an unsupported or unbound format, an unsupported lexical form, a malformed sign or scale, a binding failure (including a namespace mismatch), a transformation failure, inline document unavailable | `UNKNOWN`, naming each reason | O-2, accounting category | Only confirmation that "its inputs are absent" covers inputs that exist but do not establish a scale |

**The mapping changes nothing else.** It introduces no new status, outcome or reason category. NC-E, R-6, the identifiability pass-through and the separation of the three outputs are unchanged.

## 8. Point in time

- The inline document is part of the candidate's own filing, so its public availability is that filing's conservative bound. Under `RESEARCH_AS_OF(T)` (IS-15), it is visible exactly when the candidate is.
- A later amendment's presentation is a separate filing. It is evaluated only as its own candidate, and never re-scores an earlier one.
- A later cutoff is a separate, append-only evaluation. No replay-mode comparison is proposed.

## 9. Evidence used, and how it is labelled

**Accepted source observations (owner disposition of 2026-10-23; narrow documentation only):**
- **D-1 (MCD):** the 2025 weighted averages are displayed under a "millions" header while their tags carry unscaled values (713.4 and 716.4 shares), and the increment tag has `scale="6"`.
- **D-3 (WMT):** the single dimensional fact `f-367`, 7,969 million shares at 2026-01-31, in the "Common Stock / Shares" balance cell.

Both carry their limits: no inference of intent, no value corrected, whole-component semantics qualified. D-5 (the JNJ increment rows) and PILOT-POST-1 (the JNJ antidilutive rows) are **not used**.

**This RFC's own readings (unapproved interpretations).** The worked examples in Appendix A are outputs of the proposed rules on local markup, read by the drafting session, unblinded. They are not accepted observations, adjudications or canonical claims. None of the facts is a P-1 candidate: no local inline document contains a non-dimensional `CommonStockSharesOutstanding` at E. The outputs classify none of the 153 pending Stage 1 items or PILOT-POST-1, and infer no cause.

**Summary of the worked examples** (full output in Appendix A):

| Filing, fact | What the rules produce, and why |
|---|---|
| MCD `CommonStockSharesIssued` `f-228` | `VERIFIED`. The stub text "issued – 1,660.6 million shares" (IN, 6) and the table heading "In millions, except per share data" (TABLE, 6) agree with `scale="6"` |
| MCD `WeightedAverageNumberOfDilutedSharesOutstanding` `f-113` (D-1's fact) | `CONTRADICTED`. The table heading declares millions under V-PS, and the tag's `scale` is 0. This restates D-1's accepted description in the rule's terms. It does not say why, or which magnitude is right |
| WMT `CommonStockSharesOutstanding` `f-367` (D-3's fact) | The occurrence is `AMBIGUOUS`: "(Amounts in millions)" has an unresolved noun. The fact is dimensional, so as a candidate it is refused before IS-13Cd (P-2) |
| JNJ `CommonStockSharesIssued` `f-145` | `VERIFIED`. The balance-sheet stub shows the full count under the caption "(Dollars in Millions Except Share and Per Share Amounts)" (V-EX gives 0), and a prose duplicate `f-1844` is literal (V-PROSE). Both match `scale="0"` |
| JNJ `TreasuryStockCommonShares` `f-152` | `UNKNOWN`. The balance-sheet occurrence is consistent (V-EX), but its duplicate `f-1841` in the treasury-stock note sits under "(Amounts in Millions Except Treasury Stock Shares in Thousands)", whose qualified noun is ambiguous. Strict aggregation blocks |

**Revision 2 changes no worked example**, under P0 or P1, in result or in any recorded occurrence (Appendix A.3, Part 3).

**Revision 4 changes them under the strict default.** Each local filing contains a script, so every worked example becomes `UNKNOWN` (`VISIBILITY_UNDETERMINED`, `SCRIPT_PRESENT`); the table above then describes their outcomes only under the unapproved modelling assumption A-SCRIPT (SD-10), under which nothing changes (Appendix A.7, Part 3). Those results describe the collected artifact under that assumption, not the filed document (R5-2).

**Local evidence limitation.** Eight issuers' study instances carry an entity-level, non-dimensional count at their fiscal year end: AAPL, AMGN, HD, HON, JPM, SMG, TRV and UNH. No inline document for any of them is in the local evidence, so `SV-A` cannot run on any of them. Their IS-13Cd would be `UNKNOWN` (`INLINE_PRESENTATION_UNAVAILABLE`). Nothing was fetched to fill the gap.

**Hash verification.** Before use, the diagnostic verifies each inline document against the pilot's `collection_manifest.json`, and each instance against the Stage 1 `retrieval_manifest.json`. All six verify.

## 10. Alternatives considered

| Alternative | Why it is not proposed |
|---|---|
| `SV-B`, a magnitude bound | Rejected by the owner (QD-5) |
| Inferring scale from `decimals` | Precision is not scale (D-1 shows them diverging); QD-4 governs precision |
| Use the label or presentation linkbases to resolve qualified nouns or "amounts" | Possible coverage gain, but it adds label semantics, and those files were collected for only three filings. It would need its own decision |
| Accept the first matching heading, or the one consistent with the tag | That chooses the interpretation that makes the numbers agree (§4) |
| Treat "no declaration" as scale 0 in tables | It would pass a cell under a missing or overlooked heading. Only V-EX and V-PROSE read 0, and each needs approval |
| Lenient aggregation (one consistent occurrence suffices) | Contrary to the approved per-candidate practice, in which other valid evidence does not override a defect (IS-13Cb) |
| Correct a contradicted tag to the presented scale | Rescaling is not admissible (P-4) |

## 11. Limitations and failure modes

- **Declarations, not truth.** A consistently mis-stated filing passes (§1).
- **Coverage.** The coverage cost was not measured. P0, strict aggregation and the closed vocabulary will refuse many real presentations. In the local sample, two of five occurrence sets are blocked by wording ("amounts", a qualified noun).
- *(Corrected 2026-10-24, SD-11: the bullet below describes source-text eligibility, not visibility, and its two "assumptions" are not adopted; §15.)*
- **Visibility (R4-1; supersedes Revision 3's statement).** Visibility is established only within the supported subset (§4.1); everything outside it is `UNKNOWN`. The subset's two assumptions (a positive font size is legible; a colour that differs as written from the background is visible) are stated, not verified. No rendering is performed. Under the strict boundary, all three local filings are outside the subset because each contains a script, so no local example can verify without the unapproved A-SCRIPT option. Its coverage cost on real filings was not measured beyond these three.
- **Script provenance is not established (R5-2).** No independently verified original of any local filing is available. A matching size difference is consistent with delivery insertion but proves neither insertion nor byte equality with the filed document. That is why A-SCRIPT is framed as an assumption and the strict default stands.
- **The transformation boundary is narrow by design (R3-2).** One format and two lexical subsets are supported, as observed locally. Forms outside them are refused even where a registry might define them. This coverage cost was not measured on a P-1 population.
- **Structural parsing.** Zones and scopes rest on table, row, cell and block markup. Layout produced without table markup, multi-document inline sets, and column-specific headers are handled only conservatively: every TABLE-scope declaration counts, whatever its column.
- **The caption region's boundary** (previous table or page break) is a proposed convention. Prose in that region containing a scale token in a parenthesized segment, or an unparsable short unit, causes `UNKNOWN`. A scale statement made only in long, unparenthesized prose outside the region is not seen.
- **The vocabulary** covers wording observed in three filings and the obvious variants. Anything else is `UNKNOWN`.
- **The unresolved-wording check (R2-3) is conservative.** A prose block or stub cell that uses a scale word other than directly after a numeral ("billions of dollars") is `UNKNOWN`. Its coverage cost was not measured.
- **Synthetic, not real, coverage.** Revision 2's new cases are synthetic. They show only that the sketch does what this text says. No eligible real P-1 candidate has been tested.
- **The diagnostic is a sketch.** It does not exhaustively implement this text (for example, inline document sets or footnote markers), and it is not production code.

## 12. Smallest owner decisions

| # | Decision | Recommendation |
|---|---|---|
| **SD-1** | The claim C-SV (§1, as revised by R4-1), binding B1 to B7 (§3) with exact, precision-independent transformation, recorded malformed metadata and namespace-qualified identity (R2-1, R2-4, R3-2), the presentation-evidence contract of §4.1 (R4-1), the inline document of the candidate's own filing as the only presentation evidence, and per-occurrence evaluation | **DECIDED 2026-10-25 (§17): approved**, as revised through Revision 7, with C-SV as narrowed in §15.2. *(Was: Approve)* |
| **SD-2** | The closed vocabulary of §4.3, including V-PS, the conflicting-assignment rule (R2-2), the attached and unresolved scale-word rule (R2-3), and unlisted wording `UNKNOWN` | **DECIDED 2026-10-25 (§17): approved.** *(Was: Approve)* |
| **SD-3** | V-EX: an exception naming share counts, with no assignment of its own, reads them at scale 0 | **DECIDED 2026-10-25 (§17): not adopted.** Without another eligible, explicit declaration, the result is `UNKNOWN`. *(Was: Approve, or reject (such counts become `NOT_DECLARED`))* |
| **SD-4** | V-PROSE: a prose numeral without a scale word, and with nothing applicable or unresolved in its own block, reads at scale 0 | **DECIDED 2026-10-25 (§17): not adopted.** Without another eligible, explicit declaration, the result is `UNKNOWN`. *(Was: Approve, or reject (such prose occurrences become `NOT_DECLARED`))* |
| **SD-5** | Precedence: P0 (no precedence) or P1 (IN, then ROW or BLOCK, then TABLE) | **DECIDED 2026-10-25 (§17): P0.** P1 is not adopted. *(Was: P0 (Revision 1's recommendation, unchanged; the choice is the owner's))* |
| **SD-6** | Mapping of `CONTRADICTED`: IS-13Cd `FAIL` or `UNKNOWN` | **DECIDED 2026-10-25 (§17): `FAIL`.** It establishes neither the correct count nor its cause. *(Was: `FAIL`, with reason `SCALE_CONTRADICTION_ESTABLISHED` and no claim about the correct magnitude)* |
| **SD-7** | Strict aggregation (§5): every displayed occurrence and every bound candidate must be consistent. Hidden occurrences and known-hidden declarations are never presentation evidence and do not block on presentation, but a hidden occurrence's transformation is still checked, so a hidden value conflict or malformed attribute blocks (R3-1). Undetermined visibility, of the fact, a numeral fragment or any evidence text, always blocks, under P0 and P1 alike (R4-1, R5-1) | **DECIDED 2026-10-25 (§17): approved.** Undetermined eligibility blocks verification. *(Was: Approve)* |
| **SD-8** | The caption-region boundary (§4.2), and the supported transformation boundary of B5: namespace-qualified format identity, the two lexical subsets refused before normalization, and the `sign` and `scale` forms (R3-2). Extending it needs the registry text or a further decision | **DECIDED 2026-10-25 (§17): approved, subject to SD-12.** *(Was: Approve)* |
| **SD-9** | The supported styling subset of §4.1 (R4-1, revised by R6-4): the document boundary, the element rules, and the property allowlist and value constraints, as an **eligibility** boundary. *(Revision 6: the two font-size and colour assumptions are withdrawn from the proposal; they are not adopted.)* | **DECIDED 2026-10-25 (§17): approved only as the revised source-text eligibility policy**, never as a visibility test. The font-size and colour assumptions remain withdrawn. *(Was: Approve, or narrow it. A narrower subset makes more cases `UNKNOWN`; nothing outside it can verify)* |
| **SD-10** | **A-SCRIPT, a modelling assumption (option; corrected in R5-2):** analyze the collected document as hashed, with one script element assumed to have no effect on presentation. It applies only when its precondition holds: exactly one script, immediately before `</body>`, whose byte length equals the collected file's excess over the filing index's document size. The precondition is consistent with delivery insertion. It does not establish insertion, that the remaining bytes equal the filed document, the script's origin or harmlessness, or historical public availability, and it permits nothing beyond this one stated assumption. Results under it describe the collected artifact, not the filed document. Without it, the three local filings cannot verify | **DECIDED 2026-10-25 (§17): not adopted.** The strict script boundary is kept. *(Was: No recommendation; the owner's choice. Rejecting it keeps the strict boundary)* |
| **SD-11** | **Added by the §14 addendum.** What C-SV's presentation part claims: markup-level declaration consistency only (route A, §14.3), or rendered presentation (only routes B or C could support it, each needing separate authorization) | **DECIDED by the owner, 2026-10-24: markup-level declaration consistency** (§15.1). A narrowing of the proposed C-SV, not something QD-5's approval settled. Routes B and C are deferred. **It stands** (§17, 2026-10-25) |
| **SD-12** | **Added by Revision 6; restated by Revision 7 (R7-2).** Two lexical sub-choices, kept separate from the repairs of incorrect interpretations. **(a)** For the one supported transformation, `num-dot-decimal`: keep the proposed R3-2 subset (comma groups of three, no space separators, an integer part required), or accept every input valid for TR4's `numDotDecimalType` (`TR4_NUM_DOT_DECIMAL`), which includes an omitted integer part such as ".5". **(b)** For `scale`: keep R2-4's `-?[0-9]+`, or accept every `xs:integer` form (`XS_INTEGER`), such as "+6". Neither alternative is full registry or processor support. *(Revision 6 named the combined alternative `TR4_FULL`, which overstated it, and refused ".5" under it; corrected in §16.3.)* | **DECIDED 2026-10-25 (§17): (a) `TR4_NUM_DOT_DECIMAL`; (b) `XS_INTEGER`.** Neither approves other transformations, general processor conformance, rescaling the valuation denominator or a tolerance. The prototype still defaults to the subsets (§17.3). *(Was: **Undecided**; no recommendation; the owner's choice. The diagnostic implements each sub-choice and defaults to the subsets)* |

**Approving any of these would not authorize** data acquisition, inline-document collection, production records, schemas, implementation, activation or any edit to an authority document. Each needs its own authorization.

## 13. What would remain unmet even if this proposal were approved

**IS-13Cd itself:**
- **Evidence:** P-1 acquisition carrying `decimals` and the context entity, plus the inline document of every candidate's filing. Neither is authorized; locally, no inline document exists for any of the eight issuers with a count at E.
- **Schema (D17):** a record for the per-occurrence evaluation.
- **Implementation:** a separately authorized slice.
- **Presentation styling:** documents outside the supported subset (§4.1), including every local filing unless A-SCRIPT is chosen, cannot verify.
- **The transformation registry:** not read here. Any format or lexical form beyond B5's boundary stays unsupported until its text is available or the owner decides otherwise.

**The rest of IS-13C and the comparison** (unchanged; ENGINE_SPEC §25.1):
- the P-8 records for entity and security mapping (IS-13Ca), class (IS-12C), instruments at E (IS-11), cash eligibility (IS-10), the presentation basis b, and split and event evidence;
- QD-6, wherever a non-empty interval needs it (IS-13Ce when b ≠ E);
- the flow conditions IS-1 to IS-8 and IS-16;
- an R-6 branch, with R-1 stated;
- an admissible unadjusted closing price on E;
- the comparison schema, implementation and activation.

**Open points this RFC does not touch:** QD-7, and the five unresolved points of `IMPLEMENTATION_PLAN.md` §10.15, including the O-2 reason category for the NC-E refusals.

No real comparison would pass, and every gate would stay as it is. No diagnostic result, under any revision, satisfies IS-13Cd while the method's operational rules remain unapproved (§15.7).

## 14. Decision addendum: what the specifications support (2026-10-24 UTC)

**Scope.** On 2026-10-24 the owner accepted Revision 5's two corrections as diagnostic repairs, not methodology approval. Parser development is paused. This addendum answers three questions from official technical documentation only. It changes no rule, diagnostic or output, and no diagnostic was rerun. Supporting detail is in Appendix C.

**Labels used:**
- **SPEC:** what a cited specification states.
- **SUBSET:** a deliberately narrower rule than a specification allows; a policy choice.
- **ASSUMPTION:** something no specification read here establishes.
- **DEVIATION:** where the Revision 5 diagnostic departs from a cited specification. Deviations are recorded and **not fixed** here.

### 14.0 Sources read

| Ref | Document | Version | Sections relied on | Page as read (bytes, sha256 prefix) |
|---|---|---|---|---|
| S1 *(see the correction in §15.3: a version with errata corrections to 14 July 2026 exists)* | [Inline XBRL Part 1: Specification 1.1](https://www.xbrl.org/specification/inlinexbrl-part1/rec-2013-11-18/inlinexbrl-part1-rec-2013-11-18.html) | Recommendation, 18 November 2013; "No errata have been incorporated" (App. E) | §2.2, §2.4, §3.1–§3.3, §8.1.2, §9.1–§9.1.2, §10.1 (Table 11), §10.1.1, §10.1.2, §10.2.3, §16.1–§16.4 | 223,034; `b6953fb3ea2fdf85` |
| S2 | [XII Transformation Registry 4](https://www.xbrl.org/Specification/inlineXBRL-transformationRegistry/REC-2020-02-12/inlineXBRL-transformationRegistry-REC-2020-02-12.html) | Recommendation, 12 February 2020; namespace `http://www.xbrl.org/inlineXBRL/transformation/2020-02-12` | §2, §3 (table), §4 (introduction), §4.1 (`numDotDecimalType`, `fixedZeroType`), §4.2 (entry 4.95, `ixt:num-dot-decimal`) | 1,550,104; `9594a64a938387ab` |
| S3 | [Namespaces in XML 1.0 (Third Edition)](https://www.w3.org/TR/2009/REC-xml-names-20091208/) | Recommendation, 8 December 2009 | §2.3, §5, §6.1, §6.2 | 51,390; `b4a649e5fdab9852` |
| S4 | [XML Schema Part 2: Datatypes Second Edition](https://www.w3.org/TR/2004/REC-xmlschema-2-20041028/) | Recommendation, 28 October 2004 | §3.2.3.1, §3.2.18, §3.3.13.1, §4.3.6 | 644,011; `980de872aa2c5001` |
| S5 | [CSS 2.1](https://www.w3.org/TR/2011/REC-CSS2-20110607/) | Recommendation, 7 June 2011, edited in place 12 April 2016 and 7 December 2021 | §6.4.1–§6.4.3 (cascade.html), §9.2.4, §9.6 (visuren.html), §11.1.1, §11.2 (visufx.html) | `c7aff33e6f0d4bbc`, `3f334c530cf450f6`, `2bc674cb7ab0dcd0` |
| S6 | [CSS Color Module Level 3](https://www.w3.org/TR/2022/REC-css-color-3-20220118/) | Recommendation, 18 January 2022 | §3.2, §4.1, §4.2.1, §4.2.3 | 170,304; `5961922f98ea1e71` |
| S7 | [HTML Living Standard](https://html.spec.whatwg.org/multipage/interaction.html) | Living standard, "Last Updated 22 October 2026" as read | §6.1, the `hidden` attribute | 453,781; `a42f368394ee5af8` |

All pages were read between 05:00 and 05:30 UTC on 2026-10-24. Their copies are not committed. S7 is a living standard, so its text can change after the date read.

### 14.1 Transformation correctness (B2 to B5)

**Supported by the specifications:**
- **Fact identity.** The Inline XBRL namespace is `http://www.xbrl.org/2013/inlineXBRL` (S1 §2.4).
- **Format identity.** `format` is a QName whose expanded name must match a registry rule's signature name (S1 Table 11, §10.1.2). QName values need an in-scope namespace declaration (S4 §3.2.18), whose scope is the element and its content (S3 §6.1). Identifying the format by namespace URI plus local name (R3-2) therefore follows the specifications.
- **The rule exists.** `num-dot-decimal` is defined in the 2020-02-12 registry (S2 §3, §4.2 entry 4.95).
- **The value.** It is the text content (S1 §10.1, `{value}`), transformed, multiplied by 10 to the power of `scale`, and negated when `sign` is present (S1 §10.2.3). `sign`, if present, MUST be "-" (S1 §10.1.1), as R3-2 enforces. Exact exponent arithmetic (R2-1) computes that product without rounding.

**Deliberately narrower subsets** (policy choices, not requirements):
- **The lexical subset for `num-dot-decimal`.** TR4's input type is the pattern `[,  0-9]*(\.[  0-9]+)?`, with whitespace `collapse` (S2 §4.1). Its revision note reads "Allow digit separators to appear anywhere in the non-fractional part" (S2 §4.2, entry 4.95). So "1,2,3", "12,34" and "1 234" are valid input under TR4, and the output type is a non-negative decimal (S2 §3, §4). R3-2's refusal of these forms is therefore a SUBSET, not a specification requirement. Revision 3's statement that deleting separators "does not implement the named transformation" is not supported for `num-dot-decimal`: TR4 documents comma, space and no-break space as "optional digit separators" (S2 §4.1). Note that TR4's text read here gives no step-by-step separator-removal algorithm.
- **The `scale` form.** `scale` is an `xs:integer` (S1 Table 11). An integer's lexical form allows a leading "+" and leading zeros (S4 §3.3.13.1), with whitespace collapsed (S4 §4.3.6). The `-?[0-9]+` rule (R2-4) is a SUBSET.
- **Supported formats.** `fixed-zero` maps "any string" to 0 (S2 §3), so Revision 3's statement that its content rules "are not established" is corrected here. Excluding it remains a SUBSET, and a zero count could not pass IS-13Cb in any case.
- **Registry choice.** Inline XBRL 1.1's Specified Registry is the 2010-04-20 registry. Processors "MAY" support other registry versions and "MUST support the Specified Registry" (S1 §16.3–§16.4). Relying on the 2020-02-12 registry is therefore a policy choice that the specification permits, not one it requires.

**Assumptions:**
- **Content with no format.** S1 says only that the `{value}` "MUST be a non-negative number" (§10.1.2), without defining the term. R3's plain-digits rule is an ASSUMPTION about that term, as well as a SUBSET.
- **Contexts and units.** Their semantics come from XBRL 2.1, which was not in the authorized reading. B3 and B4 remain unreviewed against it. *(Corrected 2026-10-24: XBRL 2.1 was read under the later authorization and B3/B4 are reviewed in §15.4, R6-5.)*

**Deviations of the Revision 5 diagnostic (recorded, not fixed):**
- **Content model.** An `ix:nonFraction` "MUST have exactly one child which SHALL be either an `ix:nonFraction` element or a text node" (S1 §10.1.1). The diagnostic accepts other element children and concatenates their text. So `1<span>00</span>` (S37c) is non-conformant markup, yet it gives `VERIFIED`.
- **Nested facts.** Nested facts' `{format}`, `{scale}` and `{unit reference}` MUST match their ancestors' (S1 §10.1.1, §10.1.2). The diagnostic does not check this.
- **Whitespace.** `collapse` covers only #x9, #xA, #xD and #x20 (S4 §4.3.6). The diagnostic treats U+00A0 and every Unicode white space as white space.
- **Name handling.** The HTML tokenizer lower-cases prefixes and names. Namespace URI comparison is case-sensitive (S3 §2.3), and Inline XBRL processing depends on XML and XML Names (S1 §3.3.2).

**Agreement with the SEC-generated instances is not conformance.** The 5,056-of-5,056 agreement (Appendix A.5, Part 4) shows only that one unidentified processor's outputs agree with the subset on the forms observed in three filings. It neither tests the specification, nor shows that the subset is complete, nor shows that the filings conform.

### 14.2 Presentation evidence

**What the static diagnostic can establish, from source markup only:**
- which declaration text exists;
- where it sits in the markup (cell, row, table, caption region);
- each element's inline `style` and `hidden` attributes;
- whether a stylesheet, script or event handler is present;
- that a fragment is excluded by `display:none` within inline-only styling. CSS 2.1 makes `display:none` apply to every descendant, and "this behavior cannot be overridden by setting the 'display' property on the descendants" (S5 §9.2.4).

**What it cannot establish without rendering or a separate inspection:** whether text is actually displayed. S1 defines placement so that values "may be displayed by a browser" (§3.1), and requires facts "not to be displayed" to be children of `ix:hidden`, as a *non-validatable* constraint (§9.1.2). Display is therefore a rendering question that markup alone does not settle. Specifically, static markup cannot establish:
- the computed style;
- overlap and stacking (a box offset by `position:relative` with `top` or `bottom`, which SD-9 admits, can be drawn over other text);
- clipping by ancestors;
- images painted over text;
- missing fonts;
- the medium and viewport.

**Deviations from cited specifications (recorded, not fixed).** Each can wrongly exclude visible evidence, and excluding a visible, contradicting declaration could produce a false `VERIFIED`:
- **`visibility:hidden`.** Descendants "will be visible if they have 'visibility: visible'" (S5 §11.2). The diagnostic treats every descendant of `visibility:hidden` as `HIDDEN`.
- **The `hidden` attribute.** HTML says it "is typically implemented using CSS" and so "it's also possible to override it using CSS" (S7 §6.1). The diagnostic treats it as `HIDDEN` even when an inline `display` value would override it.
- **`!important`.** An important declaration "takes precedence over a normal declaration" (S5 §6.4.2). The diagnostic keeps the last written value of each property and ignores `!important`. For example, `display:none !important; display:block` is treated as visible.

**SD-9's two assumptions are not verified visibility:**
- **A positive font size.** None of S5 to S7 defines legibility. A positive size renders, but may be unreadable (the local filings use 1pt spans). Treating it as visible remains an ASSUMPTION.
- **A colour written differently from the background.** S6 shows that different spellings denote the same colour ("These examples all specify the same color": `#f00`, `#ff0000`, `rgb(255,0,0)`, §4.2.1), and that `transparent` is "transparent black, rgba(0,0,0,0)" (§4.2.3). A textual-difference test therefore neither detects equal colours written differently, nor transparent text, nor a background inherited from elsewhere. The colour rule is an ASSUMPTION, and a weak one.

**Conclusion.** Under the current rules, "VISIBLE" means *not excluded by the supported static rules, under stated assumptions*. It does not mean the text was seen or displayed, and must not be described as verified visibility. *(Corrected 2026-10-24 by SD-11 and Revision 6: the state is renamed ELIGIBLE, meaning source-text eligible, and the stated assumptions are not adopted; §15.2.)*

### 14.3 The smallest defensible route

| Route | What it would establish | What remains uncertain | Authorization it needs | Practical coverage |
|---|---|---|---|---|
| **A. Strictly bounded static method, unsupported cases `UNKNOWN`** | Markup-level facts: that applicable declaration text exists, where it sits, and that it agrees with the tag. This is the "declarations, not truth" claim QD-5 describes | Actual rendering; the deviations in §14.1 and §14.2 until repaired; SD-9's assumptions | Approval of the method's SD choices; a separate conformance-repair revision; no new data for design | Zero for the three local filings under the strict boundary (scripts present), and unmeasured elsewhere. No eligible P-1 candidate exists locally |
| **B. A separately authorized, auditable human presentation check** | A recorded human observation of what one identified, hashed artifact displayed in a named viewer: the numeral and the applicable heading, with captures and citations | Human error and judgment; the viewer and environment; which artifact was viewed (collected or filed); script execution in the viewer; not deterministically reproducible; historical public availability not shown | Collection authorization; a review protocol (blinding, second review, disagreement handling); manual records (P-8-like); a schema if persisted (D17) | Labour-bound. Feasible for a small, preregistered set; not for a general population |
| **C. A separately authorized rendering-based method** | Computed visibility and geometry in a pinned engine and configuration: deterministic for that configuration | Engine, font and viewport dependence; whether to execute scripts (executing remote content is not authorized now); occlusion and contrast would need new thresholds, which the project does not set before diagnostics; not what a historical reader saw | A new dependency; sandboxing; possibly script execution; collection; methodology approval for any threshold; records and schema | Broad once authorized, but bounded by the engine, its configuration and its policy choices |

**Recommendation: one next step.** Decide **SD-11**: whether C-SV's presentation part claims only *markup-level declaration consistency* (route A), or *rendered presentation* (which only B or C could support). Until it is decided:
- C-SV should not be read as more than route A can show.
- A narrower claim should not be adopted because it would let the current examples verify; under the strict boundary they are all `UNKNOWN`.
- B and C should not be developed. Both need authorizations that have not been given, and their value cannot be judged while no eligible P-1 candidate, and no candidate inline document, exists in the local evidence.

If SD-11 chooses markup-level consistency, the smallest coherent follow-up is a separately authorized conformance-repair revision of route A for the recorded deviations. It would keep A-SCRIPT unapproved and the strict default.

**Unchanged by this addendum:**
- A-SCRIPT stays unapproved. No script exemption, and no claim of historical public availability, follows from this review.
- No SD decision is approved.
- Every gate is unchanged.

## 15. SD-11 decision and Revision 6 (2026-10-24 UTC)

### 15.1 Decision recorded (owner, 2026-10-24)

- **The design target is markup-level declaration consistency.** It establishes agreement between the tagged value and declarations selected from the identified source artifact, under an approved extraction policy.
- **It establishes none of the following:** actual browser visibility, legibility, issuer intent, the correctness of the reported count, or historical public availability.
- **Its standing:** it is an explicit clarification and narrowing of the proposed C-SV, not something the earlier QD-5 approval had already settled.
- **Unchanged:** SD-1 to SD-10 remain unapproved. A-SCRIPT remains unapproved. Routes B and C (§14.3) are deferred.
- **Authorized:**
  - one bounded diagnostic revision, this one;
  - reading the official XBRL 2.1 sections needed for B3/B4, plus directly relevant errata for the specifications already cited.

No issuer collection or other research is authorized.

### 15.2 C-SV as narrowed (the current proposed claim)

For one candidate fact k, all of the following hold:
1. **Binding:** k is bound to inline facts of its own filing's inline document with the same concept, entity, period, unit and no dimensions. Identity uses namespace names and case-sensitive local names (B1 to B7, as revised by R6-1 and R6-5).
2. **Transformation:** for every bound occurrence, the value computed from its `{value}` source exactly equals k's value. That source is the single text node, or the nested fact, under the content model of S1 §10.1.1. The computation applies the format, `scale` and `sign` within the supported boundary (R6-2, R6-3).
3. **Declarations:** at least one occurrence is **source-text eligible**, and for every eligible occurrence:
   - each of its numeral fragments is eligible;
   - the declarations that apply to it, selected only from eligible source text before any comparison, state exactly one scale;
   - no evidence text in its scopes has undetermined eligibility;
   - that scale equals its `scale` attribute.

**"Eligible"** means not excluded by a recognized construct, and not of undetermined eligibility, under the extraction policy (§15.4, R6-4). It never means displayed, seen or legible.

**The narrowed claim does not establish** visibility, legibility, the issuer's intent, the count's correctness or suitability, or historical public availability. Every other non-claim in §1 also stands.

### 15.3 Additional sources (read 2026-10-24, about 05:30–05:40 UTC)

| Ref | Document | Version | Sections relied on | Page as read (bytes, sha256 prefix) |
|---|---|---|---|---|
| S1′ | [Inline XBRL Part 1: Specification 1.1, with errata corrections](https://www.xbrl.org/Specification/inlineXBRL-part1/REC-2013-11-18+errata-2026-07-14/inlineXBRL-part1-REC-2013-11-18+corrected-errata-2026-07-14.html) | Recommendation 18 November 2013 "with errata corrections to 14 July 2026" (listed on the official [specification index](https://specifications.xbrl.org/work-product-index-inline-xbrl-inline-xbrl-1.1.html)) | §3 (definitions), §3.3.1, §8.1.2, §16.2–§16.2.1; Appendix E (errata 1 to 4) | 227,215; `a534f4a5a97fe924` |
| S8 | [Extensible Business Reporting Language (XBRL) 2.1](https://www.xbrl.org/Specification/XBRL-2.1/REC-2003-12-31/XBRL-2.1-REC-2003-12-31+corrected-errata-2013-02-20.html) | Recommendation 2003-12-31 with corrected errata to 2013-02-20 (the latest listed on the official [index](https://specifications.xbrl.org/work-product-index-group-base-spec-base-spec.html)) | §4.6.2, §4.7.1, §4.7.2, §4.7.3.1, the `<segment>` and `<scenario>` element definitions, §4.8, and the `<measure>` element with Table 3 | 1,119,965; `0aabd01fa4c77b41` |

**Corrections to §14 from the errata version (S1′).** §14 cited the 2013 text without errata.
- **Unchanged:** the text of §9.1.2, §10.1, §10.1.1, §10.1.2, §10.2.3, §16.3 and §16.4 is identical in S1 and S1′.
- **Changed by errata**, so §14's citations of the earlier text are corrected here:
  - **§3:** "An Inline XBRL Document is a well-formed XML document containing Markup Elements and zero or more Inline XBRL Elements" (erratum 3, 14 April 2026).
  - **§3.3.1:** an XHTML Inline XBRL Document Set conforms to the rules "except those documented as being non-validatable" (erratum 2, 4 September 2018).
  - **§8.1.2:** the RECOMMENDED display-none container "is intended to allow conformant processors to perform a simplified check", and processors "MAY raise a warning" if it is not followed (erratum 2).
  - **§16.2.1:** rules with the same local name "MUST have the same functionality for any input that is valid for the earlier version", and a later version "MAY permit additional values as valid input" (erratum 4, 15 April 2026). This strengthens §14's point that support is version-specific: forms valid under one registry version may not be valid under an earlier one.

**Errata not found or not read:**
- **TR4:** its official index lists no errata or corrected version. Its release history is members-only and was not read.
- **W3C and WHATWG texts:** their separate errata pages (Namespaces in XML, XML Schema Part 2, CSS 2.1, CSS Color 3) were not consulted. The CSS 2.1 text read is "edited in place" to 7 December 2021, and the HTML standard is a living document.

### 15.4 Revision 6: repairs within an explicitly limited supported subset

| # | Recorded deviation (Appendix C) | Revision 6 | Basis, and what stays policy |
|---|---|---|---|
| **R6-1** | P-4: the HTML tokenizer lower-cased names | **Repaired.** A namespace-aware XML parser is used. Element and attribute names are case-sensitive, and the in-scope bindings are kept per element. A document that is not well-formed is `UNKNOWN` (`DOCUMENT_NOT_WELL_FORMED`). HTML structure (tables, cells, blocks) is recognized only in the XHTML namespace | S1′ §3 (well-formed XML); S3 §2.3, §6.1. **Policy:** XHTML-only structure recognition; unprefixed QNames unsupported |
| **R6-2** | P-1, P-2: element children accepted; nested facts unchecked | **Repaired.** Exactly one child is required: a non-empty text node, or a nested `ix:nonFraction`, whose `{value}` is used. Anything else is `CONTENT_STRUCTURE_NONCONFORMANT`. Nested facts must match their ancestors and descendants in format, `scale` and `unitRef` (`NESTED_FACT_MISMATCH`), and every enclosing fact's structure is checked (`NESTED_STRUCTURE_NONCONFORMANT`). `xsi:nil` facts are unsupported | S1 §10.1, §10.1.1, §10.1.2 |
| **R6-3** | P-3: Unicode white space treated as XML white space | **Repaired.** XML `collapse` (#x9, #xA, #xD, #x20 only) is applied to TR4's `xs:string`-based type before its pattern. Comma, space and no-break space are TR4 digit separators, removed only after the input is TR4-valid. With no format, the raw text is used unchanged. Exact arithmetic (R2-1) and every failure reason are kept | S2 §4.1; S4 §4.3.6. **Policy, kept separate (SD-12):** the R3-2 subset refuses TR4-valid forms such as "1,2,3", "12,34", "1 234" and "1 234.5", and R2-4's subset refuses a valid `xs:integer` such as "+6". Each is reported as `OUTSIDE_SUPPORTED_SUBSET`, a proposed restriction and not a specification finding. Input invalid under TR4 is `TR4_INPUT_INVALID`. The no-format plain-digits rule stays an ASSUMPTION. *(Corrected in Revision 7, R7-2: the alternative wrongly required an integer digit after separator removal, so ".5" was `TR4_OUTPUT_NOT_ESTABLISHED`. It is renamed and scoped; §16.3.)* |
| **R6-4** | P-5, P-6, P-7, and a stylesheet via processing instruction | **Repaired conservatively.** `visibility` is inherited, and a descendant's `visibility:visible` makes its text eligible again. The `hidden` attribute (which CSS can override), any `!important`, an `xml-stylesheet` processing instruction, and `head`, `title`, `noscript` and `template` make eligibility **undetermined**, which blocks. Nothing uncertain is excluded | S5 §11.2, §6.4.1–§6.4.2; S7 §6.1. **Not done:** no renderer; the allowlist is not broadened; SD-9's font-size and colour assumptions are not adopted (the exact-colour-equality refusal is kept only as a conservative refusal, not a test) |
| **R6-5** | T-20: B3/B4 unreviewed | **Reviewed.** Contexts: entity `identifier` (a token, compared after collapse) and `@scheme` (§4.7.3.1); `instant` or `startDate`/`endDate` (§4.7.2); any `<segment>` or `<scenario>` makes the context dimensional. Units: a single `xbrli:measure` QName resolved by namespace; a shares item requires local part `shares` in the instance namespace (§4.8, Table 3); a `<divide>` unit never matches | S8. **Subset:** periods are compared as written, so equal instants written differently (a date-only `instant` means the end of that day, §4.7.2) are refused, never falsely matched. The concept's item type (`sharesItemType`) is not verified, because the DTS is not read. *(Revision 7, R7-1: duplicated context and unit identifiers are now refused; §16.2.)* |

**Unsupported, reported rather than guessed.** This diagnostic is **not a conformant general XBRL or Inline XBRL processor.** It does not support:
- Inline XBRL Document Sets of more than one document;
- `ix:continuation`, `ix:exclude`, `ix:footnote`, `ix:fraction`, tuples and `ix:relationship`;
- `xsi:nil` facts;
- XHTML + iXBRL schema validation;
- the DTS (taxonomy), and so concept types;
- period equivalence;
- formats other than one;
- unprefixed QNames;
- any styling outside the subset;
- stylesheets, scripts and event handlers;
- comments inside facts: the XML parser drops comments, so a comment child, which would make a fact non-conformant, is not detected (a limitation).

### 15.5 Changed outcomes (Appendix A.11)

- **The recorded deviations:** 16 reproduction cases were run on the pinned Revision 5 diagnostic and on Revision 6.
  - **11 change** from a definite Revision 5 result to `UNKNOWN` in Revision 6, each with its reason: S43, S43e, S44, S45b, S46, S46c, S46d, S46e, S46f and S47 were `VERIFIED`, and S43c was `CONTRADICTED`. Some follow a cited specification (content model, nesting, XML names, well-formedness, `visibility` inheritance, `!important`). Others are conservative refusals where exclusion or the no-format form cannot be established: S44, S46d and S46f.
  - **2 stay `VERIFIED`:** S45 (case-sensitive prefixes), which Revision 6 binds by namespace, case-sensitively; and S46b, an inherited exclusion that is established.
  - **3 stay `UNKNOWN`:** S44c, S44e and S44i, whose reasons now name the subset restriction as policy.
- **Revision 5's 106 synthetic cases:**
  - one result change: S37c, `1<span>00</span>`, goes from `VERIFIED` to `UNKNOWN` because the content is non-conformant;
  - four other substantive record changes: S30d's Revision 5 fixture `<td hidden>` is not well-formed XML, and S37, S37b and S37d now fail on content structure first;
  - the other 101 change only in the SD-11 renames and reason wording.
- **Worked examples:** none of the 18 comparisons changes, strict or under A-SCRIPT, in result or occurrence status.
- **The extraction layer on the three local filings (Part 4; real markup):**
  - supported facts: 2,731 (JNJ), 1,163 (MCD) and 1,162 (WMT), the same counts as Revision 3; every one equals the SEC-generated instance value;
  - 7 facts with empty content that Revision 3 counted as lexical refusals are `xsi:nil` facts;
  - no local fact has non-conformant content, a nested mismatch, or a TR4-valid form refused by the subset.

  This shows consistency with one processor on observed forms. It is not conformance, and none of these facts is a P-1 candidate.
- **New synthetic cases:** S43 to S47, 25 cases, whose expected outcomes are proposed.

### 15.6 Not changed

- the vocabulary, P0 and P1, V-EX, V-PROSE, the mapping, and every SD choice other than SD-11, all of which remain proposals;
- A-SCRIPT, still unapproved, and the strict default: every worked example is `UNKNOWN` under it;
- Revisions 1 to 5 and their outputs, which are preserved;
- production, dependencies, schemas, canonical records, authority documents, activation and gates.

### 15.7 Still unmet

- **The method's rules:** no diagnostic success satisfies IS-13Cd while they are unapproved. SD-1 to SD-10, and SD-12, are undecided.
- **A real candidate:** none eligible has been tested. No local inline document contains a P-1 candidate, and none of the eight issuers with a count at E has a local inline document.
- **Every other prerequisite of §13 remains unmet:**
  - P-1 and inline-document acquisition;
  - the P-8 records;
  - QD-6 wherever needed;
  - the flow conditions;
  - an R-6 branch with R-1;
  - a price on E;
  - the schema, implementation and activation.

## 16. Revision 7: duplicate identifiers and the num-dot-decimal alternative (2026-10-25 UTC)

### 16.1 Scope

Two bounded corrections to Revision 6, which the owner reproduced at `5cd06bc`. This session reproduced both against the pinned `scale_check_r6.py` (hash checked) before repairing them; see Appendix A.13, Part 1.
- **Preserved:** the SD-11 decision.
- **Not approved or changed:** any other SD decision. SD-12 stays undecided, and A-SCRIPT stays unapproved.
- **Not done:** no rendering, no broadened vocabulary, no issuer data, and no other policy change.

### 16.2 R7-1: duplicate context and unit identifiers

**The defect.** `header()` kept the last definition of each identifier, so document order decided the binding.
- With two contexts `cE`, dated 2025-12-31 and 2024-12-31, placing the matching one last gave `VERIFIED`, and placing it first gave `UNKNOWN`.
- The same happened with two units `shares` holding `xbrli:shares` and `xbrli:pure`.

**The repair.** Every definition is kept per identifier, in document order. Before any reference is resolved, an occurrence that refers to an identifier with more than one definition is refused: `DUPLICATE_CONTEXT_ID` or `DUPLICATE_UNIT_ID`, naming the count. The affected candidate is then `UNKNOWN`, whatever the order.
- **Identical duplicates** are refused too: a reference with several definitions cannot establish an unambiguous binding.
- **Distinct identifiers with equivalent definitions** remain usable (S48g, S48h).
- **A duplicated identifier that no candidate occurrence refers to** affects nothing (S48i).

**Basis.** The owner's binding policy: a reference with multiple definitions cannot establish an unambiguous binding. XBRL 2.1 requires every context's `@id` to "conform to the [XML] rules for attributes with the ID type" (§4.7.1), and `@unitRef` "MUST be equal to the value of an @id attribute on a <unit> element" (§4.6.2). XML 1.0's ID uniqueness rule itself was not read. This is not general schema validation, and none is performed.

### 16.3 R7-2: the num-dot-decimal alternative, corrected and scoped

**The defect.** Under Revision 6's alternative `TR4_FULL`, with scale 6 and candidate 500000, "0.5" gave `VERIFIED`, but ".5" and " .5 " gave `UNKNOWN` (`TR4_OUTPUT_NOT_ESTABLISHED`). The check applied after separator removal wrongly required an integer digit.

**What the source says:**
- TR4's normative pattern `[,  0-9]*(\.[  0-9]+)?` allows an empty integer part (S2 §4.1).
- Its non-normative Appendix F, for `numdotdecimal` → `num-dot-decimal`: "The integer part is now optional if the dot and fractional part are present."

The registry was re-read on 2026-10-25 and was byte-identical to the copy cited in §14.0 (sha256 `9594a64a938387ab…`).

**The repair:**
- **The alternative's check:** it now accepts `[0-9]*\.[0-9]+` as well as `[0-9]+(\.[0-9]+)?`.
- **Exact arithmetic:** cases cover ".5" at scales 6 and −3, a 30-digit fractional part at scale 30, an unequal candidate, and the invalid controls ".", "5." and "." followed by a no-break space (S49 to S49k).
- **Naming and scope:**
  - the alternative is now two sub-choices: `TR4_NUM_DOT_DECIMAL`, for the one supported transformation's input forms, and `XS_INTEGER`, for `scale` forms;
  - `TR4_FULL` stays only as an alias for both, so that Revision 6's cases still run;
  - neither alternative is full registry or processor support (SD-12, §12).
- **The default:** the narrower subset stays the default, as an unapproved policy choice. Under it, ".5" is `OUTSIDE_SUPPORTED_SUBSET`, a proposed restriction and not a specification finding (S49d).

### 16.4 Changed outcomes (Appendix A.13)

- **The reported cases** (Part 1, Revision 6 against Revision 7):
  - **Duplicates:** four of the six cases change from `VERIFIED` to `UNKNOWN`: the matching definition placed last (S48, S48d) and the identical duplicates (S48c, S48f). The two reversed orders (S48b, S48e) were already `UNKNOWN`, and now give the duplicate reason. All three controls stay `VERIFIED` (S48g to S48i).
  - **Omitted integer part:** S49, S49b and S49k change from `UNKNOWN` to `VERIFIED`, and S49h and S49i from `UNKNOWN` to `CONTRADICTED`, under the alternative. S49c stays `VERIFIED`, and the invalid and default-policy controls stay `UNKNOWN`.
- **Revision 6's 131 synthetic cases:** 0 result changes and 0 record changes. Inherited case names that say `TR4_FULL` (S44d, S44f, S44j) now run with the explicit pair of sub-choices.
- **Worked examples:** none of the 18 comparisons changes, strict or under A-SCRIPT.
- **The three local filings** (Part 4; real markup): no duplicated context or unit identifier (1,084, 254 and 340 contexts; 12, 5 and 15 units). The supported counts are unchanged under both policies: 2,731, 1,163 and 1,162, all equal to the SEC-generated instance values. No local fact uses a form that only the corrected alternative accepts.
- **New synthetic cases:** S48 to S49k, 20 cases, whose expected outcomes are proposed.

### 16.5 Unchanged, and still unmet

*(Superseded in part by the owner decision of 2026-10-25, §17: SD-1 to SD-10 and SD-12 are now decided. The other points below still stand.)*

- **SD-11 stands.** SD-1 to SD-10 and SD-12 are undecided, A-SCRIPT is unapproved, and routes B and C are deferred.
- **IS-13Cd:** no diagnostic result satisfies it while the method's operational rules are unapproved.
- **A real candidate:** none eligible has been tested.
- **Everything else in §15.7** remains unmet.

## 17. Owner decision record: SD-1 to SD-12 (2026-10-25 UTC)

### 17.1 The decision, as given

Recorded against the reviewed head `c783237decd64a426f072734b589fda2f62ee51a`. **It approves a design only. It does not certify the diagnostic, and it does not authorize production implementation.**

| # | Owner decision |
|---|---|
| **SD-11** | **Stands** (§15.1): markup-level declaration consistency. No rendering, legibility, truth or historical-availability claim |
| **SD-1** | **Approved:** the binding and exact-transformation design as revised through Revision 7, and C-SV as narrowed in §15.2 |
| **SD-2** | **Approved:** the closed vocabulary and its ambiguity handling |
| **SD-3** | **Not adopted (V-EX).** An exception from a heading's scale does not by itself establish scale zero. Without another eligible, explicit declaration, the result is `UNKNOWN` |
| **SD-4** | **Not adopted (V-PROSE).** A bare prose numeral does not by itself establish scale zero. Without another eligible, explicit declaration, the result is `UNKNOWN` |
| **SD-5** | **P0:** all applicable eligible declarations must agree. P1 is not adopted |
| **SD-6** | **An established contradiction maps to IS-13Cd `FAIL`.** This establishes neither the correct count nor its cause |
| **SD-7** | **Approved:** strict aggregation. Undetermined eligibility blocks verification |
| **SD-8** | **Approved, subject to SD-12:** the bounded structural scope and the namespace-qualified transformation design |
| **SD-9** | **Approved only as the revised source-text eligibility policy**, never as a visibility test. The font-size and colour assumptions remain withdrawn |
| **SD-10** | **A-SCRIPT is not adopted.** The strict script boundary is kept |
| **SD-12(a)** | **`TR4_NUM_DOT_DECIMAL`** |
| **SD-12(b)** | **`XS_INTEGER`** |

Neither SD-12 choice approves:
- any other transformation;
- general processor conformance;
- rescaling the valuation denominator;
- a tolerance.

**Coverage cost of SD-3 and SD-4, recorded without replacement wording.** No new vocabulary is proposed in place of V-EX or V-PROSE.
- **Synthetic cases (Appendix A.14):** 8 of the 151 Revision 7 cases lose a definite result and become `UNKNOWN` (`NOT_DECLARED`):
  - **V-EX:** S5, S16 and S44f (each was `VERIFIED`), and S49i (was `CONTRADICTED`);
  - **V-PROSE:** S8, S26d and S36c (each was `VERIFIED`), and S8b (was `CONTRADICTED`).
  Each was attributed by reading its fixture.
- **Local markup:** the JNJ filing's heading "(Dollars in Millions Except Share and Per Share Amounts)" is the V-EX form. In the recorded output, f-145 verified only under the A-SCRIPT assumption, which is not adopted, and through V-EX (its table occurrence) and V-PROSE (its prose occurrence f-1844; Appendix A.12, Part W). f-152's declaration came from the same heading. Under the selected configuration none of them can reach a declaration, because the script blocks them first (A.14, Part 2). Without V-EX and V-PROSE, they would also have no eligible declaration. That last point is read from the recorded declarations; it was not run.
- **Not measured:** coverage loss on eligible real P-1 candidates.

### 17.2 Where this decision supersedes earlier proposals

Earlier text is preserved as history, and this list governs where they differ.

| Earlier proposal or default | Where | Now |
|---|---|---|
| SD-3: "Approve" recommended; V-EX reads an exception as scale 0 | §12; §4.3; §0.1 | **Not adopted.** Such wording is not a declaration (`NOT_DECLARED` → `UNKNOWN`) |
| SD-4: "Approve" recommended; V-PROSE reads a bare prose numeral as scale 0 | §12; §4.3–§4.4; R2-3 (§0.1) | **Not adopted.** No literal default for prose |
| SD-5: P0 recommended, with P1 offered | §12; §4.5 | **P0 decided.** P1 is not part of the design |
| SD-6: `FAIL` recommended, with `UNKNOWN` offered | §12; §7 | **`FAIL` decided**, with no claim about the correct magnitude or the cause |
| SD-9: "Approve, or narrow it"; R4-1's visibility wording | §12; §4.1; §11 | **Approved only as source-text eligibility** (§15.2, R6-4). Nothing in §4.1 is a visibility test |
| SD-10: no recommendation; "Without it, the three local filings cannot verify" | §12; §0.4; §11; §13 | **Not adopted.** A-SCRIPT is not part of the design. All three local filings remain `UNDETERMINED` (`SCRIPT_PRESENT`) |
| SD-12: "the diagnostic … defaults to the subsets" (R3-2's comma-group subset and R2-4's `-?[0-9]+`) | §12; §15.4 (R6-3); §16.3 | **The alternatives are selected:** `TR4_NUM_DOT_DECIMAL` and `XS_INTEGER`. The subsets are no longer the design's lexical forms |
| SD-8: "the two lexical subsets refused before normalization" | §12; B5 (§3) | **Approved subject to SD-12:** the lexical forms are SD-12's selection; the rest of the boundary stands |
| SD-1: "the presentation-evidence contract of §4.1 (R4-1)" | §12 | **Approved as narrowed** by SD-11 and §15.2 (eligibility, not visibility) |

SD-2, SD-7 and SD-11 are approved as proposed, as revised through Revision 7.

### 17.3 The selected configuration, and its mismatch with the prototype

| Element | Selected | Prototype (`scale_check_r7.py`, unchanged) |
|---|---|---|
| Precedence | `policy="P0"` | default `"P0"`: **matches**. P1 is still offered as a parameter |
| V-EX | `v_ex=False` | default `True` in `evaluate_candidate`, `evaluate_occurrence` and `parse_declaration`: **mismatch** |
| V-PROSE | `v_prose=False` | default `True`: **mismatch** |
| Scripts | `delivery_scripts=frozenset()` (strict) | default `frozenset()`: **matches**. A-SCRIPT is still offered as a parameter |
| Lexical forms | `lexical_policy=("TR4_NUM_DOT_DECIMAL", "XS_INTEGER")` | default `"R3_SUBSET"`, that is (`R3_SUBSET`, `R2_SUBSET`): **mismatch**. `TR4_FULL` is an alias for the selected pair |
| Contradiction | `CONTRADICTED` → IS-13Cd `FAIL` | `is13cd(..., contradiction_maps_to="FAIL")`: **matches** |

**Further mismatches:**
- **Recorded expectations:** the prototype's proposed outcomes, and its recorded output (A.12), still embody the unselected defaults and options. Under the selected configuration, 17 of its 151 synthetic cases give a different result (A.14):
  - 8 from SD-3 and SD-4 (§17.1);
  - 3 from P0 instead of P1: S6b, S7c and S42b, from `VERIFIED` to `UNKNOWN`;
  - 1 from strict scripts instead of A-SCRIPT: S38d, from `VERIFIED` to `UNKNOWN`;
  - 5 from SD-12's alternatives: S33b ("12,34"), S33c ("1 234"), S44c ("1 234.5" with a no-break space), S44i (scale "+6") and S49d (".5"), from `UNKNOWN` to `VERIFIED`.
- **The grammar self-check:** `run_synthetic` asserts that the JNJ heading parses as `LITERAL 0`. That holds only under V-EX.

**Not fixed here.** As instructed, there is no parser revision and no change of defaults. `decision_configuration.py` is read-only. It checks the Revision 7 diagnostic's hash, and calls it with the selected configuration.

### 17.4 What is approved, what is demonstrated, and what remains

**1. Design approved.** The approved design is the C-SV claim of §15.2, under SD-11, with:
- binding B1 to B7 as revised through R7-1;
- exact, namespace-qualified transformation within the bounded structural scope (SD-1, SD-8);
- the closed vocabulary without V-EX or V-PROSE (SD-2 to SD-4);
- P0 (SD-5);
- contradiction → `FAIL` (SD-6);
- strict aggregation (SD-7);
- source-text eligibility (SD-9);
- the strict script boundary (SD-10);
- the two lexical alternatives (SD-12).

This is a design approval only. It does not establish that the diagnostic implements the design. It authorizes no implementation, and no change to an authority document.

**2. Diagnostic behaviour demonstrated** (synthetic, or on local markup that contains no P-1 candidate):
- **Under the selected configuration**, the unchanged Revision 7 prototype runs every one of its 151 synthetic cases. The 17 result differences from its recorded expectations are listed and attributed above (A.14, Part 1). The expected outcomes remain the prototype's proposals. Passing them certifies nothing.
- **Duplicate identifiers** are refused independent of order. The ".5" form is accepted under the selected pair (A.13).
- **The local filings:** under the selected lexical pair, the extraction layer supports 2,731 (JNJ), 1,163 (MCD) and 1,162 (WMT) facts, each equal to the SEC-generated instance value, and the filings contain no duplicate identifiers (A.13, Part 4). This is consistency with one unidentified processor on observed forms, not conformance.
- **The worked examples:** every one is `UNKNOWN`, or `ELIGIBILITY_UNDETERMINED` for the occurrence-only example, because of `SCRIPT_PRESENT` (A.14, Part 2).
- **No existing diagnostic success establishes an operational IS-13Cd `PASS`.** This covers every revision's `VERIFIED` result: none is a P-1 candidate, and none is a certified implementation.

**3. Remaining implementation limitations and unmet prerequisites:**
- **Comments:** the XML parser drops comments, so a comment child of a fact, which makes it non-conformant, is not detected (§15.4).
- **Schema and taxonomy validation:** none. There is no XHTML + iXBRL schema validation, the DTS is not read, the concept's item type is not verified, and XML ID uniqueness is enforced only for referenced context and unit ids (R7-1).
- **Unsupported document structures** (§15.4):
  - Inline XBRL Document Sets of more than one document;
  - `ix:continuation`, `ix:exclude`, `ix:footnote`, `ix:fraction`, tuples and `ix:relationship`;
  - `xsi:nil` facts;
  - period equivalence;
  - formats other than `num-dot-decimal`;
  - unprefixed QNames;
  - styling outside the subset;
  - stylesheets, scripts and event handlers, which make eligibility undetermined;
  - layout without table markup, and column-specific headers (§11).

  - **What the design requires:** an occurrence that depends on any of these must not verify. It is `UNKNOWN`.
  - **What the prototype demonstrates is narrower.** Listing a feature here does not establish that the prototype detects or refuses it reliably. Refusal is demonstrated only where a recorded output shows it, and only for the inputs tested there:
    - `UNSUPPORTED_FORMAT` (S12; A.11 and A.13, Part 4);
    - `NIL_FACT_UNSUPPORTED` (A.13, Part 4);
    - `ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]` (A.12, Part W; A.14, Part 2).
  - **The rest is unverified.** For the other features listed, and for forms outside the tested inputs, a refusal has not been demonstrated. Some are handled only conservatively rather than refused: layout without table markup, and column-specific headers (§11).
  - **Comments are a known gap.** The prototype does not detect them at all (the **Comments** limitation above).
- **Provenance:** no independently verified original of any local filing exists. The script's origin is not established (R5-2). With A-SCRIPT not adopted, every local filing stays `UNDETERMINED`. No historical-availability claim is made.
- **No eligible real-candidate demonstration:** no local inline document contains a P-1 candidate, and none of the eight issuers with a count at E has one locally. Collection is not authorized.
- **The prototype is not the design:** its defaults differ from the selection (§17.3). It is a sketch, not production code, and is not certified.
- **Coverage cost:** unmeasured on any P-1 population, including the cost of SD-3, SD-4, P0 and the strict script boundary.
- **Every other prerequisite of §13 and §15.7 remains unmet:**
  - P-1 and inline-document acquisition;
  - the D17 record schema;
  - a separately authorized implementation slice;
  - the P-8 records;
  - QD-6 wherever needed;
  - the flow conditions;
  - an R-6 branch with R-1;
  - a price on E;
  - the comparison schema, implementation and activation.

**Unchanged:**
- Routes B and C stay deferred.
- QD-7 and the five unresolved points of `IMPLEMENTATION_PLAN.md` §10.15 are not touched.
- No collection, model call, production, dependency, schema, canonical record, authority-document incorporation, activation or gate change is made or authorized. Every gate stays as it is.

### 17.5 Repository hygiene, reported, not changed

`git diff --check` against the base reports **64 lines with trailing white space**, all in recorded diagnostic evidence:
- 12 in `revision6_evidence.txt`;
- 20 in `revision7_evidence.txt`;
- 32 in this RFC's embedded copies of those two outputs (Appendix A.11 and A.13).

They are padded case-name lines that Part 1 of each evidence script prints (a fixed-width field followed by a line break). The bytes are historical output and are preserved, not normalized. The new output in A.14 has none.

## Appendix A: Diagnostic

### A.1 Revision 1 (preserved)

The Revision 1 script and output below are unchanged from `57d44be`, and are historical. Revision 2 supersedes the script's behaviour where §0.1 says so; the four gaps are reproduced against this exact file in A.3.

**Script:** [`diagnostics/qd5_scale_extraction/scale_check.py`](../diagnostics/qd5_scale_extraction/scale_check.py), standard library only. Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check.py
```

**Inputs:**
- **Part S:** synthetic documents only.
- **Part W:** the three local inline 10-Ks under `data/q2_share_count_study/stage2_raw/` and their Stage 1 instances under `data/q2_share_count_study/raw/` (git-ignored; hashes checked against the committed manifests), plus the committed `corrected/facts.csv`. Without the local files, Part W reports the limitation and does not evaluate.

**How to read it:**
- Part S's expected outcomes are **proposed**; the script asserts them. Passing shows only that the sketch does what this text says. It does not validate the methodology.
- Part W's outputs are rule outputs on markup, labelled "not an IS-13Cd status" because none of the facts is a P-1 candidate.

The recorded Revision 1 output is in [`output.txt`](../diagnostics/qd5_scale_extraction/output.txt), reproduced here:

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     IS-13Cd PASS
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     IS-13Cd PASS
  S5b the same with V-EX not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     IS-13Cd PASS
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     IS-13Cd PASS
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     IS-13Cd PASS
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     IS-13Cd PASS
  S8b prose, no scale word, but scale 6                                          CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED IS-13Cd FAIL
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      IS-13Cd UNKNOWN
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT (ixt-sec:numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     IS-13Cd PASS
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS ['-5', 'INF']
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  27 synthetic cases and the set-level checks hold

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; displayed '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; displayed '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; displayed '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; displayed '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed checks hold (illustrative only; they do not validate the methodology)
```

### A.2 Revision 2 diagnostic

**Script:** [`diagnostics/qd5_scale_extraction/scale_check_r2.py`](../diagnostics/qd5_scale_extraction/scale_check_r2.py), standard library only. It is a copy of Revision 1 with the four repairs marked R2-1 to R2-4. Cases S1 to S20 are kept unchanged, and S22 to S29 are appended. Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check_r2.py
```

The expected outcomes of the new cases are **proposed**. Passing them does not validate the methodology. The recorded output is in [`output_r2.txt`](../diagnostics/qd5_scale_extraction/output_r2.txt):

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     IS-13Cd PASS
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     IS-13Cd PASS
  S5b the same with V-EX not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     IS-13Cd PASS
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     IS-13Cd PASS
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     IS-13Cd PASS
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     IS-13Cd PASS
  S8b prose, no scale word, but scale 6                                          CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED IS-13Cd FAIL
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      IS-13Cd UNKNOWN
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT (ixt-sec:numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     IS-13Cd PASS
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S22 29-digit coefficient, scale 6, exact candidate                             VERIFIED     IS-13Cd PASS
  S22b the same, candidate equal only after rounding to 28 digits                UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 12345678901234567890123456789000000 vs candidate 12345678901234567890123456790000000
  S23 negative scale -2, exact candidate (no vocabulary declares -2)             CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S23b negative scale -2, rounded candidate                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 123456789012345678901234567.89 vs candidate 123456789012345678901234567.9
      f1: CONTRADICTED []
  S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's) VERIFIED     IS-13Cd PASS
  S24b sign='-', candidate without the sign                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline -12345678901234567890123456789000000 vs candidate 12345678901234567890123456789000000
  S25 'dollars in millions except shares in thousands and shares in millions'; scale 6 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25b the assignments reversed; scale 6                                         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25c the conflicting phrase under P1 (one phrase: still ambiguous)             UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3 VERIFIED     IS-13Cd PASS
  S25e the identical repeated assignment; scale 6                                CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0              CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26b the same paragraph; scale 6                                               VERIFIED     IS-13Cd PASS
  S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0 VERIFIED     IS-13Cd PASS
  S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6    UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S27 scale='bad': recorded, no crash                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SCALE_MALFORMED ('bad')"]
  S28 equal occurrences: decimals INF and decimals absent                        VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', 'INF'), ('f2', 'ABSENT')]
      note: PRECISION_ABSENT f2 (a QD-4 matter; no effect on scale)
  S28b a single occurrence without decimals (QD-4 governs; scale unaffected)     VERIFIED     IS-13Cd PASS
      note: PRECISION_ABSENT f1 (a QD-4 matter; no effect on scale)
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  46 synthetic cases and the set-level checks hold
  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; displayed '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; displayed '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; displayed '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; displayed '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed Revision 2 checks hold (illustrative only; they do not validate the methodology)
```

### A.3 Revision 2 evidence: the reproduced gaps and every changed outcome

**Script:** [`diagnostics/qd5_scale_extraction/revision2_evidence.py`](../diagnostics/qd5_scale_extraction/revision2_evidence.py). It checks that `scale_check.py` is byte-identical to Revision 1 (sha256 `8106d81b…`) before importing it. Where Revision 1 raises, it records the exception type only, because the G4b message depends on Python's per-process hash seed.
- **Part 1** reproduces the owner's four gaps on Revision 1, and runs the same inputs on Revision 2.
- **Part 2** compares every Revision 1 synthetic case.
- **Part 3** compares every hash-verified local worked example under P0 and P1, including each occurrence's zone, status, declarations, scale and precision.

The recorded output is in [`revision2_evidence.txt`](../diagnostics/qd5_scale_extraction/revision2_evidence.txt):

```text
Part 1. The four reported gaps: Revision 1 (pinned) against Revision 2
  G1a 29-digit coefficient, scale 6, exact candidate                           prec  28  R1 UNKNOWN                                   R2 VERIFIED
  G1a 29-digit coefficient, scale 6, exact candidate                           prec  50  R1 VERIFIED                                  R2 VERIFIED
  G1b the same, unequal candidate 12345678901234567890123456790000000          prec  28  R1 VERIFIED                                  R2 UNKNOWN
  G1b the same, unequal candidate 12345678901234567890123456790000000          prec  50  R1 UNKNOWN                                   R2 UNKNOWN
  G2a 'dollars in millions except shares in thousands and shares in millions'  prec  28  R1 VERIFIED                                  R2 UNKNOWN
  G2b the assignments reversed                                                 prec  28  R1 CONTRADICTED                              R2 UNKNOWN
  G3 prose 'Shares outstanding (in millions): 100 shares', scale 0             prec  28  R1 VERIFIED                                  R2 CONTRADICTED
  G4a scale='bad'                                                              prec  28  R1 raises ValueError                         R2 UNKNOWN
  G4b equal occurrences, decimals INF and absent                               prec  28  R1 raises TypeError                          R2 VERIFIED

Part 2. Every Revision 1 synthetic case, Revision 1 against Revision 2
  S18 precision differs across consistent occurrences; decimals never decides: VERIFIED -> VERIFIED (result unchanged)
      notes: ["DIFFERING_PRECISION_DECLARATIONS ['-5', 'INF']"]
        ->   ["DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]"]
  27 Revision 1 cases compared; 1 with any change in result or record

Part 3. Hash-verified local worked examples, Revision 1 against Revision 2 (not P-1 candidates)
  MCD CommonStockSharesIssued f-228 P0: unchanged (VERIFIED -> VERIFIED)
  MCD CommonStockSharesIssued f-228 P1: unchanged (VERIFIED -> VERIFIED)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 P0: unchanged (CONTRADICTED -> CONTRADICTED)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 P1: unchanged (CONTRADICTED -> CONTRADICTED)
  WMT CommonStockSharesOutstanding f-367 (occurrence only): unchanged (AMBIGUOUS -> AMBIGUOUS)
  JNJ CommonStockSharesIssued f-145 P0: unchanged (VERIFIED -> VERIFIED)
  JNJ CommonStockSharesIssued f-145 P1: unchanged (VERIFIED -> VERIFIED)
  JNJ TreasuryStockCommonShares f-152 P0: unchanged (UNKNOWN -> UNKNOWN)
  JNJ TreasuryStockCommonShares f-152 P1: unchanged (UNKNOWN -> UNKNOWN)
  worked-example comparisons with any change: 0
  No eligible real P-1 candidate exists in the local evidence; none has been tested.
```

**Synthetic coverage versus real-data evidence.** Parts 1 and 2, and A.2's new cases, are synthetic. Part 3 is real local markup, but for facts that are not P-1 candidates. No eligible real candidate has been tested.

### A.4 Revision 3 diagnostic

**Script:** [`diagnostics/qd5_scale_extraction/scale_check_r3.py`](../diagnostics/qd5_scale_extraction/scale_check_r3.py), standard library only. It is a copy of Revision 2 with the repairs marked R3-1 and R3-2. Cases S1 to S28 are kept, and S30 to S34 are added. The synthetic fixtures now declare the namespace bindings the three local filings use. Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check_r3.py
```

The expected outcomes of the new cases are **proposed**, and passing them does not validate the methodology. The recorded output is in [`output_r3.txt`](../diagnostics/qd5_scale_extraction/output_r3.txt):

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     IS-13Cd PASS
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     IS-13Cd PASS
  S5b the same with V-EX not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     IS-13Cd PASS
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     IS-13Cd PASS
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     IS-13Cd PASS
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     IS-13Cd PASS
  S8b prose, no scale word, but scale 6                                          CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED IS-13Cd FAIL
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      IS-13Cd UNKNOWN
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     IS-13Cd PASS
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S22 29-digit coefficient, scale 6, exact candidate                             VERIFIED     IS-13Cd PASS
  S22b the same, candidate equal only after rounding to 28 digits                UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 12345678901234567890123456789000000 vs candidate 12345678901234567890123456790000000
  S23 negative scale -2, exact candidate (no vocabulary declares -2)             CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S23b negative scale -2, rounded candidate                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 123456789012345678901234567.89 vs candidate 123456789012345678901234567.9
      f1: CONTRADICTED []
  S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's) VERIFIED     IS-13Cd PASS
  S24b sign='-', candidate without the sign                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline -12345678901234567890123456789000000 vs candidate 12345678901234567890123456789000000
  S25 'dollars in millions except shares in thousands and shares in millions'; scale 6 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25b the assignments reversed; scale 6                                         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25c the conflicting phrase under P1 (one phrase: still ambiguous)             UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3 VERIFIED     IS-13Cd PASS
  S25e the identical repeated assignment; scale 6                                CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0              CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26b the same paragraph; scale 6                                               VERIFIED     IS-13Cd PASS
  S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0 VERIFIED     IS-13Cd PASS
  S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6    UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S27 scale='bad': recorded, no crash                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SCALE_MALFORMED ('bad')"]
  S28 equal occurrences: decimals INF and decimals absent                        VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', 'INF'), ('f2', 'ABSENT')]
      note: PRECISION_ABSENT f2 (a QD-4 matter; no effect on scale)
  S28b a single occurrence without decimals (QD-4 governs; scale unaffected)     VERIFIED     IS-13Cd PASS
      note: PRECISION_ABSENT f1 (a QD-4 matter; no effect on scale)
  S30 display:none on the fact itself (only occurrence)                          UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S30b display:none on the enclosing span (only occurrence)                      UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S30c visibility:hidden on the fact itself                                      UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S30d the HTML hidden attribute on the fact's cell                              UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED []
  S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence VERIFIED     IS-13Cd PASS
      f2: NOT_DISPLAYED []
  S30f visible consistent + hidden-on-fact with another value: still transformation-checked UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000
      f2: NOT_DISPLAYED []
  S30g visible ambiguous + hidden consistent: hidden cannot rescue               UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
      f2: NOT_DISPLAYED []
  S30h a stylesheet plus a class on the fact's cell: visibility undetermined     UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED (stylesheet classes are not evaluated)']
  S31 sign='bogus' on a positive fact                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SIGN_MALFORMED ('bogus')"]
  S31b sign='' (empty)                                                           UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SIGN_MALFORMED ('')"]
  S31c sign='-' with the exact negative candidate (negativity is IS-13Cb's)      VERIFIED     IS-13Cd PASS
  S32 'ixt' bound to an unrelated namespace                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://example.com/not-a-registry}num-dot-decimal)']
  S32b the 'ixt' prefix unbound                                                  UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_PREFIX_UNBOUND ('ixt')"]
  S32c another prefix spelling bound to the supported namespace                  VERIFIED     IS-13Cd PASS
  S32d format without a prefix                                                   UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('num-dot-decimal')"]
  S32e 'ixt:numdotdecimal' (supported by name in Revisions 1-2; not in the local bindings) UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}numdotdecimal)']
  S32f 'ixt:fixed-zero' (supported in Revisions 1-2; its content rules are not established) UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero)']
  S32g the 'ix' prefix bound to an unrelated namespace: not an Inline XBRL fact  UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: element namespace 'http://example.com/other' is not Inline XBRL (http://www.xbrl.org/2013/inlineXBRL)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S32h the concept prefix bound to another taxonomy namespace                    UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: concept {http://fasb.org/us-gaap/2024}CommonStockSharesOutstanding
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S33 '1,2,3' (not comma groups of three)                                        UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,2,3')"]
  S33b '12,34'                                                                   UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('12,34')"]
  S33c '1 234' (space separator)                                                 UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1 234')"]
  S33d '1,234.' (trailing point)                                                 UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,234.')"]
  S33e non-ASCII digits                                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('١٢٣')"]
  S33f '1,234,567.5' and '1234567.5' are both in the subset                      VERIFIED     IS-13Cd PASS
  S33g no format attribute with grouped digits '1,234'                           UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,234')"]
  S34 a malformed format value ('ixt:')                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('ixt:')"]
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  73 synthetic cases and the set-level checks hold
  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; displayed '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; displayed '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; displayed '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; displayed '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed Revision 3 checks hold (illustrative only; they do not validate the methodology)
```

### A.5 Revision 3 evidence: the reproduced gaps, every changed outcome, and the transformation survey

**Script:** [`diagnostics/qd5_scale_extraction/revision3_evidence.py`](../diagnostics/qd5_scale_extraction/revision3_evidence.py). It checks that `scale_check_r2.py` is byte-identical to Revision 2 (sha256 `6e361937…`) before importing it. It has four parts:
- **Part 1:** the owner's cases on Revision 2 and on Revision 3.
- **Part 2:** every Revision 2 synthetic case, run with the local filings' namespace bindings, and also without any.
- **Part 3:** every hash-verified worked example under P0 and P1.
- **Part 4:** the survey of every Inline XBRL numeric fact in the three local filings, by namespace-qualified format and outcome, compared with the SEC-generated instance where the instance carries the fact.

The recorded output is in [`revision3_evidence.txt`](../diagnostics/qd5_scale_extraction/revision3_evidence.txt):

```text
Part 1. The reported gaps: Revision 2 (pinned) against Revision 3
  G5a display:none on the fact itself              R2 VERIFIED       R3 UNKNOWN
  G5b display:none on its enclosing span           R2 UNKNOWN        R3 UNKNOWN
  G6a sign='bogus' on a positive fact              R2 VERIFIED       R3 UNKNOWN
  G6b 'ixt' bound to an unrelated namespace        R2 VERIFIED       R3 UNKNOWN
  G7 displayed '1,2,3', scale 0                    R2 VERIFIED       R3 UNKNOWN

Part 2. Every Revision 2 synthetic case under Revision 3 (fixtures given the local filings' bindings)
  S12 unsupported transformation format: UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ["f1: UNSUPPORTED ['UNSUPPORTED_FORMAT (ixt-sec:numwordsen)']"]
        ->   ["f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)']"]
      occurrence f1: ('f1', 'DATA_CELL', 'UNSUPPORTED', 6, ('UNSUPPORTED_FORMAT (ixt-sec:numwordsen)',), (('TABLE', 'APPLIES', 6, 'in millions'),), 6, '-5')
        ->   ('f1', 'DATA_CELL', 'UNSUPPORTED', 6, ('UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)',), (('TABLE', 'APPLIES', 6, 'in millions'),), 6, '-5')
  46 Revision 2 cases compared; 1 with any change in result or record
  the same fixtures with no namespace bindings at all, under Revision 3: {'UNKNOWN': 46} (nothing binds without declarations)

Part 3. Hash-verified local worked examples, Revision 2 against Revision 3 (not P-1 candidates)
  MCD CommonStockSharesIssued f-228 P0: unchanged (VERIFIED -> VERIFIED)
  MCD CommonStockSharesIssued f-228 P1: unchanged (VERIFIED -> VERIFIED)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 P0: unchanged (CONTRADICTED -> CONTRADICTED)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 P1: unchanged (CONTRADICTED -> CONTRADICTED)
  WMT CommonStockSharesOutstanding f-367 (occurrence only): unchanged (AMBIGUOUS -> AMBIGUOUS)
  JNJ CommonStockSharesIssued f-145 P0: unchanged (VERIFIED -> VERIFIED)
  JNJ CommonStockSharesIssued f-145 P1: unchanged (VERIFIED -> VERIFIED)
  JNJ TreasuryStockCommonShares f-152 P0: unchanged (UNKNOWN -> UNKNOWN)
  JNJ TreasuryStockCommonShares f-152 P1: unchanged (UNKNOWN -> UNKNOWN)
  worked-example comparisons with any change: 0

Part 4. Supported-transformation survey on the local inline filings (real markup; observed forms only)
  JNJ:
          2  (absent)  -> UNSUPPORTED_LEXICAL_FORM
       1379  (absent)  -> supported
          4  {http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen  -> UNSUPPORTED_FORMAT
        225  {http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero  -> UNSUPPORTED_FORMAT
       1352  {http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}num-dot-decimal  -> supported
      refused lexical forms under (absent): ['']
      supported facts against the SEC-generated instance: {'equal': 2731}
  MCD:
          3  (absent)  -> UNSUPPORTED_LEXICAL_FORM
        722  (absent)  -> supported
          1  {http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen  -> UNSUPPORTED_FORMAT
         45  {http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero  -> UNSUPPORTED_FORMAT
        441  {http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}num-dot-decimal  -> supported
      refused lexical forms under (absent): ['']
      supported facts against the SEC-generated instance: {'equal': 1163}
  WMT:
          2  (absent)  -> UNSUPPORTED_LEXICAL_FORM
        457  (absent)  -> supported
         13  {http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen  -> UNSUPPORTED_FORMAT
         21  {http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero  -> UNSUPPORTED_FORMAT
        705  {http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}num-dot-decimal  -> supported
      refused lexical forms under (absent): ['']
      supported facts against the SEC-generated instance: {'equal': 1162}
  The survey describes observed markup. It does not show the subset is complete for any registry, and
  the registry's own definition of num-dot-decimal was not read.

No eligible real P-1 candidate exists in the local evidence; none has been tested.
```

**Synthetic coverage versus real-data evidence.** Parts 1 and 2, and A.4's new cases, are synthetic. Parts 3 and 4 use real local markup, but none of the facts is a P-1 candidate, and Part 4 corroborates the transformation subset on observed forms only. No eligible real candidate has been tested.

### A.6 Revision 4 diagnostic

**Script:** [`diagnostics/qd5_scale_extraction/scale_check_r4.py`](../diagnostics/qd5_scale_extraction/scale_check_r4.py), standard library only. It is a copy of Revision 3 with the presentation-evidence contract (R4-1). Cases S1 to S34 are kept, and S35 to S40 are added:
- visible headings (S35, S39);
- hidden-only headings (S35b to S35d);
- mixed visible and hidden declarations (S36 to S36e);
- hidden and undetermined numeral fragments (S37 to S37d);
- stylesheets, scripts and event handlers (S38 to S38e);
- unsupported inline styling (S39b to S40).

Its worked examples run under the strict default, and under A-SCRIPT where its size precondition is met. *(Wording corrected in Revision 5; the precondition is not provenance evidence.)* Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check_r4.py
```

The expected outcomes of the new cases are **proposed**, and passing them does not validate the methodology. The recorded output is in [`output_r4.txt`](../diagnostics/qd5_scale_extraction/output_r4.txt):

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     IS-13Cd PASS
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     IS-13Cd PASS
  S5b the same with V-EX not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     IS-13Cd PASS
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     IS-13Cd PASS
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     IS-13Cd PASS
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     IS-13Cd PASS
  S8b prose, no scale word, but scale 6                                          CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [ix:hidden]']
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED IS-13Cd FAIL
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      IS-13Cd UNKNOWN
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     IS-13Cd PASS
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S22 29-digit coefficient, scale 6, exact candidate                             VERIFIED     IS-13Cd PASS
  S22b the same, candidate equal only after rounding to 28 digits                UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 12345678901234567890123456789000000 vs candidate 12345678901234567890123456790000000
  S23 negative scale -2, exact candidate (no vocabulary declares -2)             CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S23b negative scale -2, rounded candidate                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 123456789012345678901234567.89 vs candidate 123456789012345678901234567.9
      f1: CONTRADICTED []
  S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's) VERIFIED     IS-13Cd PASS
  S24b sign='-', candidate without the sign                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline -12345678901234567890123456789000000 vs candidate 12345678901234567890123456789000000
  S25 'dollars in millions except shares in thousands and shares in millions'; scale 6 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25b the assignments reversed; scale 6                                         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25c the conflicting phrase under P1 (one phrase: still ambiguous)             UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3 VERIFIED     IS-13Cd PASS
  S25e the identical repeated assignment; scale 6                                CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0              CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26b the same paragraph; scale 6                                               VERIFIED     IS-13Cd PASS
  S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0 VERIFIED     IS-13Cd PASS
  S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6    UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S27 scale='bad': recorded, no crash                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SCALE_MALFORMED ('bad')"]
  S28 equal occurrences: decimals INF and decimals absent                        VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', 'INF'), ('f2', 'ABSENT')]
      note: PRECISION_ABSENT f2 (a QD-4 matter; no effect on scale)
  S28b a single occurrence without decimals (QD-4 governs; scale unaffected)     VERIFIED     IS-13Cd PASS
      note: PRECISION_ABSENT f1 (a QD-4 matter; no effect on scale)
  S30 display:none on the fact itself (only occurrence)                          UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30b display:none on the enclosing span (only occurrence)                      UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30c visibility:hidden on the fact itself                                      UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [visibility:hidden]']
  S30d the HTML hidden attribute on the fact's cell                              UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [hidden attribute]']
  S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence VERIFIED     IS-13Cd PASS
      f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30f visible consistent + hidden-on-fact with another value: still transformation-checked UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000
      f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30g visible ambiguous + hidden consistent: hidden cannot rescue               UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
      f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30h a stylesheet plus a class on the fact's cell: visibility undetermined     UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S31 sign='bogus' on a positive fact                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SIGN_MALFORMED ('bogus')"]
  S31b sign='' (empty)                                                           UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SIGN_MALFORMED ('')"]
  S31c sign='-' with the exact negative candidate (negativity is IS-13Cb's)      VERIFIED     IS-13Cd PASS
  S32 'ixt' bound to an unrelated namespace                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://example.com/not-a-registry}num-dot-decimal)']
  S32b the 'ixt' prefix unbound                                                  UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_PREFIX_UNBOUND ('ixt')"]
  S32c another prefix spelling bound to the supported namespace                  VERIFIED     IS-13Cd PASS
  S32d format without a prefix                                                   UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('num-dot-decimal')"]
  S32e 'ixt:numdotdecimal' (supported by name in Revisions 1-2; not in the local bindings) UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}numdotdecimal)']
  S32f 'ixt:fixed-zero' (supported in Revisions 1-2; its content rules are not established) UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero)']
  S32g the 'ix' prefix bound to an unrelated namespace: not an Inline XBRL fact  UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: element namespace 'http://example.com/other' is not Inline XBRL (http://www.xbrl.org/2013/inlineXBRL)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S32h the concept prefix bound to another taxonomy namespace                    UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: concept {http://fasb.org/us-gaap/2024}CommonStockSharesOutstanding
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S33 '1,2,3' (not comma groups of three)                                        UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,2,3')"]
  S33b '12,34'                                                                   UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('12,34')"]
  S33c '1 234' (space separator)                                                 UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1 234')"]
  S33d '1,234.' (trailing point)                                                 UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,234.')"]
  S33e non-ASCII digits                                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('١٢٣')"]
  S33f '1,234,567.5' and '1234567.5' are both in the subset                      VERIFIED     IS-13Cd PASS
  S33g no format attribute with grouped digits '1,234'                           UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,234')"]
  S34 a malformed format value ('ixt:')                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('ixt:')"]
  S35 control: a visible heading cell 'In millions'; scale 6                     VERIFIED     IS-13Cd PASS
  S35b the heading cell hidden (display:none on the cell): no visible declaration UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In millions [display:none]')] (known-hidden; neither supports nor contradicts)
  S35c the heading in a hidden caption block                                     UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_HIDDEN [('TABLE', '(In millions) [display:none]')] (known-hidden; neither supports nor contradicts)
  S35d the heading in a hidden span inside a visible cell                        UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In millions [display:none]')] (known-hidden; neither supports nor contradicts)
  S36 visible 'In millions' + hidden '(In thousands)': the hidden one cannot contradict VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('TABLE', '(In thousands) [display:none]')] (known-hidden; neither supports nor contradicts)
  S36b visible '(In thousands)' + hidden 'In millions': the hidden one cannot support CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In millions [display:none]')] (known-hidden; neither supports nor contradicts)
  S36c prose with a hidden '(in millions)'; scale 0: the reader sees a bare numeral (V-PROSE) VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('BLOCK', '(in millions) [display:none]')] (known-hidden; neither supports nor contradicts)
  S36d the same with the span's visibility undetermined: no fall-through to V-PROSE UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED']
  S36e a hidden scale word after the numeral is not an IN word; the visible heading decides VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('ROW', 'billion [display:none]')] (known-hidden; neither supports nor contradicts)
  S37 numeral '1<hidden>00</hidden>', candidate 100000000 (transformation text)  UNKNOWN      IS-13Cd UNKNOWN
      f1: NUMERAL_NOT_ESTABLISHED ['NUMERAL_FRAGMENT_HIDDEN [display:none]']
  S37b the same, candidate 1000000 (the visible remainder): never stripped       UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 100000000 vs candidate 1000000
      f1: NUMERAL_NOT_ESTABLISHED ['NUMERAL_FRAGMENT_HIDDEN [display:none]']
  S37c control: '1<span>00</span>' with every fragment visible                   VERIFIED     IS-13Cd PASS
  S37d a numeral fragment with undetermined visibility                           UNKNOWN      IS-13Cd UNKNOWN
      f1: NUMERAL_NOT_ESTABLISHED ['NUMERAL_FRAGMENT_UNDETERMINED [UNSUPPORTED_STYLE font-size:0]']
  S38 stylesheet rule '#f1{display:none}' and no class attribute                 UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38b any stylesheet, even one with no matching rule                            UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38c a script element                                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
  S38d the same script excluded under the unapproved option A-SCRIPT (mechanism only) VERIFIED     IS-13Cd PASS
  S38e an event-handler attribute                                                UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [EVENT_HANDLER_ATTRIBUTE_PRESENT]']
  S39 supported inline styling on the chain (font, colour, padding, border)      VERIFIED     IS-13Cd PASS
  S39b position:absolute on an ancestor                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [UNSUPPORTED_STYLE position:absolute]']
  S39c opacity on an ancestor                                                    UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [UNSUPPORTED_STYLE opacity]']
  S39d a negative text-indent on the fact's own stub cell (TABLE_TEXT)           UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [UNSUPPORTED_STYLE text-indent:-18pt (negative or unrecognized length)]']
  S39e text colour equal to the background colour                                UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [COLOR_EQUALS_BACKGROUND (#ffffff)]']
  S40 an unparseable inline style on the fact                                    UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ["VISIBILITY_UNDETERMINED [STYLE_UNPARSEABLE ('display')]"]
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  97 synthetic cases and the set-level checks hold
  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT evidence: one script of 117 bytes before </body> = collected 2182382 - index 2182265
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone UNDETERMINED; displayed None; scale 6; decimals -5; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
      [A-SCRIPT, unapproved] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; displayed '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT evidence: one script of 117 bytes before </body> = collected 2182382 - index 2182265
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone UNDETERMINED; displayed None; scale 0; decimals 1; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
      [A-SCRIPT, unapproved] P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; displayed '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved] P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      A-SCRIPT evidence: one script of 117 bytes before </body> = collected 2324098 - index 2323981
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      [strict] occurrence f-367: value 7969000000 = instance 7969000000: True; zone UNDETERMINED; scale 6; decimals -6; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [A-SCRIPT, unapproved] occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT evidence: one script of 117 bytes before </body> = collected 3701704 - index 3701587
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone UNDETERMINED; displayed None; scale 0; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1844: zone UNDETERMINED; displayed None; scale 0; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
      [A-SCRIPT, unapproved] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      [A-SCRIPT, unapproved] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT evidence: one script of 117 bytes before </body> = collected 3701704 - index 3701587
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone UNDETERMINED; displayed None; scale 0; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1841: zone UNDETERMINED; displayed None; scale 3; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
      [A-SCRIPT, unapproved] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; displayed '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; displayed '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      [A-SCRIPT, unapproved] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed Revision 4 checks hold (illustrative only; they do not validate the methodology)
```

### A.7 Revision 4 evidence: the reproduced cases and every changed outcome

**Script:** [`diagnostics/qd5_scale_extraction/revision4_evidence.py`](../diagnostics/qd5_scale_extraction/revision4_evidence.py). It checks that `scale_check_r3.py` is byte-identical to Revision 3 (sha256 `0913304b…`) before importing it. It has three parts:
- **Part 1:** the owner's four cases on Revision 3 and on Revision 4.
- **Part 2:** every Revision 3 synthetic case.
- **Part 3:** every hash-verified worked example, under P0 and P1, for both the strict default and A-SCRIPT.

The recorded output is in [`revision4_evidence.txt`](../diagnostics/qd5_scale_extraction/revision4_evidence.txt):

```text
Part 1. The reported cases: Revision 3 (pinned) against Revision 4
  V1 heading cell 'In millions' with display:none      R3 VERIFIED   R4 UNKNOWN    [('f1', 'NOT_DECLARED', ('PRESENTATION_SCALE_NOT_DECLARED',))]
  V2 the same heading in a hidden caption              R3 VERIFIED   R4 UNKNOWN    [('f1', 'NOT_DECLARED', ('PRESENTATION_SCALE_NOT_DECLARED',))]
  V3 numeral 1<span style='display:none'>00</span>     R3 VERIFIED   R4 UNKNOWN    [('f1', 'NUMERAL_NOT_ESTABLISHED', ('NUMERAL_FRAGMENT_HIDDEN [display:none]',))]
  V4 stylesheet '#f1{display:none}', no class          R3 VERIFIED   R4 UNKNOWN    [('f1', 'VISIBILITY_UNDETERMINED', ('VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]',))]

Part 2. Every Revision 3 synthetic case under Revision 4
  S9 the only occurrence is hidden (ix:hidden): UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ['NOT_DISPLAYED', 'f1: NOT_DISPLAYED []']
        ->   ['NOT_DISPLAYED', "f1: NOT_DISPLAYED ['FACT_HIDDEN [ix:hidden]']"]
      occurrence f1: ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 0, '-5', '1234500000')
        ->   ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [ix:hidden]',), (), 0, '-5', None)
  S30 display:none on the fact itself (only occurrence): UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ['NOT_DISPLAYED', 'f1: NOT_DISPLAYED []']
        ->   ['NOT_DISPLAYED', "f1: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']"]
      occurrence f1: ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '100')
        ->   ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [display:none]',), (), 6, '-5', None)
  S30b display:none on the enclosing span (only occurrence): UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ['NOT_DISPLAYED', 'f1: NOT_DISPLAYED []']
        ->   ['NOT_DISPLAYED', "f1: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']"]
      occurrence f1: ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '100')
        ->   ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [display:none]',), (), 6, '-5', None)
  S30c visibility:hidden on the fact itself: UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ['NOT_DISPLAYED', 'f1: NOT_DISPLAYED []']
        ->   ['NOT_DISPLAYED', "f1: NOT_DISPLAYED ['FACT_HIDDEN [visibility:hidden]']"]
      occurrence f1: ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '100')
        ->   ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [visibility:hidden]',), (), 6, '-5', None)
  S30d the HTML hidden attribute on the fact's cell: UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ['NOT_DISPLAYED', 'f1: NOT_DISPLAYED []']
        ->   ['NOT_DISPLAYED', "f1: NOT_DISPLAYED ['FACT_HIDDEN [hidden attribute]']"]
      occurrence f1: ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '100')
        ->   ('f1', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [hidden attribute]',), (), 6, '-5', None)
  S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence: VERIFIED -> VERIFIED (result unchanged)
      reasons: ['f2: NOT_DISPLAYED []']
        ->   ["f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']"]
      occurrence f2: ('f2', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '100')
        ->   ('f2', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [display:none]',), (), 6, '-5', None)
  S30f visible consistent + hidden-on-fact with another value: still transformation-checked: UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ['DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000', 'f2: NOT_DISPLAYED []']
        ->   ['DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000', "f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']"]
      occurrence f2: ('f2', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '101')
        ->   ('f2', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [display:none]',), (), 6, '-5', None)
  S30g visible ambiguous + hidden consistent: hidden cannot rescue: UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ["f1: AMBIGUOUS ['UNRESOLVED_NOUN']", 'f2: NOT_DISPLAYED []']
        ->   ["f1: AMBIGUOUS ['UNRESOLVED_NOUN']", "f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']"]
      occurrence f2: ('f2', 'HIDDEN', 'NOT_DISPLAYED', None, (), (), 6, '-5', '100')
        ->   ('f2', 'HIDDEN', 'NOT_DISPLAYED', None, ('FACT_HIDDEN [display:none]',), (), 6, '-5', None)
  S30h a stylesheet plus a class on the fact's cell: visibility undetermined: UNKNOWN -> UNKNOWN (result unchanged)
      reasons: ["f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED (stylesheet classes are not evaluated)']"]
        ->   ["f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']"]
      occurrence f1: ('f1', 'UNDETERMINED', 'VISIBILITY_UNDETERMINED', None, ('VISIBILITY_UNDETERMINED (stylesheet classes are not evaluated)',), (), 6, '-5', '100')
        ->   ('f1', 'UNDETERMINED', 'VISIBILITY_UNDETERMINED', None, ('VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]',), (), 6, '-5', None)
  73 Revision 3 cases compared; 0 result changes; 9 with any change in result or record

Part 3. Hash-verified local worked examples (not P-1 candidates): Revision 3 against Revision 4
  MCD CommonStockSharesIssued f-228 [strict] P0: VERIFIED -> UNKNOWN  RESULT CHANGED  (records differ)
  MCD CommonStockSharesIssued f-228 [strict] P1: VERIFIED -> UNKNOWN  RESULT CHANGED  (records differ)
  MCD CommonStockSharesIssued f-228 [A-SCRIPT] P0: VERIFIED -> VERIFIED
  MCD CommonStockSharesIssued f-228 [A-SCRIPT] P1: VERIFIED -> VERIFIED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P0: CONTRADICTED -> UNKNOWN  RESULT CHANGED  (records differ)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P1: CONTRADICTED -> UNKNOWN  RESULT CHANGED  (records differ)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT] P0: CONTRADICTED -> CONTRADICTED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT] P1: CONTRADICTED -> CONTRADICTED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [strict]: AMBIGUOUS -> VISIBILITY_UNDETERMINED  STATUS CHANGED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [A-SCRIPT]: AMBIGUOUS -> AMBIGUOUS ['UNRESOLVED_NOUN']
  JNJ CommonStockSharesIssued f-145 [strict] P0: VERIFIED -> UNKNOWN  RESULT CHANGED  (records differ)
  JNJ CommonStockSharesIssued f-145 [strict] P1: VERIFIED -> UNKNOWN  RESULT CHANGED  (records differ)
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT] P0: VERIFIED -> VERIFIED
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT] P1: VERIFIED -> VERIFIED
  JNJ TreasuryStockCommonShares f-152 [strict] P0: UNKNOWN -> UNKNOWN  (records differ)
  JNJ TreasuryStockCommonShares f-152 [strict] P1: UNKNOWN -> UNKNOWN  (records differ)
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT] P1: UNKNOWN -> UNKNOWN
  strict: 9 comparisons, 7 result or status changes
  A-SCRIPT: 9 comparisons, 0 result or status changes
  A-SCRIPT is an unapproved option; its byte evidence shows a delivery-added script, not how any page renders.

No eligible real P-1 candidate exists in the local evidence; none has been tested.
```

**Synthetic coverage versus real-data evidence.** Parts 1 and 2, and A.6's new cases, are synthetic. Part 3 uses real local markup, but none of the facts is a P-1 candidate. Under the strict default, no local example can verify. No eligible real candidate has been tested.

**History note (R5-2).** A.6 and A.7 reproduce Revision 4's output verbatim. Its lines "A-SCRIPT evidence: …" and "its byte evidence shows a delivery-added script" overstate what the size match shows. They are preserved as history and superseded by §0.4 and A.8 to A.9.

### A.8 Revision 5 diagnostic

**Script:** [`diagnostics/qd5_scale_extraction/scale_check_r5.py`](../diagnostics/qd5_scale_extraction/scale_check_r5.py), standard library only. It is a copy of Revision 4 with two corrections:
- **R5-1:** visibility eligibility is applied before precedence.
- **R5-2:** the script-precondition commentary and output are corrected.

Cases S1 to S40 are kept, and S41 to S42d are added. The styling subset is unchanged. Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check_r5.py
```

The expected outcomes of the new cases are **proposed**, and passing them does not validate the methodology. The recorded output is in [`output_r5.txt`](../diagnostics/qd5_scale_extraction/output_r5.txt):

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     IS-13Cd PASS
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     IS-13Cd PASS
  S5b the same with V-EX not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     IS-13Cd PASS
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     IS-13Cd PASS
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     IS-13Cd PASS
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     IS-13Cd PASS
  S8b prose, no scale word, but scale 6                                          CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [ix:hidden]']
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED IS-13Cd FAIL
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      IS-13Cd UNKNOWN
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     IS-13Cd PASS
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S22 29-digit coefficient, scale 6, exact candidate                             VERIFIED     IS-13Cd PASS
  S22b the same, candidate equal only after rounding to 28 digits                UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 12345678901234567890123456789000000 vs candidate 12345678901234567890123456790000000
  S23 negative scale -2, exact candidate (no vocabulary declares -2)             CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S23b negative scale -2, rounded candidate                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 123456789012345678901234567.89 vs candidate 123456789012345678901234567.9
      f1: CONTRADICTED []
  S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's) VERIFIED     IS-13Cd PASS
  S24b sign='-', candidate without the sign                                      UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline -12345678901234567890123456789000000 vs candidate 12345678901234567890123456789000000
  S25 'dollars in millions except shares in thousands and shares in millions'; scale 6 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25b the assignments reversed; scale 6                                         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25c the conflicting phrase under P1 (one phrase: still ambiguous)             UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3 VERIFIED     IS-13Cd PASS
  S25e the identical repeated assignment; scale 6                                CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0              CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
  S26b the same paragraph; scale 6                                               VERIFIED     IS-13Cd PASS
  S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0 VERIFIED     IS-13Cd PASS
  S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6    UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S27 scale='bad': recorded, no crash                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SCALE_MALFORMED ('bad')"]
  S28 equal occurrences: decimals INF and decimals absent                        VERIFIED     IS-13Cd PASS
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', 'INF'), ('f2', 'ABSENT')]
      note: PRECISION_ABSENT f2 (a QD-4 matter; no effect on scale)
  S28b a single occurrence without decimals (QD-4 governs; scale unaffected)     VERIFIED     IS-13Cd PASS
      note: PRECISION_ABSENT f1 (a QD-4 matter; no effect on scale)
  S30 display:none on the fact itself (only occurrence)                          UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30b display:none on the enclosing span (only occurrence)                      UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30c visibility:hidden on the fact itself                                      UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [visibility:hidden]']
  S30d the HTML hidden attribute on the fact's cell                              UNKNOWN      IS-13Cd UNKNOWN
      NOT_DISPLAYED
      f1: NOT_DISPLAYED ['FACT_HIDDEN [hidden attribute]']
  S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence VERIFIED     IS-13Cd PASS
      f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30f visible consistent + hidden-on-fact with another value: still transformation-checked UNKNOWN      IS-13Cd UNKNOWN
      DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000
      f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30g visible ambiguous + hidden consistent: hidden cannot rescue               UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
      f2: NOT_DISPLAYED ['FACT_HIDDEN [display:none]']
  S30h a stylesheet plus a class on the fact's cell: visibility undetermined     UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S31 sign='bogus' on a positive fact                                            UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SIGN_MALFORMED ('bogus')"]
  S31b sign='' (empty)                                                           UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["SIGN_MALFORMED ('')"]
  S31c sign='-' with the exact negative candidate (negativity is IS-13Cb's)      VERIFIED     IS-13Cd PASS
  S32 'ixt' bound to an unrelated namespace                                      UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://example.com/not-a-registry}num-dot-decimal)']
  S32b the 'ixt' prefix unbound                                                  UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_PREFIX_UNBOUND ('ixt')"]
  S32c another prefix spelling bound to the supported namespace                  VERIFIED     IS-13Cd PASS
  S32d format without a prefix                                                   UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('num-dot-decimal')"]
  S32e 'ixt:numdotdecimal' (supported by name in Revisions 1-2; not in the local bindings) UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}numdotdecimal)']
  S32f 'ixt:fixed-zero' (supported in Revisions 1-2; its content rules are not established) UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero)']
  S32g the 'ix' prefix bound to an unrelated namespace: not an Inline XBRL fact  UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: element namespace 'http://example.com/other' is not Inline XBRL (http://www.xbrl.org/2013/inlineXBRL)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S32h the concept prefix bound to another taxonomy namespace                    UNKNOWN      IS-13Cd UNKNOWN
      BINDING_MISMATCH f1: concept {http://fasb.org/us-gaap/2024}CommonStockSharesOutstanding
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S33 '1,2,3' (not comma groups of three)                                        UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,2,3')"]
  S33b '12,34'                                                                   UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('12,34')"]
  S33c '1 234' (space separator)                                                 UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1 234')"]
  S33d '1,234.' (trailing point)                                                 UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,234.')"]
  S33e non-ASCII digits                                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('١٢٣')"]
  S33f '1,234,567.5' and '1234567.5' are both in the subset                      VERIFIED     IS-13Cd PASS
  S33g no format attribute with grouped digits '1,234'                           UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["UNSUPPORTED_LEXICAL_FORM ('1,234')"]
  S34 a malformed format value ('ixt:')                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('ixt:')"]
  S35 control: a visible heading cell 'In millions'; scale 6                     VERIFIED     IS-13Cd PASS
  S35b the heading cell hidden (display:none on the cell): no visible declaration UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In millions [display:none]')] (known-hidden; neither supports nor contradicts)
  S35c the heading in a hidden caption block                                     UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_HIDDEN [('TABLE', '(In millions) [display:none]')] (known-hidden; neither supports nor contradicts)
  S35d the heading in a hidden span inside a visible cell                        UNKNOWN      IS-13Cd UNKNOWN
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In millions [display:none]')] (known-hidden; neither supports nor contradicts)
  S36 visible 'In millions' + hidden '(In thousands)': the hidden one cannot contradict VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('TABLE', '(In thousands) [display:none]')] (known-hidden; neither supports nor contradicts)
  S36b visible '(In thousands)' + hidden 'In millions': the hidden one cannot support CONTRADICTED IS-13Cd FAIL
      f1: CONTRADICTED []
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In millions [display:none]')] (known-hidden; neither supports nor contradicts)
  S36c prose with a hidden '(in millions)'; scale 0: the reader sees a bare numeral (V-PROSE) VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('BLOCK', '(in millions) [display:none]')] (known-hidden; neither supports nor contradicts)
  S36d the same with the span's visibility undetermined: no fall-through to V-PROSE UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S36e a hidden scale word after the numeral is not an IN word; the visible heading decides VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('ROW', 'billion [display:none]')] (known-hidden; neither supports nor contradicts)
  S37 numeral '1<hidden>00</hidden>', candidate 100000000 (transformation text)  UNKNOWN      IS-13Cd UNKNOWN
      f1: NUMERAL_NOT_ESTABLISHED ['NUMERAL_FRAGMENT_HIDDEN [display:none]']
  S37b the same, candidate 1000000 (the visible remainder): never stripped       UNKNOWN      IS-13Cd UNKNOWN
      TRANSFORMATION_MISMATCH f1: inline 100000000 vs candidate 1000000
      f1: NUMERAL_NOT_ESTABLISHED ['NUMERAL_FRAGMENT_HIDDEN [display:none]']
  S37c control: '1<span>00</span>' with every fragment visible                   VERIFIED     IS-13Cd PASS
  S37d a numeral fragment with undetermined visibility                           UNKNOWN      IS-13Cd UNKNOWN
      f1: NUMERAL_NOT_ESTABLISHED ['NUMERAL_FRAGMENT_UNDETERMINED [UNSUPPORTED_STYLE font-size:0]']
  S38 stylesheet rule '#f1{display:none}' and no class attribute                 UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38b any stylesheet, even one with no matching rule                            UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38c a script element                                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
  S38d the same script excluded under the unapproved option A-SCRIPT (mechanism only) VERIFIED     IS-13Cd PASS
  S38e an event-handler attribute                                                UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [EVENT_HANDLER_ATTRIBUTE_PRESENT]']
  S39 supported inline styling on the chain (font, colour, padding, border)      VERIFIED     IS-13Cd PASS
  S39b position:absolute on an ancestor                                          UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [UNSUPPORTED_STYLE position:absolute]']
  S39c opacity on an ancestor                                                    UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [UNSUPPORTED_STYLE opacity]']
  S39d a negative text-indent on the fact's own stub cell (TABLE_TEXT)           UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [UNSUPPORTED_STYLE text-indent:-18pt (negative or unrecognized length)]']
  S39e text colour equal to the background colour                                UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [COLOR_EQUALS_BACKGROUND (#ffffff)]']
  S40 an unparseable inline style on the fact                                    UNKNOWN      IS-13Cd UNKNOWN
      f1: VISIBILITY_UNDETERMINED ["VISIBILITY_UNDETERMINED [STYLE_UNPARSEABLE ('display')]"]
  S41 owner's case: heading 'In thousands' with opacity:0; visible IN 'million'; P0 UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41b the same under P1: undetermined evidence blocks before precedence         UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41c reversed: visible heading 'In millions', IN word with opacity:0; P0       UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41d the reversed case under P1                                                UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41e undetermined ROW cell '(in thousands)', visible IN 'million'; P1          UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S42 control: visible heading 'In thousands' + visible IN 'million'; P0 (conflict) UNKNOWN      IS-13Cd UNKNOWN
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S42b the visible control under P1 (IN governs among eligible evidence)         VERIFIED     IS-13Cd PASS
  S42c control: known-hidden heading (display:none) + visible IN 'million'; P0   VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In thousands [display:none]')] (known-hidden; neither supports nor contradicts)
  S42d the known-hidden control under P1                                         VERIFIED     IS-13Cd PASS
      note: f1: EXCLUDED_HIDDEN [('TABLE', 'In thousands [display:none]')] (known-hidden; neither supports nor contradicts)
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  106 synthetic cases and the set-level checks hold
  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2182382 - index 2182265 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone UNDETERMINED; displayed None; scale 6; decimals -5; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
      [A-SCRIPT, unapproved assumption] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; displayed '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved assumption] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2182382 - index 2182265 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone UNDETERMINED; displayed None; scale 0; decimals 1; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
      [A-SCRIPT, unapproved assumption] P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; displayed '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved assumption] P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2324098 - index 2323981 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      [strict] occurrence f-367: value 7969000000 = instance 7969000000: True; zone UNDETERMINED; scale 6; decimals -6; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [A-SCRIPT, unapproved assumption] occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 3701704 - index 3701587 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone UNDETERMINED; displayed None; scale 0; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1844: zone UNDETERMINED; displayed None; scale 0; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
      [A-SCRIPT, unapproved assumption] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; displayed '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      [A-SCRIPT, unapproved assumption] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 3701704 - index 3701587 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone UNDETERMINED; displayed None; scale 0; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1841: zone UNDETERMINED; displayed None; scale 3; decimals -3; declared None; VISIBILITY_UNDETERMINED ['VISIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
      [A-SCRIPT, unapproved assumption] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; displayed '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; displayed '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      [A-SCRIPT, unapproved assumption] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed Revision 5 checks hold (illustrative only; they do not validate the methodology)
```

### A.9 Revision 5 evidence: the reproduced bypass and every changed outcome

**Script:** [`diagnostics/qd5_scale_extraction/revision5_evidence.py`](../diagnostics/qd5_scale_extraction/revision5_evidence.py). It checks that `scale_check_r4.py` is byte-identical to Revision 4 (sha256 `58e00cb3…`) before importing it. It has three parts:
- **Part 1:** the owner's case and its controls under P0 and P1, on Revision 4 and on Revision 5.
- **Part 2:** every Revision 4 synthetic case.
- **Part 3:** every hash-verified worked example, under the strict default and under the A-SCRIPT assumption.

The recorded output is in [`revision5_evidence.txt`](../diagnostics/qd5_scale_extraction/revision5_evidence.txt):

```text
Part 1. Visibility before precedence: Revision 4 (pinned) against Revision 5
  S41 owner's case: heading 'In thousands' with opacity:0; visible IN 'million'; P0  P0  R4 UNKNOWN   R5 UNKNOWN   ['AMBIGUOUS']
  S41b the same under P1: undetermined evidence blocks before precedence             P1  R4 VERIFIED  R5 UNKNOWN   ['AMBIGUOUS']
  S41c reversed: visible heading 'In millions', IN word with opacity:0; P0           P0  R4 UNKNOWN   R5 UNKNOWN   ['AMBIGUOUS']
  S41d the reversed case under P1                                                    P1  R4 UNKNOWN   R5 UNKNOWN   ['AMBIGUOUS']
  S41e undetermined ROW cell '(in thousands)', visible IN 'million'; P1              P1  R4 VERIFIED  R5 UNKNOWN   ['AMBIGUOUS']
  S42 control: visible heading 'In thousands' + visible IN 'million'; P0 (conflict)  P0  R4 UNKNOWN   R5 UNKNOWN   ['AMBIGUOUS']
  S42b the visible control under P1 (IN governs among eligible evidence)             P1  R4 VERIFIED  R5 VERIFIED  ['CONSISTENT']
  S42c control: known-hidden heading (display:none) + visible IN 'million'; P0       P0  R4 VERIFIED  R5 VERIFIED  ['CONSISTENT']
  S42d the known-hidden control under P1                                             P1  R4 VERIFIED  R5 VERIFIED  ['CONSISTENT']

Part 2. Every Revision 4 synthetic case under Revision 5
  S36d the same with the span's visibility undetermined: no fall-through to V-PROSE: UNKNOWN -> UNKNOWN
      occurrence f1: ('f1', 'PROSE', 'AMBIGUOUS', None, ('VISIBILITY_UNDETERMINED',), (('BLOCK', 'AMBIGUOUS', 'VISIBILITY_UNDETERMINED', '(in millions) [UNSUPPORTED_STYLE opacity]'),), 0, '-5', '100')
        ->   ('f1', 'PROSE', 'AMBIGUOUS', None, ('VISIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)',), (('BLOCK', 'AMBIGUOUS', 'VISIBILITY_UNDETERMINED', '(in millions) [UNSUPPORTED_STYLE opacity]'),), 0, '-5', '100')
  97 Revision 4 cases compared; 0 result changes; 1 with any change in result or record

Part 3. Hash-verified local worked examples (not P-1 candidates): Revision 4 against Revision 5
  MCD CommonStockSharesIssued f-228 [strict] P0: UNKNOWN -> UNKNOWN
  MCD CommonStockSharesIssued f-228 [strict] P1: UNKNOWN -> UNKNOWN
  MCD CommonStockSharesIssued f-228 [A-SCRIPT assumption] P0: VERIFIED -> VERIFIED
  MCD CommonStockSharesIssued f-228 [A-SCRIPT assumption] P1: VERIFIED -> VERIFIED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P0: UNKNOWN -> UNKNOWN
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P1: UNKNOWN -> UNKNOWN
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT assumption] P0: CONTRADICTED -> CONTRADICTED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT assumption] P1: CONTRADICTED -> CONTRADICTED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [strict]: VISIBILITY_UNDETERMINED -> VISIBILITY_UNDETERMINED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [A-SCRIPT assumption]: AMBIGUOUS -> AMBIGUOUS
  JNJ CommonStockSharesIssued f-145 [strict] P0: UNKNOWN -> UNKNOWN
  JNJ CommonStockSharesIssued f-145 [strict] P1: UNKNOWN -> UNKNOWN
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT assumption] P0: VERIFIED -> VERIFIED
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT assumption] P1: VERIFIED -> VERIFIED
  JNJ TreasuryStockCommonShares f-152 [strict] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [strict] P1: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT assumption] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT assumption] P1: UNKNOWN -> UNKNOWN
  18 comparisons; 0 with any change in result or record
  A-SCRIPT is an unapproved modelling assumption. Its size precondition is consistent with delivery insertion;
  it does not establish insertion, origin, harmlessness, historical availability, or that the remaining
  bytes equal the filed document. Under it, the artifact analyzed is the collected document as hashed.

No eligible real P-1 candidate exists in the local evidence; none has been tested.
```

**Synthetic coverage versus real-data evidence.** Parts 1 and 2, and A.8's new cases, are synthetic. Part 3 uses real local markup for facts that are not P-1 candidates. Under the strict default, no local example can verify, and A-SCRIPT's results describe the collected artifact under an assumption, not the filed document. No eligible real candidate has been tested.

### A.10 Revision 6 diagnostic

**Script:** [`diagnostics/qd5_scale_extraction/scale_check_r6.py`](../diagnostics/qd5_scale_extraction/scale_check_r6.py), standard library only. It is a copy of Revision 5 with R6-1 to R6-5 (§15.4). "Eligible" means source-text eligible, never seen or displayed.
- **Cases:** S1 to S42d are kept. Revision 6 changes one inherited expectation, S37c; its synthetic fixtures declare the XHTML default namespace, and S30d's `hidden` attribute is written as XML. S43 to S47 are added.
- **Lexical policy:** `lexical_policy="R3_SUBSET"` (the default) applies the proposed restriction, and `"TR4_FULL"` shows the unapproved alternative (SD-12). *(Corrected in Revision 7: `TR4_FULL` overstated its coverage and refused ".5". See §16.3 and A.12.)*

Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check_r6.py
```

The expected outcomes are **proposed**, and passing them does not validate the methodology. The printed "proposed mapping" is not an IS-13Cd status. The recorded output is in [`output_r6.txt`](../diagnostics/qd5_scale_extraction/output_r6.txt):

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing; 'eligible' means
        source-text eligible under the extraction policy, never seen or displayed)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S5b the same with V-EX not approved                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S8b prose, no scale word, but scale 6                                          CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [ix:hidden]']
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S22 29-digit coefficient, scale 6, exact candidate                             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S22b the same, candidate equal only after rounding to 28 digits                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 12345678901234567890123456789000000 vs candidate 12345678901234567890123456790000000
  S23 negative scale -2, exact candidate (no vocabulary declares -2)             CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S23b negative scale -2, rounded candidate                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 123456789012345678901234567.89 vs candidate 123456789012345678901234567.9
      f1: CONTRADICTED []
  S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S24b sign='-', candidate without the sign                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline -12345678901234567890123456789000000 vs candidate 12345678901234567890123456789000000
  S25 'dollars in millions except shares in thousands and shares in millions'; scale 6 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25b the assignments reversed; scale 6                                         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25c the conflicting phrase under P1 (one phrase: still ambiguous)             UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3 VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S25e the identical repeated assignment; scale 6                                CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0              CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S26b the same paragraph; scale 6                                               VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0 VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S27 scale='bad': recorded, no crash                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SCALE_INVALID ('bad'; not an xs:integer)"]
  S28 equal occurrences: decimals INF and decimals absent                        VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', 'INF'), ('f2', 'ABSENT')]
      note: PRECISION_ABSENT f2 (a QD-4 matter; no effect on scale)
  S28b a single occurrence without decimals (QD-4 governs; scale unaffected)     VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: PRECISION_ABSENT f1 (a QD-4 matter; no effect on scale)
  S30 display:none on the fact itself (only occurrence)                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30b display:none on the enclosing span (only occurrence)                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30c visibility:hidden on the fact itself                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [visibility:hidden (inherited; not overridden)]']
  S30d the HTML hidden attribute on the fact's cell                              UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [HIDDEN_ATTRIBUTE (can be overridden by CSS, S7 §6.1; exclusion not established)]']
  S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      f2: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30f visible consistent + hidden-on-fact with another value: still transformation-checked UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000
      f2: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30g visible ambiguous + hidden consistent: hidden cannot rescue               UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
      f2: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30h a stylesheet plus a class on the fact's cell: visibility undetermined     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S31 sign='bogus' on a positive fact                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SIGN_INVALID ('bogus'; S1 §10.1.1 requires '-')"]
  S31b sign='' (empty)                                                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SIGN_INVALID (''; S1 §10.1.1 requires '-')"]
  S31c sign='-' with the exact negative candidate (negativity is IS-13Cb's)      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S32 'ixt' bound to an unrelated namespace                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://example.com/not-a-registry}num-dot-decimal)']
  S32b the 'ixt' prefix unbound                                                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["FORMAT_PREFIX_UNBOUND ('ixt')"]
  S32c another prefix spelling bound to the supported namespace                  VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S32d format without a prefix                                                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["FORMAT_QNAME_UNPREFIXED_UNSUPPORTED ('num-dot-decimal')"]
  S32e 'ixt:numdotdecimal' (supported by name in Revisions 1-2; not in the local bindings) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}numdotdecimal)']
  S32f 'ixt:fixed-zero' (supported in Revisions 1-2; its content rules are not established) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero)']
  S32g the 'ix' prefix bound to an unrelated namespace: not an Inline XBRL fact  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_MISMATCH f1: element namespace 'http://example.com/other' is not Inline XBRL (http://www.xbrl.org/2013/inlineXBRL)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S32h the concept prefix bound to another taxonomy namespace                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_MISMATCH f1: concept {http://fasb.org/us-gaap/2024}CommonStockSharesOutstanding
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S33 '1,2,3' (not comma groups of three)                                        UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1,2,3'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S33b '12,34'                                                                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('12,34'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S33c '1 234' (space separator)                                                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1 234'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S33d '1,234.' (trailing point)                                                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('1,234.'; does not match numDotDecimalType, S2 §4.1)"]
  S33e non-ASCII digits                                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('١٢٣'; does not match numDotDecimalType, S2 §4.1)"]
  S33f '1,234,567.5' and '1234567.5' are both in the subset                      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S33g no format attribute with grouped digits '1,234'                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1,234'; no format: 'non-negative number' is undefined in S1 §10.1.2, so the plain-digits rule is an assumption)"]
  S34 a malformed format value ('ixt:')                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('ixt:')"]
  S35 control: a visible heading cell 'In millions'; scale 6                     VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S35b the heading cell hidden (display:none on the cell): no visible declaration UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In millions [display:none]')] (excluded source text; neither supports nor contradicts)
  S35c the heading in a hidden caption block                                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', '(In millions) [display:none]')] (excluded source text; neither supports nor contradicts)
  S35d the heading in a hidden span inside a visible cell                        UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In millions [display:none]')] (excluded source text; neither supports nor contradicts)
  S36 visible 'In millions' + hidden '(In thousands)': the hidden one cannot contradict VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', '(In thousands) [display:none]')] (excluded source text; neither supports nor contradicts)
  S36b visible '(In thousands)' + hidden 'In millions': the hidden one cannot support CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In millions [display:none]')] (excluded source text; neither supports nor contradicts)
  S36c prose with a hidden '(in millions)'; scale 0: the reader sees a bare numeral (V-PROSE) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('BLOCK', '(in millions) [display:none]')] (excluded source text; neither supports nor contradicts)
  S36d the same with the span's visibility undetermined: no fall-through to V-PROSE UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S36e a hidden scale word after the numeral is not an IN word; the visible heading decides VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('ROW', 'billion [display:none]')] (excluded source text; neither supports nor contradicts)
  S37 numeral '1<hidden>00</hidden>', candidate 100000000 (transformation text)  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S37b the same, candidate 1000000 (the visible remainder): never stripped       UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S37c control: '1<span>00</span>' with every fragment visible                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S37d a numeral fragment with undetermined visibility                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S38 stylesheet rule '#f1{display:none}' and no class attribute                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38b any stylesheet, even one with no matching rule                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38c a script element                                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
  S38d the same script excluded under the unapproved option A-SCRIPT (mechanism only) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S38e an event-handler attribute                                                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [EVENT_HANDLER_ATTRIBUTE_PRESENT]']
  S39 supported inline styling on the chain (font, colour, padding, border)      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S39b position:absolute on an ancestor                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [UNSUPPORTED_STYLE position:absolute]']
  S39c opacity on an ancestor                                                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [UNSUPPORTED_STYLE opacity]']
  S39d a negative text-indent on the fact's own stub cell (TABLE_TEXT)           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [UNSUPPORTED_STYLE text-indent:-18pt (negative or unrecognized length)]']
  S39e text colour equal to the background colour                                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [COLOR_EQUALS_BACKGROUND (#ffffff; a conservative refusal, not a test)]']
  S40 an unparseable inline style on the fact                                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ["ELIGIBILITY_UNDETERMINED [STYLE_UNPARSEABLE ('display')]"]
  S41 owner's case: heading 'In thousands' with opacity:0; visible IN 'million'; P0 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41b the same under P1: undetermined evidence blocks before precedence         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41c reversed: visible heading 'In millions', IN word with opacity:0; P0       UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41d the reversed case under P1                                                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41e undetermined ROW cell '(in thousands)', visible IN 'million'; P1          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S42 control: visible heading 'In thousands' + visible IN 'million'; P0 (conflict) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S42b the visible control under P1 (IN governs among eligible evidence)         VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S42c control: known-hidden heading (display:none) + visible IN 'million'; P0   VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In thousands [display:none]')] (excluded source text; neither supports nor contradicts)
  S42d the known-hidden control under P1                                         VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In thousands [display:none]')] (excluded source text; neither supports nor contradicts)
  S43 element child inside ix:nonFraction ('1<span>00</span>', all eligible): non-conformant UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S43b conforming nested facts (same format, scale and unit; outer in another context) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S43c nested facts with different scales (6 around 3)                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NESTED_FACT_MISMATCH f0 (S1 §10.1.1: format, scale and unitRef must match)']
  S43d nested facts with different formats (absent around num-dot-decimal)       UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NESTED_FACT_MISMATCH f0 (S1 §10.1.1: format, scale and unitRef must match)']
  S43e text beside a nested fact (two children): non-conformant                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NESTED_STRUCTURE_NONCONFORMANT f0 (an enclosing ix:nonFraction does not have exactly one child, S1 §10.1.1)']
  S43f an xsi:nil fact is unsupported                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NIL_FACT_UNSUPPORTED']
  S44 no format, an em space before '100' (not XML white space)                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('\\u2003100'; no format: 'non-negative number' is undefined in S1 §10.1.2, so the plain-digits rule is an assumption)"]
  S44b num-dot-decimal with XML white space around '1,234.5' (collapsed per TR4's type) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S44c '1 234.5' (no-break space separator): TR4-valid, outside the proposed subset UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1\\xa0234.5'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S44d the same under lexical_policy TR4_FULL (an unapproved option)             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S44e '1,2,3': TR4-valid, refused only by the proposed subset                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1,2,3'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S44f '1,2,3' under TR4_FULL (an unapproved option)                             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S44g '1.2.3': invalid TR4 input under both policies                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('1.2.3'; does not match numDotDecimalType, S2 §4.1)"]
  S44h ',' alone: matches the pattern but yields no decimal                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_OUTPUT_NOT_ESTABLISHED (','; no non-negative decimal results)"]
  S44i scale '+6': a valid xs:integer, outside the proposed subset               UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SCALE_OUTSIDE_SUPPORTED_SUBSET ('+6'; a valid xs:integer refused by the proposed subset)"]
  S44j scale '+6' under TR4_FULL (an unapproved option)                          VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S45 prefixes 'ix' (unrelated) and 'IX' (Inline XBRL): IX:nonFraction binds by namespace, case-sensitively VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S45b attribute 'CONTEXTREF' is not 'contextRef' (XML names are case-sensitive) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S46 visibility:hidden container with a visibility:visible '(In thousands)' inside, plus 'In millions' UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S46b the same container without the override: '(In thousands)' is excluded source text VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', '(In thousands) [visibility:hidden (inherited; not overridden)]')] (excluded source text; neither supports nor contradicts)
  S46c hidden attribute plus inline display:block on '(In thousands)'            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S46d hidden attribute alone on '(In thousands)': exclusion not established     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S46e a fact styled 'display:none !important; display:block'                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [IMPORTANT_DECLARATION (display:none !important; cascade not evaluated)]']
  S46f an xml-stylesheet processing instruction                                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PROCESSING_INSTRUCTION_PRESENT]']
  S47 a document that is not well-formed XML                                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DOCUMENT_NOT_WELL_FORMED (mismatched tag: line 1, column 2618)
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  131 synthetic cases and the set-level checks hold
  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2182382 - index 2182265 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone UNDETERMINED; eligible text None; scale 6; decimals -5; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
      [A-SCRIPT, unapproved assumption] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; eligible text '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved assumption] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2182382 - index 2182265 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone UNDETERMINED; eligible text None; scale 0; decimals 1; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
      [A-SCRIPT, unapproved assumption] P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; eligible text '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved assumption] P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2324098 - index 2323981 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      [strict] occurrence f-367: value 7969000000 = instance 7969000000: True; zone UNDETERMINED; scale 6; decimals -6; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [A-SCRIPT, unapproved assumption] occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 3701704 - index 3701587 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone UNDETERMINED; eligible text None; scale 0; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1844: zone UNDETERMINED; eligible text None; scale 0; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
      [A-SCRIPT, unapproved assumption] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; eligible text '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; eligible text '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      [A-SCRIPT, unapproved assumption] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 3701704 - index 3701587 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone UNDETERMINED; eligible text None; scale 0; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1841: zone UNDETERMINED; eligible text None; scale 3; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
      [A-SCRIPT, unapproved assumption] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; eligible text '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; eligible text '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      [A-SCRIPT, unapproved assumption] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed Revision 6 checks hold (illustrative only; they do not validate the methodology; no result satisfies IS-13Cd while the method's operational rules are unapproved)
```

### A.11 Revision 6 evidence: the recorded deviations, every changed outcome, and the extraction layer on local markup

**Script:** [`diagnostics/qd5_scale_extraction/revision6_evidence.py`](../diagnostics/qd5_scale_extraction/revision6_evidence.py). It checks that `scale_check_r5.py` is byte-identical to Revision 5 (sha256 `e22fd7f0…`) before importing it. It has four parts:
- **Part 1:** the deviations of §14 on Revision 5 and on Revision 6.
- **Part 2:** every Revision 5 synthetic case, normalized for the SD-11 renames, so that substantive changes are listed separately.
- **Part 3:** every hash-verified worked example, strict and under A-SCRIPT.
- **Part 4:** every Inline XBRL numeric fact of the three local filings, under both lexical policies, against the SEC-generated instance.

The recorded output is in [`revision6_evidence.txt`](../diagnostics/qd5_scale_extraction/revision6_evidence.txt):

```text
Part 1. The deviations recorded in §14 (Appendix C): Revision 5 (pinned) against Revision 6
  S43 element child inside ix:nonFraction ('1<span>00</span>', all eligible): non-confor
      R5 VERIFIED      R6 UNKNOWN   ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S43c nested facts with different scales (6 around 3)                                  
      R5 CONTRADICTED  R6 UNKNOWN   ['NESTED_FACT_MISMATCH f0 (S1 §10.1.1: format, scale and unitRef must match)']
  S43e text beside a nested fact (two children): non-conformant                         
      R5 VERIFIED      R6 UNKNOWN   ['NESTED_STRUCTURE_NONCONFORMANT f0 (an enclosing ix:nonFraction does not have exactly one child, S1 §10.1.1)']
  S44 no format, an em space before '100' (not XML white space)                         
      R5 VERIFIED      R6 UNKNOWN   ["OUTSIDE_SUPPORTED_SUBSET ('\\u2003100'; no format: 'non-negative number' is undefined in S1 §10.1.2, so the plain-digits rule is an assumption)"]
  S44c '1 234.5' (no-break space separator): TR4-valid, outside the proposed subset     
      R5 UNKNOWN       R6 UNKNOWN   ["OUTSIDE_SUPPORTED_SUBSET ('1\\xa0234.5'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S44e '1,2,3': TR4-valid, refused only by the proposed subset                          
      R5 UNKNOWN       R6 UNKNOWN   ["OUTSIDE_SUPPORTED_SUBSET ('1,2,3'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S44i scale '+6': a valid xs:integer, outside the proposed subset                      
      R5 UNKNOWN       R6 UNKNOWN   ["SCALE_OUTSIDE_SUPPORTED_SUBSET ('+6'; a valid xs:integer refused by the proposed subset)"]
  S45 prefixes 'ix' (unrelated) and 'IX' (Inline XBRL): IX:nonFraction binds by namespac
      R5 VERIFIED      R6 VERIFIED  []
  S45b attribute 'CONTEXTREF' is not 'contextRef' (XML names are case-sensitive)        
      R5 VERIFIED      R6 UNKNOWN   ['BINDING_FAILED: no equivalent inline fact with id f1']
  S46 visibility:hidden container with a visibility:visible '(In thousands)' inside, plu
      R5 VERIFIED      R6 UNKNOWN   ['CONFLICTING_DECLARATIONS [3, 6]']
  S46b the same container without the override: '(In thousands)' is excluded source text
      R5 VERIFIED      R6 VERIFIED  []
  S46c hidden attribute plus inline display:block on '(In thousands)'                   
      R5 VERIFIED      R6 UNKNOWN   ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S46d hidden attribute alone on '(In thousands)': exclusion not established            
      R5 VERIFIED      R6 UNKNOWN   ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S46e a fact styled 'display:none !important; display:block'                           
      R5 VERIFIED      R6 UNKNOWN   ['ELIGIBILITY_UNDETERMINED [IMPORTANT_DECLARATION (display:none !important; cascade not evaluated)]']
  S46f an xml-stylesheet processing instruction                                         
      R5 VERIFIED      R6 UNKNOWN   ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PROCESSING_INSTRUCTION_PRESENT]']
  S47 a document that is not well-formed XML                                            
      R5 VERIFIED      R6 UNKNOWN   ['DOCUMENT_NOT_WELL_FORMED (mismatched tag: line 1, column 2618)']

Part 2. Every Revision 5 synthetic case under Revision 6 (fixtures given the XHTML default namespace)
  RECORD  S30d the HTML hidden attribute on the fact's cell: (('f1', 'EXCLUDED', 'EXCLUDED_BY_MARKUP', None),)
          -> ()  ['DOCUMENT_NOT_WELL_FORMED (not well-formed (invalid token): line 1, column 2194)']
  RECORD  S37 numeral '1<hidden>00</hidden>', candidate 100000000 (transformation text): (('f1', 'NUMERAL_NOT_ESTABLISHED', 'NUMERAL_NOT_ESTABLISHED', None),)
          -> (('f1', 'NUMERAL_NOT_ESTABLISHED', 'UNSUPPORTED', None),)  ["f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']"]
  RECORD  S37b the same, candidate 1000000 (the visible remainder): never stripped: (('f1', 'NUMERAL_NOT_ESTABLISHED', 'NUMERAL_NOT_ESTABLISHED', None),)
          -> (('f1', 'NUMERAL_NOT_ESTABLISHED', 'UNSUPPORTED', None),)  ["f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']"]
  RESULT  S37c control: '1<span>00</span>' with every fragment visible: VERIFIED -> UNKNOWN  ["f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']"]
  RECORD  S37d a numeral fragment with undetermined visibility: (('f1', 'NUMERAL_NOT_ESTABLISHED', 'NUMERAL_NOT_ESTABLISHED', None),)
          -> (('f1', 'NUMERAL_NOT_ESTABLISHED', 'UNSUPPORTED', None),)  ["f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']"]
  106 Revision 5 cases: 1 result changes; 4 other substantive record changes; 101 unchanged apart from the SD-11 renames and reason wording

Part 3. Hash-verified local worked examples (not P-1 candidates): Revision 5 against Revision 6
  MCD CommonStockSharesIssued f-228 [strict] P0: UNKNOWN -> UNKNOWN
  MCD CommonStockSharesIssued f-228 [strict] P1: UNKNOWN -> UNKNOWN
  MCD CommonStockSharesIssued f-228 [A-SCRIPT assumption] P0: VERIFIED -> VERIFIED
  MCD CommonStockSharesIssued f-228 [A-SCRIPT assumption] P1: VERIFIED -> VERIFIED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P0: UNKNOWN -> UNKNOWN
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P1: UNKNOWN -> UNKNOWN
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT assumption] P0: CONTRADICTED -> CONTRADICTED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT assumption] P1: CONTRADICTED -> CONTRADICTED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [strict]: ELIGIBILITY_UNDETERMINED -> ELIGIBILITY_UNDETERMINED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [A-SCRIPT assumption]: AMBIGUOUS -> AMBIGUOUS
  JNJ CommonStockSharesIssued f-145 [strict] P0: UNKNOWN -> UNKNOWN
  JNJ CommonStockSharesIssued f-145 [strict] P1: UNKNOWN -> UNKNOWN
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT assumption] P0: VERIFIED -> VERIFIED
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT assumption] P1: VERIFIED -> VERIFIED
  JNJ TreasuryStockCommonShares f-152 [strict] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [strict] P1: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT assumption] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT assumption] P1: UNKNOWN -> UNKNOWN
  18 comparisons; 0 with a change in result or occurrence status (after renames)

Part 4. Revision 6 extraction layer on every Inline XBRL numeric fact of the local filings (real markup)
  JNJ [R3_SUBSET] 2962 facts: {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 229, 'supported': 2731}
      supported facts against the SEC-generated instance: {'equal': 2731}
  JNJ [TR4_FULL] 2962 facts: {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 229, 'supported': 2731}
      supported facts against the SEC-generated instance: {'equal': 2731}
      TR4-valid forms refused only by the proposed subset: 0 []
  MCD [R3_SUBSET] 1212 facts: {'NIL_FACT_UNSUPPORTED': 3, 'UNSUPPORTED_FORMAT': 46, 'supported': 1163}
      supported facts against the SEC-generated instance: {'equal': 1163}
  MCD [TR4_FULL] 1212 facts: {'NIL_FACT_UNSUPPORTED': 3, 'UNSUPPORTED_FORMAT': 46, 'supported': 1163}
      supported facts against the SEC-generated instance: {'equal': 1163}
      TR4-valid forms refused only by the proposed subset: 0 []
  WMT [R3_SUBSET] 1198 facts: {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 34, 'supported': 1162}
      supported facts against the SEC-generated instance: {'equal': 1162}
  WMT [TR4_FULL] 1198 facts: {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 34, 'supported': 1162}
      supported facts against the SEC-generated instance: {'equal': 1162}
      TR4-valid forms refused only by the proposed subset: 0 []
  Agreement shows consistency with one unidentified processor on observed forms; it is not conformance.

No eligible real P-1 candidate exists in the local evidence; none has been tested. No result satisfies IS-13Cd.
```

**Synthetic coverage versus real-data evidence.** Parts 1 and 2, and A.10's new cases, are synthetic. Parts 3 and 4 use real local markup for facts that are not P-1 candidates. No eligible real candidate has been tested, and no result satisfies IS-13Cd.

### A.12 Revision 7 diagnostic

**Script:** [`diagnostics/qd5_scale_extraction/scale_check_r7.py`](../diagnostics/qd5_scale_extraction/scale_check_r7.py), standard library only. It is a copy of Revision 6 with R7-1 and R7-2 (§16).
- **Cases:** S1 to S47 are kept, with inherited `TR4_FULL` arguments run as the explicit pair of sub-choices. S48 to S49k are added.
- **Lexical policy:** `"TR4_NUM_DOT_DECIMAL"` and `"XS_INTEGER"` are the unapproved alternatives (SD-12).

Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/scale_check_r7.py
```

The expected outcomes are **proposed**, and the printed "proposed mapping" is not an IS-13Cd status. The recorded output is in [`output_r7.txt`](../diagnostics/qd5_scale_extraction/output_r7.txt):

```text
Part S. Synthetic counterexamples (expected outcomes are PROPOSED; passing validates nothing; 'eligible' means
        source-text eligible under the extraction policy, never seen or displayed)
  S1 data cell; '(In millions, except per share data)'; scale 6                  VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S2 same heading; tag carries the displayed number unscaled (scale absent)      CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S3 '(Amounts in millions)': the noun 'amounts' is not resolved                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
  S4 '(Dollars in millions)' only: no declaration covers share counts            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S5b the same with V-EX not approved                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S6 table '(In millions)' and row stub '(in thousands)'; scale 3; P0            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S6b the same under P1 (row governs)                                            VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S7 stub text '1,234.5 million shares' under 'In millions'; scale 6             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S7b stub text '1.2345 billion shares' under 'In millions'; scale 9; P0         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']
  S7c the same under P1 (in-text word governs)                                   VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)                             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S8b prose, no scale word, but scale 6                                          CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED ['PROSE_NUMERAL_LITERAL (V-PROSE)']
  S8c prose with V-PROSE not approved                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S9 the only occurrence is hidden (ix:hidden)                                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [ix:hidden]']
  S10 two occurrences: one consistent, one contradicted                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_VALUE_CONFLICT f2: inline 1234.5 vs candidate 1234500000
      f2: CONTRADICTED []
  S10b two occurrences, equal values: one consistent, one contradicted           CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f2: CONTRADICTED []
  S11 two occurrences: one consistent, one under an ambiguous heading            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f2: AMBIGUOUS ['UNRESOLVED_NOUN']
  S12 unsupported transformation format                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.sec.gov/inlineXBRL/transformation/2015-08-31}numwordsen)']
  S13 candidate value differs from the inline transformation                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 1234500000 vs candidate 1234.5
  S14 the candidate's id is bound to a dimensional inline context                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_MISMATCH f1: inline context is dimensional
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S15 unrecognized heading '(000s omitted)'                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRECOGNIZED_DECLARATION']
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0 VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S17 a heading before a page break does not reach the next page's table         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
  S18 precision differs across consistent occurrences; decimals never decides    VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', '-5'), ('f2', 'INF')]
  S19 qualified noun '(Shares of treasury stock in thousands)'                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
  S20 two table headings, one agreeing with the tag: never picked                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S22 29-digit coefficient, scale 6, exact candidate                             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S22b the same, candidate equal only after rounding to 28 digits                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 12345678901234567890123456789000000 vs candidate 12345678901234567890123456790000000
  S23 negative scale -2, exact candidate (no vocabulary declares -2)             CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S23b negative scale -2, rounded candidate                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 123456789012345678901234567.89 vs candidate 123456789012345678901234567.9
      f1: CONTRADICTED []
  S24 sign='-' on a 29-digit coefficient, exact negative candidate (negativity is IS-13Cb's) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S24b sign='-', candidate without the sign                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline -12345678901234567890123456789000000 vs candidate 12345678901234567890123456789000000
  S25 'dollars in millions except shares in thousands and shares in millions'; scale 6 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25b the assignments reversed; scale 6                                         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25c the conflicting phrase under P1 (one phrase: still ambiguous)             UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_ASSIGNMENTS [3, 6]']
  S25d identical repeated assignment 'shares in thousands and shares in thousands'; scale 3 VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S25e the identical repeated assignment; scale 6                                CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S26 prose 'Shares outstanding (in millions): 100 shares'; scale 0              CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S26b the same paragraph; scale 6                                               VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S26c prose 'Shares outstanding, in millions: 100' (unparenthesized wording); scale 0 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0 VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S26e table stub with unparenthesized wording 'Shares, in millions'; scale 6    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_SCALE_WORDING']
  S27 scale='bad': recorded, no crash                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SCALE_INVALID ('bad'; not an xs:integer)"]
  S28 equal occurrences: decimals INF and decimals absent                        VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: DIFFERING_PRECISION_DECLARATIONS [('f1', 'INF'), ('f2', 'ABSENT')]
      note: PRECISION_ABSENT f2 (a QD-4 matter; no effect on scale)
  S28b a single occurrence without decimals (QD-4 governs; scale unaffected)     VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: PRECISION_ABSENT f1 (a QD-4 matter; no effect on scale)
  S30 display:none on the fact itself (only occurrence)                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30b display:none on the enclosing span (only occurrence)                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30c visibility:hidden on the fact itself                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      NO_ELIGIBLE_OCCURRENCE
      f1: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [visibility:hidden (inherited; not overridden)]']
  S30d the HTML hidden attribute on the fact's cell                              UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [HIDDEN_ATTRIBUTE (can be overridden by CSS, S7 §6.1; exclusion not established)]']
  S30e visible consistent + hidden-on-fact under a contradicting heading: hidden is not evidence VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      f2: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30f visible consistent + hidden-on-fact with another value: still transformation-checked UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_VALUE_CONFLICT f2: inline 101000000 vs candidate 100000000
      f2: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30g visible ambiguous + hidden consistent: hidden cannot rescue               UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['UNRESOLVED_NOUN']
      f2: EXCLUDED_BY_MARKUP ['FACT_EXCLUDED [display:none]']
  S30h a stylesheet plus a class on the fact's cell: visibility undetermined     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S31 sign='bogus' on a positive fact                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SIGN_INVALID ('bogus'; S1 §10.1.1 requires '-')"]
  S31b sign='' (empty)                                                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SIGN_INVALID (''; S1 §10.1.1 requires '-')"]
  S31c sign='-' with the exact negative candidate (negativity is IS-13Cb's)      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S32 'ixt' bound to an unrelated namespace                                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://example.com/not-a-registry}num-dot-decimal)']
  S32b the 'ixt' prefix unbound                                                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["FORMAT_PREFIX_UNBOUND ('ixt')"]
  S32c another prefix spelling bound to the supported namespace                  VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S32d format without a prefix                                                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["FORMAT_QNAME_UNPREFIXED_UNSUPPORTED ('num-dot-decimal')"]
  S32e 'ixt:numdotdecimal' (supported by name in Revisions 1-2; not in the local bindings) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}numdotdecimal)']
  S32f 'ixt:fixed-zero' (supported in Revisions 1-2; its content rules are not established) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['UNSUPPORTED_FORMAT ({http://www.xbrl.org/inlineXBRL/transformation/2020-02-12}fixed-zero)']
  S32g the 'ix' prefix bound to an unrelated namespace: not an Inline XBRL fact  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_MISMATCH f1: element namespace 'http://example.com/other' is not Inline XBRL (http://www.xbrl.org/2013/inlineXBRL)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S32h the concept prefix bound to another taxonomy namespace                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_MISMATCH f1: concept {http://fasb.org/us-gaap/2024}CommonStockSharesOutstanding
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S33 '1,2,3' (not comma groups of three)                                        UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1,2,3'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S33b '12,34'                                                                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('12,34'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S33c '1 234' (space separator)                                                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1 234'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S33d '1,234.' (trailing point)                                                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('1,234.'; does not match numDotDecimalType, S2 §4.1)"]
  S33e non-ASCII digits                                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('١٢٣'; does not match numDotDecimalType, S2 §4.1)"]
  S33f '1,234,567.5' and '1234567.5' are both in the subset                      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S33g no format attribute with grouped digits '1,234'                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1,234'; no format: 'non-negative number' is undefined in S1 §10.1.2, so the plain-digits rule is an assumption)"]
  S34 a malformed format value ('ixt:')                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["FORMAT_QNAME_MALFORMED ('ixt:')"]
  S35 control: a visible heading cell 'In millions'; scale 6                     VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S35b the heading cell hidden (display:none on the cell): no visible declaration UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In millions [display:none]')] (excluded source text; neither supports nor contradicts)
  S35c the heading in a hidden caption block                                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', '(In millions) [display:none]')] (excluded source text; neither supports nor contradicts)
  S35d the heading in a hidden span inside a visible cell                        UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In millions [display:none]')] (excluded source text; neither supports nor contradicts)
  S36 visible 'In millions' + hidden '(In thousands)': the hidden one cannot contradict VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', '(In thousands) [display:none]')] (excluded source text; neither supports nor contradicts)
  S36b visible '(In thousands)' + hidden 'In millions': the hidden one cannot support CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In millions [display:none]')] (excluded source text; neither supports nor contradicts)
  S36c prose with a hidden '(in millions)'; scale 0: the reader sees a bare numeral (V-PROSE) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('BLOCK', '(in millions) [display:none]')] (excluded source text; neither supports nor contradicts)
  S36d the same with the span's visibility undetermined: no fall-through to V-PROSE UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S36e a hidden scale word after the numeral is not an IN word; the visible heading decides VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('ROW', 'billion [display:none]')] (excluded source text; neither supports nor contradicts)
  S37 numeral '1<hidden>00</hidden>', candidate 100000000 (transformation text)  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S37b the same, candidate 1000000 (the visible remainder): never stripped       UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S37c control: '1<span>00</span>' with every fragment visible                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S37d a numeral fragment with undetermined visibility                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S38 stylesheet rule '#f1{display:none}' and no class attribute                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38b any stylesheet, even one with no matching rule                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PRESENT]']
  S38c a script element                                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
  S38d the same script excluded under the unapproved option A-SCRIPT (mechanism only) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S38e an event-handler attribute                                                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [EVENT_HANDLER_ATTRIBUTE_PRESENT]']
  S39 supported inline styling on the chain (font, colour, padding, border)      VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S39b position:absolute on an ancestor                                          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [UNSUPPORTED_STYLE position:absolute]']
  S39c opacity on an ancestor                                                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [UNSUPPORTED_STYLE opacity]']
  S39d a negative text-indent on the fact's own stub cell (TABLE_TEXT)           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [UNSUPPORTED_STYLE text-indent:-18pt (negative or unrecognized length)]']
  S39e text colour equal to the background colour                                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [COLOR_EQUALS_BACKGROUND (#ffffff; a conservative refusal, not a test)]']
  S40 an unparseable inline style on the fact                                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ["ELIGIBILITY_UNDETERMINED [STYLE_UNPARSEABLE ('display')]"]
  S41 owner's case: heading 'In thousands' with opacity:0; visible IN 'million'; P0 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41b the same under P1: undetermined evidence blocks before precedence         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41c reversed: visible heading 'In millions', IN word with opacity:0; P0       UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41d the reversed case under P1                                                UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S41e undetermined ROW cell '(in thousands)', visible IN 'million'; P1          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S42 control: visible heading 'In thousands' + visible IN 'million'; P0 (conflict) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S42b the visible control under P1 (IN governs among eligible evidence)         VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S42c control: known-hidden heading (display:none) + visible IN 'million'; P0   VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In thousands [display:none]')] (excluded source text; neither supports nor contradicts)
  S42d the known-hidden control under P1                                         VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', 'In thousands [display:none]')] (excluded source text; neither supports nor contradicts)
  S43 element child inside ix:nonFraction ('1<span>00</span>', all eligible): non-conformant UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['CONTENT_STRUCTURE_NONCONFORMANT (S1 §10.1.1: exactly one child, a text node or an ix:nonFraction)']
  S43b conforming nested facts (same format, scale and unit; outer in another context) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S43c nested facts with different scales (6 around 3)                           UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NESTED_FACT_MISMATCH f0 (S1 §10.1.1: format, scale and unitRef must match)']
  S43d nested facts with different formats (absent around num-dot-decimal)       UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NESTED_FACT_MISMATCH f0 (S1 §10.1.1: format, scale and unitRef must match)']
  S43e text beside a nested fact (two children): non-conformant                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NESTED_STRUCTURE_NONCONFORMANT f0 (an enclosing ix:nonFraction does not have exactly one child, S1 §10.1.1)']
  S43f an xsi:nil fact is unsupported                                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ['NIL_FACT_UNSUPPORTED']
  S44 no format, an em space before '100' (not XML white space)                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('\\u2003100'; no format: 'non-negative number' is undefined in S1 §10.1.2, so the plain-digits rule is an assumption)"]
  S44b num-dot-decimal with XML white space around '1,234.5' (collapsed per TR4's type) VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S44c '1 234.5' (no-break space separator): TR4-valid, outside the proposed subset UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1\\xa0234.5'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S44d the same under lexical_policy TR4_FULL (an unapproved option)             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S44e '1,2,3': TR4-valid, refused only by the proposed subset                   UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('1,2,3'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S44f '1,2,3' under TR4_FULL (an unapproved option)                             VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S44g '1.2.3': invalid TR4 input under both policies                            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('1.2.3'; does not match numDotDecimalType, S2 §4.1)"]
  S44h ',' alone: matches the pattern but yields no decimal                      UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_OUTPUT_NOT_ESTABLISHED (','; no non-negative decimal results)"]
  S44i scale '+6': a valid xs:integer, outside the proposed subset               UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["SCALE_OUTSIDE_SUPPORTED_SUBSET ('+6'; a valid xs:integer refused by the proposed subset)"]
  S44j scale '+6' under TR4_FULL (an unapproved option)                          VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S45 prefixes 'ix' (unrelated) and 'IX' (Inline XBRL): IX:nonFraction binds by namespace, case-sensitively VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S45b attribute 'CONTEXTREF' is not 'contextRef' (XML names are case-sensitive) UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S46 visibility:hidden container with a visibility:visible '(In thousands)' inside, plus 'In millions' UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']
  S46b the same container without the override: '(In thousands)' is excluded source text VERIFIED     proposed mapping PASS (not an IS-13Cd status)
      note: f1: EXCLUDED_BY_MARKUP [('TABLE', '(In thousands) [visibility:hidden (inherited; not overridden)]')] (excluded source text; neither supports nor contradicts)
  S46c hidden attribute plus inline display:block on '(In thousands)'            UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S46d hidden attribute alone on '(In thousands)': exclusion not established     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: AMBIGUOUS ['ELIGIBILITY_UNDETERMINED (evidence in scope; blocks before precedence)']
  S46e a fact styled 'display:none !important; display:block'                    UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [IMPORTANT_DECLARATION (display:none !important; cascade not evaluated)]']
  S46f an xml-stylesheet processing instruction                                  UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [STYLESHEET_PROCESSING_INSTRUCTION_PRESENT]']
  S47 a document that is not well-formed XML                                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DOCUMENT_NOT_WELL_FORMED (mismatched tag: line 1, column 2618)
  S48 two contexts 'cE' (2024 first, the matching 2025 last)                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_CONTEXT_ID 'cE': 2 definitions (f1); the reference is ambiguous
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S48b the same, reversed (the matching 2025 first)                              UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_CONTEXT_ID 'cE': 2 definitions (f1); the reference is ambiguous
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S48c two identical contexts 'cE'                                               UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_CONTEXT_ID 'cE': 2 definitions (f1); the reference is ambiguous
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S48d two units 'shares' (pure first, shares last)                              UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_UNIT_ID 'shares': 2 definitions (f1); the reference is ambiguous
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S48e the same, reversed (shares first)                                         UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_UNIT_ID 'shares': 2 definitions (f1); the reference is ambiguous
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S48f two identical units 'shares'                                              UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      DUPLICATE_UNIT_ID 'shares': 2 definitions (f1); the reference is ambiguous
      BINDING_FAILED: no equivalent inline fact with id f1
      NO_INLINE_OCCURRENCE
  S48g control: distinct context ids cE and cE2 with equivalent definitions, one fact each VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S48h control: distinct unit ids with equivalent definitions                    VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S48i control: a duplicated context id that no candidate occurrence refers to   VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S49 '.5', scale 6, under TR4_NUM_DOT_DECIMAL                                   VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S49b ' .5 ' (XML white space collapsed first)                                  VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S49c control: '0.5'                                                            VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S49d '.5' under the default subset: refused as a proposed restriction          UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET ('.5'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]
  S49e '.' alone: invalid TR4 input                                              UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('.'; does not match numDotDecimalType, S2 §4.1)"]
  S49f '.' then a no-break space: TR4-valid input but no decimal                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_OUTPUT_NOT_ESTABLISHED ('.\\xa0'; no non-negative decimal results)"]
  S49g '5.': invalid TR4 input (a point needs fractional digits)                 UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      f1: UNSUPPORTED ["TR4_INPUT_INVALID ('5.'; does not match numDotDecimalType, S2 §4.1)"]
  S49h '.000000000000000000000000000001', scale 30: transformation exactly 1 (heading contradicts) CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S49i '.5', scale -3: transformation exactly 0.0005 (heading contradicts)       CONTRADICTED proposed mapping FAIL (not an IS-13Cd status)
      f1: CONTRADICTED []
  S49j '.5', scale 6, a candidate one order of magnitude off                     UNKNOWN      proposed mapping UNKNOWN (not an IS-13Cd status)
      TRANSFORMATION_MISMATCH f1: inline 500000 vs candidate 50000
  S49k '.5' with a scale of '+6' needs both alternatives                         VERIFIED     proposed mapping PASS (not an IS-13Cd status)
  S21 candidate set: VERIFIED + UNKNOWN -> UNKNOWN; VERIFIED + CONTRADICTED -> FAIL (or UNKNOWN, SD-6)
  grammar: five local heading strings parse as RFC §4.3 states
  151 synthetic cases and the set-level checks hold
  S29 all cases give identical results at ambient precisions 5, 28, 50 and 200

Part W. Worked examples on local, hash-verified Q2 study files (rule outputs on markup; no cause inferred;
        no review item classified; none of these facts is a P-1 candidate)
  MCD CommonStockSharesIssued f-228 (issued, not outstanding (concept))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2182382 - index 2182265 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone UNDETERMINED; eligible text None; scale 6; decimals -5; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
      [A-SCRIPT, unapproved assumption] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
          f-228: zone TABLE_TEXT; eligible text '1,660.6'; scale 6; decimals -5; declared 6; CONSISTENT []
              declaration ('IN', 'APPLIES', 6, 'million')
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved assumption] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 1660600000, decimals -5
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 (a weighted average over a period (D-1's accepted observation))
      inline mcd-20251231.htm: verified; instance ac8ef07147a41f56_mcd-20251231_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2182382 - index 2182265 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone UNDETERMINED; eligible text None; scale 0; decimals 1; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
      [A-SCRIPT, unapproved assumption] P0: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
          f-113: zone DATA_CELL; eligible text '716.4'; scale 0; decimals 1; declared 6; CONTRADICTED []
              declaration ('TABLE', 'APPLIES', 6, 'in millions, except per share data')
      [A-SCRIPT, unapproved assumption] P1: rule output CONTRADICTED (not an IS-13Cd status: not a P-1 candidate)  instance value 716.4, decimals 1
  WMT CommonStockSharesOutstanding f-367 (dimensional (P-2; D-3's accepted observation))
      inline wmt-20260131.htm: verified; instance 07c72faa90cf8515_wmt-20260131_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 2324098 - index 2323981 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      candidate path: refused before Cd (dimensional context; P-2 excluded)
      [strict] occurrence f-367: value 7969000000 = instance 7969000000: True; zone UNDETERMINED; scale 6; decimals -6; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [A-SCRIPT, unapproved assumption] occurrence f-367: value 7969000000 = instance 7969000000: True; zone DATA_CELL; scale 6; decimals -6; AMBIGUOUS ['UNRESOLVED_NOUN']
          declaration ('TABLE', 'AMBIGUOUS', 'UNRESOLVED_NOUN', 'amounts in millions')
  JNJ CommonStockSharesIssued f-145 (issued, not outstanding (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 3701704 - index 3701587 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone UNDETERMINED; eligible text None; scale 0; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1844: zone UNDETERMINED; eligible text None; scale 0; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
      [A-SCRIPT, unapproved assumption] P0: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
          f-145: zone TABLE_TEXT; eligible text '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1844: zone PROSE; eligible text '3,119,843,000'; scale 0; decimals -3; declared 0; CONSISTENT ['PROSE_NUMERAL_LITERAL (V-PROSE)']
      [A-SCRIPT, unapproved assumption] P1: rule output VERIFIED     (not an IS-13Cd status: not a P-1 candidate)  instance value 3119843000, decimals -3
  JNJ TreasuryStockCommonShares f-152 (treasury shares (concept))
      inline jnj-20251228.htm: verified; instance 37d6dddc840c2dc7_jnj-20251228_htm.xml: verified
      A-SCRIPT precondition: size precondition met: one script of 117 bytes before </body> = collected 3701704 - index 3701587 (consistent with delivery insertion; not proof of it, and not proof that the remaining bytes equal the filed document)
      [strict] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone UNDETERMINED; eligible text None; scale 0; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
          f-1841: zone UNDETERMINED; eligible text None; scale 3; decimals -3; declared None; ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
      [strict] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
      [A-SCRIPT, unapproved assumption] P0: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3
          f-152: zone TABLE_TEXT; eligible text '711,904,000'; scale 0; decimals -3; declared 0; CONSISTENT []
              declaration ('TABLE', 'LITERAL', 0, 'dollars in millions except share and per share amounts')
          f-1841: zone DATA_CELL; eligible text '711,904'; scale 3; decimals -3; declared None; AMBIGUOUS ['QUALIFIED_SHARE_NOUN']
              declaration ('TABLE', 'AMBIGUOUS', 'QUALIFIED_SHARE_NOUN', 'amounts in millions except treasury stock shares in thousands')
      [A-SCRIPT, unapproved assumption] P1: rule output UNKNOWN      (not an IS-13Cd status: not a P-1 candidate)  instance value 711904000, decimals -3

  Instances only: entity-level, non-dimensional us-gaap:CommonStockSharesOutstanding in an original 10-K
    AAPL  0000320193-25-000079  instant 2025-09-27  decimals  -3  value  14773260000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    AMGN  0000318154-26-000010  instant 2025-12-31  decimals  -5  value    538800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HD    0001628280-26-019436  instant 2026-02-01  decimals  -6  value    996000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    HON   0000773840-26-000013  instant 2025-12-31  decimals  -5  value    635300000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    JPM   0001628280-26-008131  instant 2025-12-31  decimals  -5  value   2696200000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    SMG   0000825542-25-000022  instant 2025-09-30  decimals  -5  value     57800000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    TRV   0000086312-26-000065  instant 2025-12-31  decimals  -5  value    217500000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
    UNH   0000731766-26-000062  instant 2025-12-31  decimals  -6  value    906000000  -> IS-13Cd UNKNOWN if a candidate (INLINE_PRESENTATION_UNAVAILABLE: no inline document in local evidence)
  8 issuers: SV-A cannot run on any of them from local evidence; nothing was fetched

all proposed Revision 7 checks hold (illustrative only; they do not validate the methodology; no result satisfies IS-13Cd while the method's operational rules are unapproved)
```

### A.13 Revision 7 evidence: the reproduced issues and every changed outcome

**Script:** [`diagnostics/qd5_scale_extraction/revision7_evidence.py`](../diagnostics/qd5_scale_extraction/revision7_evidence.py). It checks that `scale_check_r6.py` is byte-identical to Revision 6 (sha256 `7feb9933…`) before importing it. It has four parts:
- **Part 1:** the reported issues on Revision 6 and on Revision 7.
- **Part 2:** every Revision 6 synthetic case.
- **Part 3:** every hash-verified worked example.
- **Part 4:** duplicate identifiers, and the extraction layer under both policies, in the three local filings.

The recorded output is in [`revision7_evidence.txt`](../diagnostics/qd5_scale_extraction/revision7_evidence.txt):

```text
Part 1. The reported issues: Revision 6 (pinned) against Revision 7
  S48 two contexts 'cE' (2024 first, the matching 2025 last)                          
      R6 VERIFIED     R7 UNKNOWN      ["DUPLICATE_CONTEXT_ID 'cE': 2 definitions (f1); the reference is ambiguous"]
  S48b the same, reversed (the matching 2025 first)                                   
      R6 UNKNOWN      R7 UNKNOWN      ["DUPLICATE_CONTEXT_ID 'cE': 2 definitions (f1); the reference is ambiguous"]
  S48c two identical contexts 'cE'                                                    
      R6 VERIFIED     R7 UNKNOWN      ["DUPLICATE_CONTEXT_ID 'cE': 2 definitions (f1); the reference is ambiguous"]
  S48d two units 'shares' (pure first, shares last)                                   
      R6 VERIFIED     R7 UNKNOWN      ["DUPLICATE_UNIT_ID 'shares': 2 definitions (f1); the reference is ambiguous"]
  S48e the same, reversed (shares first)                                              
      R6 UNKNOWN      R7 UNKNOWN      ["DUPLICATE_UNIT_ID 'shares': 2 definitions (f1); the reference is ambiguous"]
  S48f two identical units 'shares'                                                   
      R6 VERIFIED     R7 UNKNOWN      ["DUPLICATE_UNIT_ID 'shares': 2 definitions (f1); the reference is ambiguous"]
  S48g control: distinct context ids cE and cE2 with equivalent definitions, one fact 
      R6 VERIFIED     R7 VERIFIED     []
  S48h control: distinct unit ids with equivalent definitions                         
      R6 VERIFIED     R7 VERIFIED     []
  S48i control: a duplicated context id that no candidate occurrence refers to        
      R6 VERIFIED     R7 VERIFIED     []
  S49 '.5', scale 6, under TR4_NUM_DOT_DECIMAL                                        
      R6 UNKNOWN      R7 VERIFIED     []
  S49b ' .5 ' (XML white space collapsed first)                                       
      R6 UNKNOWN      R7 VERIFIED     []
  S49c control: '0.5'                                                                 
      R6 VERIFIED     R7 VERIFIED     []
  S49d '.5' under the default subset: refused as a proposed restriction               
      R6 UNKNOWN      R7 UNKNOWN      ['f1: UNSUPPORTED ["OUTSIDE_SUPPORTED_SUBSET (\'.5\'; TR4-valid input refused by the proposed R3-2 restriction, not a specification finding)"]']
  S49e '.' alone: invalid TR4 input                                                   
      R6 UNKNOWN      R7 UNKNOWN      ['f1: UNSUPPORTED ["TR4_INPUT_INVALID (\'.\'; does not match numDotDecimalType, S2 §4.1)"]']
  S49f '.' then a no-break space: TR4-valid input but no decimal                      
      R6 UNKNOWN      R7 UNKNOWN      ['f1: UNSUPPORTED ["TR4_OUTPUT_NOT_ESTABLISHED (\'.\\\\xa0\'; no non-negative decimal results)"]']
  S49g '5.': invalid TR4 input (a point needs fractional digits)                      
      R6 UNKNOWN      R7 UNKNOWN      ['f1: UNSUPPORTED ["TR4_INPUT_INVALID (\'5.\'; does not match numDotDecimalType, S2 §4.1)"]']
  S49h '.000000000000000000000000000001', scale 30: transformation exactly 1 (heading 
      R6 UNKNOWN      R7 CONTRADICTED ['f1: CONTRADICTED []']
  S49i '.5', scale -3: transformation exactly 0.0005 (heading contradicts)            
      R6 UNKNOWN      R7 CONTRADICTED ['f1: CONTRADICTED []']
  S49j '.5', scale 6, a candidate one order of magnitude off                          
      R6 UNKNOWN      R7 UNKNOWN      ['TRANSFORMATION_MISMATCH f1: inline 500000 vs candidate 50000']
  S49k '.5' with a scale of '+6' needs both alternatives                              
      R6 UNKNOWN      R7 VERIFIED     []

Part 2. Every Revision 6 synthetic case under Revision 7
  131 Revision 6 cases: 0 result changes; 0 record changes

Part 3. Hash-verified local worked examples (not P-1 candidates): Revision 6 against Revision 7
  MCD CommonStockSharesIssued f-228 [strict] P0: UNKNOWN -> UNKNOWN
  MCD CommonStockSharesIssued f-228 [strict] P1: UNKNOWN -> UNKNOWN
  MCD CommonStockSharesIssued f-228 [A-SCRIPT assumption] P0: VERIFIED -> VERIFIED
  MCD CommonStockSharesIssued f-228 [A-SCRIPT assumption] P1: VERIFIED -> VERIFIED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P0: UNKNOWN -> UNKNOWN
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [strict] P1: UNKNOWN -> UNKNOWN
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT assumption] P0: CONTRADICTED -> CONTRADICTED
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113 [A-SCRIPT assumption] P1: CONTRADICTED -> CONTRADICTED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [strict]: ELIGIBILITY_UNDETERMINED -> ELIGIBILITY_UNDETERMINED
  WMT CommonStockSharesOutstanding f-367 (occurrence only) [A-SCRIPT assumption]: AMBIGUOUS -> AMBIGUOUS
  JNJ CommonStockSharesIssued f-145 [strict] P0: UNKNOWN -> UNKNOWN
  JNJ CommonStockSharesIssued f-145 [strict] P1: UNKNOWN -> UNKNOWN
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT assumption] P0: VERIFIED -> VERIFIED
  JNJ CommonStockSharesIssued f-145 [A-SCRIPT assumption] P1: VERIFIED -> VERIFIED
  JNJ TreasuryStockCommonShares f-152 [strict] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [strict] P1: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT assumption] P0: UNKNOWN -> UNKNOWN
  JNJ TreasuryStockCommonShares f-152 [A-SCRIPT assumption] P1: UNKNOWN -> UNKNOWN
  18 comparisons; 0 with any change in result or record

Part 4. Local filings: duplicate identifiers, and the extraction layer under each policy (real markup)
  JNJ: 1084 context ids, duplicated none; 12 unit ids, duplicated none
      [R3_SUBSET] {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 229, 'supported': 2731}; against the instance {'equal': 2731}; Revision 6 supported 2731
      [TR4_NUM_DOT_DECIMAL+XS_INTEGER] {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 229, 'supported': 2731}; against the instance {'equal': 2731}; Revision 6 supported 2731
  MCD: 254 context ids, duplicated none; 5 unit ids, duplicated none
      [R3_SUBSET] {'NIL_FACT_UNSUPPORTED': 3, 'UNSUPPORTED_FORMAT': 46, 'supported': 1163}; against the instance {'equal': 1163}; Revision 6 supported 1163
      [TR4_NUM_DOT_DECIMAL+XS_INTEGER] {'NIL_FACT_UNSUPPORTED': 3, 'UNSUPPORTED_FORMAT': 46, 'supported': 1163}; against the instance {'equal': 1163}; Revision 6 supported 1163
  WMT: 340 context ids, duplicated none; 15 unit ids, duplicated none
      [R3_SUBSET] {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 34, 'supported': 1162}; against the instance {'equal': 1162}; Revision 6 supported 1162
      [TR4_NUM_DOT_DECIMAL+XS_INTEGER] {'NIL_FACT_UNSUPPORTED': 2, 'UNSUPPORTED_FORMAT': 34, 'supported': 1162}; against the instance {'equal': 1162}; Revision 6 supported 1162
  Agreement is consistency with one unidentified processor on observed forms, not conformance.

No eligible real P-1 candidate exists in the local evidence; none has been tested. No result satisfies IS-13Cd.
```

**Synthetic coverage versus real-data evidence.** Parts 1 and 2, and A.12's new cases, are synthetic. Parts 3 and 4 use real local markup for facts that are not P-1 candidates. No eligible real candidate has been tested, and no result satisfies IS-13Cd.

### A.14 The owner-selected configuration on the unchanged Revision 7 diagnostic (read-only)

**Script:** [`diagnostics/qd5_scale_extraction/decision_configuration.py`](../diagnostics/qd5_scale_extraction/decision_configuration.py). It is not a parser revision and changes no rule. It checks that `scale_check_r7.py` is byte-identical to Revision 7 (sha256 `0332bac7…`). It then calls that diagnostic with the configuration of §17.3, overriding each case's own settings. It has two parts:
- **Part 1:** every Revision 7 synthetic case whose result differs from its recorded expectation.
- **Part 2:** every hash-verified worked example.

Run it from the repository root:

```text
python3 -I diagnostics/qd5_scale_extraction/decision_configuration.py
```

The recorded output, reproduced byte-identically on a second run, is in [`decision_configuration_output.txt`](../diagnostics/qd5_scale_extraction/decision_configuration_output.txt):

```text
Part 1. Revision 7 synthetic cases under the selected configuration (expected outcomes remain proposals)
  S5 '(Dollars in millions, except share data)'; full count; scale 0 (V-EX)
      recorded VERIFIED     selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S6b the same under P1 (row governs)
      recorded VERIFIED     selected UNKNOWN      ["f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']"]  case settings overridden: ['policy']
  S7c the same under P1 (in-text word governs)
      recorded VERIFIED     selected UNKNOWN      ["f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [6, 9]']"]  case settings overridden: ['policy']
  S8 prose '1,234,500,000 shares'; scale 0 (V-PROSE)
      recorded VERIFIED     selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S8b prose, no scale word, but scale 6
      recorded CONTRADICTED selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S16 caption before the table: '(Dollars in millions except share amounts)'; scale 0
      recorded VERIFIED     selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S26d prose; another numeral's own word ('$5 million') is not a declaration; scale 0
      recorded VERIFIED     selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S33b '12,34'
      recorded UNKNOWN      selected VERIFIED     []  case settings overridden: none (prototype defaults)
  S33c '1 234' (space separator)
      recorded UNKNOWN      selected VERIFIED     []  case settings overridden: none (prototype defaults)
  S36c prose with a hidden '(in millions)'; scale 0: the reader sees a bare numeral (V-PROSE)
      recorded VERIFIED     selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S38d the same script excluded under the unapproved option A-SCRIPT (mechanism only)
      recorded VERIFIED     selected UNKNOWN      ["f1: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']"]  case settings overridden: ['delivery_scripts']
  S42b the visible control under P1 (IN governs among eligible evidence)
      recorded VERIFIED     selected UNKNOWN      ["f1: AMBIGUOUS ['CONFLICTING_DECLARATIONS [3, 6]']"]  case settings overridden: ['policy']
  S44c '1 234.5' (no-break space separator): TR4-valid, outside the proposed subset
      recorded UNKNOWN      selected VERIFIED     []  case settings overridden: none (prototype defaults)
  S44f '1,2,3' under TR4_FULL (an unapproved option)
      recorded VERIFIED     selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: none (prototype defaults)
  S44i scale '+6': a valid xs:integer, outside the proposed subset
      recorded UNKNOWN      selected VERIFIED     []  case settings overridden: none (prototype defaults)
  S49d '.5' under the default subset: refused as a proposed restriction
      recorded UNKNOWN      selected VERIFIED     []  case settings overridden: none (prototype defaults)
  S49i '.5', scale -3: transformation exactly 0.0005 (heading contradicts)
      recorded CONTRADICTED selected UNKNOWN      ["f1: NOT_DECLARED ['PRESENTATION_SCALE_NOT_DECLARED']"]  case settings overridden: ['lexical_policy']
  151 cases; 17 result changes: {'CONTRADICTED -> UNKNOWN': 2, 'UNKNOWN -> VERIFIED': 5, 'VERIFIED -> UNKNOWN': 10}

Part 2. Hash-verified local worked examples under the selected configuration (not P-1 candidates)
  MCD CommonStockSharesIssued f-228: rule output UNKNOWN ["f-228: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']"] (not an IS-13Cd status)
  MCD WeightedAverageNumberOfDilutedSharesOutstanding f-113: rule output UNKNOWN ["f-113: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']"] (not an IS-13Cd status)
  WMT CommonStockSharesOutstanding f-367 (occurrence only): ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']
  JNJ CommonStockSharesIssued f-145: rule output UNKNOWN ["f-145: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']"] (not an IS-13Cd status)
  JNJ TreasuryStockCommonShares f-152: rule output UNKNOWN ["f-152: ELIGIBILITY_UNDETERMINED ['ELIGIBILITY_UNDETERMINED [SCRIPT_PRESENT]']"] (not an IS-13Cd status)

No eligible real P-1 candidate exists in the local evidence; none has been tested. No result satisfies IS-13Cd.
```

**Reading it.** The "case settings overridden" column lists each case's own keyword arguments that differ from the selection. Where it says "none", the difference comes from a prototype default (§17.3). For S49i it names only the scale sub-policy, but the result changes because of V-EX: its heading is "(Dollars in millions, except share data)". The attribution in §17.1 and §17.3 comes from reading each fixture. All of Part 1 is synthetic. Part 2 is real local markup for facts that are not P-1 candidates. No result satisfies IS-13Cd.

## Appendix B: §65 Method Change RFC fields

| Field | Where |
|---|---|
| Problem | §1 |
| Evidence | §9; Appendix A (synthetic cases, and rule outputs on hash-verified local markup) |
| Proposed change | §3 to §7 |
| Alternative explanations | §10 |
| Historical cases affected | None. No comparison exists, and no record is rewritten |
| Expected benefit | A deterministic way to move IS-13Cd from `UNKNOWN` for counts whose presentation is unambiguous. Not measured |
| Potential failure mode | §11 |
| Simple baseline comparison | The current state: IS-13Cd `UNKNOWN` for every count |
| Validation results | Appendix A's assertions hold for Revision 1 (A.1), Revision 2 (A.2, A.3), Revision 3 (A.4, A.5), Revision 4 (A.6, A.7), Revision 5 (A.8, A.9), Revision 6 (A.10, A.11) and Revision 7 (A.12, A.13). A.14 runs the owner-selected configuration on Revision 7. They are illustrative, not validation |
| Hidden-test result | Not run. No VALIDATION or reserve evidence was read |
| Decision | Design decided by the owner, 2026-10-25 UTC (§17): SD-1 to SD-12. A design approval only: the diagnostic is not certified and no implementation is authorized. *(Was: Pending)* |

## Appendix C: Addendum traceability (§14)

Labels: **SPEC** is a statement in a cited specification. **SUBSET**, **ASSUMPTION** and **DEVIATION** are as defined in §14. "Implication" states the consequence for the proposal. Nothing here is fixed.

| ID | Finding | Source | Label | Implication |
|---|---|---|---|---|
| T-1 | The Inline XBRL namespace is `http://www.xbrl.org/2013/inlineXBRL` | S1 §2.4 | SPEC | B2's namespace test is supported |
| T-2 | `format` is a QName; `{format}` is its expanded name and must match a registry signature name | S1 Table 11, §10.1, §10.1.2 | SPEC | R3-2's namespace-plus-local-name identity is supported |
| T-3 | QName values need an in-scope namespace declaration; declarations are scoped to their element and its content | S4 §3.2.18; S3 §6.1 | SPEC | Supported. The unprefixed-QName refusal is a SUBSET (the default-namespace case is not settled in the sections read) |
| T-4 | The Specified Registry is 2010-04-20; other registry versions are "MAY"; when a version is supported, all its rules must be | S1 §16.3–§16.4 | SPEC | Reliance on the 2020-02-12 registry is permitted but optional; a policy choice |
| T-5 | `num-dot-decimal` input pattern `[,  0-9]*(\.[  0-9]+)?`, `collapse`; "Comma, space or no-break space allowed as optional digit separators"; revision: "Allow digit separators to appear anywhere in the non-fractional part" | S2 §4.1; §4.2 entry 4.95 | SPEC | "1,2,3", "12,34" and "1 234" are valid TR4 input; R3-2's refusal is a SUBSET |
| T-6 | The pattern also matches the empty string; the text node must be non-empty | S2 §4.1; S1 §10.1.1 | SPEC | The diagnostic's refusal of empty content agrees |
| T-7 | Output type `nonNegativeDecimalType`, normalized (trailing zeros and leading "+" removed, and so on) | S2 §3, §4 introduction | SPEC | Exact decimal comparison is unaffected by normalization |
| T-8 | No step-by-step separator-removal algorithm appears in the TR4 sections read | S2 §3, §4 | Gap | Separator removal rests on reading the type documentation |
| T-9 | TR4's type schema declares `targetNamespace` `…/transformation/2020`, while §2 and the function definitions use `…/2020-02-12` | S2 §2, §4.1, §4.2 | Source observation | The format identity uses `…/2020-02-12`, the registry's stated namespace |
| T-10 | `fixed-zero`: "Any string" → 0 | S2 §3 | SPEC | Corrects Revision 3's "content rules are not established"; its exclusion stays a SUBSET |
| T-11 | `numdotdecimal` does not appear in TR4 | S2 §3, §4 | SPEC | Its refusal under the 2020-02-12 namespace is correct. *(Corrected 2026-10-25: it is not a TR4 rule, but it does appear in TR4's non-normative Appendix F as the Registry 3 name whose equivalent is `num-dot-decimal`; see T-25)* |
| T-12 | `sign`, if present, MUST be "-"; the result is negated | S1 §10.1.1, §10.2.3 | SPEC | R3-2 agrees |
| T-13 | `scale` is an `xs:integer` (a leading "+" and leading zeros allowed; whitespace collapsed); the value is multiplied by 10^scale | S1 Table 11, §10.2.3; S4 §3.3.13.1, §4.3.6 | SPEC | R2-1's arithmetic agrees; R2-4's `-?[0-9]+` is a SUBSET |
| T-14 | With no format, the `{value}` "MUST be a non-negative number" (undefined) | S1 §10.1.2 | Gap | R3's plain-digits rule is an ASSUMPTION and a SUBSET; no-format whitespace handling is also an ASSUMPTION |
| T-15 | `{value}` is the nested fact's value or the text content; exactly one child, a text node or `ix:nonFraction` | S1 §10.1, §10.1.1 | SPEC | **DEVIATION P-1:** element children are accepted and concatenated; S37c's `VERIFIED` concerns non-conformant markup |
| T-16 | Nested facts must match their ancestors' `{format}`, `{scale}` and `{unit reference}` | S1 §10.1.1, §10.1.2 | SPEC | **DEVIATION P-2:** not checked |
| T-17 | `collapse` covers #x9, #xA, #xD and #x20 only | S4 §4.3.6 | SPEC | **DEVIATION P-3:** U+00A0 and other Unicode white space are treated as white space |
| T-18 | Namespace URI comparison is case-sensitive; Inline XBRL processing depends on XML and XML Names | S3 §2.3; S1 §3.3.2 | SPEC | **DEVIATION P-4:** the HTML tokenizer lower-cases prefixes and names |
| T-19 | `decimals` or `precision`: exactly one is required | S1 §10.1.1 | SPEC | Consistent with leaving precision to QD-4 (IS-13Cb) |
| T-20 | Contexts and units: XBRL 2.1 was not read | — | Not reviewed | B3 and B4 semantics remain unreviewed. *(Corrected 2026-10-24: reviewed against S8 in §15.4, R6-5)* |
| T-21 | Agreement of 5,056 of 5,056 local facts with SEC-generated instances | Appendix A.5 | Observation | Consistency with one processor on observed forms; not conformance |
| P-a | Values are placed so they "may be displayed by a browser"; non-displayed facts "MUST be a child of `ix:hidden`" (non-validatable) | S1 §3.1, §9.1.2 | SPEC | Display is a rendering question. A CSS-hidden fact outside `ix:hidden` is non-conformant, and treating it as `NOT_DISPLAYED` is a policy choice |
| P-b | `display:none`: descendants generate no boxes, which descendants cannot override | S5 §9.2.4 | SPEC | The diagnostic's `display:none` rule agrees, within inline-only styling |
| P-c | `visibility:hidden`: "descendants of the element will be visible if they have 'visibility: visible'" | S5 §11.2 | SPEC | **DEVIATION P-5:** the diagnostic makes all descendants `HIDDEN`; visible evidence can be wrongly excluded |
| P-d | The `hidden` attribute is "typically implemented using CSS" and can be overridden by CSS | S7 §6.1 | SPEC | **DEVIATION P-6:** an inline override is ignored; visible evidence can be wrongly excluded |
| P-e | `!important` takes precedence over normal declarations; otherwise "the latter specified wins" | S5 §6.4.1, §6.4.2 | SPEC | **DEVIATION P-7:** `!important` is not honoured |
| P-f | Absolutely positioned boxes are taken out of normal flow; `overflow:hidden` clips | S5 §9.6, §11.1.1 | SPEC | The diagnostic's refusals agree. **Limitation:** relative offsets, which SD-9 admits, can still overlap content; only rendering shows it |
| P-g | Equivalent colour notations; `transparent` is rgba(0,0,0,0); `opacity` applies to the element with its descendants | S6 §4.2.1, §4.2.3, §3.2 | SPEC | **P-8:** SD-9's colour rule misses equal colours written differently, transparent text, and inherited backgrounds; it is an ASSUMPTION, not visibility. `opacity` refusal agrees |
| P-h | No legibility definition for font size | S5–S7 | Gap | SD-9's positive-size rule is an ASSUMPTION |
| P-i | The script boundary, and A-SCRIPT | §0.4 (R5-2) | Policy | Unchanged: no exemption and no historical-availability claim follow |
| T-22 | (Errata, S1′) An Inline XBRL Document "is a well-formed XML document" | S1′ §3 (erratum 3) | SPEC | R6-1 parses with an XML parser and refuses documents that are not well-formed |
| T-23 | (Errata, S1′) Validating processors need not enforce non-validatable rules; the display-none container is a RECOMMENDED aid to a simplified check | S1′ §3.3.1, §8.1.2 (erratum 2) | SPEC | §9.1.2 stays non-validatable; treating CSS-hidden facts outside `ix:hidden` as excluded source text remains a policy |
| T-24 | (Errata, S1′) Later registry versions "MAY permit additional values as valid input" | S1′ §16.2.1 (erratum 4) | SPEC | Input validity is registry-version-specific; the supported format is identified by its 2020-02-12 namespace |
| X-1 | Entity `identifier` content is a token, with a required `@scheme` | S8 §4.7.3.1 | SPEC | R6-5 compares the scheme and the collapsed token |
| X-2 | A date-only `instant` or `endDate` means midnight at the end of that day | S8 §4.7.2 | SPEC | String comparison is a SUBSET: equivalent forms are refused, never falsely matched |
| X-3 | A `segment` or `scenario`, if present, MUST NOT be empty | S8 (the `<segment>` and `<scenario>` elements) | SPEC | Any segment or scenario makes the context dimensional, and P-2 excludes it |
| X-4 | A unit is a single `measure` or a `divide`; a shares item's measure has local part `shares` in `http://www.xbrl.org/2003/instance` | S8 §4.8, Table 3 | SPEC | R6-5 requires that single measure, resolved by namespace; the concept's item type is not verified (no DTS) |
| X-5 | `@unitRef` must equal the `@id` of a unit; every context has an `@id` | S8 §4.6.2, §4.7.1 | SPEC | Binding by id, case-sensitively |
| T-25 | Appendix F (non-normative), `numdotdecimal` → `num-dot-decimal`: "The integer part is now optional if the dot and fractional part are present" | S2 Appendix F | SPEC (non-normative; consistent with the normative pattern, §4.1) | R7-2: the `TR4_NUM_DOT_DECIMAL` alternative accepts ".5"; the default subset refuses it as a proposed restriction |
| B-1 | A reference to an identifier with more than one definition cannot establish an unambiguous binding | Owner's binding policy (2026-10-25); S8 §4.6.2, §4.7.1 | POLICY | R7-1: `DUPLICATE_CONTEXT_ID` and `DUPLICATE_UNIT_ID`, independent of order; not general schema validation |

## 18. Merge record (2026-10-25 UTC)

**The merge:**
- **Merge:** PR #49 head `02361d7b9c865f141a9bfe6d81914377071c49ea` was merged into `master` as `f3941e4be32f80ad84046874d683569bc850a478` at 2026-10-25T05:16:32Z. It was a GitHub merge commit pinned to the reviewed head.
- **Parents:** base `10fb2eaa6389bc3ea4275262c9d9d0bac1c22512` and the head.
- **Tree:** `a5436e20b454a1c0b65bf5e08f252e941e8a5d90`, identical to the expected tree and to the prospective merge tree checked before merging.

**Checked before merging:**
- both pins against the live repository;
- a clean working tree;
- the scope: exactly 29 added files (this RFC and `diagnostics/qd5_scale_extraction/`), with no modified or deleted files;
- GitHub reporting MERGEABLE / CLEAN, with no checks reported.

The branch and its ten commits (`57d44be` to `02361d7`) are preserved.

**Checks, attributed.** The checks recorded in §16, §17 and Appendix A were run by the implementing session at the reviewed heads. They were not rerun for the merge, because the merged tree equals the checked tree. The 64 historical trailing-space lines (§17.5) are acknowledged by the owner and preserved. No production tests were run, because no code changed.

**What the merge accepts:** the design decided in §17 (with SD-11, §15.1) and this research record.

**It does not:**
- certify the prototype, whose defaults differ from the selected configuration (§17.3);
- establish an operational IS-13Cd `PASS`;
- demonstrate coverage on eligible real P-1 candidates.

The limitations and unmet prerequisites of §17.4 all remain.

**Not authorized:** collection, model calls, parser work, schemas, implementation, activation, and incorporation into `ENGINE_SPEC.md` §25.1 or any other adopted authority document. Status is recorded in [`IMPLEMENTATION_PLAN.md` §10.16](IMPLEMENTATION_PLAN.md#1016-qd-5-scale-extraction-sv-a-extraction-rules-owner-design-decision-2026-10-25-utc-bounded-design-and-research-record-merged-2026-10-25-utc).

**Gates:** all unchanged.
