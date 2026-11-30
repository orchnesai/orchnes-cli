# Security policy

## Reporting a vulnerability

Please report vulnerabilities privately through GitHub's private vulnerability reporting:
<https://github.com/orchnesai/orchnes-cli/security/advisories/new> (or **Security → Report a vulnerability** on this repository).
Do not open a public issue for a suspected vulnerability.
If you cannot use GitHub, email **security@orchnes.com**.

Include steps to reproduce, the `orchnes` version (`orchnes --version`), and your OS.

## Scope

Relevant areas: handling of API keys (they must only come from environment variables and never appear in output or logs),
file writes by `install`/`export` (paths must stay inside the chosen destination), requests sent by the model gateway,
and the release chain (crates.io package, GitHub Release binaries with `SHA256SUMS` and build provenance, and the npm launcher).

## Supported versions

Security fixes go into the latest released version. Please check that the issue still exists in it before reporting.

## Disclosure process

We aim to acknowledge a report within 7 days and to agree on a fix and disclosure timeline with you.
Once a fix is released we publish a GitHub security advisory and credit the reporter, unless you prefer to stay anonymous.
