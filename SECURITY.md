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
- [`tools/privacy_guard.py`](tools/privacy_guard.py) is a pre-commit check for the owner's private portfolio data. It holds no private data itself; it reads a private folder outside the repository at run time.
