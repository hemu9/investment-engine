# NET pilot (Cloudflare): diagnostics

Offline, `SHADOW_ONLY` research tooling for the Cloudflare pilot, under the decisions recorded in `docs/COMPOUNDER_RESEARCH_PROGRAM_PHASE0_MAPPING.md` §10. Nothing here is production code. Nothing writes a canonical store, and no schema is added. Raw downloads live in git-ignored `data/net_pilot/raw/` and are identified by sha256 in the committed manifests.

## Order of work (each step committed and pushed before the next)

| Step | File | What it fixes or produces |
|---|---|---|
| R0 | `R0_PREREGISTRATION.md`, `price_event.py`, `test_price_event.py` | Price-movement rule M-1, cutoff rule and reconstruction rules, frozen before any price or filing was read (pushed `1337ebf`, 2026-11-07T05:55:30Z) |
| R1 | `R1_EVENT_AND_CUTOFFS.md`, `manifest_prices.json`, `r1_event.json`, `r1_post_hoc_m2.py`/`.json` | Dated movements and the frozen cutoffs T1 (rule) and T2 (post hoc, labelled), before any filing was read (pushed `88c88a8`, 2026-11-07T05:57:00Z) |
| Collection | `sec_fetch.py`, `sec_plan.json`, `manifest_sec.json` | Selection rule S-1 and 47 SEC requests within a cap of 60 (`8be84da`) |
| NET-1 | `textify.py`, `extract.py` → `extract_output.json`, `quotes.py` → `quotes.json`, `source_check.py` | Tables, ratios, text metrics and verbatim quotations for `docs/research_dossiers/cloudflare-net-pilot/v001.md`, plus acceptance checks C1–C7 |
| NET-2 freeze | `V1_METHOD.md`, `valuation_v1.py`, `test_valuation_v1.py` | Case valuation method V1 and its scenario assumptions, frozen before any Cloudflare value (`58d7722`) |
| NET-2 | `valuation_v1_output.json`, `valuation_v1_posthoc.py`/`.json` | V1 results and labelled post-hoc sensitivities; dossier v002 §13 (`6e8bcdc`) |
| NET-3 | `net3_review/` | Same-model adversarial review, unedited, with the reviewer's scripts (`ac609ce`) |
| v003 | `drivers_v003.py` → `drivers_v003_output.json`, `test_drivers_v003.py` | Growth split D-SPLIT and cost shares; dossier v003 §14 (`88acc80`) |
| NET-4 | `retro.py` → `retro_output.json`; check C8 | `RESEARCH_AS_OF` retrospectives at T1 and T2, and present-day price against cash; `docs/research_dossiers/cloudflare-net-pilot/net4-retrospective.md` (`c363500`) |
| v004 | quotations Q106–Q114 | NET-3 corrections, author responses and research status; dossier v004 |

## Run

Always use `python3 -I`, from the repository root:

```
python3 -I diagnostics/net_pilot/test_price_event.py   # synthetic checks of rule M-1
python3 -I diagnostics/net_pilot/textify.py            # optional reading aid → data/net_pilot/text/
python3 -I diagnostics/net_pilot/extract.py
python3 -I diagnostics/net_pilot/quotes.py
python3 -I diagnostics/net_pilot/drivers_v003.py       # dossier v003 §14 growth split and cost shares
python3 -I diagnostics/net_pilot/test_drivers_v003.py  # synthetic checks of the split
python3 -I diagnostics/net_pilot/retro.py              # NET-4 retrospectives at T1 and T2 → retro_output.json
python3 -I diagnostics/net_pilot/source_check.py       # exit 0 only if every check passes
```

`price_event.py fetch` and `sec_fetch.py index|docs` make network requests. They have already run; rerunning them appends to the manifests and spends the request cap.

## Reusing this for another company

The scripts are generic apart from these constants:
- `sec_fetch.py`: `CIK`, the date floors of selection rule S-1, and `CAP`;
- `price_event.py`: `TICKER` and the period;
- `extract.py`: the `FLOW`/`INSTANT` concept lists and `TEXT_PATTERNS`. These are issuer-specific, because company-defined metrics such as retention or "large customers" differ by issuer;
- `quotes.py`: the anchor list.

A second company needs its own directory, with its own freeze order (R0 before prices; R1 before filings) and its own exposure record.

**Not supported:** IFRS or non-USD filers (Phase 0 brief B-1); issuers that file through a parent CIK; dimensional XBRL facts, which company facts omit (for example share counts by class, here taken from text). Financial-sector issuers fall outside the approved templates (B-2).
