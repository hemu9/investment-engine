# ServiceTitan (TTAN): underwriting plan, frozen before any ServiceTitan data is downloaded

**Authority.** On 2026-11-10 the owner wrote: "let's do servicetitan underwriting". TTAN (CIK 1638826, per SEC `company_tickers.json`) is an owner-added ticker outside the brief's universe and the AI set. The rules are Claude's, revisable by the owner (Phase 0 §11). `SHADOW_ONLY`. Not a recommendation, and not a `VALIDATED_ASYMMETRY` classification.

**Method.** Unchanged code from earlier work:
- **The six questions:** SQ-3's `compute3`, with SQ3_RULES.md and amendments AM-1 to AM-4.
- **The underwriting sections:** UW-1's, with UW1_RULES.md, its text extraction (UW1-AM-1 and AM-2), its uniform bear, base and bull scenarios, and its "lopsided on price" rule.

**Data.** Through `sixq_fetch._get` (caps and manifest):
- SEC submissions, companyfacts and the latest 10-K primary document: 3 requests.
- One Yahoo chart request.

**Price.** If fetched before 16:30 New York, the provider's latest price, labelled with its time (as SQ3-AM-5); otherwise the latest completed close.

**Known in advance.** ServiceTitan listed in December 2024 and its fiscal year ends on 31 January, so few annual periods carry XBRL. Questions needing five years of history are likely to show "too new to tell". That is reported, not worked around.
