# Open-World Discovery Corpus V1 — Run Configuration Freeze (Stage 4)

Recorded before either process's output on Corpus V1 has been examined.
Per the task's own rule, none of the values below may change once
execution begins.

## Frozen configuration

| Field | Value |
|---|---|
| `corpus manifest_hash` | `0cc0253ac1c53c5eda906f020e75e2d262fa5de550ef2a48effb5ead1ddeac4e` |
| `methodology_version` | `methodology_v2.4` (the currently-adopted methodology version already in use elsewhere in this codebase — reused, not invented, per `docs/METHODOLOGY_VERSIONS_SLICE_B_CHECKPOINT.md`) |
| `structured_model_name` | `claude-sonnet-5` |
| `structured_model_version` | `claude-sonnet-5` |
| `structured_prompt_version` | `open_world_discovery_state_inception_v1` — the shipped, unmodified `STATE_INCEPTION_QUESTION` constant in `src/investment_engine/open_world_discovery/state_inception.py`, used verbatim |
| `baseline_model_name` | `claude-sonnet-5` |
| `baseline_model_version` | `claude-sonnet-5` |
| `baseline_prompt_version` | `open_world_discovery_baseline_v1` — the shipped, unmodified `BASELINE_QUESTION` constant in `src/investment_engine/open_world_discovery/evaluation.py`, used verbatim |

## Same-model disclosure

Both the structured and baseline `semantic_fn` roles are performed by the
identical model (`claude-sonnet-5`) — there is no separate LLM-calling
tool or API available in this environment to invoke a genuinely different
model instance. This actually satisfies, rather than compromises, the
task's own instruction to "prefer the same frontier model for both
processes... the comparison is about workflow/prompt structure, not
secretly comparing a stronger model to a weaker one": the only variable
between the two passes is the question/prompt each is asked, never model
capability. No finer-grained dated snapshot identifier than
`claude-sonnet-5` is exposed to this session, so `model_name` and
`model_version` are identical strings — this is disclosed as a real
environmental limitation, not a simplification chosen for convenience.

## Methodology note on independence

Both passes over a given document are produced in a single reading of
that document by one reasoning process (structured question answered
first, then baseline question answered as a separate, later step in the
same pass), not two fully separate blind reads. This is a disclosed,
deliberate practical compromise, not an attempt to claim two independent
readers — the comparison's actual object of study (per
`docs/OPEN_WORLD_DISCOVERY_EVALUATION_DESIGN.md`) is what each
*question/framing* elicits from the same underlying comprehension of the
source, not inter-annotator independence between two separate models.

## Grounding scope for this first run

Every observation in this run cites its evidence at the whole-document
level (`chunk_id` omitted) rather than pinpointing a specific offered
chunk. This is valid per the existing, unmodified schema — `chunk_id` is
optional, and an omitted one falls back to `document.content_hash` for
`EvidenceReference.source_content_hash`, exactly as
`extract_state_inception_leads`/`extract_baseline_observations` already
implement, unmodified. Per-chunk grounding precision is out of scope for
this first real run and is disclosed here rather than silently assumed.

## Freeze statement

Once Stage 5 execution begins, none of the above may change: no prompt
edits, no model substitution, no case/document changes beyond the
preregistered replacement rule (not invoked — see the corpus import
results doc), and no re-running a case after viewing its own output.
