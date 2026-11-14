# QR-1 amendments (both made after the first output was seen; recorded before any page)

## QR1-AM-1: price for today's date

The plan takes a price within 7 days **after** T. The charts end on T3 = 2026-11-10, so T3 got no prices and was empty.

**Fix:** for T3 only, use the latest close on or before T, within 7 days. T1 and T2 are unchanged.

## QR1-AM-2: revenue concept-break guard

Conagra passed at T1 on a 58% "normal" owner-cash margin. Its 2012–2016 `Revenues` tag is about $1.6B, apparently a partial line. VM-1's year-by-year concept merge used it alongside the later full revenue tag, about $7.8B–9.5B.

**Fix:** the history stops at the first year where the revenue concept changes **and** the value jumps more than 2× either way. Margins, CAGR and the revenue peak use the guarded history.

**Defect D25.** The same weakness exists in VM-1's `vm.series`, which UW-B type views use. VM-1 is unchanged here, to keep its recorded results reproducible; whether to fix it there is the owner's decision.

**Disclosure.** META's T2 pass was seen before these fixes. The rerun shows whether it holds.
