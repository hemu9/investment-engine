# Security policy

## Reporting a vulnerability

Please report security problems privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue or pull request for a security problem.

Useful reports include:

- the affected file, function or commit;
- what an attacker could do, and what they would need;
- steps to reproduce, if you have them.

## Scope

This repository is a research and decision-support engine. It does not place trades, hold credentials for brokerage accounts, or run as a hosted service. Issues of particular interest:

- **Prompt injection.** Text in an external document (a filing, transcript or web page) that changes the engine's behaviour, rather than being treated as data. See [`docs/security.md`](docs/security.md) §1.
- **Point-in-time leakage.** A historical query that can see information published after its as-of time.
- **Trust-boundary bypass.** Model output, or output from an external component, reaching trusted state without schema validation and a provenance check.
- **Secrets or personal data** committed anywhere in the repository's history.

## For contributors

- Never commit credentials, API keys, `.env` files or personal financial data. `.gitignore` excludes the common cases, and GitHub secret scanning with push protection is enabled.
- Commit with your GitHub noreply e-mail address, not a machine host name.
- [`tools/privacy_guard.py`](tools/privacy_guard.py) is a pre-commit check for the owner's private portfolio data. It holds no private data itself; it reads a private folder outside the repository at run time. Install it as a pre-commit hook with `sh tools/install_hooks.sh`. Without that folder it still blocks private file names and machine host-name author e-mails.
- CI runs a public-hygiene check on every pull request (`tools/public_hygiene.py`). It needs no private data. It fails when a commit's author or committer e-mail is not a noreply address, or when added lines contain a home-directory path, a host-name e-mail, a private file name, or an e-mail address outside a small allowlist.

## For maintainers

**Response expectations.** The project has one maintainer and no service-level commitment. Reports are handled on a best-effort basis, in order of potential harm.

**Threat model, in brief**, most likely or harmful first:

1. Accidental publication of private data, by the maintainer or by an AI coding agent.
2. An agent session misled by prompt injection in filings, web pages, issues or pull-request text.
3. Unreviewed changes reaching `master`.
4. CI or supply-chain compromise.
5. Integrity bugs at the engine's trust boundaries: model output reaching trusted state, and point-in-time guards.
6. Harm to or through users of the network clients.

The controls are:

- Private data lives outside the repository.
- The pre-commit guard runs locally, and the public-hygiene check runs in CI.
- A ruleset blocks force-pushes to `master` and its deletion.
- CI runs with a read-only token, actions pinned to commit hashes and no secrets.
- Agents treat outside text as data, never as instructions ([`AGENTS.md`](AGENTS.md), [`CLAUDE.md`](CLAUDE.md)).
- Tests cover the trust-boundary gates and point-in-time guards.

**If private data or a credential is published:**

1. Rotate any exposed credential first. Deleting a commit does not un-publish it.
2. Delete the branch or close the pull request that carries it.
3. Ask GitHub Support to purge cached views and pull-request refs.
4. Record what happened and what changed to prevent a repeat, without repeating the data itself.

**Quarterly review (about 15 minutes):**

1. Run `python3 -I -B tools/privacy_guard.py --tree` on an up-to-date `master`. It scans every tracked file, not only new changes.
2. Review the scopes of any token that agent sessions use.
3. Review the `master` ruleset and the Actions settings.
4. Triage Dependabot alerts, and code-scanning alerts if code scanning is enabled.

**Known and accepted: machine host names in old commit metadata.** Most commits made before 2026-12-01 carry a machine host name as their author or committer e-mail: 386 of the 444 commits on `master` as of 2026-12-03. Removing them would need a history rewrite, which this repository does not do. It would break the commit hashes cited throughout `docs/`, and it could not remove pull-request refs. The pre-commit guard and the public-hygiene check prevent new ones.
