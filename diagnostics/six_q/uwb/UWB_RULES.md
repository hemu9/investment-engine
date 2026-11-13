# UW-B: one-command underwriting page builder (rules frozen before the tool is first run)

**Status: frozen when first pushed.**

**Authority.** On 2026-11-13 the owner wrote: "let's make a link builder for these underwritings so we dont use so as many credits every time we build a link". The rules are Claude's (Phase 0 §11, 26bf4a8).

This is tooling. It reuses the approved SQ-4, UW-1 and UW-2 machinery and the KV-1/CK-1 steps unchanged. No methodology, label or cut-off changes. `SHADOW_ONLY`. The output is not a buy or sell call and not a `VALIDATED_ASYMMETRY` classification.

**Freeze discipline.** These rules are the frozen plan for every run. A run records the commit of the rules it used. A per-company plan is needed only for a departure from them.

## Command

    python3 -I -B diagnostics/six_q/uwb/uwb.py TICKER --out PAGE.html

## 1. Refusals

The tool stops, with a message and no page, for:
- an excluded company (`sixq.excluded()` or its CIK);
- a ticker missing from SEC `company_tickers.json`;
- a company whose latest annual report is not a 10-K (20-F and 40-F filers need a per-company plan, as CK-1);
- "path B": SQ-4 `compute4` does not return "included" (for example, no annual report yet). Such a company needs a manual record (as CB-1).

## 2. Data

Through `sixq_fetch._get`, within the project caps.

**Submissions and companyfacts.**
- Reused if a copy fetched within 7 days is on disk (the standard path or a dated UW-B copy).
- Otherwise fetched into `sec/uwb/<date>/`. Originals are never overwritten.
- The run redirects reads to the chosen copy.

**Annual report.** The latest 10-K primary document goes to `sec/filings/uwb/<T>_10k_<accession>.htm`. UW-1 reads it through the same redirect.

**Results release.** For the latest 8-K with item 2.02, the tool fetches the index and the release. The release is:
- the exhibit whose name matches ex-99.1;
- otherwise, the only `.htm` that is not the primary document, an `R*.htm` file or an index file.

If none or several qualify, no release is read, and the page says so.

**Price.**
- One Yahoo daily chart since 2019, with events, unless a chart for the ticker fetched today is already on disk.
- The price comes from SQ-4 `price_for_run` on the run date.

## 3. Computation

Unchanged from KV-1:
- `compute4`, `underwrite4`;
- UW-2 `stress` and `uw2_checks`;
- the D15 current-debt check;
- the independent-code 12-month recheck;
- price ÷ owner cash at each 10-K filing date;
- insiders from the Form 3/4/5 data sets on disk;
- "what the price requires": owner cash needed in year 10 for 10% a year at a 20× exit, as a share of year-10 revenue, under three cases: UW-1 base growth, UW-1 bull growth, and the latest fiscal year's growth kept up.

**Asymmetric** = UW-1 "lopsided on price" **and** UW-2 stress survival (bear > 0 and S2 > 0).

**Added context.** These two figures don't change any label:
- **Buybacks over 12 months:** from `PaymentsForRepurchaseOfCommonStock`, with the same 12-month construction (`recheck_survivors.ttm`). This fills the UW-1 backing tag gap seen in KV-1.
- **Share count:** the last five quarterly weighted diluted share counts.

## 4. Release sentences

Up to 6 sentences, in document order, from `textsplit` on the release. A sentence qualifies if it:
- contains a digit and one of these keywords: revenue, guidance, outlook, customers, free cash flow, repurchase, net revenue retention;
- is 40–400 characters long;
- contains no "|" (no table rows).

Each sentence is quoted verbatim, and the run re-checks that it appears in the release text.

## 5. The page

All wording comes from fixed sentence rules applied to the numbers, with no hand-written judgment:
- the yes/no answer and the three scenario returns;
- S1 breakeven;
- price ÷ owner cash, now and at past 10-K filings;
- net cash or debt;
- buybacks and the share-count trend;
- insider purchases and sales;
- the price history (first close in the chart, high, low);
- the what-the-price-requires table;
- the release sentences;
- the UW-1 card;
- fixed caveats: the BT-1 result, no independent review, data dates.

## 6. Record

Each run writes `diagnostics/six_q/uwb/runs/<T>_<run date>.json`, append-only (a second run the same day needs `--tag`). The record holds:
- every computed figure;
- the files used, with their fetch times;
- the rules commit.

Publishing the page (the Artifact tool) and committing stay manual steps.

## Acceptance test

Run on KVYO with the KV-1 data on disk. The run must reproduce `kv1_output.json`'s six-question labels, owner cash, scenarios, UW-2 figures and insider totals exactly.
