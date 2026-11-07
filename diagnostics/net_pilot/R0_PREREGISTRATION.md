# NET pilot — R0 preregistration: price-movement rule, cutoff T and reconstruction rules

**Status:** frozen when this file is first pushed to GitHub on branch `research/net-pilot`. The GitHub server-side record of that push is the evidence of time; git dates are not. Written 2026-11-07 UTC, **before any Cloudflare price, filing, release or outcome was fetched or read** in this work (Phase 0 brief §8). Authority: delegated decision DR-7 (b) (`docs/COMPOUNDER_RESEARCH_PROGRAM_PHASE0_MAPPING.md` §10). It is Claude's decision and revisable by the owner.

**What this is:** an illustrative retrospective, as the owner's brief requires. The case was chosen with knowledge that a price movement may have occurred, so it is **not a blind test and not evidence of investment edge**. Any performance claim needs a separately approved, prospectively frozen evaluation protocol.

**Designer exposure, disclosed before freezing:** the model writing this holds general public background knowledge of Cloudflare and its share price from before mid-2026. That knowledge is not evidence and does not enter the rule. The rule is mechanical, and it is fixed here before the price series is fetched.

## 1. Price series (R1 input)

- **Source:** the Yahoo Finance chart endpoint that the shipped producer uses (`point_in_time/market_data.py`, `fetch_historical_daily_bars`), with the same `User-Agent: Mozilla/5.0`, and with `events=split|div` added so that splits and dividends are reported. Limitations (D14): not an authoritative source; the provider can revise history; no exchange-official close.
- **Request:** `NET`, `interval=1d`, `period1` = 2019-09-01T00:00:00Z, `period2` = 2026-11-07T00:00:00Z.
- **Raw bytes** are saved under git-ignored `data/net_pilot/raw/prices/`. Their sha256, size, URL, HTTP status and fetch time are committed in `manifest_prices.json`.
- **Parsing:** JSON numbers are kept as exact decimals (`parse_float=Decimal`). No arithmetic uses floats.
- **Session date:** each bar's timestamp converted to the America/New_York calendar date. Only bars with a non-null `close` count.
- **Completed sessions only:** sessions strictly before the fetch's America/New_York calendar date. Call the last one L.
- **Level basis:** the provider's `close`, which is split-adjusted. If the response reports any split, every level is labelled split-adjusted and the split is reported. If it reports none, that is recorded as the provider reporting none in the requested range. It does not prove no split occurred.

## 2. The movement (rule M-1)

- **Window:** the completed sessions with dates in [L − 365 calendar days, L].
- **Movement:** the largest peak-to-trough decline in `close` within the window, with the peak before the trough: the maximum over sessions i < j of (close_i − close_j) / close_i. Ties go to the earliest peak, then the earliest trough. Call the peak session P, the trough Q, and the decline D.
- **No threshold.** D is reported whatever its size. If D is small, the report says so, and says the brief's premise of a decline is weak for this window. The retrospective still uses the rule's P and Q.
- **Also reported, as disclosure and not as the event:** L's close; the change from Q to L; the series' highest close and its date; and every split and dividend the response lists.

## 3. Cutoff and windows

- **T** = 16:00 America/New_York on P, expressed in UTC. This is the regular session close. If P was an early-close session, that is disclosed, and T stays at 16:00. No holiday calendar is used.
- **Windows:**
  - *before the decline:* public at or before T;
  - *during the decline:* after T, and at or before 16:00 America/New_York on Q;
  - *after:* later than that.

## 4. Reconstruction rules (`RESEARCH_AS_OF(T)`)

- **Admissible evidence:**
  - SEC EDGAR documents for CIK 1477333 whose submissions-index `acceptanceDateTime` is at or before T;
  - closes for sessions at or before P.
  - Nothing else: no news, transcripts, analyst material or investor-relations pages.
- **Uncertain availability:** a document without an established acceptance time is inadmissible, because no latest plausible bound exists. No time is guessed.
- **Supersession:** a document amended after T is used as it stood at T. A post-T amendment is not visible at T.
- **Mechanical check:** every citation in the reconstruction must resolve to a manifest entry with acceptance time ≤ T. A later document may be read for the current dossier, but is never cited in the reconstruction.
- **`OPERATIONAL_REPLAY_AS_OF(T)`** is kept separate. It covers what this system had recorded by T, and is reported from repository records only. The retrospective does not claim the system held any evidence it ingested later.

## 5. The brief's questions, and how each is answered

| Question | Rule |
|---|---|
| Would our quality screen have identified Cloudflare? | `NOT_EVALUABLE` unless an approved screen exists at reconstruction time. P1 (`QualityAssessment`) is S1 gated. No screen is invented |
| Would our valuation framework have flagged a review zone? | `NOT_EVALUABLE` on the same terms: the valuation-review channel is P5, S5 gated |
| What evidence supported or undermined the opportunity? | From the admissible pre-T packet only, with facts, derived metrics and model inferences labelled separately |
| What would the system have done without knowing subsequent returns? | Reported from `OPERATIONAL_REPLAY_AS_OF(T)` evidence of what the system actually recorded. A hypothetical run is never presented as one that happened |
| What changes would improve future discovery? | Labelled proposals only. Each would need its own authorization |

## 6. Not authorized by this preregistration

Any performance or edge claim; any persisted record, schema or production change; and any change to this file after it is pushed. A correction is a new, separately pushed file that names this one.
