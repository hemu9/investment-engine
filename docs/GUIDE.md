# Beginner's guide

A plain-language tour of the Investment Engine for people with no finance background. It covers the problem the engine solves, what the example program shows, how the pieces fit together, and where to start in the code.

Any finance word you don't know is in the [glossary](GLOSSARY.md). This guide explains; it does not change any rule. The authoritative description is [`ENGINE_SPEC.md`](ENGINE_SPEC.md), and the authoritative status record is [`IMPLEMENTATION_PLAN.md` §10](IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24).

> **Not investment advice.** The engine is a research tool. It does not recommend investments and cannot trade.

## Contents

1. [The problem, in one story](#the-problem-in-one-story)
2. [What the engine does about it](#what-the-engine-does-about-it)
3. [Walk-through of the example](#walk-through-of-the-example)
4. [How the pieces fit together](#how-the-pieces-fit-together)
5. [What stays with a person](#what-stays-with-a-person)
6. [Using it in your own code](#using-it-in-your-own-code)
7. [Common questions](#common-questions)

## The problem, in one story

Imagine you want to know whether a simple rule would have been a good way to pick companies over the last five years, for example "look closely at a company whenever its sales jump more than 10% in a quarter".

You collect the companies' sales figures, run the rule over the past, and it looks brilliant. But several things may have quietly gone wrong:

- **Some figures were corrected later.** A company reported sales of 100 in August and corrected them to 95 the following February. Your data only has the 95, so your test "knew" the corrected figure months before anyone could have. That is *look-ahead bias*.
- **Some companies are missing.** Companies that went bankrupt dropped out of your data, so the past looks better than it was. That is *survivorship bias*.
- **Nobody can check your numbers.** Six months later, you can't say which report a figure came from, or when it was published.
- **Guesses crept in.** An AI summary said "demand appears to be accelerating", and somewhere along the way that became a fact in your spreadsheet.
- **Gaps were filled in.** A company with no data was quietly treated as "no change", which is a guess, not a finding.

Each of these makes research look more reliable than it is. The engine is built to make them hard to do by accident.

## What the engine does about it

| Problem | What the engine does |
|---|---|
| Later corrections leak into the past | Every record has the date it became public. You ask questions *as of* a date and get only what was public by then. Corrections are added as new records; the original is kept. |
| Companies go missing | It can store which companies were under consideration on each date (a *universe snapshot*). |
| Numbers can't be checked | Every fact points to the document it came from, and can point to the exact passage, with a fingerprint (a *content hash*) of that text. |
| Guesses become facts | Facts, calculations, AI interpretations and human decisions are four separate kinds of record. An AI interpretation can never be stored as a fact. |
| Gaps get filled in | Missing or contradictory data produces an explicit answer such as `INSUFFICIENT_EVIDENCE` or `CONFLICTING_EVIDENCE`, never a made-up value. |
| AI output is trusted too easily | AI output has to pass strict format checks and source checks before anything relies on it. Passing them shows the output is well-formed, not that it is right. |
| Hindsight about decisions | Decisions, the reasons for them, and the alternatives not chosen are all recorded at the time, so they can be judged fairly later. |

## Walk-through of the example

Run the example from the repository root:

```bash
PYTHONPATH=src python3 examples/point_in_time_replay.py
```

Its output has five sections. Everything in it is made up. Here is what each section shows.

### 1. Point-in-time visibility and an append-only restatement

```text
  RESEARCH_AS_OF(2026-07-31) Q2                -> nothing visible
  RESEARCH_AS_OF(2026-12-01) Q2                -> [('ACME-REV-Q2-orig', 100.0)]
  RESEARCH_AS_OF(2027-03-01) Q2                -> [('ACME-REV-Q2-restated', 95.0)]
  original row still stored and unchanged: 100.0
```

ACME reported second-quarter (Q2) sales of 100 on 1 August 2026, then corrected them to 95 on 1 February 2027.

- Asked about 31 July 2026, the engine shows nothing, because the report was not out yet.
- Asked about 1 December 2026, it shows 100: that was the figure everyone had at the time.
- Asked about 1 March 2027, it shows the corrected 95.
- The original 100 is still stored, unchanged.

### 2. Backfill: two kinds of "as of"

```text
  RESEARCH_AS_OF(2026-09-01)                   -> [('BETA-REV-Q2', 40.0)]
  OPERATIONAL_REPLAY_AS_OF(2026-09-01)         -> nothing visible
  OPERATIONAL_REPLAY_AS_OF(2027-07-01)         -> [('BETA-REV-Q2', 40.0)]
```

BETA's report was public on 1 August 2026, but this system only loaded it in June 2027.

- `RESEARCH_AS_OF` asks what the world could have known. On 1 September 2026, the 40 was public.
- `OPERATIONAL_REPLAY_AS_OF` asks what this system itself had recorded. On 1 September 2026, it had nothing.

Both answers are correct; they answer different questions. Use the first to study the past fairly, and the second to replay what the engine actually did at the time.

### 3. Where a number came from

```text
  ACME-REV-Q2-orig: FACT 100.0 -> document ACME-Q2-v1 (public 2026-08-01 16:00Z) -> chunk 'page 1, line 1'
  chunk text 'revenue: $100 million'; sha256 ec97335401aceb6a...; matches the fact's anchor: True
```

The 100 is a `FACT`. It points to the document it came from, the time that document became public, the exact line, and a fingerprint of that line. If anyone edited the source text, the fingerprint would no longer match.

### 4. Records that are refused

The example tries to store four bad records:

- a fact citing a document that does not exist;
- a fact claiming to be public before its own source document was;
- a date with no time zone, which makes "before" and "after" ambiguous;
- an AI interpretation (`INFERENCE`) stored as if it were a reported number.

Each one raises an error, and nothing is stored (`records stored by the refused attempts: []`).

### 5. Noticing a change, without guessing

```text
  ACME-SYNTH    as_of 2026-12-01: status=PENDING comparability=COMPARABLE materiality=NEEDS_RESEARCH current=100.0 prior=90.0 change=+11.11%
  ACME-SYNTH    as_of 2027-03-01: status=PENDING comparability=COMPARABLE materiality=NEEDS_RESEARCH current=95.0 prior=90.0 change=+5.56%
  NO-DATA-SYNTH as_of 2026-12-01: status=PENDING comparability=INSUFFICIENT_EVIDENCE materiality=INSUFFICIENT_EVIDENCE current=None prior=None change=None
  GAMMA-SYNTH   as_of 2026-12-01: status=PENDING comparability=CONFLICTING_EVIDENCE materiality=CONFLICTING_EVIDENCE current=None prior=None change=None
```

The engine's change discovery compares each company's latest quarter with the one before.

- **ACME, December 2026:** sales went from 90 to 100, up 11.11%. Both quarters are measured the same way (`COMPARABLE`). Whether an 11% rise *matters* is a judgment, and no rule for it has been supplied, so the engine says `NEEDS_RESEARCH` instead of deciding.
- **ACME, March 2027:** the same comparison after the correction, now 90 to 95, up 5.56%. The answer changed because what was known changed.
- **NO-DATA:** there are no figures, so the answer is `INSUFFICIENT_EVIDENCE`, not zero.
- **GAMMA:** two documents give different Q2 figures (10 and 12). The engine reports `CONFLICTING_EVIDENCE` and picks neither.

`status=PENDING` means "not assessed yet". It is not a rejection.

## How the pieces fit together

The engine is organised as a pipeline. Information comes in at the top; a person makes the decision near the bottom; the results are reviewed afterwards.

```mermaid
flowchart TD
    PIT["1. Dated storage<br/>documents, numbers, where each came from"]
    A["2a. What changed?<br/>a real change at the company"]
    B["2b. What does the price assume?<br/>working backwards from the share price"]
    R["3. Research<br/>evidence, causes, similar past cases,<br/>arguments against, scenarios, forecasts"]
    VA["4. Reality checks<br/>can it survive? does outside evidence back it?<br/>is the possible gain worth the risk?"]
    T["5. The idea, written down (thesis)"]
    W["6a. Does new information change the idea?"]
    P["6b. What do my holdings have in common?"]
    H(["7. A person decides"])
    L["8. Decision diary, with the choices not made"]
    O["9. Looking back: did the process help?"]

    PIT --> A & B
    A & B --> R --> VA --> T
    T --> W & P
    W & P --> H --> L --> O
```

What each step is, where it lives, and whether it exists yet. **Built** means implemented and tested; **shadow-only** means it runs but its output is only recorded and checked; **not built** means planned at most, and not approved for building.

| Step | In plain words | Package | Status |
|---|---|---|---|
| 1. Dated storage | Documents and numbers, with when they became public and where they came from | `point_in_time/` | Built |
| 2a. What changed? | Spot a real change against a fair earlier figure; never decide on its own that it matters | `change_discovery/` | Built |
| 2a. Price reaction | Measure how much the share price already moved on the news | `repricing/` | Built |
| 2b. What the price assumes | Work backwards from today's price to the future it implies (a *reverse DCF*) | `expectations/` | Built |
| 3. Research | Rules and checks for AI-written analysis; you supply the AI model call | `research/` | Built (no AI model included) |
| 3. Similar past cases | Choose a comparison group *before* seeing results, and compare this case with it | `reference_class/`, `inside_outside_view/` | Built |
| 3. Scenarios and forecasts | Good, middle and bad outcomes; written-down, checkable predictions | `underwriting/`, `forecasts/` | Built |
| 3. Timing | Whether it is worth researching now, and spot checks of rejected ideas | `research_timing/` | Partly built |
| 4. Reality checks | Survival check, outside-evidence check, and the validated-asymmetry classification | `research/`, `forecasts/` | Built |
| 5. The thesis | The idea in writing, versioned so old versions are kept | `thesis/` | Built |
| 6a. Thesis watch | Flag when new information is relevant to an open thesis | `thesis_watch/` | Built |
| 6b. Portfolio | What is held | `portfolio/` | Snapshots built; the analysis of shared risks is not built |
| 7–8. Decisions | The person's decision, the reason, and the alternatives not chosen | `decision/`, `counterfactuals/` | Built |
| 9. Looking back | Outcomes, postmortems, and tests of whether the process works | `outcomes/`, `evaluation/` | Built (evaluation: the foundation) |
| All of the above, daily | One function that runs the stages in order | `orchestration/` | Shadow-only |

Three more packages sit alongside: `open_world_discovery/` captures leads about kinds of change that no tracked number covers, `methodology/` records which version of the rules produced each result, and `external_components/` vets outside libraries before any may be used (none has been admitted).

## What stays with a person

The engine is decision *support*. By design, these stay with a person:

- **Deciding whether a change matters.** The engine calculates the change; a materiality rule, if there is one, is supplied by the user.
- **Every investment decision**, recorded with its reason.
- **Judging outcomes.** Whether a result was good is a human judgment, not just whether the price went up.
- **Changing the rules.** New or changed methodology needs the owner's approval, recorded in a Method Change RFC.

And the engine never trades. No part of it can place an order.

## Using it in your own code

1. **Run the two examples.** The README's [quickstart](../README.md#use-it-in-your-own-code) is the smallest program to copy from, and [`examples/point_in_time_replay.py`](../examples/point_in_time_replay.py) shows every guarantee above in about 180 lines.
2. **Start with `point_in_time/`.** Almost everything else reads from it. The key classes are `SourceDocument` (a document), `SourceChunk` (a passage within it), `MetricObservation` (a number) and the repositories that store them, each with `research_as_of` and `operational_replay_as_of` queries.
3. **Then try `change_discovery/`.** Section 5 of the example shows how to set up a `ChangeDiscoveryEngine`. To get `MATERIAL` or `NOT_MATERIAL` answers, you supply your own materiality rule; the engine has none built in.
4. **Plug in an AI model only if you need one.** The research roles in `research/` take a function you write that calls your model. The engine checks what comes back.
5. **Live data is optional.** `point_in_time/market_data.py` can fetch company figures from the SEC and daily prices from Yahoo Finance. Read the README's [Live data](../README.md#live-data) section first: the SEC requires you to identify yourself, and Yahoo's endpoint is unofficial.

Storage is in memory today (plus a simple file store for source documents), so data lasts only while your program runs.

## Common questions

**Can it tell me what to buy?**
No. It helps you research and keeps that research honest. Even its most positive classification, `VALIDATED_ASYMMETRY`, is a reason to look closer, not an instruction to buy.

**Do I need an AI model or an API key?**
No. Storage, change discovery, repricing, reverse expectations and the record-keeping all work without one. Only the research roles use a model, and you supply it.

**Does it send my data anywhere?**
Not unless you call the live-data fetchers, which contact the SEC or Yahoo Finance. The tests and examples never use the network.

**Why are some tests skipped when I run them?**
They need a collection of third-party documents that cannot be published. They are skipped visibly, with the reason printed, and a skipped test does not count as a pass. See the README's [Running the tests](../README.md#running-the-tests).

**Why are there so many documents in `docs/`?**
Every design, decision and study is kept as a dated record, so that each rule in the engine can be traced to when and why it was adopted. You don't need to read them to use the engine. The [documentation index](README.md) groups them by kind.

**What do the codes like `QD-5` or `AC-14` mean?**
They are the IDs of individual decisions in those records. The [documentation index](README.md#glossary-of-decision-ids) explains where each series is defined.
