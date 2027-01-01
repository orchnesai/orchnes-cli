# orchnes — Orchnes 360 CLI

[![npm](https://img.shields.io/npm/v/orchnes.svg)](https://www.npmjs.com/package/orchnes) [![crates.io](https://img.shields.io/crates/v/orchnes.svg)](https://crates.io/crates/orchnes) [![Downloads](https://img.shields.io/crates/d/orchnes.svg)](https://crates.io/crates/orchnes) [![CI](https://github.com/orchnesai/orchnes-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/orchnesai/orchnes-cli/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) ![Rust](https://img.shields.io/badge/Rust-2024-orange) [![OpenSSF Scorecard](https://api.scorecard.dev/projects/github.com/orchnesai/orchnes-cli/badge)](https://scorecard.dev/viewer/?uri=github.com/orchnesai/orchnes-cli)

`orchnes` is the command-line companion of [**Orchnes 360**](https://github.com/orchnesai/orchnes-360), a library of [Agent Skills](https://agentskills.io)
(skill folders, each with a `SKILL.md` and an optional `references/` folder). It validates skills, installs them for supported targets,
exports them to nine instruction formats, routes tasks to model tiers, and calls supported OpenAI-compatible or Anthropic models. Compatible local endpoints are supported; hosted providers may charge for inference.

It is the first step of the **runtime layer** in the Orchnes 360 [`ROADMAP.md`](https://github.com/orchnesai/orchnes-360/blob/main/ROADMAP.md):
the skills hold the knowledge; the runtime runs them across models.

## Try it in the first minute (Linux / POSIX shell)

Use a disposable directory so existing project rules are not changed. Git, Node.js 18 or newer, npm and a POSIX shell are needed. The first run downloads public release artifacts; no model API key or inference is needed. The npm and ORCHNES caches are confined to the temporary directory, and the subshell stops on any failed step.

```sh
(
  set -eu
  work="$(mktemp -d)"
  export npm_config_cache="$work/npm-cache"
  export ORCHNES_CACHE_DIR="$work/orchnes-cache"
  git clone --depth 1 --branch v0.3.1 https://github.com/orchnesai/orchnes-360.git "$work/skills"
  cd "$work/skills"
  npx --yes orchnes@0.3.0 validate
  npx --yes orchnes@0.3.0 install --target agents --dest "$work/demo" token-economy
  printf 'Installed files: %s\n' "$work/demo/.agents/skills/token-economy"
)
```

Expected: **26 skills checked, 0 errors**, and one installed skill with its reference file, at the printed path. The pinned Linux x86-64 package was tested on December 31, 2026. A fresh download requires network access; first-run speed depends on network and machine. This checks local tooling, not model behavior or native loading by an AI client. When finished, remove the temporary directory if you no longer need its files.

## First run: a portable skill, no API key

This reproducible example uses the published [v0.3.0 release](https://github.com/orchnesai/orchnes-cli/releases/tag/v0.3.0) before configuring a model. Install the CLI using the release asset for your platform (verify its checksum; see [Install](#install)). The example below uses a POSIX shell and `unzip`. It writes only to a new temporary directory and makes no model request.

```sh
(
  set -eu
  work="$(mktemp -d)"
  cd "$work"
  mkdir -p skills/demo/references
  cat > skills/demo/SKILL.md <<'EOF'
---
name: demo
description: Demonstrate a portable skill with a relative reference.
---
Read `references/example.md` for the expected response.
EOF
  printf '%s\n' 'portable-demo-ok' > skills/demo/references/example.md

  orchnes --version
  orchnes --skills-dir skills validate
  orchnes --skills-dir skills install --target agents --dest exported demo
  orchnes --skills-dir skills export --format cursor --out exported
  orchnes --skills-dir skills export --format claude-zip --out exported
  mv skills source-renamed
  mv exported relocated

  grep -Fx 'portable-demo-ok' relocated/.agents/skills/demo/references/example.md
  grep -F '.agents/skills/demo/references/' relocated/.cursor/rules/demo.mdc
  unzip -p relocated/demo.zip demo/references/example.md | grep -Fx 'portable-demo-ok'
  unzip -t relocated/demo.zip
  printf 'Files: %s/relocated\n' "$work"
)
```

Expected: one skill checked, zero errors, one installed skill, one Cursor rule and one ZIP. The reference survives moving the output and renaming the source. The Cursor rule alone does not copy reference files; the install step supplies those files. This example was checked with the published npm v0.3.0 launcher and checksum-verified Linux x86-64 binary on December 29, 2026. The same fixture was also verified with v0.2.6. Other operating systems and live AI-client loading are separate tests.

For the full 26-skill library, clone [Orchnes 360](https://github.com/orchnesai/orchnes-360), change into its checkout (`cd orchnes-360`), then run `orchnes validate` and choose the install target appropriate to your agent. Model inference is optional and provider charges may apply. New gateway retry/deadline/uncertain-outcome behavior merged in [PR #31](https://github.com/orchnesai/orchnes-cli/pull/31) was added after v0.2.6 and is included in the published v0.3.0 release.

Explore the 26 skills and generate local install commands without inference in the free [ORCHNES 360 Skill Explorer](https://huggingface.co/spaces/orchnes/ORCHNES-360-Skill-Explorer).

Feedback on the first-run path is welcome: share OS/architecture, CLI version, the command that failed, and a sanitized error. See the [contributor guide](https://github.com/orchnesai/.github/blob/main/CONTRIBUTING.md).

## Install

From [npm](https://www.npmjs.com/package/orchnes) (launcher for a prebuilt binary, no Rust needed). The first launch needs access to the matching GitHub release; subsequent launches can reuse a checksum-verified cached binary.

```sh
npx orchnes@0.3.0 --help
npm install -g orchnes@0.3.0
```

From [crates.io](https://crates.io/crates/orchnes):

```sh
cargo install orchnes --locked --version 0.3.0
```

Omit `--version` to install the latest published crate. The `--locked` option uses the packaged lockfile for reproducible dependencies. For Rust library/API reference (not the end-user CLI guide), see [docs.rs for v0.3.0](https://docs.rs/orchnes/0.3.0/orchnes/).

Prebuilt binaries for Linux (x64/arm64), macOS (x64/arm64) and Windows (x64) are also attached to each [GitHub Release](https://github.com/orchnesai/orchnes-cli/releases) with `SHA256SUMS`. From v0.2.4 on, each release also carries a Sigstore-signed SLSA build provenance attestation (`orchnes.intoto.jsonl`); check a binary with the GitHub CLI:

```sh
gh attestation verify orchnes-x86_64-unknown-linux-musl --repo orchnesai/orchnes-cli
```

On Windows (PowerShell 5.1+, no Rust or npm needed), download the latest binary, verify its `SHA256SUMS` entry with `Get-FileHash`, and run a quick check:

```powershell
$asset = 'orchnes-x86_64-pc-windows-msvc.exe'
$url = 'https://github.com/orchnesai/orchnes-cli/releases/latest/download'
Invoke-WebRequest -Uri "$url/$asset" -OutFile $asset -UseBasicParsing
Invoke-WebRequest -Uri "$url/SHA256SUMS" -OutFile 'SHA256SUMS' -UseBasicParsing

$line = Get-Content 'SHA256SUMS' | ForEach-Object { $_.Trim() } | Where-Object { $_ -match ('\s' + [regex]::Escape($asset) + '$') } | Select-Object -First 1
if (-not $line) { throw "Checksum entry not found for $asset" }
$expected = ($line -split '\s+')[0].ToLower()
$actual = (Get-FileHash $asset -Algorithm SHA256).Hash.ToLower()
if ($actual -ne $expected) { throw "SHA256 mismatch: expected $expected, got $actual" }

Move-Item $asset 'orchnes.exe' -Force
Unblock-File '.\orchnes.exe'
.\orchnes.exe --version
.\orchnes.exe --help
```

If you have the GitHub CLI installed, you can also verify provenance on Windows with `gh attestation verify .\orchnes.exe --repo orchnesai/orchnes-cli`.

From source (latest `main`):

```sh
cargo install --locked --git https://github.com/orchnesai/orchnes-cli
# or, inside a clone
cargo install --locked --path .
```

The v0.3.0 source declares Rust 1.97 as its minimum supported compiler. CI checks the pinned 1.97.0 toolchain separately from stable. The first-run example above is a release-specific v0.3.0 baseline; see the registry for newer published versions.

Follow [GitHub releases](https://github.com/orchnesai/orchnes-cli/releases) for published versions and checksums. To receive release notifications only, use GitHub's **Watch → Custom → Releases** option (opt in; no account is needed to read releases).

## Commands

Every command reads skills from `--skills-dir` (default `./skills`).

```sh
# Name + first sentence of each description
orchnes list --skills-dir ../orchnes-360/skills

# Print a skill's SKILL.md
orchnes show agent-orchestra

# Same checks as orchnes-360's scripts/validate.py; exit code 1 on errors
orchnes validate

# Routing matrix from agent-orchestra (each factor 1–3)
orchnes route --complexity 2 --risk 2 --context 2 --capability 1
# tier: T2
# reason: all factors ≤ 2, sum 7 (7–8 → T2)
orchnes route --complexity 1 --risk 3 --context 1 --capability 1 --sensitive
# tier: T1
# reason: risk = 3 (any factor 3 → T1)
# providers: local/compliant providers only

# Export to another tool's format
orchnes export --format cursor --out .

# Copy skill folders into an agent's native skills directory
orchnes install --target claude                 # ./.claude/skills/<name>/
orchnes install --target agents --scope user    # ~/.agents/skills/<name>/
orchnes install --target cursor --dest ../app agent-behavior memory
```

### Validation

`validate` checks that SKILL.md exists and has frontmatter that parses as YAML. The name must be 1–64 characters of `[a-z0-9-]`, with no leading or trailing hyphen and no `--`, and must match the folder name. The description must be non-empty and at most 1024 characters. SKILL.md must be 500 lines or fewer, and every `` `references/...` `` file it mentions must exist. Two repo-level checks run only when the skills folder's parent directory has them: `evals/<name>.md` must exist, and `README.md` must list `skills/<name>/SKILL.md`.

### Routing

The rule from `skills/agent-orchestra/references/routing-matrix.md`: if any factor is 3, the tier is T1. Otherwise a sum of 6 or less gives T3, and a sum of 7–8 gives T2. `--sensitive` restricts the task to local or compliant providers, whatever the tier.

### Export formats

| `--format` | Output (under `--out`) |
|---|---|
| `agents-md` | `AGENTS.md`: short intro and an index of skills with paths to each SKILL.md, relative to `--out` |
| `gemini` | `GEMINI.md`, with the same content as `agents-md` |
| `bundle` | `SKILLS.md`: table of contents plus every SKILL.md body, for system prompts or custom instructions |
| `aider` | `CONVENTIONS.md`, with the same content as `bundle` |
| `cursor` | `.cursor/rules/<name>.mdc` with `description`, empty `globs` and `alwaysApply: false` (`true` for `agent-behavior`) |
| `copilot` | `.github/copilot-instructions.md`: index of skills (pointing to `.github/skills/`) + `agent-behavior` body. Copilot loads skills natively, so install them with `orchnes install --target copilot` instead of per-file instructions that would load every skill on every request |
| `windsurf` | `.windsurf/rules/<name>.md` with `trigger: model_decision` (`always_on` for `agent-behavior`) and `description` |
| `continue` | `.continue/rules/<name>.md` with `name`, `description` and `alwaysApply` |
| `claude-zip` | `<name>.zip` per skill, with the skill folder at the archive root, for upload to Claude.ai |

Rule formats (`cursor`, `windsurf`, `continue`) contain only the SKILL.md body, with a note pointing to `.agents/skills/<name>/references/`; run `orchnes install --target agents` so those reference files exist. `AGENTS.md`/`GEMINI.md` index entries point to the same install location.

Gemini CLI can also read `AGENTS.md` directly if you add `{"context":{"fileName":["AGENTS.md","GEMINI.md"]}}` to its `settings.json`.

### Install targets

| `--target` | `--scope project` (under `--dest`, default `.`) | `--scope user` (under `--dest`, default `$HOME`) |
|---|---|---|
| `agents`, `codex` | `.agents/skills/` (read by Codex, Cursor, Copilot, Gemini CLI, Windsurf) | `~/.agents/skills/` |
| `claude` | `.claude/skills/` | `~/.claude/skills/` |
| `cline` | `.cline/skills/` | `~/.cline/skills/` |
| `cursor` | `.cursor/skills/` | `~/.cursor/skills/` |
| `copilot` | `.github/skills/` | `~/.copilot/skills/` |
| `gemini` | `.gemini/skills/` | `~/.gemini/skills/` |
| `windsurf` | `.windsurf/skills/` | `~/.agents/skills/` |

If a skill folder already exists at the destination, `install` refuses to continue. Pass `--force` to replace the folder.

## Model gateway

`orchnes ask` sends a prompt to a model through one interface and `orchnes models` shows what is configured.
Two adapters cover most models:

| `provider` | API | Works with |
|---|---|---|
| `openai` | OpenAI-compatible `POST {base_url}/chat/completions` | OpenAI, OpenRouter, LiteLLM, Ollama, vLLM, LM Studio, Gemini's OpenAI-compatible endpoint, … |
| `anthropic` | Anthropic Messages `POST {base_url}/v1/messages` (`anthropic-version: 2026-10-21`) | Claude models |

```sh
cp orchnes.example.yaml orchnes.yaml          # edit models, tiers, prices
export ANTHROPIC_API_KEY=...                    # keys only via the env vars named in the config
orchnes models                                 # tier, provider, local/hosted, credential env var set/MISSING (never the value)
orchnes ask --tier T2 "Summarize this in 3 bullets: ..."
orchnes ask --model local-small "Explain RAFT consensus"       # pin a model directly (no fallback)
orchnes ask --complexity 2 --risk 3 --context 1 --capability 2 --skill security-operations "Review this config: ..."
orchnes ask --tier T3 --sensitive - < patient-notes.txt   # only local/compliant models
orchnes ask --tier T1 --dry-run "..."          # print the request (keys masked) without sending
orchnes ask --tier T2 --retries 2 "..."        # retry transient HTTP/pre-send errors up to 2 times per model
orchnes ask --tier T2 --log run.log "..."      # append an agent-orchestra run-log line
```

How it chooses and recovers:
- **Model** can be pinned directly with `--model <id>` to run against a specific configured model strictly without fallback; `server_fallback` is ignored for a pinned model.
- **Tier** comes from `--tier` or the routing matrix (`--complexity --risk --context --capability`).
- **Order**: models of that tier in config order, then higher tiers only (T3 → T2 → T1). A weaker model never silently takes a harder task.
- **Retries**: `retries` defaults to `0` and can be set globally in `orchnes.yaml`, per model, or via `--retries <N>` (precedence: CLI > model > global). Retries use bounded exponential backoff with jitter (`retry_base_ms`, `retry_max_ms`), honor `Retry-After` headers, and cap per-request HTTP timeouts to the remaining `max_elapsed_secs` deadline (stopping if a wait or response exceeds it). Permanent errors, quota exhaustion, missing credentials, and ambiguous timeouts (unless `retry_ambiguous: true` / `--retry-ambiguous`) are never replayed.
- **Fallback**: transient failures after retries, quota exhaustion, permanent provider errors, or unset key env vars move on to the next model (unless `--model` is pinned). Refusals (including OpenAI `message.refusal`), content-filter stops, and ambiguous timeouts (unless replay is opted into) halt immediately without sending the prompt to another candidate. Diagnostics go to stderr using allowlisted status/error codes (never raw upstream bodies or prompt text) with retry number and failure class.
- **Sensitive** (`--sensitive`): only models marked `local: true` or `compliant: true`; if none fit, the request fails instead of leaking data.
- **Cost**: `price_in`/`price_out` (USD per 1M tokens) give a successful-completion cost estimate on stderr and in the run log when both rates and response counters are valid. Missing or invalid values yield `cost n/a`; this is not a provider invoice or a total across failed attempts.
- **Skills**: `--skill NAME` uses that skill's SKILL.md body as the system prompt.
- **Anthropic**: `server_fallback: true` adds Anthropic's server-side refusal fallback (`fallbacks: "default"` with the `server-side-fallback-2026-07-01` beta); only text blocks are returned (thinking blocks are skipped).
- **OpenAI-compatible**: `max_tokens_param` renames the output-limit field for providers that require `max_completion_tokens`.

Requests are blocking and non-streaming (default `--max-tokens 16000`, `timeout_secs` 600).

## Library

The crate is also a library (`orchnes`) with these modules for later runtime work:

- `skill`: parse frontmatter, load and check skills.
- `validate`: the validate.py checks.
- `routing`: the tier matrix (`Tier`, `Factors`, `route`).
- `contract`: `TaskContract` and `Verdict`, round-tripped through YAML. Fields follow agent-orchestra's `references/contracts.md`.
- `runlog`: the append-only run log line format from `contracts.md` (`Entry`, `append`, `read`).
- `export`, `install`: the formats and targets above.
- `gateway`: model config, request building/parsing per provider, candidate order, fallback (`complete`), with a `Transport` trait so it is testable without a network.

## Development

```sh
cargo fmt --check && cargo clippy --all-targets -- -D warnings && cargo test
```

Integration tests run the binary against temporary fixtures. `tests/gateway_http.rs` runs `orchnes ask` over real HTTP against a local fake provider (no external network). They also run against the real orchnes-360 repo, read-only, when it is at `../orchnes-360/skills` or at the path in `ORCHNES_SKILLS_DIR`. If neither exists, those tests print `SKIPPED` and pass.

## Not implemented yet (roadmap)

- **Gateway next steps**: streaming, tool use, per-run budgets and a hard spend limit, dispatching `TaskContract`s.
- **Review loop**: automated checks, then `Verdict`s, then the REVISE/REASSIGN escalation ladder.
- **24/7 scheduling**: long-running and scheduled runs with a kill switch.
- **Agent messaging**: a structured task board or queue between agents, plus notifications.
- **Audit log**: `ask --log` writes run-log lines; still to do for every dispatched task in a multi-agent run.

## Releasing

Releases are automatic. Bump `version` in `Cargo.toml` (and add a `CHANGELOG.md` entry) in a pull request; when it merges to `main`, [`publish.yml`](.github/workflows/publish.yml) publishes the new version to [crates.io](https://crates.io/crates/orchnes), builds binaries for five platforms, creates the GitHub Release `vX.Y.Z` with `SHA256SUMS`, and publishes the npm launcher, all through Trusted Publishing (no stored tokens). Steps already done for a version are skipped, so re-running the workflow completes a partial release.

## License

MIT © Ömer Faruk Alibal · [Orchnes](https://github.com/orchnesai). See [LICENSE](LICENSE). Changes: [CHANGELOG.md](CHANGELOG.md). Security: [SECURITY.md](SECURITY.md).
