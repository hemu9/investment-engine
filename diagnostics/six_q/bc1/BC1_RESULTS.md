# BC-1 — Adobe bear cases: counterarguments scored against the filings

Influence: SHADOW_ONLY. Research only; not a buy, hold or sell call.

**Post-hoc label:** the four-level rubric (Strong / Moderate / Weak / Unresolved) was written in the same pass as the scores, not frozen
before the evidence was read. The scores are judgment applied to verified quotes, not a deterministic measure.

Sources (already on disk, no new requests): Q3 FY2026 release (`sec/filings/gd1/ADBE_ex991.htm`), 10-Q to 2026-08-28
(`sec/filings/dd1/ADBE_10q_2026-08-28.htm`), 10-K FY2025 (`sec/filings/uw1/ADBE_10k.htm`). `bc1.py` checks every quote verbatim
against the rendered text and refuses to build if any is missing. All 13 found. Numbers come from the AT-1 tracker run
(`tracker/runs/ADBE_2026-11-14.json`) and the release income statement.

| # | Bear case | Score | Falsifier |
|---|---|---|---|
| 1 | AI commoditises Acrobat/PDF | Strong | Business Professionals & Consumers subscription growth < 5% |
| 2 | Generative AI replaces creative tools | Moderate | Creative & Marketing Professionals subscription growth < 5% |
| 3 | AI-coding clones force price cuts | Moderate | Tracker S1 < 5% two quarters, or S4 −3 pts |
| 4 | Fewer paid seats per customer | Unresolved | No direct measure disclosed |
| 5 | AI compute squeezes margins | Weak (bear partly right) | Tracker S4 −3 pts |
| 6 | AI products are a cost, not revenue | Weak | Size of AI-first ARR never disclosed |
| 7 | Growth is bought (Semrush, buybacks) | Moderate | Organic growth disclosed < 8%, or total owner cash stops growing |
| 8 | Contracted revenue slowing | Weak (bear partly right) | Tracker S2 < 0 |
| 9 | Value trap | Strong | Tracker S3 down two filings (sell-rule condition) |

Tally: 2 Strong, 3 Moderate, 3 Weak, 1 Unresolved.

Evidence that runs against the counterarguments, stated plainly:
- Gross margin 88.7% vs 89.3% a year earlier, down three quarters in a row (89.62 → 89.20 → 88.71%). Cost of subscription revenue
  +24% vs subscription revenue +14%. 10-Q attributes the increase mainly to hosting and data-centre costs (22% QTD).
- RPO growth slowed to 8.4% from 13.1% the quarter before.
- ARR growth of 11.2% includes Semrush (acquired 2026-04-28, $1.87B), and Adobe doesn't split it out. Q1 FY26 revenue growth was
  12.0% before the acquisition.
- "AI-first ARR grew more than 150%" has no disclosed base.

Arithmetic checks: owner cash TTM $8,521M vs $7,705M (+10.6%). Per share $21.54 (+18.6%), and shares −6.7%. Flat owner cash per share,
12× exit, at $243.08: `s1.solve_r` = 9.28% a year. Gross margins: 5,997/6,760 = 88.71% and 5,346/5,988 = 89.28%.

Conclusion: the evidence supports "AI hasn't hurt Adobe yet". It cannot show "AI won't hurt Adobe". The two measurable signals that
run the bear's way (margin, RPO) are already in the AT-1 tracker. Falsifiers 1, 2, 6 and 7 are **not** tracker conditions. Adding
them would change AT-1's conditions and needs the owner's approval.

Page: https://claude.ai/artifact/8XW91VMDAkxByCvg9XN7bQ
