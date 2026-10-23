# Q2 Stage 2 pilot: source-check memo and decision list (appended 2026-10-23)

**What this is.** One transparent, **unblinded** source check, made by this session from existing local, hash-verified files only. It was made after reading the frozen readings.

**What it is not:**
- an independent participant;
- an adjudication of the frozen experiment;
- an adoption of any reading.

**What it did not do:**
- no API call, token count, collection or model participant;
- no change to any frozen artifact (see [`REPORTING_CORRECTIONS.md`](REPORTING_CORRECTIONS.md));
- no change to any measurement, production fact, value, threshold, suitability judgement or review item.

**Evidence base.** All statements below come from **one filing per case**, so together they form **one evidence family per case**:
- inline 10-K documents in `data/q2_share_count_study/stage2_raw/`;
- extracted instances in `data/q2_share_count_study/raw/`.

They are not independent corroboration of one another. In particular, the extracted instance is generated from the inline document.

**Citations.** Each `[ID]` is a byte range in a sha256-verified file. [`source_check.py`](../source_check.py) re-reads every range, and **49 of 49 verify** ([`source_check_results.json`](source_check_results.json)). Byte offsets are [start, end) in the raw file.

| File | sha256 |
|---|---|
| `mcd-20251231.htm` | `204f5c6d…` |
| `wmt-20260131.htm` | `d7b8c30d…` |
| `jnj-20251228.htm` | `934f56d3…` |
| MCD instance | `ac8ef071…` |
| WMT instance | `07c72faa…` |
| JNJ instance | `37d6dddc…` |

**Kinds of statement in the cards:**
- **Source description:** what the markup and text literally say.
- **Arithmetic on displayed values:** done here only to describe how the presentation fits together. It is never stored and never a correction.
- **Hypothesis:** an explanation the files do not establish.
- **Unresolved mapping:** anything that needs the taxonomy schemas, which were not collected.

---

## Card 1: MCD (accession 0000063908-26-000035, FY 2025-01-01..2025-12-31)

**Frozen readings:**
- **Reader:** no answers (an instrument failure, C-1); not recoverable here.
- **Verifier:**
  - MCD-1: "Millions of shares", supported by checks;
  - MCD-2: `SAME`, check failed;
  - MCD-3: `CONSISTENT`, supported by checks.

**Displayed presentation (source description):**
- **Income statement header:** the table states "In millions, except per share data" for "Years ended December 31, 2025 | 2024 | 2023" [M-1].
- **Basic row:** "Weighted-average shares outstanding–basic" shows 713.4 for 2025 [M-2, M-3].
- **Diluted row:** "Weighted-average shares outstanding–diluted" shows 716.4 [M-4, M-5].
- **EPS note:** "Diluted weighted-average shares include weighted-average shares outstanding plus the dilutive effect of share-based compensation calculated using the treasury stock method, of (in millions of shares): 2025–3.0" [M-10, M-11].

**Literal tags (source description):**

| Fact | Context | Markup | Tagged value |
|---|---|---|---|
| Basic weighted average, `f-110` | `c-1` = 2025-01-01..2025-12-31 [M-12] | `unitRef="shares"`, `decimals="1"`, **no `scale` attribute**, content `713.4` [M-3] | instance: `713.4` shares, `decimals="1"` [M-13] |
| Diluted weighted average, `f-113` | `c-1` | `decimals="1"`, **`scale="0"`**, content `716.4` [M-5] | instance: `716.4` [M-14] |
| Increment, `f-600` | `c-1` | `decimals="-5"`, **`scale="6"`**, content `3.0` [M-11] | instance: `3000000.0` [M-15] |

- **The other years:** the 2024 and 2023 weighted-average tags follow the same pattern, with `scale="0"` or no `scale` and `decimals="1"` [M-6, M-7, M-8, M-9].
- **No scaled occurrence:** this inline document has no other occurrence of these weighted-average concepts with `scale="6"`. The six table cells are the only ones.

**Supported description:**
- The filing **presents** the 2025 weighted averages under a "millions" header.
- The **tags** for those two facts carry the displayed numbers unscaled: 713.4 and 716.4 shares, declared to one decimal place.
- The increment's tag is scaled by 10^6.
- Read **within the presentation**, the rows display 716.4 − 713.4 = 3.0, and the note displays a dilutive effect of 3.0 "in millions of shares". This is arithmetic on displayed values.

**Limiting evidence:**
- The declared XBRL unit is the same for all three facts (`shares`).
- What differs is the `scale` attribute and therefore the tagged magnitude.
- Whether MCD-2's "unit" means the declared XBRL unit or the presentation scale is a matter of question wording; the files do not settle it.

**Hypothesis (not established):** that the weighted-average tags omit an intended `scale="6"`. The files do not say why the scales differ. No count is corrected, rescaled or replaced here.

**Unestablished:**
- what the filer intended for the tagged values;
- whether any later filing restates them;
- whether the absent reader answers would have agreed (not recoverable).

## Card 2: WMT (accession 0000104169-26-000055, FY ending 2026-01-31)

**Frozen readings:**
- **WMT-1:** both roles read the member as the "Common Stock" equity-component column; QUALIFIED.
- **WMT-2:** both `AFFIRMATIVE_STATEMENT_FOUND`, single source (the Note 3 sentence).
- **WMT-3:** both `YES`; QUALIFIED for both after C-3.

**The dimensional fact (source description):**
- **Tag:** `f-367`, `us-gaap:CommonStockSharesOutstanding`, `decimals="-6"`, `scale="6"`, content `7,969` [W-4].
- **Context:** `c-56` = instant 2026-01-31 with `us-gaap:StatementEquityComponentsAxis=us-gaap:CommonStockMember` [W-5].
- **Instance value:** `7969000000`, `decimals="-6"` [W-12].
- **Cell position:** the cell carrying `f-367` is in the row "Balances as of January 31, 2026" [W-3]. Grid positions were computed from `colspan`, and the header's `rowspan="2"` offsets the second header row by three columns [W-1, W-2]. On that grid the cell occupies columns 3–4, under "Common Stock" (columns 3–11) and "Shares" (columns 3–5); "Amount" occupies columns 9–11. The table header states "(Amounts in millions)" [W-1].
- **No other fact at that date:** the instance has no other `CommonStockSharesOutstanding` fact at 2026-01-31, dimensional or not. Its other three such facts are at earlier balance dates on the same axis and member.

**The narrative statement (source description; this corrects a packet-level impression):**
- **Text:** Note 3 says "of which 8.0 billion were issued and outstanding as of January 31, 2026 and 2025" [W-9].
- **The "8.0" is tagged.** It carries **four nested inline facts**: `us-gaap:SharesIssued` and `us-gaap:SharesOutstanding`, each in contexts `c-104` and `c-105`, all with `decimals="-8"` and `scale="9"` [W-8].
- **Those contexts are dimensional:**
  - `c-104` = instant 2026-01-31 with **`us-gaap:StatementClassOfStockAxis=us-gaap:CommonStockMember`** [W-6];
  - `c-105` = the same at instant 2025-01-31 [W-7].
- **Instance value:** `8000000000.0` at `decimals="-8"` [W-11].
- **The packet excerpt contained this markup.** It lay inside the `ix:continuation` range of excerpt WMT-B3-003 [W-10]. The packet rendered only the text, so the excerpt carried no metadata. The concepts `SharesIssued` and `SharesOutstanding` are not in the Stage 1 element list, so no Part A or B1F excerpt showed them.

**What this means for WMT-2 (source description):**
- **True, within the question's literal terms:** the narrative statement is not expressed through `StatementEquityComponentsAxis`.
- **But not untagged or dimensionless:** it is a dimensional fact on a **different axis** (class of stock), with the **same member name**, under a **different concept** (`SharesOutstanding`, not `CommonStockSharesOutstanding`).
- **The reader's wording overreached:** its interpretation said the statement is "not expressed through StatementEquityComponentsAxis or CommonStockMember in this packet". The underlying markup does use `CommonStockMember`.
- **The verifier left it open:** it said "The packet does not show whether or how this sentence is tagged."

**Two separate quantities:**
- **Coarse narrative count:** 8.0 billion, declared at `decimals="-8"`, stated jointly for two dates and tagged as both "issued" and "outstanding".
- **More precise dimensional fact:** 7,969 million at `decimals="-6"`, stated for one date.

They are kept separate here, and neither is reconciled to the other.

**Other count in the filing (source description):** the cover page reports `dei:EntityCommonStockSharesOutstanding` = `7972402501` at **2026-03-11**, non-dimensional and `decimals="INF"` [W-13, W-14]. This is a different date and is not a 2026-01-31 count.

**Supported description:** a single tagged fact, `f-367`, gives a 2026-01-31 common-shares-outstanding count at a stated precision of millions. Reading it requires no summation of dimensional facts. It sits in the "Common Stock / Shares" cell of the equity statement's period-end balance row.

**Unresolved mappings (need the schemas):**
- that `CommonStockMember` on the equity-components axis denotes the **whole** common-stock component rather than a part;
- what the member means on the class-of-stock axis;
- how the labels and presentation arcs attach to these concepts.

Each stays **qualified**. The member name, the column heading and the single class described in Note 3 are consistent with a whole-component reading. They do not establish it without schema resolution.

## Card 3: JNJ (accession 0000200406-26-000016, FY 2024-12-30..2025-12-28)

**Frozen readings:**
- **JNJ-1:** the row "Potential shares exercisable under stock option plans"; QUALIFIED for the reader, supported by checks for the verifier.
- **JNJ-2:** both `NO`.
- **JNJ-3:** both `NOT_COMPARABLE`.

**Rows, columns and periods (source description):**
- **Introduction:** "The following is a reconciliation of basic net earnings per share to diluted net earnings per share for the fiscal years ended December 28, 2025, …" [J-1].
- **Header:** "(In Millions Except Per Share Amounts) | 2025 | 2024 | 2023" [J-2].
- **Column-to-period mapping,** checked through each cell's `contextRef` rather than by layout:

  | Column | Context | Period |
  |---|---|---|
  | 2025 | `c-1` | 2024-12-30..2025-12-28 [J-11] |
  | 2024 | `c-17` | 2024-01-01..2024-12-29 [J-12] |
  | 2023 | `c-18` | 2023-01-02..2023-12-31 [J-13] |

- **The 2025 cells:**

  | Row | Concept | Content | Markup |
  |---|---|---|---|
  | "Average shares outstanding — basic" [J-3] | `f-1907` `WeightedAverageNumberOfSharesOutstandingBasic` | `2,407.4` | `scale="6"`, `decimals="-5"` [J-4] |
  | "Potential shares exercisable under stock option plans" [J-5] | `f-1910` `IncrementalCommonSharesAttributableToShareBasedPaymentArrangements` | `124.1` | `scale="6"` [J-6]; instance `124100000` [J-20] |
  | "Less: shares repurchased under treasury stock method" [J-7] | `f-1913` **`jnj:SharesWhichCouldBeRepurchasedUnderTreasuryStockMethod`** (a company extension) | `102.1` | `scale="6"`, **no `sign` attribute**; the parentheses lie **outside** the tag [J-8]. Instance: **`102100000`, positive** [J-19] |
  | "Adjusted average shares outstanding — diluted" [J-9] | `f-1916` `WeightedAverageNumberOfDilutedSharesOutstanding` | `2,429.4` | `scale="6"` [J-10] |

**Supported description:**
- **The tagged increment is the gross row.** The concept tagged as the increment carries the **gross "potential shares exercisable" row** (124.1 million displayed) for the 2025 fiscal year.
- **The deduction is a separate tag.** It is a separate line tagged with an extension concept, as a positive value; the subtraction is expressed only by "Less:" and the display parentheses.
- **Displayed arithmetic** (on displayed values): 2,407.4 + 124.1 − 102.1 = 2,429.4. The **net** diluted-minus-basic difference displayed is 22.0, which differs from the displayed 124.1. The 2024 and 2023 columns reconcile the same way.

**Unresolved mappings and hypotheses:**
- **The extension concept's meaning:** the definition of `jnj:SharesWhichCouldBeRepurchasedUnderTreasuryStockMethod` is in the filer's schema, which was not collected. It stays qualified beyond its row text.
- **Hypothesis (not established):** that applying the us-gaap increment concept to a gross row departs from the concept's standard meaning. That would need the us-gaap definition and the filer's intent, and neither is resolved here.

**Adjacent observation (source description; not a pilot question).** The antidilutive-shares row sits under "(Shares in Millions)" [J-15]:
- **2025:** "—", tagged `0` with `format="ixt:fixed-zero"`, `scale="0"` and `decimals="2"` [J-16].
- **2024:** `54.1`, tagged `scale="0"` [J-17].
- **2023 column:** its `43.0` carries context **`c-429` = 2022-01-03..2023-01-01** [J-14, J-18], not `c-18`.

These are recorded without interpretation. They bear on Stage 1's JNJ antidilutive fact (`0`, `decimals="2"`) and are a candidate review item, not a conclusion.

---

## Separation summary

| Category | Items |
|---|---|
| **Supported source descriptions** | MCD: presentation in millions vs. unscaled weighted-average tags, plus the scaled increment (Card 1). WMT: the single dimensional period-end fact and its cell; the tagged dimensional narrative on the class-of-stock axis (Card 2). JNJ: the table's row, column and period associations; the gross-row increment and the separately tagged positive deduction (Card 3). |
| **Hypotheses** | MCD omitted scale; JNJ concept usage departing from its standard meaning. |
| **Instrument failures** | MCD reader's empty answer set; MCD-2 verifier statement cited both ways; Stage 1 element list missing `SharesOutstanding`/`SharesIssued` and the JNJ extension concept; text-block excerpts drop inline tag metadata; the mechanical mapping label misses indirect dependencies (C-3). |
| **Unresolved mappings** | Every label and presentation association; the meaning of `CommonStockMember` on both WMT axes; the meaning of the JNJ extension concept. |

## Decision list (owner)

Each item is a separate decision about **one narrow source description**.

**What accepting one would mean:** recording that description as a reviewed observation about one filing, with its citations, for use in later Q2 design discussion.

**What it would not authorize:**
- changing any Stage 1 measurement, extracted fact or production record;
- normalizing or rescaling any value;
- choosing a threshold or tolerance;
- assessing suitability;
- resolving any of the 153 review items;
- generalizing to other filers;
- extending the element list or packet rules (each would need its own proposal).

| # | Narrow description offered for review | Basis | Remains open |
|---|---|---|---|
| D-1 | MCD presents the 2025 weighted averages in millions, while their tags carry unscaled values (713.4 and 716.4 shares). The increment tag is scaled by 10^6. | [M-1–M-15] | The filer's intent; whether MCD-2's "unit" means the declared unit or the scale |
| D-2 | MCD's reader produced no answers. MCD has no compared pilot readings, and the verifier's MCD-1 and MCD-3 stand alone. | C-1 | — |
| D-3 | WMT tags one 2026-01-31 common-shares-outstanding fact (7,969 million, on the equity-components axis), placed in the "Common Stock / Shares" balance cell. | [W-1–W-5, W-12] | Whole-component meaning of the member (schema) |
| D-4 | WMT's Note 3 "8.0 billion" is itself a dimensional fact on `StatementClassOfStockAxis=CommonStockMember`, a coarser quantity. The packet-level impression that it was dimension-free is withdrawn. | [W-6–W-11] | Axis and member semantics (schema) |
| D-5 | JNJ tags the gross potential-shares row (124.1 million) with the us-gaap increment concept, and the treasury-method deduction separately as a positive extension fact. The displayed net difference is 22.0 million. | [J-1–J-13, J-19, J-20] | Concept and extension definitions (schemas); the filer's intent |
| D-6 | Whether to open separate proposals for the instrument findings: the schema shape; the element-list coverage; metadata for tags inside text blocks; the indirect-dependency labelling. | C-2, C-3, Card 2 | Each needs its own proposal; nothing is changed here |
| D-7 | Whether the JNJ antidilutive-row observations (`scale="0"` under "(Shares in Millions)"; the 2023 column carrying a fiscal-2022 context) should become a review item | [J-14–J-18] | Interpretation |

**Gates:** all existing gates are unchanged. Q2 is unresolved, outputs are `SHADOW_ONLY`, TTM valuation is disabled, `methodology_v2.5` is inactive, and the S0 gate is not passed.
