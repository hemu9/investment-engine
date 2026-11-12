# IN-1: insider buying after the reset, and whether insider buying has historically mattered (frozen before any IN-1 data)

**Status: frozen when first pushed**, before any IN-1 request and before any IN-1 result is computed.

**Authority.** I proposed "Today, using data we already have: list every company among the ~680 in the test universe where insiders bought after the June peak" and "test whether insider buying actually predicted better five-year results … That's a new evaluation, so it needs your yes." On 2026-11-11 the owner wrote: "let's look at insiders idea and then assyemtric etfs/index funds. make links for both". **This plan reads that as approval of both parts**, including the historical test, which is evaluation methodology. The owner can withdraw it.

`SHADOW_ONLY`. Insider buying is one source of backing (management); it is not validation by itself. No validation state is assigned.

## Part A: today's broad screen, with no new data

- SQ-4's `compute4` at run date 2026-11-10 runs on **every company in the BT-1 universe** (680 CIKs).
- It uses their current submissions and companyfacts (on disk, fetched 2026-11-11) and the 2026-11-10 close from their BT-1 charts. Each chart's split-adjusted close equals the actual price, because no split falls after the run date.
- **Excluded:** the owner's excluded companies (never in the universe) and financials (by the screen's existing rule).
- **Output:** `in1_screen.json`, also reused by EF-1.

## Part B: who has bought since the peak (data on disk)

- **Source:** BK-1's Form 3/4/5 data sets 2026q2 and 2026q3 (filings to 2026-09-30).
- **Measured:** open-market purchases (code P, non-derivative) dated **on or after 2026-07-01**, after the late-June peak seen across the AI and blind-spot sets.
- **Companies covered:** the BT-1 universe, the SQ-3 AI set, BS-1, TTAN and CHKP.
- **Per company:**
  - the number of distinct buyers and their roles (officer, director, 10% owner);
  - the dollar total and the latest date;
  - its screen labels (Part A or earlier passes);
  - its distance from its 1-year high.
- **Listing:** alphabetical. Facts only, with no score.
- **Not covered:** Forms 4 filed after 2026-09-30 (not in the data sets). Their count per company is shown.

## Part C: does insider buying predict anything? (point-in-time, the BT-1 machinery)

**Data:** the quarterly Form 3/4/5 data sets 2016q4 to 2021q3, 20 requests through `sixq_fetch._get`, under an SEC cap of 2,400 (1,772 used). The data-set page on disk lists the links. If it doesn't list the older quarters, the URLs follow its pattern for those years: `files/structureddata/data/form-345-data-sets/{y}q{q}_form345.zip`.

**Companies:** at each BT-1 date T, every BT-1 universe company with a price on the first trading day after T (within 7 days, per BT1-AM-1), whether or not the screen evaluated it.

**Groups, by insider activity in the 12 months before T** (filing date before T, transaction date in that window):

| Group | Definition |
|---|---|
| G1 | At least one open-market purchase by an officer or director |
| G2 | At least two distinct officers or directors bought |
| G0 | No open-market purchase by an officer or director |

10% owners who are not officers or directors are kept out of G1 and G2.

**Outcome:** BT-1's five-year and three-year excess total return against `^SP500TR`, from the price day after T.

**Report:** for G1 against G0 and G2 against G0, pooled and by date:
- the medians;
- the share beating the index;
- the robustness cuts used for BT-1 (each company once, without 2018, relative to each date's median).

No statistical significance is claimed. The same survivorship and overlap limits as BT-1 apply, and are restated.

## Page

One page, "Insider buying after the reset":
- Part B's list;
- Part C's answer;
- caveats, including that insiders can be early or wrong (TTD's CEO bought at $23–25; the stock was $15.42 on 2026-11-10).
