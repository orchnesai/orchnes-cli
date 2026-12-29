# Changelog

All notable changes to `orchnes` are documented here. Versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.3.0]
### Added
- Gateway requests use bounded retries, backoff and `Retry-After` handling with elapsed-time and attempt limits. Ambiguous outcomes are reported as uncertain and do not fall through to another provider by default; refusal handling and redaction were strengthened ([PR #31](https://github.com/orchnesai/orchnes-cli/pull/31)).
- Reproducible no-model first-run example, package installation instructions and a checked library example ([PR #39](https://github.com/orchnesai/orchnes-cli/pull/39), [PR #40](https://github.com/orchnesai/orchnes-cli/pull/40)).
### Changed
- Gateway consumers matching `GatewayError` exhaustively must handle the new `Stopped`, `Uncertain` and `BudgetExhausted` variants. An uncertain result must be reconciled, not automatically replayed; explicit opt-in replay can be unsafe for non-idempotent requests.
- Rust library callers using `Config`, `ModelSpec` or `Attempt` struct literals must supply the new retry, deadline and failure-class fields. Custom `Transport` implementations now accept the remaining-deadline `Duration` and return `Result<HttpResponse, TransportError>` instead of `Result<(u16, String), String>`. Existing YAML configurations retain defaults for the new fields.
- Declare the minimum Rust compiler in the Cargo manifest and test that toolchain in CI. Add the docs.rs link and align crate/npm descriptions with supported APIs.

## [0.2.6] — 2026-12-03
### Fixed
- `validate` no longer reports "referenced file missing" for links with a section anchor such as `references/run.md#common-errors`. The anchor is dropped and only the file is checked.

## [0.2.5] — 2026-12-03
### Fixed
- SKILL.md files with CRLF line endings or a leading UTF-8 byte order mark are now read correctly. Before, `validate`, `list`, `show`, `export` and `install` reported every such skill as "missing YAML frontmatter". This hit Windows users who clone a skills repo with Git's default `core.autocrlf=true` (for example, all 26 orchnes-360 skills failed).

## [0.2.4] — 2026-11-30
### Added
- Each GitHub Release carries a Sigstore-signed SLSA build provenance attestation for its binaries (`orchnes.intoto.jsonl`), verifiable with `gh attestation verify`.

### Changed
- The GitHub Release is built as a draft and published only after all binaries, the provenance and `SHA256SUMS` are uploaded. A re-run after a failure finishes the draft with fresh builds, so checksums and provenance always describe the published binaries, and published assets are never replaced.
- `SECURITY.md`: private reporting link, scope, supported versions and disclosure process.

## [0.2.3] — 2026-11-30
### Added
- `orchnes ask --model <id>` calls one configured model directly, with no tier routing and no fallback (also with `--dry-run` and `--log`). It cannot be combined with `--tier` or the routing flags, and `--sensitive` still applies. Anthropic `server_fallback` is ignored for a pinned model. Contributed by extremecoder-rgb in #11.

### Changed
- CI: all `github/codeql-action` steps stay on one version (Dependabot group).

## [0.2.2] — 2026-11-30
### Fixed
- npm launcher caches the binary as `orchnes` (`orchnes.exe` on Windows), so `--help` shows the program name instead of the release asset name.

## [0.2.1] — 2026-11-30
### Added
- Prebuilt binaries for Linux x64/arm64 (static musl), macOS x64/arm64 and Windows x64 on each GitHub Release, with `SHA256SUMS`.
- npm package `orchnes`: `npx orchnes` / `npm install -g orchnes` downloads the matching binary on first run and verifies its SHA-256.

### Changed
- `orchnes models` reports `env NAME: set` / `MISSING` instead of `key NAME: …` (wording only; the config field is still `api_key_env`).
- Dependency updates (Dependabot).
- Repository moved to the `orchnesai` organization: links, badges and install commands now use `github.com/orchnesai/...` (old `github.com/orchnes/...` links redirect).

### Fixed
- `orchnes models` output and internal naming no longer look like credential logging (CodeQL `rust/cleartext-logging`, alert #1). Only the environment variable's name and whether it is set were ever printed; the config field stays `api_key_env`.

## [0.2.0] — 2026-11-22
### Added
- Model gateway: `orchnes ask` and `orchnes models`. OpenAI-compatible (OpenAI, OpenRouter, LiteLLM, Ollama, vLLM, …) and Anthropic Messages adapters; tier routing with upward-only fallback; `--sensitive` restricted to local/compliant models; per-call cost; run-log lines; `--dry-run` with masked keys; `--skill` as system prompt.
- `orchnes.example.yaml` gateway config.
### Changed
- Renamed from `skillctl` to `orchnes` (crate and binary), part of Orchnes 360.
- Errors print as one clean line; index exports point to `.agents/skills/`; Copilot export writes the index only.
- CI also checks out `orchnes/orchnes-360` so integration tests run against the real skills.

## [0.1.0] — 2026-11-22
### Added
- `list`, `show`, `validate`, `route`, `export` (9 formats), `install` (8 agent targets).
