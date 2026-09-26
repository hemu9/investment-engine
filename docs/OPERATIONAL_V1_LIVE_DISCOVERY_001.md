# Operational V1 Live Discovery Experiment #001

**Status:** Experiment only. No production code, prompts, methodology, or architecture was modified. This is the first real discovery experiment run against the frozen Operational V1 engine (`docs/OPERATIONAL_V1_FREEZE.md`, master `037626a`).

---

## 1. Information window and PIT cutoff

**Cutoff: 2026-09-25 16:00 US/Eastern.** No information dated or accepted after this instant was used anywhere in corpus construction, extraction, or adjudication.

**Filing window:** 2026-09-15 through 2026-09-25 (business days: 9/15, 9/16, 9/17, 9/18, 9/21, 9/22, 9/23, 9/24, 9/25 — no filings exist for the intervening weekend).

**A real PIT boundary violation was caught and corrected before freezing, not after.** SEC EDGAR's daily full-index files record only the *date* a filing was submitted, not the exact acceptance time. Checking every 2026-09-25-dated 8-K's real `<ACCEPTANCE-DATETIME>` header directly (141 companies filed that day) found that **89 of 141 (63%)** were accepted *after* 16:00:00 ET — a large cluster right at and after market close, which is exactly when many companies file earnings-related 8-Ks. Two of the originally-selected 50 companies (CXW/CoreCivic, GNK/Genco Shipping) had their only qualifying filing in this after-cutoff group and were removed from the eligible universe before the final, frozen selection was run. This is disclosed here as a real, informative finding about the practical cost of a same-day PIT cutoff, not a defect concealed after the fact.

---

## 2. Corpus construction

**Eligible universe:** SEC EDGAR's real daily full-index files (`form.YYYYMMDD.idx`, one per business day) were fetched directly and parsed for every 8-K filing in the window (1,645 total 8-K filings). Each filer's CIK was cross-referenced against SEC's own canonical, machine-readable exchange-listing file (`company_tickers.json`, 10,428 entries) to restrict the universe to real, exchange-listed operating/reporting entities. After removing the 89 after-cutoff-accepted filings (§1), the final eligible universe was **1,020 unique companies**.

**Selection procedure:** the real, production `simple_random_hash_v1` function (`investment_engine.research_timing.rejected_idea_audit`) was invoked directly — `eligible_population_candidate_ids` = every eligible company's zero-padded CIK string, `random_seed="OPERATIONAL_V1_LIVE_DISCOVERY_001"`, `sample_size_target=50`. No company was inspected for "interestingness" before or during selection; the deterministic hash ranking alone determined membership. (An earlier run against a not-yet-PIT-corrected universe produced the same 48 of 50 companies, with only the two after-cutoff-affected slots changing once corrected — confirming the hash ranking's own stability, not cherry-picking.)

**Selected 50** (ticker — company — source item type):

| # | Ticker | Company | Primary source |
|---|---|---|---|
| 1 | TECH | Bio-Techne Corp | EX-99.1 |
| 2 | RIBBR | Ribbon Acquisition Corp. | 8-K body |
| 3 | QIND | Quality Industrial Corp. | 8-K body |
| 4 | SAFX | XCF Global, Inc. | 8-K body |
| 5 | TNXP | Tonix Pharmaceuticals Holding Corp. | EX-99.01 |
| 6 | VTR | Ventas, Inc. | 8-K body |
| 7 | ITP | IT Tech Packaging, Inc. | 8-K body |
| 8 | JMKE | Jersey Mike's Subs Inc. | 8-K body |
| 9 | LPBBU | Launch Two Acquisition Corp. | 8-K body |
| 10 | GBX | Greenbrier Companies Inc | EX-99.1 |
| 11 | WHK | WhiteHawk Minerals Corp. | 8-K body |
| 12 | BLSM | BlossomHill Therapeutics, Inc. | EX-99.1 |
| 13 | RLBY | Reliability Incorporated | EX-99.1 |
| 14 | INBKZ | First Internet Bancorp | EX-99.1 |
| 15 | INGM | Ingram Micro Holding Corp | 8-K body |
| 16 | JAGX | Jaguar Health, Inc. | EX-99.1 |
| 17 | IE | Ivanhoe Electric Inc. | EX-99.2 |
| 18 | PGR | Progressive Corp/OH/ | EX-99 |
| 19 | ALL-PB | Allstate Corp | EX-99 |
| 20 | VRMK | ERP Operating LP | 8-K body |
| 21 | NTHI | NeOnc Technologies Holdings, Inc. | EX-99.1 |
| 22 | OPTT | Ocean Power Technologies, Inc. | EX-99.1 |
| 23 | HCWB | HCW Biologics Inc. | EX-99.1 |
| 24 | TBNRL | Tamboran Resources Corp | EX-99.1 |
| 25 | VISM | Visium Technologies, Inc. | 8-K body |
| 26 | ERNAW | Ernexa Therapeutics Inc. | 8-K body |
| 27 | OBK | Origin Bancorp, Inc. | EX-99.1 |
| 28 | BAM | Brookfield Asset Management Ltd. | EX-99.1 |
| 29 | HBNC | Horizon Bancorp Inc /IN/ | 8-K body |
| 30 | KTB | Kontoor Brands, Inc. | 8-K body |
| 31 | TOP | TOP Financial Group Ltd | 8-K body |
| 32 | DSP | Viant Technology Inc. | 8-K body |
| 33 | STRW | Strawberry Fields REIT, Inc. | EX-99.1 (large — Israeli TASE bond offering) |
| 34 | ABAT | American Battery Technology Co | EX-99.2 |
| 35 | IPW | iPower Inc. | 8-K body |
| 36 | NTIC | Northern Technologies International Corp | 8-K body |
| 37 | CNVS | Cineverse Corp. | 8-K body |
| 38 | BRT | BRT Apartments Corp. | 8-K body |
| 39 | SMTK | SmartKem, Inc. | 8-K body |
| 40 | FMFG | Farmers & Merchants Bancshares, Inc. | 8-K body |
| 41 | HTLD | Heartland Express Inc | 8-K body |
| 42 | SNOA | Sonoma Pharmaceuticals, Inc. | 8-K body |
| 43 | CBRL | Cracker Barrel Old Country Store, Inc | EX-99.1 |
| 44 | ELMT | Elmet Group Co. | 8-K body |
| 45 | NBTB | NBT Bancorp Inc | 8-K body |
| 46 | SMG | Scotts Miracle-Gro Co | EX-99.1 |
| 47 | FJDIR | ARC Group Securities Acquisition I | EX-99.1 |
| 48 | KBH | KB Home | EX-99.1 |
| 49 | TONX | TON Strategy Co | EX-99.1 (image-only, no extractable text) |
| 50 | VTGN | Vistagen Therapeutics, Inc. | EX-99.1 |

**Corpus composition (disclosed, not curated):** only 4/50 selected filings carry an explicit "Results of Operations and Financial Condition" (Item 2.02) designation. The rest span director/officer changes (10), material agreements (8), Regulation FD disclosures (16, overlapping other items), shareholder votes (3), and other material events (15) — a genuine reflection of the task's own broad "earnings release; material operating/business 8-K; or company-filed earnings exhibit" eligibility definition, not a skew toward earnings-only content. The sample also mechanically included several SPACs/shell entities (RIBBR, LPBBU, FJDIR) — an honest consequence of "exchange-listed" not implying "operating with revenue," disclosed rather than filtered out after the fact.

**Ingestion:** all 50 documents were converted to plain text via a deterministic (non-LLM) HTML extractor and imported through the real, unmodified `point_in_time.corpus_import.import_corpus()` into `JsonlSourceDocumentRepository`/`JsonlSourceChunkRepository`.

**Corpus hash:** `e3c7e25a9508ae75c2c46a837dc2f0e46e42575d54463ac6739f1a7f96979b5f`
**Documents:** 50 · **Chunks:** 421

---

## 3. Process A — Investment Engine

**Closed-world Change Discovery: not practically usable, as expected and predicted.** `ChangeDiscoveryEngine.evaluate()` requires real historical `MetricObservation`s via `research_as_of()`; zero exist for any of the 50 companies (no real metric-ingestion pipeline from live documents exists anywhere in this codebase, confirmed again directly — this is the same, already-named `POST_V1_ENHANCEMENT` gap from `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md`). No metric data was fabricated or manually backfilled to force a run. This is recorded as the observed limitation the task anticipated, not something worked around.

**Open-World Discovery: ran for real, via a fresh, isolated agent applying the exact canonical `STATE_INCEPTION_QUESTION`** (`open_world_discovery.state_inception`), reading all 50 documents. Every one of its 38 proposed findings was then run through the real, unmodified `extract_state_inception_leads()` and persisted into a real `InMemoryOpenWorldDiscoveryLeadRepository` — **all 38 passed validation with zero errors**, confirming the output is genuinely engine-compatible, not merely free-form text. **24 of 50 documents** produced at least one finding; 26 produced zero (routine director appointments with no other substance, procedural SPAC/vote mechanics, ordinary monthly insurer metric disclosures, and the one image-only exhibit — TONX).

---

## 4. Process B — Simple baseline

A second, independently-invoked, isolated agent — blind to `STATE_INCEPTION_QUESTION`, `ChangeFamily`, and every other engine-internal concept — applied the exact task-specified prompt ("Identify recent developments that could materially change an investment case...") to the same 50 documents. **33 of 50 documents** produced at least one finding (38 findings total); 17 produced zero.

---

## 5. Adjudication (blinded, frozen before comparison)

A third, independent, blinded agent (labeled "Process X"/"Process Y", unaware which was the engine and which was the baseline) evaluated every one of the 76 findings from both processes against the real source text, then cross-matched developments per document as BOTH / ENGINE_ONLY / BASELINE_ONLY / UNCERTAIN. Unblinded here for reporting:

| Metric | Value |
|---|---|
| Engine findings | 38 (3 flagged `unsupported_or_uncertain`) |
| Baseline findings | 38 (0 flagged `unsupported_or_uncertain`) |
| Cross-matched developments | 52 total |
| **BOTH** | 30 |
| **ENGINE_ONLY** | 8 |
| **BASELINE_ONLY** | 14 |
| **UNCERTAIN** | 0 |
| Documents with findings from both processes | 26 |
| Documents where baseline found something and the engine found nothing at all | 12 |
| Documents where the engine found something and the baseline found nothing at all | **0** |
| Documents with zero findings from either | 12 |

**Precision was excellent for both processes** — the adjudicator found no fabricated or materially mischaracterized quotes in either dataset. **The gap is recall, not accuracy.**

### Valid engine-only findings (8)

Genuinely real, source-supported observations the baseline did not separately list (often finer-grained sub-facts within a document the baseline also engaged with): Ivanhoe Electric's specific permitting/construction-timeline detail and its Tunnel Boring Machine design integration; Tamboran's non-binding Liberty Energy MOU; Strawberry Fields' S&P Maalot bond rating; American Battery Technology's $30M battery-cleanup project win and its Battery Network partnership; KB Home's headquarters relocation to Tempe, AZ (correctly caught by the engine, buried in risk-factor boilerplate the baseline's own summary-level pass skipped).

### Valid baseline-only findings (14) and engine-miss diagnosis

Using this session's own established failure-analysis approach (`docs/OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md`'s precedent — classify by cause, don't just tally):

| Miss | Diagnosis |
|---|---|
| LPBBU (S-4 filing progress), INGM (Capital Markets Day framework), HCWB ($1.5M placement), KTB (board expansion), IPW (note drawdown), CNVS (dilutive-issuance vote), BRT (refinancing+buyback), SMTK (deal-linked retention bonuses), **CBRL (new-CEO turnaround guidance — the single most newsworthy document in the entire corpus, missed entirely by the engine)**, SMG (debt redemption+buyback) | **Ontology-boundary miss.** Each is a genuine, material, non-metric development that nonetheless falls outside `STATE_INCEPTION_QUESTION`'s own framing as literally worded ("a meaningful state... not representable by any metric or change-family this engine currently monitors") — corporate-action/financing/governance developments the extractor appears to systematically treat as closer to "ordinary business" than the baseline's more permissive "material development" framing does. This is the same class of miss (not a bug, a genuine ontology-narrowness effect) `docs/OPEN_WORLD_DISCOVERY_RECALL_FAILURE_ANALYSIS.md` already characterized in the DJIA corpus experiment — reproduced here on an entirely independent, mechanically-sampled corpus. |
| PGR (combined-ratio deterioration), ALL-PB (elevated cat losses) | **Correctly excluded by design, not a miss.** The adjudicator itself flagged both as `ordinary_metric_movement=true`. `STATE_INCEPTION_QUESTION` explicitly excludes anything "representable by any metric or change-family this engine currently monitors" — insurance combined ratio and catastrophe losses map directly to existing `ChangeFamily` concepts (`MARGIN`, `FINANCING`). These are exactly what **closed-world Change Discovery** should catch instead — and cannot, because of §3's already-recorded limitation. This is not an Open-World Discovery recall failure; it is further, independent evidence of the closed-world metric-ingestion gap. |
| IE (higher 2026 vs. 2025 feasibility-study costs) | **Comparative/quantitative framing miss.** The engine caught the qualitative permitting/construction facts on the same document but not the "costs rose relative to the prior study" comparison — a genuinely harder, numbers-comparison-shaped observation the current ontology's framing doesn't obviously invite. |
| KBH (backlog inflection + leverage rise) | Same ontology-boundary pattern as the first group, on the same document where the engine did catch a different (headquarters-relocation) fact — confirming this is about *which developments* the ontology admits, not a per-document read failure. |

---

## 6. Was closed-world Discovery practically usable?

**No — completely unusable**, exactly as anticipated. Zero real `MetricObservation` history exists for any of the 50 companies. This is not a new finding; it is the first *empirical* confirmation, on a genuinely live, mechanically-sampled corpus, of the gap `docs/OPERATIONAL_V1_COMPLETION_REVIEW.md` already named as a `POST_V1_ENHANCEMENT`.

## 7. Did Open-World Discovery add value?

**Yes, real but partial value.** It surfaced 8 genuinely valid, source-grounded, engine-only findings across 50 real documents with zero fabrications, and its output passed the real production validation code without a single rejection. But it under-recalls materially against even a simple, unstructured baseline prompt — missing entire high-value documents (most notably CBRL) outright. The gap reproduces the exact pattern already found and analyzed in this session's own prior DJIA-corpus experiment, now confirmed on a second, independent, mechanically-sampled corpus spanning a much broader company universe.

---

## 8. Operational friction

| Item | Classification |
|---|---|
| Closed-world Change Discovery unrunnable (no real metric-ingestion pipeline) | **BLOCKER** (for closed-world specifically; not for the overall discovery capability, since Open-World substitutes) |
| Determining true per-filing acceptance time required checking 141 individual filing headers beyond the daily index's date-only granularity | **MANUAL_BUT_ACCEPTABLE** (inherent to using EDGAR's real data at all, not an engine defect; the underlying PIT check itself worked correctly once applied) |
| A hand-written HTML-to-text extraction script was needed for this experiment (no production tool converts a raw SEC full-submission text file into a `SourceDocument`-ready plain text) | **MANUAL_BUT_ACCEPTABLE** for a one-off experiment; **FRICTION** as a standing gap if live corpus acquisition becomes routine |
| Exhibit-selection heuristic (which of several EX-99.x exhibits is the real press release) initially mis-picked a 700K-character mineral technical report over the actual release; a second, related bug re-skipped an entire document body by wrongly treating the inline-XBRL `<XBRL>` wrapper as skippable | **QUALITY_FAILURE** in this experiment's own scratch tooling — both caught and fixed before freezing, not after, but the same *class* of skip-tag bug (a container element wrongly treated as discardable) has now appeared twice in this session's ad hoc HTML extraction code, suggesting the deterministic-regex-parser approach is fragile and worth hardening (or replacing with a real HTML parser) if this becomes a recurring need |
| One exhibit (TONX) is genuinely image-only with no extractable text at all | **FRICTION** — an honest, undiagnosable-within-this-experiment corpus limitation, not a bug |
| One document (STRW, ~289KB) required the extraction agent to read a partial excerpt rather than the full text, due to length | **FRICTION** — a real corpus/agent-context scaling constraint worth accounting for if future corpora include very long exhibits |
| Both 50-document extraction agents each took 6-11 minutes and ~300K tokens | **FRICTION** — a real-time or larger-scale deployment would need per-document parallelization rather than one single massive extraction call |

---

## 9. Candidate nomination (explicit human/judgment step)

Using only information available at the 2026-09-25 16:00 ET cutoff — no post-cutoff price action consulted for this judgment — the following genuinely deserve further research, spanning distinct situations and sectors:

1. **VTGN (Vistagen Therapeutics)** — Phase 3 PALISADE-4 missed its primary randomized endpoint; the company is now presenting open-label-extension and post-hoc subgroup data and is preparing an FDA meeting this quarter on a new registrational trial. A genuine, near-term, largely binary regulatory-pathway question.
2. **IE (Ivanhoe Electric)** — Santa Cruz copper project's 2026 feasibility study shows materially higher capex/costs than 2025 alongside real permitting progress; strong NPV at spot copper prices but real sensitivity to a price pullback and dependence on a still-pending U.S. EXIM loan.
3. **TBNRL (Tamboran Resources)** — genuine transition from development-stage to first commercial gas production in the Beetaloo Basin, delivered under budget; the open question is whether well performance confirms the reserve assumptions behind further large-scale development.
4. **BLSM (BlossomHill Therapeutics)** — a 45% objective response rate in a genuinely hard-to-treat, no-approved-therapy lung-cancer resistance population, with FDA Fast Track; open question is whether a small, open-label Phase 1/2 result holds up in a larger controlled study.
5. **CBRL (Cracker Barrel)** — new CEO guiding a sharp reversal from declining to growing comparable-store sales while divesting a recent, underperforming acquisition; a classic turnaround-credibility question, and notably the single item the engine's own Open-World Discovery pass missed entirely in this whole experiment.

**Selected for Live End-to-End Run #1: VTGN (Vistagen Therapeutics).**

**Exact research question:** *Does Vistagen's open-label-extension and post-hoc subgroup evidence for fasedienol in social anxiety disorder — collected after PALISADE-4's randomized portion missed its primary endpoint — constitute a scientifically and regulatorily credible basis for the FDA to agree, at the company's planned this-quarter meeting, to a viable registrational Phase 3 pathway; and if the FDA instead requires an entirely new pivotal trial, what does that imply for Vistagen's realistic cash runway and financing need before any such trial could report?*

This candidate was chosen over the others because it has the cleanest, most falsifiable near-term catalyst (a specific FDA meeting, "during the current quarter"), a real bear case already on the record (the primary-endpoint miss itself — not a hypothetical risk), and has not been touched by any prior work in this codebase's history (no overlap with the DJIA-based real corpus used in this session's earlier Open-World Discovery experiments).

---

## 10. Does the frozen engine demonstrate useful stock/opportunity sourcing capability on this corpus, and what appears to be the main limiting layer?

**Partially yes.** On a genuinely live, mechanically-unbiased, 50-company corpus the engine had never seen before, Open-World Discovery produced 38 real, schema-valid, near-zero-fabrication findings, 8 of which the baseline missed entirely — real, if narrow, sourcing signal, not noise. It did not surface a false positive the adjudicator judged unsupported at any material rate (3/38, and even those were contextual/framing issues, not fabrications).

**The main limiting layer is the extraction ontology/prompt layer of Open-World Discovery, not the architecture, schema, or PIT machinery.** Every mechanical piece — corpus acquisition, PIT cutoff enforcement, chunking, ingestion, the real `extract_state_inception_leads()` validation path — worked exactly as designed, with zero errors across 38 real persisted leads. The gap is that `STATE_INCEPTION_QUESTION`'s own framing ("not representable by any metric or change-family... never expected return... never confidence/novelty score") appears to make the extractor systematically more conservative than a plain "identify material developments" instruction, missing genuine, material, non-fabricated developments (most strikingly, the single most newsworthy document in the whole corpus, CBRL's new-CEO turnaround). This exact pattern — high precision, materially lower recall than an unstructured baseline — was already found and analyzed once before in this session's own DJIA-corpus work; today's result reproduces it on a second, independent, much broader and more mechanically-unbiased corpus, which is stronger evidence that this is a real, general property of the current extraction question rather than a one-off artifact of either corpus.

**The second limiting layer, structurally distinct from the first, is closed-world Change Discovery's complete unavailability** due to the absence of any real metric-ingestion pipeline — confirmed here empirically for the first time on live data, not merely inferred from a code review.

---

## 11. Confirmation

No production code, prompt, methodology, or architecture was modified during this experiment. No system change is proposed based on this single run — per instruction, this document does not redesign anything; it records what was observed. All artifacts (eligible universe, PIT-correction log, selected-50, full raw extraction/adjudication JSON, corpus manifest) are preserved in this session's scratchpad for reproducibility; the frozen corpus documents themselves are not committed to git (copyright discipline, matching this session's own established real-corpus precedent), referenced here only by hash and public SEC URL.
