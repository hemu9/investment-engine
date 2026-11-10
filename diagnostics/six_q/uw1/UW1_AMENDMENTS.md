# UW-1 amendments (post-freeze; text extraction only, no number affected)

**UW1-AM-1.** The section finder now also accepts headings written "ITEM 1 - BUSINESS", "Item 1: Business" and "Item 1 | Business". The first run found no Item 1 for INTU and HUBB.

**UW1-AM-2.** The description now skips leading boilerplate sentences before taking up to about 450 characters of the company's own description:
- definitions of "we" ("References to…");
- glossary notes;
- incorporation history;
- fiscal-year conventions.

The first run returned such sentences for ADSK, EME, IBM and QCOM.

**UW1-AM-2, refined** after a second look at the extracted text. Boilerplate now also covers "…was incorporated in…" or "…was founded in…" further into a sentence, "a Delaware/California/New York corporation…", "herein referred to as", fiscal-year conventions, and stray heading fragments. The refinement was prompted by IBM, QCOM, POWL, HUBB and STRL.

**Data seen when made:** the first run's extracted text and scenario figures for all 20 companies. Neither amendment changes any number, verdict or scenario.
