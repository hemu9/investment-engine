"""The Corpus V2 acquisition boundary (-004 F1).

Acquisition only retrieves and preserves. It may fetch:

- SEC filing metadata the frozen eligibility rules need (the submissions
  index, filing index pages, and the 8-K's own Item 2.02 paragraph);
- the exact raw bytes of the permitted body chosen by the frozen rules;
- immutable locators and hashes for all of the above.

It never inspects prices or outcomes, never selects a document by its body
content, never derives a metric and never interprets investment relevance.
Every fetched byte is stored once (content-addressed) with a capture record.
The frozen interpretation code then parses only those stored bytes, so every
`Announcement`, availability bound, representation and body hash can be
re-derived and audited from the captures alone.

- `transport` is the separately identified HTTP component. It moves bytes and
  nothing else, and its manifest hash is recorded on every capture.
- `captures`, `edgar`, `text` and `collector` are frozen processing code."""
