---
name: gateway-failure-lab
description: Run the ORCHNES CLI gateway conformance lab when reviewing retry, fallback, timeout, refusal or response-processing changes. Reproduce real HTTP failures with two independent loopback providers and count requests; distinguish an uncertain result from a safe retry. Use only with a trusted, explicitly selected ORCHNES CLI binary, not for live services or ordinary Copilot debugging.
---

# Gateway failure lab

Use this skill when a developer is changing or reviewing the ORCHNES model gateway. A successful command is insufficient: the primary and backup request counts must match the case.

## Run

1. Identify the candidate executable and its provenance. Prefer an existing, trusted release or a local build the developer intentionally selected. Never download or execute an unknown binary or run against a production service. Do not use a real API key or request payload.
2. From this skill's directory, run:

   `python3 scripts/gateway_lab.py --binary /absolute/path/to/orchnes --sha256 EXPECTED_SHA256`

   For a local build, record its SHA-256 and explicitly select that artifact. Python 3.10+ is sufficient; no third-party dependencies or cloud accounts. The script creates two independent HTTP servers bound to `127.0.0.1` and a fresh temporary configuration, strips inherited credentials and proxies, and bounds each child process.
3. Read JSON results and process exit status. All results must be `pass` before reporting this lab passed. A `not-verified` result, absent request, wrong exit status, mismatched request count or incorrect diagnostic is not a pass. The positive fallback and retry controls establish that both behaviors remain available when safe.
4. When a result fails, report the case, expected/observed counts, failure classification and binary digest. Reproduce that specific case with `--case CASE`. Review the actual gateway code and propose a minimal fix; do not silently change the expected outcome or enable ambiguous retries. Repeat all cases on the fixed binary and preserve both reports.

See [case contract](references/cases.md) for exact expectations and scope. No live model inference, real billing, streaming, service health, production certification, or automatic deployment is implied by passing this lab.
