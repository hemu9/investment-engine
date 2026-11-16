# QV-1 results: do strong companies priced as if average do better?

**Plan:** `QV1_PLAN.md`, frozen at 1c1e7c0. **Amendments:** `QV1_AMENDMENTS.md`, AM-1 to AM-5, each made before any return was joined.

**Code:** `qv1.py`, `qv1_fetch.py`, `test_qv1.py` (7 tests). **Outputs:** `qv1_partA.json`, `qv1_partB.json`, `qv1_checks.json`, `qv1_report.json`.

`SHADOW_ONLY`: this evaluates a method, not any company.

## Verdict (the criteria fixed in advance): **no evidence**

| Criterion | Result | Met? |
|---|---|---|
| 1. G1's median (each company once, relative to the date's median) beats G2, G3 and G4 | G1 **+7.1** vs G2 **+13.0**, G3 −5.2, G4 −4.4. It beats G3 and G4 but **not G2** | No |
| 2. G1 beats its date's median at ≥ 4 of 5 dates | 5 of 5 (+1.6, +9.2, +4.6, +9.7, +59.1 points) | Yes |
| 3. At least 20 distinct G1 companies | 119 | Yes |

**Group definitions:**
- **G1:** strong, and priced at or below its strength-adjusted growth;
- **G2:** strong, and priced for more;
- **G3:** weak, and priced at ordinary growth or less;
- **G4:** today's method (BT-1's survivors);
- **G5:** everyone evaluated.

Returns are 5-year total returns minus the median evaluated company at the same date, in points.

**What this means:** strong companies priced as if average did **not** do better than strong companies priced for success. The plan's rule therefore applies: today's method stays, and nothing is proposed for adoption.

## Checks (all passed before any return was joined)

| Check | Result |
|---|---|
| Coverage of evaluated companies | 82–96% scored at each date (the plan required ≥ 60%) |
| G4 reproduction | BT-1's survivors reproduce exactly at all five dates: 44, 58, 76, 85 and 67 with outcome rows |
| Δ timing | Only Part A windows complete by each date are used: one window at 2017, five at 2021 |
| Unit tests | 7 pass |

## What else the data show (labelled; none of these is a criterion)

### 1. Strength predicted revenue growth modestly (Part A)

5-year real revenue growth, relative to the median company, with outcomes as reported today:

| Score date | Strong | Weak | Scored companies | Ended early |
|---|---|---|---|---|
| 2012 | +1.4 pts/yr | −4.0 | 232 | 37 |
| 2013 | +1.5 | −1.4 | 292 | 53 |
| 2014 | +1.7 | −1.7 | 310 | 62 |
| 2015 | +1.2 | −1.2 | 332 | 69 |
| 2016 | +1.1 | −1.7 | 321 | 57 |

Owner cash rose more often for strong companies (66–76%) than for weak ones (47–69%). The sector and upkeep versions of the score show the same direction.

### 2. On the primary score, strong beat weak-and-cheap

| Group | Median, each company once | All rows |
|---|---|---|
| G1 | +7.1 | +15.2 |
| G2 | +13.0 | +2.4 |
| G3 | −5.2 | −18.5 |
| G4 | −4.4 | −4.8 |

Weak companies that looked cheap did worst. That fits the "value trap" worry.

### 3. Ranked within industries, the strength edge disappears

| Group | Primary score | Sector-relative score (AM-4 a) |
|---|---|---|
| G1 | +7.1 | **−1.4** |
| G2 | +13.0 | +2.4 |
| G3 | −5.2 | **+8.5** |

Once strength is ranked within SIC divisions, weak-and-cheap did *best*.

**Inference, not tested:** much of the primary score's edge is an industry effect. Asset-light industries rank high on cash return on assets, and they did well over 2017–2026. The test cannot separate company strength from industry in this period.

### 4. Reinvestment-neutral score (AM-4 b)

| G1 | G2 | G3 |
|---|---|---|
| 0.0 | +14.1 | +0.6 |

Again no evidence.

### 5. Within strong companies, price discipline depends on the date

| Group | 2017 | 2018 | 2019 | 2020 | 2021 |
|---|---|---|---|---|---|
| G2 (priced for success) | +24.6 | +18.1 | +30.9 | −11.2 | −8.2 |
| G1 (priced as average) | +1.6 | +9.2 | +4.6 | +9.7 | +59.1 |

Priced-for-success won at the first three dates and lost at the last two. Over all rows, G1 beats G2 (+15.2 vs +2.4), but that rests on 2021.

**Without 2018:** G1 +1.3 against G2 +13.0. **Upkeep owner cash for g\*:** G1 +9.8.

### 6. Against the index

Every group trailed `^SP500TR` at the median (G1 −16.4, G2 −12.0, G4 −28.3, G5 −20.1), as in BT-1 (index concentration).

### 7. Today's method

G4 ≈ everyone: −4.4 against G5's −4.2, each company once. This is consistent with BT-1's finding of no edge.

Seven strong companies with owner cash not positive were in neither G1 nor G2 (AM-3).

## Limits

- **Survivorship.** BT-1's 13–23% of companies with no ticker today have no outcome. Part A's 16–21% ended early.
- **One market regime.** The outcome windows (2017–2026) were dominated by large asset-light winners, and the dates overlap. No statistical significance is claimed.
- **The score is one untuned definition.** A failure tests this definition, not "quality" in general.

## Consequences

1. **No change to the scenario method:** no RFC.
2. **On the owner's question:** the data support "avoid weak companies that look cheap" (on the primary score), but they do not show that strong companies priced as average beat strong companies priced for success. They also cannot separate strength from industry.
3. **QD-1's dossiers keep their role as recorded judgment** (risk avoidance and understanding). This test gives no evidence that a numerical strength score adds an edge.
4. **QV-2** (10-year return persistence, the technology flag, capex intensity, pricing power from 2023) was to follow only on a signal. There was none, so it is **not proposed**.
