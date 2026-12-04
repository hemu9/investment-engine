# Changelog

Notable changes, newest first. Versions are 0.x: no stable API is promised, and any release may change one. The status record for what is shipped, partial, shadow-only or not built is [`docs/IMPLEMENTATION_PLAN.md` §10](docs/IMPLEMENTATION_PLAN.md#10-current-state-and-forward-build-sequence-updated-for-methodology_v24).

## [0.1.0] - 2026-12-03

The first tagged version, published as a GitHub pre-release (research preview). It is not on PyPI. Earlier work is in the Git history and in the decision records indexed in [`docs/README.md`](docs/README.md).

Not investment advice. This is a research tool: nothing it produces is a recommendation, and nothing in it can place a trade.

### What it contains

- Point-in-time storage with two distinct query semantics (`RESEARCH_AS_OF` and `OPERATIONAL_REPLAY_AS_OF`), provenance down to a source chunk and its content hash, and append-only history.
- Deterministic change discovery, repricing and reverse-DCF expectations.
- Research-role contracts that schema-validate and provenance-check language-model output. You supply the model call.
- Thesis, forecast, decision and counterfactual ledgers.
- A daily orchestration run, which is `SHADOW_ONLY`.

### Changes in the public-readiness work (pull requests #65 to #76)

Added:
- Apache-2.0 license and `NOTICE` (#71).
- Continuous integration on Python 3.10 to 3.15, plus a run with the pure-Python `decimal` module, with network access blocked during tests; a package build check; a check that the offline diagnostics reproduce byte for byte; and a check for personal or machine identity in pull requests (#67).
- Test categories, so that tests needing the restricted corpus are skipped visibly on a fresh clone rather than failing (#66).
- An offline example, `examples/point_in_time_replay.py`, with a test that checks its output (#71).
- `CONTRIBUTING.md`, a pull-request template, and a maintainer section in `SECURITY.md` (#74).
- An index of every document in `docs/`, with a glossary of decision IDs (#76).
- A test of the package-dependency boundary in `ENGINE_SPEC.md` §82.4 (#75).
- Tests for 21 previously untested validation gates and point-in-time guards (#69).
- A whole-tree mode for the privacy guard, and a pre-commit hook installer (#74).

Fixed:
- `canonical_decimal` failed under the pure-Python `decimal` module (#68).
- A research claim's `source_content_hash` was stored as supplied by the model; it is now computed from the cited source, and a mismatch is refused (#70).
- Dates in model output are accepted only as `YYYY-MM-DD`, so the result no longer depends on the Python version (#70).
- The README, package metadata and the daily-run docstring now describe the code as it is, including which point-in-time semantics each daily-run stage uses (#71, #72).

### Known limitations

See [Limitations](README.md#limitations) in the README. In addition, the User-Agent and response-size changes for the SEC and Yahoo fetchers (pull request #73) are not in this release.
