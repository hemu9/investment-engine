# DD-1 amendments

## DD1-AM-1: resume Part A, add AECOM, retire Part B (made before any DD-1 data was fetched)

**Why.** DD-1 was paused by the owner before any data was fetched (`DD1_STATUS.md`). On 2026-11-10 the owner then wrote: "let's do something useful and use up the rest of the credits until the reset. be creative…". The combined candidates page (`cand/`) names three companies that make money in both stress tests: Adobe, GoDaddy and AECOM. Part A ("the real risk") is the next open item for all three.

**Changes:**

1. **Part A resumes for ADBE and GDDY** exactly as frozen in `DD1_PLAN.md`.
2. **AECOM (ACM) is added to Part A** before any ACM 10-Q is fetched. Its three 2026 10-Qs are for the quarters ended 2026-01-02, 2026-04-03 and 2026-07-03, and its FY2025 10-K is already on disk from BS-1. Its keywords, chosen for an engineering firm (author's choice):
   - "backlog", "contracted backlog", "net service revenue", "book-to-burn", "wins";
   - "data center", "data centers";
   - "segment adjusted operating margin", "pricing".
3. **Part B is retired.** BK-1 (`bk1/`) has since covered insider trades for all screened companies, including these three, with the same grouping rules. DD-1 makes no insider-data request.
4. **SEC cap for DD-1: 520.** It was 500, with 492 used. The 9 new requests are the 10-Qs.

Everything else in `DD1_PLAN.md` is unchanged:
- the mechanical keyword-sentence extraction;
- Claude's recorded metrics, each with an exact quote;
- the deterministic provenance check, which drops any record whose quote or number is not found verbatim;
- the comparison with UW-2's S1 rate, with no new pass/fail line;
- no validation state.

The S1 rates are now the close-based ones: ADBE −9.3%, GDDY −10.7%, ACM −5.5% a year.

## DD1-AM-2: extraction fixes (made after the first extraction was seen)

The first extraction is kept unedited as `dd1_extract_v1.json`. It had two mechanical defects:

1. **Decimals split sentences.** The splitter ended a sentence at every "." not followed by a capital letter, so "grew 11.5%" became a fragment starting "5% year-over-year growth". That loses exactly the figures Part A records, such as ARR and growth rates.
   - **Fix:** split only at ".", ";" or "•" followed by whitespace and then a capital letter, an opening quote or a bullet.
2. **Long chunks were dropped.** Chunks over 1,200 characters, usually tables rendered without full stops, were discarded. That is why AECOM's backlog tables gave zero results.
   - **Fix:** for a chunk over 1,200 characters, a 700-character window centred on each keyword occurrence is extracted instead. Overlapping windows are merged.

The keywords, the documents, the recording rule and the provenance check are unchanged. Nothing new was fetched.
