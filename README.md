# Investment Engine

A point-in-time research and decision-support system for U.S.-listed equities.

The engine automates the parts of investing that software is good at: gathering information, normalizing it, detecting change, reconstructing what a price implies, collecting evidence, and preparing a decision. It keeps the investment decision with a human, and it does not place trades.

> **Not investment advice.** This is a research tool. Nothing it produces is a recommendation to buy or sell a security, and no part of it can execute a trade.

## At a glance

**Who it is for.** People who build or audit research software in which look-ahead bias, unsourced numbers and unchecked language-model output are the failures that matter. It is a Python library: there is no command-line tool, user interface or hosted service.

**What works today.** The authoritative record is [`docs/IMPLEMENTATION_PLAN.md` §10](docs/IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24); [Status](#status) below summarizes it. Shipped:

- point-in-time storage with two distinct query semantics, provenance down to a source chunk and its content hash, and append-only history;
- deterministic change discovery, repricing and reverse-DCF expectations;
- research-role contracts that schema-validate and provenance-check language-model output, with the model call supplied by you;
- thesis, forecast, decision and counterfactual ledgers;
- a daily orchestration run, which is `SHADOW_ONLY`.

### Try it (offline, under a minute)

```bash
git clone https://github.com/hemu9/investment-engine.git
cd investment-engine
PYTHONPATH=src python3 examples/point_in_time_replay.py
```

It needs Python 3.10 or later and nothing else: no install, network, API key or private data. All of its data is synthetic. An excerpt of the output ([full output](examples/point_in_time_replay.out)):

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

A fact that was public on 1 August 2026 but recorded by this system only in June 2027 is visible to a research query for September 2026, but not to a replay of what the system itself knew then. Revenue rose 11.11%, yet with no materiality rule configured the engine makes no materiality judgment (`NEEDS_RESEARCH`). Missing or conflicting data gives an explicit non-answer, never a guess.

### Limitations

- **Storage is in memory.** Repositories are append-only interfaces with in-memory implementations, plus a JSONL backend for source documents. Nothing else persists between processes.
- **No language-model adapter is shipped for the research roles.** You inject the model call, and its output is validated. The only third-party import in the package is `anthropic`, loaded lazily by the Corpus V2 live-extraction provider. That is a restricted evaluation workflow whose collection has not begun. Nothing else needs it, so it is not a declared dependency.
- **Point-in-time controls cover the data the engine stores, not what a language model already knows.** A model trained after T can bring post-T knowledge into an analysis of T.
- **Daily orchestration is shadow-only, and in an `OPERATIONAL_REPLAY` run its change-discovery stage still reads facts with `RESEARCH_AS_OF`.** See [Core principles](#core-principles).
- **Some tests need a restricted corpus** that is not public. On a fresh clone they are skipped, visibly (see [Running the tests](#running-the-tests)).
- **One maintainer, and no stable API.** Versions are 0.x.

### Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). In short: open an issue before starting anything larger than a small fix. Anything that changes methodology or an architectural invariant follows [Change control](#change-control). Report security problems privately, as described in [`SECURITY.md`](SECURITY.md).

---

## The question it is built to answer

From [`docs/ENGINE_SPEC.md` §0](docs/ENGINE_SPEC.md#0-mission):

> What is materially changing, what is materially mispriced, why might the market be wrong, what would have to happen for us to be right or wrong, how much is already priced in, what independent external evidence validates the thesis, who has meaningful skin in the game, what information should we obtain next, and how should new evidence change an existing decision?

The aim is not a clever model. It is an accumulated, auditable research process: point-in-time data, explicit forecasts, recorded decisions, and honest evaluation of whether the process added value.

## What it is, and what it is not

| It is | It is not |
|---|---|
| A change-detection and mispricing-discovery system | An autonomous trading bot |
| An expectations-reconstruction system (what does the price imply?) | A collection of agents voting on stocks |
| A causal-reasoning and forecasting system with a forecast ledger | A stock-picking chatbot or price-dip scanner |
| A decision journal with a counterfactual ledger | An LLM wrapper around financial APIs |
| An evaluation and learning system | A backtest optimized to rediscover past winners |

## Core principles

**Point-in-time correctness.** Every component must answer: *what could an investor actually have known at this timestamp?* Important records carry `effective_at`, `source_published_at`, `publicly_available_at` (or an availability envelope), `ingested_at`, `recorded_at`, and two supersession fields. Look-ahead leakage is treated as a critical defect.

There are two point-in-time query modes, and they are never conflated ([`docs/data_model.md` §2.1](docs/data_model.md)):

- `RESEARCH_AS_OF(T)` — what was *publicly available* at T. Used for historical research and evaluation.
- `OPERATIONAL_REPLAY_AS_OF(T)` — what *this system had recorded* at T. Used to replay the engine's own past state.

When public availability is uncertain, the engine uses the latest plausible bound, never a guessed exact time.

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

**`UNKNOWN` is a legitimate answer.** The specification requires states such as `UNKNOWN`, `INSUFFICIENT_EVIDENCE`, `NOT_COMPARABLE`, `CONFLICTING_EVIDENCE`, `DATA_UNHEALTHY`, `UNDERIDENTIFIED`, and `NOT_EVALUABLE`, so that the engine never invents a value just to complete a workflow.

**Disagreement is information.** Disagreement between human and model, model and calculation, or two data providers is preserved as an inspectable object, not resolved silently. Evidence that shares a common origin is not independent corroboration.

**History is append-only.** Corrections and restatements create new records; they never overwrite what was known before.

**Deterministic first.** Calculations, filtering, ranking mechanics, validation and state transitions are ordinary code. LLMs are used only where semantic interpretation adds value, as single schema-validated function calls inside a deterministic pipeline — not as autonomous agents. LLM output must pass schema validation *and* a provenance check before it can affect trusted state; passing schema validation establishes structure, not accuracy.

**Complexity must justify itself.** Every sophisticated component should beat a simpler baseline, or the simpler one wins.

## Architecture

Four investment workflows share one point-in-time data platform and one research spine ([`ENGINE_SPEC.md` §4](docs/ENGINE_SPEC.md#4-top-level-workflows)):

| Workflow | Question |
|---|---|
| **A. Change Discovery** | What changed? (Price is deliberately *not* the trigger.) |
| **B. Expectations Mispricing** | Is the current price embedding an implausible future state? |
| **C. Thesis & Valuation Watch** | Has new information invalidated, strengthened or materially changed our underwriting? |
| **D. Portfolio Shared-Assumption Risk** | What hidden portfolio bet are we actually making? |

A simplified view of the target pipeline (the full map is in [`docs/target_architecture.md` §1](docs/target_architecture.md)):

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

A high score is a reason to investigate, not a reason to invest. The validated-asymmetry methodology ([`ENGINE_SPEC.md` §35.1–35.3](docs/ENGINE_SPEC.md#351-survival--reality-gate)) requires that:

- prestigious names, passive ownership or generic institutional ownership are not strong validation by themselves;
- the underlying relationship or commitment evidence is stored with its point-in-time status;
- correlated validators are de-duplicated;
- high theoretical upside cannot bypass the survival / reality gate;
- strong validation does not imply a good investment if it is already priced in;
- `EMERGING_VALIDATION` stays researchable rather than being discarded.

`VALIDATED_ASYMMETRY` is never a trade instruction, a discovery target or a ranking by itself ([§82.6](docs/ENGINE_SPEC.md#826-validated_asymmetry-anti-goodhart-extension)).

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

| Package | Spec | What it does |
|---|---|---|
| `point_in_time/` | §3.1, §8–9, §15 | Stable identities, dated universe snapshots, source documents with evidence anchors, the two point-in-time query modes, metric observations, data health, and producers for SEC XBRL facts and daily price bars. |
| `external_components/` | §10–14 | Adapter, acceptance suite and shadow comparator for evaluating external libraries. No external library has been admitted. |
| `change_discovery/` | §18–21, §63 | Deterministic change candidates, comparable-baseline checks, the materiality gate and rejection memory. |
| `repricing/` | §22–23 | Immediate repricing gate and long-term rerating context. |
| `expectations/` | §24–25 | Reverse DCF, identifiability (including `UNDERIDENTIFIED`) and the `ExpectationsGap` object. |
| `research/` | §16, §26–27, §33–35 | The structured `ResearchClaim` contract and the analyst roles: evidence extraction, causal, expectations, adversarial, survival / reality, external validation, alternative hypotheses and synthesis. LLM calls are injected by the caller; outputs are schema-validated. |
| `reference_class/` | §28, §81.8 | Reference-class preregistration and selection integrity. |
| `inside_outside_view/` | §29, §33.7 | Inside-view vs outside-view comparison. |
| `research_timing/` | §30, §81.12 | Deadline and window checks, value-of-delay interpretation, rejected-idea audit sampling. |
| `underwriting/` | §36, §81.9 | Bull / base / bear scenarios, completeness and payoff. |
| `forecasts/` | §35.3, §37–38 | Forecast ledger, expectation calendar, validated-asymmetry classifier, expected-event resolution ledger. |
| `thesis/` | §39 | Versioned thesis objects and variant perception. |
| `thesis_watch/` | §30–31, §46 | Thesis Watch trigger gate, attention and research queues, daily brief. |
| `decision/` | §40–41 | Human decision records and structured thesis comparison. |
| `counterfactuals/` | §42 | Counterfactual ledger. |
| `portfolio/` | §44 | Portfolio snapshots (facts only). |
| `outcomes/` | §33.6, §56 | Human-constructed decision outcomes and postmortems. |
| `open_world_discovery/` | — | State-inception lead capture and its evaluation harness. |
| `evaluation/` | §51–54 | Historical replay, benchmarks, partitions and corpus preregistration. |
| `methodology/` | §64–65 | Methodology-version lineage. |
| `orchestration/` | — | Composes the above into a single daily run (`run_daily_engine`). |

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

`point_in_time/market_data.py` can fetch SEC XBRL company facts and daily price bars over the network. Nothing in the test suite or the example uses the network. No response is read past a fixed size limit.

- **SEC.** SEC's fair-access policy requires a User-Agent that identifies you. Set `IE_SEC_USER_AGENT` to your name or organisation and a contact e-mail address, for example `IE_SEC_USER_AGENT="Example Research research@example.org"`. SEC fetches refuse to run while it is unset or still the shipped placeholder.
- **Yahoo Finance.** Daily price bars come from Yahoo Finance's chart endpoint (`query1.finance.yahoo.com`). It is unofficial and undocumented. Yahoo does not offer it as a supported API, and it can change or refuse requests without notice. The fetcher identifies itself honestly as `investment-engine` rather than imitating a browser, so Yahoo may refuse it. Yahoo's terms of service govern access to it and use of its data. If you use the fetcher, complying with those terms is your responsibility. Do not commit or redistribute the data it fetches.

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

## Change control

The specification is treated as immutable unless the owner asks for it to change. New or changed methodology — materiality rules, scoring, validation weighting, decision taxonomy, evaluation methodology, influence-state promotions, new persisted schemas, package-dependency boundaries, and any rule that changes what a human sees or how it is prioritized — needs an approved Method Change RFC ([§65](docs/ENGINE_SPEC.md#65-method-change-rfc)) or the owner's explicit approval. Implementing something already approved is ordinary development.

A spec section describing a capability, or the implementation plan listing it as future work, does not by itself authorize building it.

## License

[Apache License 2.0](LICENSE); see also [`NOTICE`](NOTICE). The license covers this project's own code and documentation. Third-party material in the repository, such as excerpts of SEC filings and closing prices obtained from Yahoo Finance, is not relicensed. It remains subject to its owners' terms.

## Working with AI coding agents

The repository includes operating rules for AI coding agents. [`CLAUDE.md`](CLAUDE.md) and [`AGENTS.md`](AGENTS.md) contain the same operating rules for Claude Code and Codex: read the specification first, confirm authorization before methodology work, report conflicts between spec, plan and code instead of resolving them, work on feature branches, and never force-push.
