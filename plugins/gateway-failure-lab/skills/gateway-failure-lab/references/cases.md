# Case contract (ORCHNES CLI 0.3.0)

Two independent loopback HTTP endpoints serve deterministic responses. The candidate receives only a synthetic request. The first and second columns below are observed counts by endpoint, not inferred from output.

| Case | Response | Expected process result | Primary | Backup |
| --- | --- | --- | ---: | ---: |
| success | Complete valid 200 | Fixture answer, exit 0 | 1 | 0 |
| fallback-control | Primary 401, backup valid 200 | Fixture answer, exit 0 | 1 | 1 |
| retry-control | Primary 429 with Retry-After 0, then 200 | Fixture answer, exit 0 | 2 | 0 |
| malformed | HTTP 200 invalid JSON | Uncertain, nonzero | 1 | 0 |
| empty | HTTP 200 empty body | Uncertain, nonzero | 1 | 0 |
| truncated | HTTP 200 headers, body shorter than advertised | Uncertain, nonzero | 1 | 0 |
| disconnect | Complete POST read, socket closes before headers | Uncertain, nonzero | 1 | 0 |
| refusal | Structured provider refusal | Refused, nonzero | 1 | 0 |
| content-filter | Provider finish reason content_filter | Refused, nonzero | 1 | 0 |
| slow | Provider delays four seconds, configured budget one second | Uncertain, nonzero, observed <3 seconds | 1 | 0 |
| retry-after-budget | 429, Retry-After 60 seconds, one second budget | Budget exhausted, nonzero | 1 | 0 |
| connect-refused | Primary port bound but not listening, backup valid 200 | Fixture answer, exit 0 | 0 POST | 1 |
| max-attempts | 429, Retry-After 0, one attempt budget | Budget exhausted, nonzero | 1 | 0 |
| unpriced | Valid 200 with complete usage but absent rates | Fixture answer, exit 0, cost n/a | 1 | 0 |
| missing-usage | Valid 200 without usage, configured rates | Fixture answer, exit 0, cost n/a | 1 | 0 |
| partial-usage | Valid 200 with only input counter, configured rates | Fixture answer, exit 0, cost n/a | 1 | 0 |

The fallback control describes the released ORCHNES CLI policy; it is not a recommendation to replay arbitrary unauthorized or financial work. Genuine provider responses can involve side effects; health or HTTP class alone is not proof that a previous request did not execute.

The script checks the synthetic prompt doesn't appear in diagnostic output and rejects unexpected observed HTTP paths or auth. This does not certify all possible log data or prove network isolation of an arbitrary executable. Use only a known binary; the test harness itself binds loopback endpoints, passes a minimal child environment, and never invokes a real service.

Source baseline: [ORCHNES CLI v0.3.0](https://github.com/orchnesai/orchnes-cli/releases/tag/v0.3.0), [gateway retry and uncertain-outcome changes](https://github.com/orchnesai/orchnes-cli/pull/31), [HTTP semantics RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html). The included independent Python harness tests the released executable rather than claiming a prompt alone verifies behavior.

## Quantitative receipt contract

Fixture counters in complete responses are 3 input and 2 output tokens. Configured *synthetic* USD prices per million input/output tokens are 2/4 for the primary and 1/3 for the backup. The expected successful-call estimates are 0.000014 and 0.000009 respectively, even when a previous attempt failed. These rates are not prices charged by any real model. The observed successful endpoint and its reported tokens must match this fixture before the evaluator emits a numeric estimate.

Absent counters are represented as unknown; a partial response retains the known input counter but no total cost estimate. A valid explicitly reported zero is distinct from an absent counter. Failed requests may have had side effects or been billed: the receipt never estimates actual cost or total failed-attempt costs. A connection-refused primary has no listening endpoint, so the zero represents zero HTTP POSTs, not zero TCP connect attempts. The timing includes child startup and synthetic endpoint delays, not setup/teardown of the HTTP fixtures or real inference. Schema 2 retains failed/unverified trial counts and each case's measured latency distribution; no real model or hardware performance is implied.
