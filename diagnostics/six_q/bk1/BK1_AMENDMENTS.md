# BK-1 amendments

## BK1-AM-1: close the gap after 2026-09-30 for the three survivors (made after BK-1 results were seen)

**Why.** The quarterly data sets end at filings dated 2026-09-30. The candidates page names three companies that make money in both stress tests:
- **ADBE:** 7 Forms 4 filed since then.
- **GDDY:** 4 Forms 4.
- **ACM:** none.

**Change.** Each of those 11 Forms 4 is fetched as its raw XML. That is the primary document named in the submissions file on disk, with the `xslF345X06/` style-sheet folder removed from the path.

Each document is parsed the same way the data sets are read:
- only non-derivative transactions with code P or S;
- shares × price, with the date, the reporting owner and the owner's relationship and title;
- the same grouping rules.

**Requests.** 11, under DD-1's SEC cap of 520; 501 were used. The XML is parsed with `xml.etree.ElementTree` and never executed.

**Disclosure.** This was made after the BK-1 results were seen. It adds coverage for the survivors only and changes nothing for the other companies. The rest of the gap stays counted, not read: 1–12 Forms 4 per company.
