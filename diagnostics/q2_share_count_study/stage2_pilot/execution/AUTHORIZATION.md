# Owner authorization: bounded Stage 2 pilot execution (2026-10-23)

This is the owner's authorization, recorded verbatim before the first API call. The harness configuration that implements it is `../execution_config.json`, and the freeze record is `freeze.json`.

---

I authorize the bounded Stage 2 pilot under Revision 2 at e56b067764a5c0f009211876ee95c7f8cc1fe602, with the conditions below.

1. Scope and evidence.
Use the three prepared packets and the frozen questions. No further SEC collection, packet expansion, additional cases or interpretation outside the packets.

The convention-based concept-to-label and presentation mappings remain unverified. State that limitation in each request. A conclusion requiring an unverified mapping must remain qualified or unresolved; faithful quotation does not verify the association.

Do not treat absent selected text blocks as absent disclosures, or repeated excerpts as independent evidence.

2. Tooling and credentials.
Authorize the invocation script and installation of an exact, recorded version of the official Anthropic SDK in .venv only. Do not change project dependencies.

Use an already configured Anthropic API credential without displaying or recording it. I authorize sending the prepared excerpts of these public SEC filings to the Anthropic API. If no credential is configured, stop and report; do not search unrelated files for one.

3. Calls and budget.
Authorize:
- at most six Messages API attempts: one reader and one blinded verifier per case;
- at most six token-count endpoint attempts;
- the Revision 2 model and settings;
- a 120,000-token preflight estimate gate on each complete request;
- max_tokens of 16,000;
- the 10% input margin and 5,000-token allowance;
- global pricing and a US$5.25 conservative ledger stop threshold;
- 600-second client timeouts and the 60-minute start window.

I accept that the dollar threshold is not a guaranteed invoice ceiling and that an in-flight request may finish after the deadline. Do not start another call after a limit or accounting assumption fails.

No retries, continuations, fallbacks, adjudication or extra "test" model calls. Disable SDK retries. Verify current API compatibility and pricing from official documentation before execution; if they invalidate the frozen configuration or accounting, stop rather than substitute.

4. Verify and freeze the invocation harness.
Use mocked responses to check request construction, complete-request counting, refusal, truncation, timeout, missing usage and budget enforcement.

Persist a call reservation before dispatch. An interrupted or uncertain attempt counts against the limit and is not repeated. Keep a durable ledger so restarting the script cannot reset the allowance.

Record this authorization, harness version, prompts, schemas and packet hashes before the first API call. Preserve the preparation artifacts.

5. Execute and stop.
Run calls sequentially and preserve each raw response before validation. Keep reader and verifier outputs isolated. Apply the frozen deterministic checks without repairing answers or changing prompts after seeing results.

Report categorical agreement per sub-question. Keep free-text interpretations side by side, with semantic agreement unassessed. Do not adjudicate or mark review items resolved.

I will review the proposed readings. No other human reviewer is assigned, and no automatic adoption is authorized.

6. Deliverables.
Authorize committing request metadata without credentials, raw model responses, check results, comparison results, the resource ledger and a concise pilot report. Keep filing downloads and rendered packets git-ignored.

Preserve all Stage 1 artifacts. No corrected valuation inputs, production records, suitability judgments, thresholds or methodology changes.

Inspect the diff, commit and push. Keep #41 draft and unmerged. Return actual usage, incomplete calls, supported versus unresolved proposed readings, disagreements and items needing my review. All existing gates remain unchanged.

---

## How the harness implements the conditions

**SDK: no installation.**
- The official `anthropic` 1.11.0 was already in `.venv` before this run, and it is not in `pyproject.toml`. The project's `corpus_v2` provider imports it lazily.
- Upgrading `.venv` to the newest release (2.1.0, a new major version) could affect that project code, so nothing was installed.
- The installed files were verified byte-for-byte against the official PyPI wheel; the result is in `freeze.json`.
- Project dependencies are unchanged.

**Mapping limitation in each request.** The text of `execution_config.json` → `execution_notice` is prepended to every user message. The frozen user message follows unchanged, and its hash without the notice equals the packet manifest's request hash.

**"Qualified or unresolved."**
- The checks stay frozen.
- After them, any checked substantive answer whose surviving support includes a `CL` (label) or `CP` (presentation) excerpt is reported as `QUALIFIED_UNVERIFIED_MAPPING`, never as plainly supported.
- Support resting on a single evidence source is reported as `SINGLE_SOURCE_SUPPORT`.
