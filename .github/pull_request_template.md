## What and why

<!-- What does this change, and why? Link the issue, and the approved RFC or owner approval if one is needed. -->

## How it was verified

<!-- Paste the category summary from `python tools/run_tests.py`. For a bug fix, say how the regression test failed before the fix. -->

## Checklist

- [ ] Tests pass. New behaviour has a test, and any new test is in the right category (`tests/categories.py`) and needs no network.
- [ ] No personal or financial data, credentials, machine paths, or third-party source text. New fixtures are synthetic.
- [ ] **Change control.** This does not change methodology, an architectural invariant, or which investment information a person sees or how it is prioritized. If it does, the approved Method Change RFC or owner approval is linked above.
- [ ] **Point in time.** Any new point-in-time-sensitive read states whether it implements `RESEARCH_AS_OF` or `OPERATIONAL_REPLAY_AS_OF`.
- [ ] Documentation is updated where behaviour or status changed.
