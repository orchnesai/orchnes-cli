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
