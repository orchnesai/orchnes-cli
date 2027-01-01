# ORCHNES Gateway Failure Lab
**Review candidate v0.1.0. Not yet a released plugin or marketplace listing.**

An intentionally small Agent Plugin for developers working on ORCHNES CLI's model gateway. It supplies executable, deterministic two-endpoint tests (no API keys, paid models, external calls by the lab, credentials, or production traffic). It does not duplicate the general behavior, memory, planning, company or business skills in the broader ORCHNES 360 collection.

A common bug is a gateway that treats a missing response as proof the first request did not execute. A backup request can then duplicate work. This lab directly observes two independent local HTTP endpoints rather than trusting the gateway's own diagnostic claims. It includes successful fallback and retry controls to prevent an incorrectly disabled backup from making negative cases look green.

## Quick start
Use a trusted existing ORCHNES CLI release or a binary built from a reviewed candidate. Obtain official release binaries and their published checksum from [ORCHNES CLI releases](https://github.com/orchnesai/orchnes-cli/releases).

```sh
python3 skills/gateway-failure-lab/scripts/gateway_lab.py --binary /absolute/path/to/orchnes --sha256 EXPECTED_SHA256
python3 -m unittest discover -s tests -v
```

Use `--case disconnect` to run a single scenario. The command emits JSON containing binary SHA-256, actual per-endpoint POST counts, process status, elapsed time and verification failures. The script exits nonzero for a failed or unverified case. All diagnostic input is synthetic.

### Reproducible routing benchmark (development candidate)
Build the candidate from source and run the same case matrix three times:

```sh
# From the repository root (Linux/macOS; use target/debug/orchnes.exe on Windows).
cargo build --locked
python3 -B plugins/gateway-failure-lab/skills/gateway-failure-lab/scripts/gateway_lab.py \
  --binary target/debug/orchnes --repeat 3 > gateway-report.json
```

The 16 cases cover successful routing and retry, safe pre-send connection failure, ambiguous post-send outcomes, refusal, deadline and attempt budgets, and known/unknown usage or pricing. The local-only benchmark's schema version 2 includes every trial, OS/architecture/Python version, the selected binary's digest, and per-case nearest-rank p50/p95/max process wall time. At three trials the p95 is effectively the maximum; compare matching builds on the same host with more repetitions (up to 20) before making performance conclusions. Failed timed cases are retained in the latency summary; unmeasured cases have an explicit count, never a zero latency.

Prices and counters are fabricated fixtures. The evaluator compares the CLI's successful-completion estimate with the counter/rate pair for the endpoint that completed, not the requested model or total attempts. Missing/partial usage or missing pricing produces an unknown estimate; failed attempts never produce a numeric billing claim. Actual provider billing and model quality are explicitly not evaluated, and no external models are called. The published v0.3.0 binary does not yet satisfy the added priced missing/partial usage regression; those tests are intended to fail until the gateway fix is present.

The candidate is MIT licensed. This is not a live model test, a Copilot model quality benchmark, a general production audit, a claim of lower real-world costs or an official vendor integration. Windows and macOS runtime checks are pending. AI assistance was used to prepare the package; the evidence below is from real executable tests.

See [case contract](skills/gateway-failure-lab/references/cases.md) and [test evidence](EVIDENCE.md).
