# QD-1: the quality dossier ("quality first, then price"), from Hohn's, Ackman's and Armitage's documented methods

**Status:** method fixed 2026-11-16, before any dossier was written.

**Approval:** the owner approved incorporating the three investors' frameworks on 2026-11-16 ("let's make these changes and try to incorporate their frameworks"), on the terms proposed in the session:
- a dossier before any decision;
- for watchlist candidates and near misses only, two to five a quarter;
- Adobe and GoDaddy first.

`SHADOW_ONLY`. A dossier is research for the owner's judgment. It changes no screen verdict, and it is not a buy, sell or short call.

**Sources for the criteria:** `diagnostics/net_pilot/net3_review/stage2_investor_methods.md`, with its PRIMARY and SECONDARY labels. Armitage's criteria rest mostly on secondary summaries. None of the three publishes a valuation model.

## Rules that apply to every dossier

1. **No famous-investor evidence.** An investor owning, buying or praising a stock is never evidence of quality (Phase 0 P1; CLAUDE.md validated-asymmetry rules). 13F filings may suggest companies to research, never support a status.
2. **Three kinds of content, labelled:**
   - **FACT:** a quote from the company's own filing, checked verbatim by script against the stored document;
   - **METRIC:** computed by `qd1.py` from stored companyfacts, with no requests;
   - **JUDGMENT:** Claude's reading, labelled as model inference.

   A JUDGMENT never becomes a FACT.
3. **Statuses:**
   - **established:** the evidence types the criterion's table row lists all support it (a FACT where FACT evidence is listed, a METRIC where METRIC evidence is listed: Q-G lists no FACT, Q-H and Q-J list no METRIC), and nothing contradicts it;
   - **contradicted:** a FACT or METRIC points the other way;
   - **not established:** everything else, including thin evidence;
   - **not assessed:** the filings cannot speak to it, for example culture.

   Missing evidence is "not established", never assumed.
4. **No thresholds invented here.** Metrics are shown as series, and as percentile ranks within the current WL-1 pool, scored with QV-1's measures on today's figures. A status is a reasoned judgment from that evidence, not a cutoff.
5. **Self-review:** each dossier ends with the strongest case **against** its own statuses.

## Criteria

| # | Criterion | From (sourced) | METRIC evidence | FACT evidence sought |
|---|---|---|---|---|
| Q-A | **Barriers to entry that last** | Hohn: "barriers to entry to competition, and sustainable value add", their persistence over a long horizon; Ackman: "formidable barriers to entry" | 10-year owner-cash margin and return on assets (strict and upkeep); pool percentile of QV-1's M1 | The company's own description of why customers stay or rivals can't copy it: switching costs, network effects, scale, licences |
| Q-B | **Pricing power** | Armitage: "pricing power matters more than almost anything" | Gross margin by year, especially 2021–2023 when costs rose | Statements of price increases and what happened to customers or volume afterwards |
| Q-C | **Exposure to disruption** | Hohn: disruption is what erodes barriers; he avoids exposed businesses, "you're asking for trouble" | Trend in revenue growth | Risk factors on substitutes (for example AI), and the company's own words on new entrants |
| Q-D | **Predictable and resilient** | Ackman: "simple, predictable … non-cyclical, economically resilient" | Worst real revenue year; owner-cash swings | Share of recurring or subscription revenue; customer concentration |
| Q-E | **Conservatively financed** | Ackman | Net debt ÷ owner cash; interest cover | Debt maturities; covenants |
| Q-F | **Reinvestment need and capital allocation** | Ackman: little reinvestment; Hohn: management "matters for reinvestment risk"; Armitage: capital allocation | Capex ÷ revenue; acquisitions over 5 years; buybacks against stock pay | The stated capital-return policy; large acquisitions |
| Q-G | **Stock-pay discipline** | Hohn (letter to Alphabet: limit stock-based compensation) | Stock pay ÷ revenue and ÷ owner cash; diluted share-count trend | — |
| Q-H | **Governance** | Ackman: avoid companies dominated by controlling shareholders; Armitage: governance | — | Share classes and voting control (10-K cover and equity note) |
| Q-I | **Accounting red flags** | Armitage: managers who "avoid manipulative accounting" | Operating cash vs net income; receivables growth vs revenue growth | Restatements, material weaknesses, auditor changes |
| Q-J | **Management candour and culture** | Armitage | — | **Not assessed** from filings alone (needs calls or interviews) |

## Summary line (a labelling rule, fixed now)

- **"Quality established"** only if Q-A and Q-B are established and no criterion is contradicted.
- **"Quality partly established"** if one of Q-A or Q-B is established and none is contradicted.
- **Otherwise "Quality not established"**, listing the reasons.

**QD1-AM-1 (2026-11-16, owner decision): the separate technology flag is removed.** It was set from the SEC industry code, which cannot tell technology exposed to disruption from technology that is itself the barrier (TCI owned Alphabet). The owner judged it added little; only the avoid-technology element is dropped. Hohn's other criteria stay: barriers that last (Q-A), disruption judged per company (Q-C, whose source line no longer cites the sector), stock-pay discipline (Q-G) and entry price.

## Where the dossier sits

It is read **before** the framework's price verdict is acted on. That is the three investors' order: quality, then price. The price question stays with UW-B, which is unchanged. A candidate whose quality is not established stays on the watchlist with that label.
