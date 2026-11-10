# Compounder Research Program and Cloudflare Pilot: Phase 0 Authority and Integration Mapping

**Status: PROPOSED — UNAPPROVED.** Revision 1, 2026-11-06 UTC. Drafted against `master` at `c06c1c0`. Documentation only.
- **Source request:** the owner's brief "Claude Code Master Prompt — Compounder Research Library and Underwriting Engine" (2026-11-06). The brief states that it "does not override repository instructions, approve a new methodology or schema, activate a gated stage, or promote an output's influence state". Its phase numbers are organizational labels, not the repository's build sequence.
- **Not done:** no collection, web research, model call, record, schema, code, diagnostic or execution. No Cloudflare filing, release, price, return or outcome was fetched or read (§8 below).
- **Gates: all unchanged.**
- **References:** bare §10.x numbers are `IMPLEMENTATION_PLAN.md`; other bare section numbers are `ENGINE_SPEC.md` unless marked "below". P1–P9, D1–D18, U1–U9 and K1–K12 are the quality-first RFC's (`METHOD_CHANGE_RFC_QUALITY_FIRST_CAPITAL_ALLOCATION.md`).

**The finding.** Phase 0 is authorized, and this document is its output. Nothing beyond it in the Cloudflare pilot is authorized today. Every pilot step depends on at least one of: a gated `methodology_v2.5` stage, collection that has not been authorized, or a methodology decision the records leave open (§2 and §3 below). The pilot therefore cannot reach Milestone A without owner decisions. §5 below proposes the smallest first slice and the decisions it needs (DR-1 to DR-8). No work is built around a gate.

## 1. What exists, mapped to the brief's objects (verified on `c06c1c0`)

| Brief object | Existing component | Status | Gap for the pilot |
|---|---|---|---|
| Company Registry | `point_in_time/identity.py`, `universe.py` (stable ids, dated `UniverseSnapshot`, §8) | Shipped (Phase 1) | No research-status, coverage or freshness fields. Adding them is a new persisted schema (D17; `CLAUDE.md` change control) |
| Source Evidence | `point_in_time/documents.py` (`SourceDocument`, `SourceChunk`), `research/claims.py` (`ResearchClaim`, nullable-company P2 claims), `point_in_time/evidence_lineage.py` | Shipped | No collection for NET is authorized. The §81.4 availability envelope is not implemented for metric observations (`IMPLEMENTATION_PLAN.md` §10.6) |
| Historical financial data | `point_in_time/market_data.py` (SEC XBRL → `MetricObservation`), `period_identity.py`, net-debt N2 (`net_debt_components.py`, `net_debt_variants.py`) | Shipped, `SHADOW_ONLY` | Ingests only revenue, weighted-average diluted shares, debt components and `CashAndCashEquivalentsAtCarryingValue` (`market_data.py:247-281`). Operating cash flow, capex, SBC, gross profit, operating income, remaining performance obligations and customer KPIs are not ingested. S0d (quality-concept ingestion) is "planned but not yet authorized" (§10.2, §10.4). US GAAP only; "no currency or unit policy" (§10.7). `SEC_USER_AGENT` is the placeholder `investment-engine-research contact@example.com` (`market_data.py:237`), a reserved domain |
| Prices | `fetch_recent_quote`, `fetch_historical_daily_bars` (Yahoo) → `PriceObservation` | Shipped | Authoritative sources (S0c) are not authorized; Yahoo is "kept temporarily with its limitations recorded" (D14, §10.4) |
| Business Quality Dossier | `QualityAssessment` (quality-first RFC P1) | Approved methodology; **S1 gated** | S1–S8 "must not begin until three conditions hold: the foundational data defects are resolved, this specification is internally consistent (including K10–K12), and the applicable stage authorization is confirmed" (RFC header). The S0 gate is not passed (§10.2). Interim vehicle: an Option A dossier (DR-1) |
| Financial Model and valuation | `expectations/reverse_dcf.py` (`ExpectationsGap`, standalone, enterprise basis); `ForwardReturnUnderwriting` (P2: IRR to an exit FCF yield, equity basis) | Reverse DCF shipped; **P2 is S2 gated** | K10–K12 were never accepted. For standalone valuation and P2's per-share return, Q2 is open; Q4 and Q5 are resolved only for comparisons; Q3 and Q6 are open; and AC-7 and R-2 to R-5 are undecided (`S0_DECISION_REQUEST.md` §10; §10.11). The committed real-data reverse-DCF runs use a placeholder price of 100.0 and measure input coherence, not market expectations (`DESIGN_REVIEW_ECONOMIC_CHANGE_TO_EXPECTATIONS.md:169`, `:372`). No owner-earnings, discounted-owner-earnings, justified-multiple, through-cycle or sum-of-the-parts methodology exists |
| Scenarios | `underwriting/scenarios.py` (`ScenarioSet`, `ScenarioBranch`), `completeness.py`, `payoff.py` (`PayoffAssessment`, qualitative) | Shipped (Phase 8) | Numeric per-branch returns are P2 (gated). `PayoffAssessment` does not consume returns (RFC P2, citing audit conflict C8) |
| Survival, validation, validated asymmetry | `research/survival.py`, `research/validation.py`, `forecasts/validated_asymmetry.py` | Shipped | Invoking the analyst roles on a real company needs model-call authorization |
| Adversarial review | `research/adversarial_analyst.py` (§33.4) | Shipped | The same. A review by the session that wrote the analysis is not independent (§82.9) |
| Investment Thesis | `thesis/thesis_version.py`, `thesis/variant_perception.py`, `forecasts/ledger.py`, `forecasts/calendar.py` | Shipped | Valuation and review zones have no approved home: §46.1 forbids valuation triggers, and the valuation-review channel is P5 (S5 gated) |
| Research Audit | `research_timing/` (`RESEARCH_TIMING_RECORD`, value of delay, rejected-idea audit) and claim provenance | Partial | No research-status ladder, coverage report or completion gate exists |
| Monitoring | `thesis_watch/` (V1 gate, attention queue, narrow §31 producer), `orchestration/` (`SHADOW_ONLY`) | Shipped | See B-7 |
| Portfolio | `portfolio/` (§44 FACT half), `decision/`, `counterfactuals/` | Shipped | §44's DERIVED half is unauthorized (§82.10); `SizingGuidance` is P6 (S6 gated) |
| CLI | None. `pyproject.toml` declares no scripts, and its description still reads "Phase 0.5 …" | — | None of the brief's ten commands exists |

## 2. Authority for each pilot step (brief Part V)

| Step | What it needs | Authority today | Decisions needed |
|---|---|---|---|
| 1. Business model | Primary sources and a written analysis | None for NET. Option A covers versioned dossiers, but its approval excludes "any new engine schema, interface, source collection or automated workflow" (design review §17) | DR-1, DR-2, DR-6 |
| 2. Historical economics | OCF, capex, SBC, RPO, customer counts, margins, shares, debt, cash and liquidity | The producer covers revenue, diluted weighted-average shares, debt and cash only; S0d is unauthorized | DR-2, DR-4 |
| 3. Driver-based forecast | Bear, base and bull branches over five years | P2 is approved methodology but S2 is gated | DR-5 |
| 4. Valuation | A verified timestamped price, market-implied expectations, scenario values, 3- and 5-year returns, sensitivities, review zones | Standalone reverse DCF shipped; the price source is limited (D14); K11 and Q2 are open (B-6); the brief's methods are absent (B-5); review zones are P5 (B-7) | DR-3, DR-5 |
| 5. Adversarial review | An independent challenge with different evidence | The role is shipped; real invocation and independence are undecided | DR-6 |
| 6. Point-in-time retrospective | A dated price event, a frozen cutoff T, a `RESEARCH_AS_OF(T)` reconstruction | Evaluation methodology. The brief itself requires a separately approved protocol for any performance claim | DR-7 |
| 7. Deliverables | Twelve items, including a persisted dataset, a reproducible model and a research-quality audit | A research-status or completion record needs a schema | DR-8 |
| 8. Acceptance tests | — | Definable now (§6 below) | — |
| 9. Stop for review | — | — | — |

## 3. Conflicts and ambiguities (reported, not resolved)

Each needs an owner decision before the affected work. None is settled here.

**B-1. Listing scope and accounting basis.** `ENGINE_SPEC.md`'s stated objective is a system "for U.S.-listed equities" (header). The brief's universe includes listings outside the US: `CSU.TO`, `TOI.V`, `WKL.AS` and `EXPN.L`. Other entries may file on IFRS (20-F or 40-F); this was not checked per issuer. The comparison contract requires US GAAP (IS-1). P2 gives an IFRS interest classification an `accounting_distortions` entry, a basis adjustment or `MODEL_INAPPLICABLE`. Currency conversion is not authorized (§10.7). The brief requires currency handling and "international equivalents".

**B-2. Financial-sector issuers.** The universe includes insurers (PGR, CB, KNSL), insurance brokers (AJG, BRO, AON), exchanges and brokers (ICE, CME, CBOE, NDAQ, IBKR) and payment and card networks. P1's first rule routes "banks, insurers, REITs, and other cases where ROIC/FCF are not meaningful" to `QUALITY_UNRATED_ALTERNATIVE_MODEL_REQUIRED`. P2 makes "financials, insurers and REITs" `MODEL_INAPPLICABLE`. No alternative model exists or is authorized, and IS-14 has no classification standard (§10.19). The brief asks for insurance, exchange and payment-network frameworks.

**B-3. Research-status ladder.** `DISCOVERED → SCREENED → UNDERWRITING → REVIEW_REQUIRED → UNDERWRITTEN → INVESTMENT_READY`, with `REJECTED_OR_IMPAIRED` and `BLOCKED`. The brief asks for these to be mapped onto existing approved workflow states, but no canonical research-status workflow exists to map them onto. Persisting them is a new state machine and schema. `INVESTMENT_READY` and `REJECTED_OR_IMPAIRED` also change what the human sees and how it is read, so they are a labelling and surfacing rule under change control.

**B-4. Level 1 categories against P1.** The brief's five categories (strong; plausible, requiring investigation; cyclical or conditional; weak or unsuitable; ineligible corporate action) differ from P1's approved first-match classification (`QUALITY_UNRATED_ALTERNATIVE_MODEL_REQUIRED`, `QUALITY_ELIGIBLE`, `QUALITY_WATCHLIST`, `INSUFFICIENT_EVIDENCE`, `NOT_ELIGIBLE`). The brief's labels would be a parallel taxonomy; P1's needs S1.

**B-5. Valuation methodology.** The brief names discounted owner earnings, reverse DCF, justified multiples, through-cycle earnings, sum-of-the-parts, "normalized owner earnings per diluted share" and "conditional attractive-price and review zones". What is approved is P2 (IRR to an exit FCF yield on an equity basis, with AC-10's T1 terminal), the standalone reverse DCF (enterprise basis), and the §25.1 comparison contract. "Owner earnings" is not defined anywhere in the repository. A new valuation method is methodology (`CLAUDE.md`; §77). The brief also asks for the enterprise-to-equity bridge. The approved C6 bridge governs comparisons only, its cash member is `CASH_AND_EQUIVALENTS` (IS-9), and any other cash eligibility needs authorized records (IS-10). Where an issuer holds material liquidity in marketable securities, the approved cash member excludes it. Whether that applies to Cloudflare was not checked.

**B-6. SBC in market-implied expectations.** The standalone reverse DCF values per share on the weighted-average diluted count and models no future SBC dilution. K11 ("for high-SBC companies, the reverse DCF's implied expectations therefore understate what the business must deliver per share") is proposed and unconfirmed. For comparisons, AC-6 and SBC-2 govern. This bears directly on the brief's "what must be true for the current price". "Material" received no separate decision; for comparisons, AC-6 deducts `SBC_c` whatever its size (`S0_DECISION_REQUEST.md` §10). Cloudflare's SBC was not checked.

**B-7. Monitoring and review zones.** The brief's integration flow tracks valuation dislocations and refreshes dossiers after earnings. §46.1's V1 signal universe is exhaustive (a promoted `ChangeCandidate` or a resolved `ExpectedEvent`) and excludes price and valuation triggers. The valuation-review channel and its D15 thresholds are P5, S5 gated.

**B-8. Portfolio and action conditions.** Level 3 asks for portfolio correlation and concentration, and for "predefined conditions for entry, addition, holding, reduction, and sale". §44's DERIVED half is unauthorized, P6 is gated, and decisions are human-owned (§41). Predefined action conditions are decision-taxonomy and portfolio-risk methodology, whatever they are called.

**B-9. Attention allocation.** The brief's seven considerations and its Level 2 and Level 3 targets would allocate research attention. §82.9 authorizes no attention-allocation formula, and the approved Attention surfacing is four unranked sections. The brief itself labels the considerations as unauthorized; any operational ordering needs an RFC.

**B-10. Overlap with the Corpus V2 evaluation draw.** The draw (-003, superseded and preserved; draft -004 "reproduces the same companies, in the same order") names MSFT, V and AXP as VALIDATION and CRM as reserve. All four are in the brief's universe, and V is in Wave 1. Under -003 §10, "a company exposed before the amendment loses VALIDATION status"; its §11 attestation covers target-period documents, prices, returns and outcomes. Researching these companies before -004 is frozen and run would expose them. NET is not in the draw.

**B-11. Retrospective order of operations.** Step 6 selects a price movement, which is seen in prices and so chosen with hindsight, and then freezes a cutoff T before reconstruction. Any current NET research done first exposes post-T information to whoever designs the reconstruction. The designing model also holds general public background knowledge of Cloudflare from before mid-2026. The brief already labels the result illustrative; the order of operations remains an owner decision (DR-7).

**B-12. Independence of review.** The brief assigns analysis, modelling and adversarial review to one session. Under §82.9, a participant that has seen another's conclusion before freezing its own is not blind and must not be labelled independent.

**No conflict:** the brief's Ackman and Armitage framing is philosophy only. P1 already forbids a famous counterparty's name alone as quality evidence, which covers investor ownership.

## 4. What can proceed now

Only this document and its review. These were considered and are **not** authorized:
- **Running the shipped reverse DCF on NET at a live price.** It needs collection from SEC and Yahoo and a real SEC contact. For standalone valuation, Q2 is open and K11 unconfirmed, so the number would rest on a basis the records call unresolved.
- **A dossier written from the model's background knowledge.** That would be unsourced model inference presented as research.
- **A deterministic owner-earnings or DCF calculator.** It is valuation methodology, and P2 is S2 gated.
- **A research-status record or coverage report.** It is a new persisted schema (B-3).

## 5. Proposed first slice and decision requests

**Proposed slice NET-1: Cloudflare business and historical-economics dossier, v001.** `SHADOW_ONLY`, offline, with no valuation.
- **Vehicle:** an Option A dossier at `docs/research_dossiers/<dossier>/v001.md`, outside canonical stores. Raw sources go in git-ignored `data/`, with a committed sha256 manifest.
- **Scope:** brief Steps 1 and 2 only. Facts are cited to primary sources by accession, document, hash and location. Derived metrics come from a small deterministic script in `diagnostics/` (not production code, not a schema), with formula ids. Interpretation is labelled model inference, never human judgment.
- **Out of scope:** valuation, scenarios, review zones, research status, the retrospective, an adversarial review presented as independent, canonical-store writes and production code.
- **Later slices**, each needing its own decision: NET-2 valuation (DR-3, DR-5); NET-3 adversarial review (DR-6); NET-4 retrospective (DR-7); NET-5 research status and coverage (DR-8).

| # | Decision | Options | Recommendation |
|---|---|---|---|
| DR-1 | Vehicle for the NET research record | (a) Extend the Option A practice to a company-level quality dossier for NET; (b) wait for S1 | (a). It needs no schema, and the record stays outside canonical stores |
| DR-2 | Collection | Bounded SEC EDGAR collection: the submissions index, `companyfacts`, the 10-K and 10-Q documents it lists, and the earnings-release exhibits for the same periods. Request cap set by the owner (estimate in §7 below). Investor-relations pages, transcripts and third-party sources excluded unless separately approved | Approve with a cap, **and a real SEC User-Agent contact supplied by the owner.** I will not invent one, and will not use the owner's account e-mail without explicit instruction. Must follow DR-7 if the retrospective is kept (B-11) |
| DR-3 | Price source (NET-2 only) | (a) The shipped Yahoo producer, with D14's limitations recorded; (b) an authoritative source (S0c, unauthorized; may cost money; nothing purchased) | Decide before NET-2; not needed for NET-1 |
| DR-4 | Concepts beyond the producer | (a) An offline diagnostic extraction into the dossier, with no `MetricObservation` and no production change; (b) authorize S0d | (a) for the pilot. (b) is the larger production change |
| DR-5 | Valuation method (NET-2) | (a) P2 as approved and amended, as an offline labelled diagnostic for NET only. This needs the owner to say whether that starts S2, and decisions on AC-7 (share conversion prices, which future grants need) and K10–K12 or Q2 for this use; (b) new methods (owner earnings, multiples, sum-of-the-parts) through an RFC; (c) qualitative "what must be true" only | Decide before NET-2. A P2 branch with future grants, buybacks or issuance needs AC-7's conversion prices, which are undecided |
| DR-6 | Authorship and independence | The session writing NET-1 produces model inference. For review: (a) a fresh instance given only the frozen sources and the dossier, instructed to find disconfirming evidence, with its exposure recorded; (b) the owner; (c) both. Any API model call needs a budget and stop threshold, as in prior pilots | (c) for NET-3. Not needed for NET-1 |
| DR-7 | Retrospective | (a) Drop it from the pilot; (b) keep it as illustrative: the owner names the event window, or authorizes a price lookup to find it, then T and the reconstruction rules are frozen before any post-T document is read; (c) defer it to a separately approved evaluation protocol | Decide **before** DR-2's collection runs, because the order matters (B-11) |
| DR-8 | Research status, coverage and completion gate | (a) An RFC for a persisted record; (b) explicit approval of a bounded schema; (c) defer, with status kept as prose in the dossier during the pilot | (c) until the pilot's results are reviewed |

**Scaling decisions** (needed only after the pilot): B-1, B-2, B-4, B-9 and B-10.

## 6. Acceptance tests for NET-1, if approved

- **AT-1 Provenance.** Every numeric fact cites a document in the committed manifest, by accession, document name, sha256 and location. A check script verifies each quotation and value against the local raw file, as `diagnostics/q2_share_count_study` did.
- **AT-2 Reproducibility.** Every derived metric is recomputed by the committed script from the cited facts, with formula ids. A rerun is byte-identical.
- **AT-3 Periods and units.** Every figure carries its period start and end, fiscal label, unit and scale. There is no TTM, and annual and quarterly figures are never mixed in one computation.
- **AT-4 SBC and shares.** SBC is reported as disclosed. Weighted-average diluted counts and period-end counts are labelled distinctly. No owner-earnings figure is derived, because its method is undecided.
- **AT-5 Missing data.** Missing items are listed as missing, with the search performed. A reported zero or silence is never recorded as absence.
- **AT-6 Categories.** Facts, derived metrics, model inferences and open questions are in separate, labelled sections. Nothing is labelled human judgment.
- **AT-7 Time.** The dossier states its evidence cutoff, each source's public availability (SEC acceptance time), and its own recording time, and is marked `SHADOW_ONLY`.
- **AT-8 Versioning.** v001 is never edited; a later version names its predecessor and its changes.
- **AT-9 No production change.** No production code, schema or canonical store changes, and the full suite still passes.
- **AT-10 Exposure.** A record of what was fetched and read, split before and after T if DR-7 (b) is chosen.

## 7. Cost estimates (labelled estimates, not measurements)

- **SEC EDGAR:** free; SEC's fair-access policy requires a descriptive User-Agent and limits request rates. NET-1 is estimated at 20 to 60 requests and tens of megabytes. This estimate comes from the filing structure (one submissions index, one `companyfacts` file, and each listed 10-K, 10-Q and earnings exhibit); the real count comes from the submissions index, which is the first request.
- **Prices:** the Yahoo producer costs nothing, under its terms and limits. Authoritative data was not priced and nothing was purchased.
- **Model calls:** NET-1 needs none beyond this session. DR-6 (a) adds one reviewer instance; in prior pilots high-effort instances used large output-token volumes, so a cap is needed.
- **Scaling to the full universe:** not estimated until the pilot's measured cost exists.

## 8. Exposure attestation

Before and while writing this document, this session read only repository files. It did not fetch or read any Cloudflare filing, earnings release, price, return or outcome, and used no web search. It read one row of the local file `data/corpus_v1/company_tickers.json`: ticker `NET`, CIK 1477333, title "Cloudflare, Inc." That file's own retrieval date was not established here.

**Disclosure:** the model holds general public background knowledge of Cloudflare from its training data, from before mid-2026, which may include price history. That knowledge is not evidence and is not used here.

## 9. Unchanged

`ENGINE_SPEC.md`, `IMPLEMENTATION_PLAN.md`, every RFC, decision brief and dossier, all code, tests, schemas, diagnostics and canonical stores. Outputs remain `SHADOW_ONLY`; `methodology_v2.4` remains active and `methodology_v2.5` inactive; TTM valuation remains disabled; Q3, Q6 and the remaining Q7 items remain open, and Q2, Q4 and Q5 are resolved only for comparisons; S0c, S0d and S1–S8 remain gated; and the S0 gate is not passed.

## 10. Delegated decisions (2026-11-07 UTC)

**The instruction, as given.** On 2026-11-07 UTC, after reading §1–§9, the owner wrote: "figure this out keep going". Revision 1 above is preserved unchanged.

**How it is read.** As delegation of the operational decisions the first slice needs, as on 2026-11-03 (Q-TO and Q-CB). These are **Claude's decisions, recorded as such and revisable by the owner.** The instruction is not read as an owner approval of methodology, a schema, a gate change or an influence promotion. `CLAUDE.md` requires explicit approval for those, and the brief says it is not one.

| # | Decision (Claude, delegated) | Limits |
|---|---|---|
| DR-1 | (a) An Option A dossier for NET at `docs/research_dossiers/cloudflare-net-pilot/vNNN.md`, under the practice approved in design review §17 (versioning, attribution, time, search outcomes and handoffs) | Outside canonical stores. No claim creation or canonical-store write |
| DR-3 | (a) The Yahoo chart endpoint, the same one the shipped producer uses, for dating the price movement (DR-7). D14's limitations are recorded | Not an authoritative price. No `PriceObservation` is stored |
| DR-4 | (a) Offline diagnostic extraction into the dossier, in `diagnostics/net_pilot/` | No `MetricObservation`, no production code and no S0d |
| DR-7 | (b) Keep the retrospective as illustrative, in a strict order: R0 freezes the event rule before any price is fetched; R1 fetches prices, dates the movement, and freezes T and the reconstruction rules; then filings are fetched. Each freeze is committed and pushed before the next step, so the GitHub server time records the order | Illustrative only; not a blind test or evidence of edge. Where no approved component exists, its question is answered `NOT_EVALUABLE` |
| DR-8 | (c) Research status stays prose in the dossier | No persisted status, coverage or completion record |

**Not decided under the delegation; they stay with the owner:**
- **DR-2's SEC contact.** SEC's fair-access policy requires a real contact in the User-Agent. The placeholder uses a reserved domain, and the owner's account e-mail is not sent to an external service without the owner's explicit instruction. DR-2's bounded scope is otherwise as §5 proposes.
- **DR-5, the valuation method.** It is methodology and would start gated S2, so it is not delegable.
- **DR-6, independent review.** No subagent or API model call is made without the owner asking for one.
- **Every gate:** S0c, S0d and S1–S8 stay gated, and outputs stay `SHADOW_ONLY`.

## 11. Owner decisions recorded (2026-11-07 to 2026-11-10)

§1 to §10 are unchanged. Each entry quotes the owner and records how it is applied.

- **DR-2, SEC contact.** On 2026-11-07 the owner supplied she.i.engine@gmail.com for the SEC User-Agent.
- **DR-6, review.** On 2026-11-07 the owner asked for "an indepdent agent review it". This produced NET-3: a same-model reviewer, so not independent and not blind (PR #61, `ac609ce`).
- **DR-5, the valuation method. Resolved by the owner.**
  - **The conflict.** On 2026-11-07 the owner wrote "ill trust you to figure what they use and apply it to this case". V1 read this as approval of a Claude-chosen method, but §10 lists DR-5 as not delegable. NET-3 (finding 3) reported the conflict.
  - **The answer.** On 2026-11-10 the owner was asked how the rules for the six-question pass should be set. The owner chose "You set them, frozen first", an option that stated: "I publish the rules before any new data is downloaded, then run everything. You review results and can change the rules for a second run. This also settles the open question about whether I may choose the valuation method."
  - **Applied as:** Claude may choose valuation rules for these research passes. V1 is included retroactively, which closes NET-3 finding 3 on this point. The rules must be frozen and pushed before the data they apply to is fetched, and they stay revisable by the owner.
  - **Not affected:** it does not make any output P2, start S2 or change any gate. Outputs stay `SHADOW_ONLY`.
- **Scaling.** On 2026-11-10 the owner asked to "do valuation based on the 6 questions for all companies". The owner chose to exclude three groups:
  - MSFT, V, AXP and CRM (B-10);
  - the eleven financial firms (B-2);
  - companies that do not file US GAAP 10-Ks (B-1).

  This approves the six-question screen (SQ-1, `diagnostics/six_q/` on branch `research/six-question-pass`) for the rest of the universe. It is not read as approval of the brief's full Part VI underwriting, status ladder (B-3) or Level 1 labels (B-4).
