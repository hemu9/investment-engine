# Investment Engine

**A Python library for researching public companies without fooling yourself.**

When people research a company, three things quietly go wrong:

1. **Hindsight leaks in.** You judge a 2024 decision using numbers that only came out in 2025.
2. **Numbers lose their source.** A figure gets copied around until nobody can say which document it came from.
3. **Guesses turn into facts.** "Sales may be speeding up" becomes "sales are speeding up" a few steps later.

This engine is built so those mistakes are hard to make. Every number it stores records *where it came from* and *when it became public*. You can ask "what was known on 1 September 2026?" and get only what was public by that day. Facts, calculations, AI-written interpretations and human decisions are stored as four separate kinds of record, and never mixed up. Old records are never overwritten.

The engine does the legwork. A person makes every decision. It cannot place trades.

> **Not investment advice.** This is a research tool. Nothing it produces is a recommendation to buy or sell anything, and no part of it can trade.

**You don't need a finance background to use it.** Finance terms used in this project are explained in plain English in the [glossary](docs/GLOSSARY.md), and the [beginner's guide](docs/GUIDE.md) walks through how the pieces fit together.

## Who it is for

- **Software engineers** who want a worked example of software that keeps a strict record of *what was known when*: the same problem shows up in auditing, compliance, forecasting and machine-learning evaluation.
- **People doing their own investment research** in Python who want their notes and numbers to stay honest and checkable.
- **Researchers** who need to test an idea on past data without accidentally using information from the future.

It is a Python library. There is no app, website, command-line tool or hosted service.

## Try it in one minute

You need Python 3.10 or later and nothing else: no install, internet connection, API key or account.

```bash
git clone https://github.com/hemu9/investment-engine.git
cd investment-engine
PYTHONPATH=src python3 examples/point_in_time_replay.py
```

Every company and number in the example is made up. Here is part of what it prints ([full output](examples/point_in_time_replay.out)):

<!-- example-output: tests/examples/test_point_in_time_replay.py checks that these lines appear, in order, in the full output -->
```text
2. Backfill: the two point-in-time modes give different, both-correct answers
  RESEARCH_AS_OF(2026-09-01)                   -> [('BETA-REV-Q2', 40.0)]
  OPERATIONAL_REPLAY_AS_OF(2026-09-01)         -> nothing visible
  OPERATIONAL_REPLAY_AS_OF(2027-07-01)         -> [('BETA-REV-Q2', 40.0)]
...
5. Change Discovery with no materiality rule, and explicit non-answers
  ACME-SYNTH    as_of 2026-12-01: status=PENDING comparability=COMPARABLE materiality=NEEDS_RESEARCH current=100.0 prior=90.0 change=+11.11%
  NO-DATA-SYNTH as_of 2026-12-01: status=PENDING comparability=INSUFFICIENT_EVIDENCE materiality=INSUFFICIENT_EVIDENCE current=None prior=None change=None
  GAMMA-SYNTH   as_of 2026-12-01: status=PENDING comparability=CONFLICTING_EVIDENCE materiality=CONFLICTING_EVIDENCE current=None prior=None change=None
```

**What this means, in plain words:**

- **Section 2.** A made-up company, BETA, published its sales figure (40) on 1 August 2026, but this system only got around to recording it in June 2027. So there are two honest answers to "what was known on 1 September 2026?":
  - *What was public by then?* (`RESEARCH_AS_OF`): yes, the 40 was public.
  - *What had this system itself recorded by then?* (`OPERATIONAL_REPLAY_AS_OF`): nothing yet.

  The engine keeps both questions separate, so you always know which one you are asking.
- **Section 5.** The engine compares each company's latest sales with the previous quarter's.
  - ACME's sales rose from 90 to 100 (+11.11%). The engine calculates that, but does not decide on its own whether the rise *matters*: it marks it `NEEDS_RESEARCH`, meaning a person should look.
  - There is no data for NO-DATA, so the answer is `INSUFFICIENT_EVIDENCE`, not a made-up number.
  - GAMMA has two documents that disagree, so the answer is `CONFLICTING_EVIDENCE`, and the engine does not quietly pick one.

The [beginner's guide](docs/GUIDE.md#walk-through-of-the-example) explains all five sections of the output.

## Use it in your own code

This is the smallest useful program: store a document, store a number taken from it, then ask what was known on two different days.

<!-- quickstart: tests/examples/test_readme_quickstart.py runs this code and checks that it prints exactly the output shown below it -->
```python
import datetime as dt

from investment_engine.point_in_time import (
    InMemoryMetricObservationRepository, InMemorySourceChunkRepository, InMemorySourceDocumentRepository,
    MetricObservation, MetricValueCategory, RawDocumentContent, SourceDocument, TemporalIntegrityError,
)


def utc(year, month, day):
    return dt.datetime(year, month, day, tzinfo=dt.timezone.utc)


documents = InMemorySourceDocumentRepository()
facts = InMemoryMetricObservationRepository(documents, InMemorySourceChunkRepository(documents))

# 1. Store the document the number came from. It became public on 1 August 2026.
text = RawDocumentContent("Example Co. Q2 report. Revenue: $100 million")
report = SourceDocument("EXCO-Q2-v1", "EXCO-Q2", "EARNINGS_RELEASE", "synthetic://exco/q2", text, text.content_hash(),
                        publicly_available_at=utc(2026, 8, 1), ingested_at=utc(2026, 8, 1), recorded_at=utc(2026, 8, 1))
documents.add(report)

# 2. Store the number as a FACT that points back to that document.
facts.add(MetricObservation("EXCO-REV-Q2", "REVENUE", "EXAMPLE-CO", MetricValueCategory.FACT, 100.0,
                            effective_at=utc(2026, 6, 30), publicly_available_at=report.publicly_available_at,
                            ingested_at=report.recorded_at, recorded_at=report.recorded_at,
                            source_id=report.document_version_id))

# 3. Ask what was public on two different days.
for day in (utc(2026, 7, 15), utc(2026, 9, 1)):
    known = [(f.observation_id, f.reported_value, f.source_id) for f in facts.research_as_of("REVENUE", "EXAMPLE-CO", day)]
    print(f"{day:%Y-%m-%d}: {known or 'nothing known yet'}")

# 4. A number claiming to be public before its own source document is refused, and nothing is stored.
try:
    facts.add(MetricObservation("EXCO-REV-BAD", "REVENUE", "EXAMPLE-CO", MetricValueCategory.FACT, 120.0,
                                effective_at=utc(2026, 6, 30), publicly_available_at=utc(2026, 7, 1),
                                ingested_at=utc(2026, 8, 2), recorded_at=utc(2026, 8, 2), source_id="EXCO-Q2-v1"))
except TemporalIntegrityError as error:
    print("refused:", type(error).__name__)
print("stored:", facts.get("EXCO-REV-BAD"))
```

It prints:

```text
2026-07-15: nothing known yet
2026-09-01: [('EXCO-REV-Q2', 100.0, 'EXCO-Q2-v1')]
refused: TemporalIntegrityError
stored: None
```

On 15 July the report was not public yet, so nothing is known. By 1 September it is, and the answer names the document it came from. The made-up record that claimed to be public before its own source is rejected outright.

## The six ideas behind it

You can use the engine without knowing any finance. These six ideas are enough.

1. **Everything is "as of" a date.** Every record says when it became public and when this system recorded it. Questions are always asked as of a date, so information from later can't leak into an earlier answer. Finance calls that leak *look-ahead bias*.
2. **There are two kinds of "as of", and they are kept apart.** `RESEARCH_AS_OF(T)` asks what the world could have known at time T. `OPERATIONAL_REPLAY_AS_OF(T)` asks what this system had actually recorded by T. They give different answers when data is added late, and both are correct. See [`docs/data_model.md` §2.1](docs/data_model.md).
3. **Four kinds of record, never mixed.**

   | Kind | Example | Rule |
   |---|---|---|
   | `FACT` | "The quarterly report says revenue was $100M" | Means "the source says so", not "this is definitely true". Always points to its source document. |
   | `DERIVED` | "Revenue rose 11% on last quarter" | A plain calculation from facts. Reproducible. No AI involved. |
   | `INFERENCE` | "The rise may mean demand is growing" | Written by an AI model. Always labelled as such, never upgraded to a fact. |
   | `JUDGMENT` | "I decided to keep watching this company" | Made by a person, with their stated reason. Never generated automatically. |

4. **"I don't know" is an allowed answer.** When data is missing, incomplete or contradictory, the engine says so (`UNKNOWN`, `INSUFFICIENT_EVIDENCE`, `CONFLICTING_EVIDENCE` and similar) instead of filling the gap with a guess.
5. **Nothing is overwritten.** When a company corrects a number it published earlier (a *restatement*), the engine adds a new record and keeps the old one. You can always see what was believed at the time.
6. **Ordinary code first, AI only where it helps, and a person decides.** Calculations, filtering and checks are plain, testable code. An AI model is used only for reading and interpreting text, and its output has to pass strict format and source checks before anything trusts it. A person makes every investment decision.

## What it can do today

Status labels: **Built** means implemented and tested. **Shadow-only** means it runs, but its output is only recorded and checked, and is not used for anything else. **Not built** means planned at most, and not approved for building.

| What | In plain words | Status |
|---|---|---|
| Point-in-time storage | Store documents and numbers with their dates and sources; ask what was known on any date | Built |
| Change discovery | Spot that a company's numbers changed compared with a fair earlier baseline, without deciding on its own whether that matters | Built |
| Repricing check | Measure how much the share price has already moved in response to an event, before spending time on research | Built |
| Reverse expectations | Work backwards from today's share price to the future growth it seems to assume (a *reverse DCF*; see the [glossary](docs/GLOSSARY.md#reverse-dcf)) | Built |
| AI research roles | Rules and checks for AI-written analysis. You supply the AI model call; the engine validates what comes back | Built (no AI model included) |
| Thesis, forecast and decision records | Write down what you believe and why, what you predict, and what you decided, so you can check yourself later | Built |
| Thesis watch | When something new happens, check whether it is relevant to an idea you already wrote down | Built |
| Counterfactual ledger | For each decision, record the choices you did not make (for example, holding instead of selling half), so you can later compare | Built |
| Daily run | One function that runs the stages above in order each day | Shadow-only |
| Portfolio risk analysis, regime warnings, specialist routing | Analysis across all your holdings at once, and more | Not built |

The authoritative and more detailed record is [`docs/IMPLEMENTATION_PLAN.md` §10](docs/IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24); [Status](#status) below summarizes it.

## What it does not do

- **It does not tell you what to buy.** It helps you research and keeps your research honest. A high score is a reason to look closer, never a reason to buy.
- **It does not trade.** No part of it can place an order.
- **It does not save anything to disk yet** (apart from source documents, which can go in a simple file). Everything else lives in memory while your program runs.
- **It does not include an AI model.** The research roles expect you to plug in your own model call, and they check what it returns.
- **It cannot stop an AI model from knowing the future.** The engine's date controls cover the data it stores. A model trained after the date you are studying may already know what happened next.
- **The daily run is not a perfect replay of the past.** Even when asked to replay what the system had recorded, its change-discovery stage reads facts by public date (`RESEARCH_AS_OF`). See [Core principles](#core-principles).
- **It is early software.** One maintainer, version 0.x, and no stable API yet.

## Where to go next

| If you want to | Read |
|---|---|
| Understand the whole thing without finance jargon | [Beginner's guide](docs/GUIDE.md) |
| Look up a term ("10-Q", "materiality", "priced in", "survival gate"…) | [Glossary](docs/GLOSSARY.md) |
| See everything the engine guarantees, in running code | [`examples/point_in_time_replay.py`](examples/point_in_time_replay.py) |
| Run the tests | [Running the tests](#running-the-tests) |
| Contribute | [`CONTRIBUTING.md`](CONTRIBUTING.md) |
| Read the full design | [`docs/ENGINE_SPEC.md`](docs/ENGINE_SPEC.md) and the [documentation index](docs/README.md) |

---

# Reference

The rest of this page is detail for contributors and for anyone checking the design.

## The question it is built to answer

The specification ([`docs/ENGINE_SPEC.md` §0](docs/ENGINE_SPEC.md#0-mission)) states the engine's purpose as a list of questions. In plain words, for any company it should help a person work out:

- **What is really changing** at the company, and is the change big enough to matter?
- **Is the share price wrong?** What does today's price already assume about the future ("how much is priced in"), and why might other investors be mistaken?
- **What would have to happen** for the idea to turn out right, or wrong?
- **Does independent evidence back it up?** Is there outside evidence, such as a customer contract or a partner's commitment, that supports the story?
- **Who has their own money on the line?** Have the people involved (such as company insiders or a strategic investor) committed money or obligations of their own, in a meaningful amount? The specification calls this "skin in the game".
- **What should we find out next**, and how should new evidence change a decision already made?

The aim is not a clever model. It is a research process that builds up over time and can be checked: dated data, written-down forecasts, recorded decisions, and an honest look back at whether the process actually helped.

## What it is, and what it is not

| It is | It is not |
|---|---|
| A system for spotting real changes at companies, and prices that may be wrong | A trading bot |
| A way to work out what a share price already assumes | A group of AI agents voting on stocks |
| A place to write down reasoning and forecasts, and check them later | A stock-picking chatbot, or a scanner for falling prices |
| A diary of decisions, and of the alternatives that were not chosen | A thin AI layer over financial data feeds |
| A way to test whether the process actually works | A backtest tuned to find yesterday's winners |

## Core principles

**Point-in-time correctness.** Every component must answer: *what could an investor actually have known at this timestamp?* Important records carry `effective_at`, `source_published_at`, `publicly_available_at` (or an availability envelope), `ingested_at`, `recorded_at`, and two supersession fields. Using information from after the timestamp ("look-ahead leakage") is treated as a critical defect.

There are two point-in-time query modes, and they are never conflated ([`docs/data_model.md` §2.1](docs/data_model.md)):

- `RESEARCH_AS_OF(T)`: what was *publicly available* at T. Used for historical research and evaluation.
- `OPERATIONAL_REPLAY_AS_OF(T)`: what *this system had recorded* at T. Used to replay the engine's own past state.

When the time something became public is uncertain, the engine uses the latest plausible time, never a guessed exact time.

Each point-in-time-sensitive feature states which of the two it implements. One consequence is worth knowing. In a daily run (`run_daily_engine`), the change-discovery stage reads facts with `RESEARCH_AS_OF`, even when the run's mode is `OPERATIONAL_REPLAY`, so it still uses a fact that was public by T but recorded later. An `OPERATIONAL_REPLAY` run is therefore not a faithful reconstruction of what the system had recorded by T. The per-stage semantics are documented in [`orchestration/daily_engine.py`](src/investment_engine/orchestration/daily_engine.py) and pinned by a test. Changing them is a methodology decision that needs a Method Change RFC.

**Four categories of record, kept separate.**

```text
DATA → DETERMINISTIC TRANSFORMS → EVIDENCE → MODEL INFERENCE → HUMAN JUDGMENT → FUTURE OUTCOME
```

| Category | Example | Rule |
|---|---|---|
| `FACT` | "The 10-Q states funded backlog = $420M" | Source-reported, not world-true. Carries provenance down to the exact source chunk. |
| `DERIVED` | "Funded backlog rose 46.3% YoY" | Deterministic and reproducible from its inputs. No LLM involved. |
| `INFERENCE` | "The increase may imply accelerating demand" | Model output. Carries model, prompt version and input hash. Never promoted to `FACT`. |
| `JUDGMENT` | A human decision or label | Carries the human's stated reason. Never auto-generated. |

(A *10-Q* is a company's quarterly report to the U.S. regulator. *Funded backlog* is work customers have ordered and paid for but the company has not yet delivered. *YoY* means compared with the same quarter a year earlier. See the [glossary](docs/GLOSSARY.md).)

**`UNKNOWN` is a legitimate answer.** The specification requires states such as `UNKNOWN`, `INSUFFICIENT_EVIDENCE`, `NOT_COMPARABLE`, `CONFLICTING_EVIDENCE`, `DATA_UNHEALTHY`, `UNDERIDENTIFIED`, and `NOT_EVALUABLE`, so that the engine never invents a value just to complete a workflow.

**Disagreement is information.** Disagreement between human and model, model and calculation, or two data providers is preserved as an inspectable object, not resolved silently. Evidence that shares a common origin is not independent corroboration.

**History is append-only.** Corrections and restatements create new records; they never overwrite what was known before.

**Deterministic first.** Calculations, filtering, ranking mechanics, validation and state transitions are ordinary code. LLMs are used only where semantic interpretation adds value, as single schema-validated function calls inside a deterministic pipeline, not as autonomous agents. LLM output must pass schema validation *and* a provenance check before it can affect trusted state; passing schema validation establishes structure, not accuracy.

**Complexity must justify itself.** Every sophisticated component should beat a simpler baseline, or the simpler one wins.

## Architecture

Four investment workflows share one point-in-time data platform and one research spine ([`ENGINE_SPEC.md` §4](docs/ENGINE_SPEC.md#4-top-level-workflows)):

| Workflow | Question | In plain words |
|---|---|---|
| **A. Change Discovery** | What changed? (Price is deliberately *not* the trigger.) | Notice when something real changes at a company, rather than reacting to share-price moves |
| **B. Expectations Mispricing** | Is the current price embedding an implausible future state? | Check whether today's price assumes a future that looks unrealistic |
| **C. Thesis & Valuation Watch** | Has new information invalidated, strengthened or materially changed our underwriting? | Keep checking whether new information breaks, supports or changes an idea already written down |
| **D. Portfolio Shared-Assumption Risk** | What hidden portfolio bet are we actually making? | Find the bets several holdings secretly have in common (not built yet) |

A simplified view of the target pipeline (the full map is in [`docs/target_architecture.md` §1](docs/target_architecture.md)). The [beginner's guide](docs/GUIDE.md#how-the-pieces-fit-together) explains each box in plain words.

```mermaid
flowchart TD
    PIT["Point-in-time data platform<br/>universe snapshots · source documents · provenance · data health"]
    A["A. Change Discovery<br/>delta → comparability → materiality → repricing"]
    B["B. Expectations Mispricing<br/>reverse-implied expectations"]
    R["Research & underwriting spine<br/>evidence · causal analysis · reference classes ·<br/>adversarial review · scenarios · forecasts"]
    VA["Validated-asymmetry layer<br/>survival / reality gate → external validation → payoff"]
    T["Thesis object"]
    W["C. Thesis Watch"]
    P["D. Portfolio risk"]
    H(["Human decision"])
    L["Decision journal · counterfactual ledger"]
    O["Outcome evaluation · postmortem · learning"]

    PIT --> A & B
    A & B --> R --> VA --> T
    T --> W & P
    W & P --> H --> L --> O
```

### Influence states

Analytical output can affect production behavior only through three states ([`ENGINE_SPEC.md` §82.5](docs/ENGINE_SPEC.md#825-influence-vocabulary)). There is no fourth, autonomous-action state.

These states are a **documented governance status, not something represented in code.** §82.5 adopts them "as methodology only" and adds no field, class or schema. No record carries an influence state and no code checks one. Where this README or the implementation plan calls an output `SHADOW_ONLY`, that is a recorded governance decision about how the output may be used, not a mechanism that enforces it.

| State | Meaning |
|---|---|
| `SHADOW_ONLY` | Recorded and evaluated; cannot alter production outputs. |
| `INFORMATIONAL_ONLY` | May be shown to the human as context; changes no canonical value. |
| `DECISION_SUPPORT_ELIGIBLE` | May be consumed by approved decision-support components. Still not evidence, and still cannot trade. |

Promotion between states requires a governance approval; a component may never promote its own output.

### Validated asymmetry

*Asymmetry* means an idea where the possible gain looks much larger than the possible loss. *Validated* means outside evidence supports it. A high score is a reason to investigate, not a reason to invest. The validated-asymmetry methodology ([`ENGINE_SPEC.md` §35.1–35.3](docs/ENGINE_SPEC.md#351-survival--reality-gate)) requires that:

- prestigious names, passive ownership or generic institutional ownership are not strong validation by themselves;
- the underlying relationship or commitment evidence is stored with its point-in-time status;
- correlated validators are de-duplicated;
- high theoretical upside cannot bypass the survival / reality gate;
- strong validation does not imply a good investment if it is already priced in;
- `EMERGING_VALIDATION` stays researchable rather than being discarded.

`VALIDATED_ASYMMETRY` is never a trade instruction, a discovery target or a ranking by itself ([§82.6](docs/ENGINE_SPEC.md#826-validated_asymmetry-anti-goodhart-extension)). The [glossary](docs/GLOSSARY.md#validated-asymmetry) explains each of these rules in plain words.

## Repository layout

```text
src/investment_engine/   the engine: one Python package, standard library only
tests/                   unittest suite, mirroring the package layout
examples/                runnable examples on synthetic data, with their expected output
docs/                    specification, implementation plan, designs, checkpoints, RFCs, decision records
diagnostics/             read-only diagnostic scripts and their outputs, cited by decision records
tools/                   test runner, CI helpers and local safety checks (the pre-commit privacy guard; install it with tools/install_hooks.sh)
data/                    local only, git-ignored (third-party source text; see "Running the tests")
```

### Packages

| Package | Spec | In plain words | What it does |
|---|---|---|---|
| `point_in_time/` | §3.1, §8–9, §15 | Dated storage | Stable identities, dated universe snapshots, source documents with evidence anchors, the two point-in-time query modes, metric observations, data health, and producers for SEC XBRL facts and daily price bars. |
| `external_components/` | §10–14 | Vetting outside code | Adapter, acceptance suite and shadow comparator for evaluating external libraries. No external library has been admitted. |
| `change_discovery/` | §18–21, §63 | What changed? | Deterministic change candidates, comparable-baseline checks, the materiality gate and rejection memory. |
| `repricing/` | §22–23 | Has the price already reacted? | Immediate repricing gate and long-term rerating context. |
| `expectations/` | §24–25 | What does the price assume? | Reverse DCF, identifiability (including `UNDERIDENTIFIED`) and the `ExpectationsGap` object. |
| `research/` | §16, §26–27, §33–35 | Checked AI analysis | The structured `ResearchClaim` contract and the analyst roles: evidence extraction, causal, expectations, adversarial, survival / reality, external validation, alternative hypotheses and synthesis. LLM calls are injected by the caller; outputs are schema-validated. |
| `reference_class/` | §28, §81.8 | How did similar cases go? | Reference-class preregistration and selection integrity. |
| `inside_outside_view/` | §29, §33.7 | This case vs. similar cases | Inside-view vs outside-view comparison. |
| `research_timing/` | §30, §81.12 | Is it worth researching now? | Deadline and window checks, value-of-delay interpretation, rejected-idea audit sampling. |
| `underwriting/` | §36, §81.9 | Good, middle and bad outcomes | Bull / base / bear scenarios, completeness and payoff. |
| `forecasts/` | §35.3, §37–38 | Written-down predictions | Forecast ledger, expectation calendar, validated-asymmetry classifier, expected-event resolution ledger. |
| `thesis/` | §39 | The idea, in writing | Versioned thesis objects and variant perception. |
| `thesis_watch/` | §30–31, §46 | Does new news change the idea? | Thesis Watch trigger gate, attention and research queues, daily brief. |
| `decision/` | §40–41 | What the person decided | Human decision records and structured thesis comparison. |
| `counterfactuals/` | §42 | Ideas passed on | Counterfactual ledger. |
| `portfolio/` | §44 | What is held | Portfolio snapshots (facts only). |
| `outcomes/` | §33.6, §56 | How it turned out | Human-constructed decision outcomes and postmortems. |
| `open_world_discovery/` | — | Finding new leads | State-inception lead capture and its evaluation harness. |
| `evaluation/` | §51–54 | Does the process work? | Historical replay, benchmarks, partitions and corpus preregistration. |
| `methodology/` | §64–65 | Which rules were in force | Methodology-version lineage. |
| `orchestration/` | — | The daily run | Composes the above into a single daily run (`run_daily_engine`). |

Storage today is in-memory, append-only repositories behind interfaces, plus a JSONL backend for source documents that proves the interfaces are swappable. DuckDB + Parquet is the recommended eventual backend and is not yet implemented.

## Getting started

Requires Python 3.10 or later. There are no third-party dependencies.

```bash
git clone https://github.com/hemu9/investment-engine.git
cd investment-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### Running the tests

The suite uses the standard library's `unittest`. From the repository root:

```bash
python tools/run_tests.py
```

This runs the same tests as `python -m unittest discover -s tests -t .` and then prints a summary per test category. Without installing, put `src` on the path instead: `PYTHONPATH=src python3 tools/run_tests.py`.

Every test belongs to one of four categories. They are defined in [`tests/categories.py`](tests/categories.py), and the summary prints the current count for each.

| Category | Runs on a fresh clone? | What it is |
|---|---|---|
| `PUBLIC` | Yes, offline | Most of the suite. |
| `EXPERIMENTAL` | Yes, offline | Integrity checks on the Corpus V2 preregistration records. |
| `RESTRICTED-DATA` | No. Skipped, with the reason printed | Tests that replay the historical corpus in `data/corpus_v1/`. |
| `NETWORK` | — | None today. CI blocks network access, so an accidental network dependency fails. |

`data/corpus_v1/` is git-ignored because it contains third-party copyrighted source text. Only summaries derived from it, such as per-document hashes and metric tables, are committed under `docs/`.

On a fresh clone, the run ends `OK (skipped=N)`, where `N` is the number of `RESTRICTED-DATA` tests. A skipped test did not run, and it is not a pass. If you have the corpus, those tests run as well. To point at a corpus in another location, set `IE_CORPUS_V1_DIR`. To make a missing corpus fail the run instead of being skipped, set `IE_REQUIRE_RESTRICTED_DATA=1`; use this before relying on any restricted-data result.

### Live data

`point_in_time/market_data.py` can fetch SEC XBRL company facts and daily price bars over the network. (*SEC* is the U.S. regulator that publishes company filings; *XBRL* is the machine-readable format the numbers in those filings come in.) Nothing in the test suite or the examples uses the network.

- **SEC.** SEC's fair-access policy requires a User-Agent that identifies you. The module ships with a placeholder (`SEC_USER_AGENT`); replace it with your own contact before making SEC requests.
- **Yahoo Finance.** Daily price bars come from Yahoo Finance's chart endpoint (`query1.finance.yahoo.com`). It is unofficial and undocumented. Yahoo does not offer it as a supported API, and it can change or refuse requests without notice. Yahoo's terms of service govern access to it and use of its data. If you use the fetcher, complying with those terms is your responsibility. Do not commit or redistribute the data it fetches.

The tests include 126 daily closing prices and 2 adjusted closes for five tickers, taken from Yahoo Finance and kept unchanged as a small factual fixture. They are attributed in [`tests/point_in_time/test_market_data.py`](tests/point_in_time/test_market_data.py) and are not covered by this project's license. No further Yahoo data is committed; new price fixtures are synthetic.

## Status

`docs/IMPLEMENTATION_PLAN.md` [§10](docs/IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24) is the authoritative status record. In brief:

- **Shipped:** the point-in-time foundation, change discovery, repricing, reverse expectations, structured research roles, reference classes, research timing (partial), underwriting and forecasts, the thesis object, decision discipline, the counterfactual ledger, portfolio snapshots, Thesis Watch V1, attention and research queue surfacing, outcomes and postmortems, the evaluation foundation, and daily orchestration.
- **Shadow only:** daily orchestration runs `SHADOW_ONLY`. No new output may leave `SHADOW_ONLY` without a separate approval.
- **Methodology:** `methodology_v2.4` is the active version in the specification. `methodology_v2.5` (quality-first capital allocation) was approved with amendments on 2026-10-08; its canonicalization is still a draft PR, and all of its new components are gated behind the S0 financial-data gate, which has not been passed.
- **Recent work:** the implied-vs-underwritten comparison contract ([`ENGINE_SPEC.md` §25.1](docs/ENGINE_SPEC.md#251-implied-versus-underwritten-comparison-current-contract-incorporated-2026-10-24-utc)) has been specified through a series of bounded decision records. These are documentation; they do not enable real comparisons.
- **Not built:** portfolio risk's derived half, the cross-company causal graph, specialist routing, the regime / crash warning monitor, learned attention allocation, and the compressed-core primitives listed in [§82.10](docs/ENGINE_SPEC.md#8210-explicitly-not-authorized-by-this-addendum).

## Documentation

Start here:

| Document | Read it for |
|---|---|
| [`docs/GUIDE.md`](docs/GUIDE.md) | A plain-language tour: the problem, the example step by step, and how the pieces fit together. |
| [`docs/GLOSSARY.md`](docs/GLOSSARY.md) | Every finance and project term, explained in plain English. |
| [`docs/ENGINE_SPEC.md`](docs/ENGINE_SPEC.md) | The specification and source of truth. §0–3 for mission and principles, §4–7 for workflows, §82 for the current architecture. |
| [`docs/IMPLEMENTATION_PLAN.md`](docs/IMPLEMENTATION_PLAN.md) | Current status (§10), open ambiguities (§9), and how each component was authorized. |
| [`docs/target_architecture.md`](docs/target_architecture.md) | Components, boundaries, and the deterministic / LLM / human split. |
| [`docs/data_model.md`](docs/data_model.md) | Record categories, the seven time dimensions, provenance and immutability rules. |
| [`docs/security.md`](docs/security.md) | Prompt injection from external documents, privilege separation, and why nothing can trade. |
| [`docs/open_source_policy.md`](docs/open_source_policy.md) | How external code is evaluated before it may be used. |

[`docs/README.md`](docs/README.md) indexes every document, with a glossary of decision IDs and what each diagnostic needs to reproduce. The rest of `docs/` follows a small set of naming conventions:

| Pattern | What it is |
|---|---|
| `*_DESIGN.md` | Design for a component before it is built. |
| `*_CHECKPOINT.md`, `*_FREEZE.md` | What a build phase delivered, its test results and its open risks. |
| `METHOD_CHANGE_RFC_*.md` | Proposed changes to methodology or architectural invariants, with the owner's decision recorded. |
| `*_DECISION_BRIEF.md`, `*_DECISION_REQUEST.md` | Options laid out for an owner decision. |
| `*_PROTOCOL.md`, `*_PREREGISTRATION_*.md`, `*_REPORT.md` | Preregistered studies and their results. |

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). In short: open an issue before starting anything larger than a small fix. Anything that changes methodology or an architectural invariant follows [Change control](#change-control). Report security problems privately, as described in [`SECURITY.md`](SECURITY.md).

## Change control

The specification is treated as immutable unless the owner asks for it to change. New or changed methodology — materiality rules, scoring, validation weighting, decision taxonomy, evaluation methodology, influence-state promotions, new persisted schemas, package-dependency boundaries, and any rule that changes what a human sees or how it is prioritized — needs an approved Method Change RFC ([§65](docs/ENGINE_SPEC.md#65-method-change-rfc)) or the owner's explicit approval. Implementing something already approved is ordinary development.

A spec section describing a capability, or the implementation plan listing it as future work, does not by itself authorize building it.

## License

[Apache License 2.0](LICENSE); see also [`NOTICE`](NOTICE). The license covers this project's own code and documentation. Third-party material in the repository, such as excerpts of SEC filings and closing prices obtained from Yahoo Finance, is not relicensed. It remains subject to its owners' terms.

## Working with AI coding agents

The repository includes operating rules for AI coding agents. [`CLAUDE.md`](CLAUDE.md) and [`AGENTS.md`](AGENTS.md) contain the same operating rules for Claude Code and Codex: read the specification first, confirm authorization before methodology work, report conflicts between spec, plan and code instead of resolving them, work on feature branches, and never force-push.
