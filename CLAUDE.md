# Investment Engine — Claude Code Instructions

## Source of truth

The authoritative product and architecture specification is:

`docs/ENGINE_SPEC.md`

Read the entire specification before making architectural decisions.

Do not silently reinterpret, simplify, remove, or replace requirements from the specification.

If implementation reality conflicts with the specification, surface the conflict explicitly rather than choosing a different design on your own.

## Objective

Build a research and decision-support investment engine.

The software automates information gathering, normalization, screening, evidence collection, analysis, monitoring, and decision preparation.

It does not autonomously make investment decisions or place trades.

Human judgment remains a deliberate part of the system where specified.

## Engineering principles

Correctness and auditability matter more than development speed.

Every important investment conclusion should be traceable to:
- source data
- timestamp
- transformation
- analysis
- assumptions
- model output where applicable

Separate:
- raw facts
- derived metrics
- model inference
- human judgment

Never turn an uncertain inference into a stored fact.

Do not hide missing data.

Do not substitute fabricated values when data is unavailable.

Do not silently change scoring definitions or investment criteria.

## Development workflow

Before implementing a major component:

1. Read the relevant portions of `docs/ENGINE_SPEC.md`.
2. State your understanding of the requirement.
3. Identify assumptions and ambiguities.
4. Produce an implementation plan.
5. Define acceptance tests.
6. Implement the smallest coherent component.
7. Run tests.
8. Verify behavior against the specification.

Do not implement the entire system in one pass.

## Architecture discipline

Prefer deterministic software for:
- calculations
- filtering
- ranking mechanics
- portfolio arithmetic
- data validation
- state transitions
- historical comparisons

Use LLM reasoning where semantic interpretation or qualitative synthesis provides genuine value.

Do not use an agent merely because an agent can perform the task.

Avoid unnecessary multi-agent architecture.

## Investment-system safeguards

Preserve negative evidence.

Do not optimize the system merely to rediscover past winners.

Avoid look-ahead bias.

Avoid survivorship bias.

Prevent future information from leaking into historical evaluations.

Keep discovery separate from final investment judgment.

A high score is evidence for further investigation, not proof that an investment should be made.

Validated-asymmetry methodology is a hard requirement:
- prestigious names, passive ownership, or generic institutional ownership are not strong validation by themselves;
- store the underlying relationship/commitment evidence and point-in-time status;
- de-duplicate correlated validators;
- high theoretical upside cannot bypass the survival/reality gate;
- strong validation does not imply a good investment if the evidence is already priced in;
- `EMERGING_VALIDATION` remains researchable rather than being discarded.

Store enough information to reproduce historical decisions and evaluate whether the process actually added value.

## Change control

Treat `docs/ENGINE_SPEC.md` as immutable unless I explicitly ask you to modify the design.

If you believe the design should change, propose the modification and rationale first.

Do not alter investment methodology simply to make implementation easier.

## Git workflow

Work only on a dedicated feature branch unless explicitly told otherwise. If the current branch is the trunk branch (`main` or, in this repository, `master`), create an appropriately named feature branch before making or committing any changes.

After completing a coherent unit of work:

1. Run all relevant tests.
2. If tests pass, inspect the full diff for unintended changes.
3. Do not commit unrelated changes — if there are pre-existing uncommitted changes that are not part of the current task, preserve them and exclude them from the commit.
4. Create a descriptive Git commit.
5. Push the commit to GitHub so it can be reviewed remotely.
6. Report: branch name, commit hash, commit message, tests run and whether they passed, and a concise summary of what changed.

Never force-push. Never rewrite published Git history. Never bypass hooks with `--no-verify`. Never push directly to the trunk branch (`master`) unless explicitly instructed to.
