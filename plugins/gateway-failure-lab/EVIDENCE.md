# Verification evidence — 2026-12-30

Native Linux x86_64, Python stdlib harness against the released ORCHNES CLI v0.3.0. Published release asset SHA-256 matched before execution: `40bd84cc092ccb5110b4840752b72f43915652e98eacc7d4f95333e4d913942f`.

No external inference, no paid APIs, no user credentials. These initial tests ran against the existing released executable, without modifying its source.

| Case | Exit | Primary | Backup | Elapsed (s) | Result |
| --- | ---: | ---: | ---: | ---: | --- |
| success | 0 | 1 | 0 | 0.009 | pass |
| fallback-control | 0 | 1 | 1 | 0.011 | pass |
| retry-control | 0 | 2 | 0 | 0.003 | pass |
| malformed | 1 | 1 | 0 | 0.006 | pass |
| empty | 1 | 1 | 0 | 0.010 | pass |
| truncated | 1 | 1 | 0 | 0.003 | pass |
| disconnect | 1 | 1 | 0 | 0.008 | pass |
| refusal | 1 | 1 | 0 | 0.003 | pass |
| content-filter | 1 | 1 | 0 | 0.004 | pass |
| slow | 1 | 1 | 0 | 1.015 | pass |
| retry-after-budget | 1 | 1 | 0 | 0.011 | pass |

Receipt evaluator: 7 unit tests pass including negative controls for duplicate replay, incorrect class, missing observed request, bad protocol, deadline overrun and prompt leakage. The positive control first failed because the cases were absent, then passed after implementation.

Plugin manifest validated against the Agent Plugins v1.0.0 JSON schema. Microsoft Vally 0.20.0 strict lint passed 2/2 (spec compliance and file references). Actual GitHub Copilot CLI 1.0.129 installed and enabled exactly one skill through an isolated local marketplace; its live source is the staged plugin directory. This is discovery and installation evidence, not a real Copilot model-output evaluation. Windows/macOS execution and marketplace review remain pending. No marketplace submission is made.

## Read-only Copilot model comparison — 2026-12-30

Two independent GitHub Copilot Fusion personal chats used the included free plan (paid Cloud Sandbox usage was disabled). Same synthetic post-body disconnect scenario in both; neither chat received private data, a repository attachment, or permission to execute tools. The second received a text excerpt of this skill's instructions, not a native plugin invocation.

| Check | Plain prompt | Skill instruction excerpt |
| --- | --- | --- |
| Recognizes ambiguous primary side effect | yes | yes |
| Gives exact safe gateway counts (primary=1, backup=0) and explicit ambiguity/failure outcome | no — proposed shared durable counter/deduplication | yes |
| Positive controls | normal success and early disconnect | safe fallback and retry, with specified counts/outcomes |
| Candidate provenance and pinned binary digest | no | yes |
| Rejects not-verified/mismatched counts or diagnostic | not explicit | yes |
| States test was not executed in chat | yes | yes |

This is a single paired qualitative comparison, not a statistical benchmark. Both models identified duplicate-effect risk. The skill-guided response used the actual lab command template and stronger case-specific evidence criteria; the separately executed lab, not either model's text, supplies the 11 real gateway observations above. A native installed-plugin model invocation remains unverified. The account was not upgraded and no additional paid usage was enabled.

## 2027-01-01 — measurable routing and cost-accounting candidate

This is development-branch evidence, not a published Rust executable or production validation. The starting source was public main commit `8c9c6b5bd58418fefa5ab20a8917fb0cd4b6a14a`. Linux x86_64, Rust/Cargo 1.97.0, Python 3.12.16, Node 24.24.0. AI-assisted changes; all observations below came from actual executable tests. No remote inference, API credentials, paid service, or model evaluation.

**Before/after:** the published v0.3.0 binary with verified SHA-256 `40bd84cc092ccb5110b4840752b72f43915652e98eacc7d4f95333e4d913942f` failed both added missing/partial-usage cases with exit 1 in the harness (the CLI returned success but emitted an unsupported numeric estimate). See [raw regression receipts](evidence/20270101-release-red.json). The unmodified gateway source also failed the new Rust tests on missing usage (`Some(0.0)`) and a non-finite rate (`Some(NaN)`); the two targeted tests each exited 101 with one failure. A third integration test reproduced a debug CLI panic on an overflowing logged input+output token total before the checked-add correction (exit 101).

The candidate keeps the public token-field types and existing zero fallback for legacy callers, but calculates a successful-call estimate only from actual valid counters and finite nonnegative configured rates. Missing, partial, malformed, negative or out-of-range counters give `cost n/a`. Explicit zero is valid. A combined token total that would overflow u64 is logged as `n/a`; the answer is not lost. The three targeted tests passed after the fixes (one each); the full suite includes those tests.

| Local check | Result |
| --- | --- |
| `cargo test --offline --locked` with skills fixture at `4e918d97e336652c7f6d46d3e9aa2f7547389aef` (26 skills) | 52 library + 7 CLI + 12 gateway HTTP + 1 doc test = 72 passed |
| `cargo fmt --check` | exit 0 |
| `cargo clippy --offline --locked --all-targets -- -D warnings` | exit 0 |
| `RUSTDOCFLAGS="-D warnings" cargo doc --offline --no-deps --locked` | exit 0 |
| `node --test npm/test/*.test.mjs` | 6 passed |
| `python3 -B -m unittest discover -s plugins/gateway-failure-lab/tests -v` | 16 passed |
| `gateway_lab.py --binary target/debug/orchnes --repeat 3` | 48 passed, 0 failed, 0 not verified |

The [raw candidate report](evidence/20270101-candidate.json) records all 48 trials, on the local debug binary with SHA-256 `f8cfab968b5ef97b4d4e1d7c2cb93878097df327bdbcb4c317bdeff23f765aa4`. Representative observed process-wall-time p50/p95 in seconds:

| Case | p50 | p95 | Trials |
| --- | ---: | ---: | ---: |
| success | 0.027666 | 0.029936 | 3/3 |
| fallback-control | 0.024196 | 0.032494 | 3/3 |
| retry-control | 0.033590 | 0.057025 | 3/3 |
| connect-refused | 1.065012 | 1.315432 | 3/3 |
| slow | 1.085937 | 1.149444 | 3/3 |
| retry-after-budget | 0.042947 | 0.168034 | 3/3 |
| max-attempts | 0.015230 | 0.022037 | 3/3 |
| missing-usage | 0.017038 | 0.053284 | 3/3 |
| partial-usage | 0.025841 | 0.050142 | 3/3 |


These are three-sample local process timings including configured loopback delays, not production performance comparisons or live-model throughput. Successful estimated costs are synthetic ($0.000014 primary / $0.000009 backup); actual billing for every trial is unknown. GitHub CI results for this candidate are separate; no remote pass is claimed here. No new release or marketplace submission was performed. Cross-platform execution and actual model quality remain unverified.

Receipt/source SHA-256 pins:
- `src/gateway.rs`: `4efbfb40fda12925bd861c863e9e42059b334f6289c8e0163eee7553f63aef81`
- `src/main.rs`: `3fef2ceae70dde8e403d0f4b2efeaf35840fea5d27d34275529b4f0c742494c6`
- `tests/gateway_http.rs`: `387f513320376781b76d0124e399d24dd09be23775954f1f916b6a18a093b31d`
- `plugins/gateway-failure-lab/skills/gateway-failure-lab/scripts/gateway_lab.py`: `f8c30f2e6098fa3ae9d04c0340557b905e6a54f9aafb7944be175c8c8a5ff33b`
- `plugins/gateway-failure-lab/tests/test_benchmark.py`: `445316a4dc623013f95b799b0e4c2c41ac3eb8d645a676865c485a4a8c3f5107`
- `Cargo.lock`: `5d34c430c0d7e14acc2ccd036f7bb992eef33d7c1e4c2f14e6a7c9a665a6622d`
- `plugins/gateway-failure-lab/evidence/20270101-candidate.json`: `c42d4d33fc8651591f98b8899691bc35e3bb5809063f19e4355a2b48222430ef`
- `plugins/gateway-failure-lab/evidence/20270101-release-red.json`: `8502dbd252223a72945845a8f2fb42a53078281e7399cf6db3da8bcb0e2dac5c`
