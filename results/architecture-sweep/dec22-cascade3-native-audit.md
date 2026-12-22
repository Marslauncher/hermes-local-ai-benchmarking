# Cascade-3 on native Hermes tasks

**Hermes finished 3 of 14 workflows.** The seven tasks on each RTX 3090 used isolated synthetic files. We scored each saved artifact against its [task rubric](../../benchmarks/capability-showdown/README.md) independently of the exit status. On Windows 3090 A the SVG earned 100 points before a repetition stop. The object design workflow exited successfully but had no required design file. Neither host qualified for unattended delegation.

Both hosts used the [same Cascade-3 weights](https://huggingface.co/Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/9f05e941b64ea074ffef4bc4db71739ec5228a4d), llama.cpp b13589 CUDA 12.4 and a 64,000-token context. Startup logs showed all 53 layers, token embeddings and the KV cache on the GPU. Hermes revisions differed. Hermes requested Low, and template checks showed binary thinking on 500 requests and off on nine. These trials did not verify a distinct Low level or force a sampler. Keep the [direct 54-case sampling comparison](dec22-cascade3-sampling-final.json) separate.

Each task allowed 7,200 seconds and 64 agent turns. Each provider request allowed 3,600 seconds and requested 32,768 generation tokens. All inputs matched the rubric fixtures by hash. Each artifact could earn up to 100 points. Missing files receive no credit for the affected checks. Decode covers provider generation, while wall time covers the whole workflow. A dash means no completed decode timing.

| Host | Task | Hermes status | Artifact (points / 100) | Decode (tok/s) | Wall time (s) | Generation cap hits (calls) | Context cap hits (calls) | Repetition stop |
|---|---|---|---:|---:|---:|---:|---:|---|
| Windows 3090 A | Coding | incomplete | 0 | 174.36 | 218.41 | 0 | 0 | Yes |
| Windows 3090 A | Agentic | incomplete | 0 | 153.29 | 700.86 | 2 | 0 | No |
| Windows 3090 A | Web search | incomplete | 15 | 145.18 | 1024.50 | 2 | 3 | No |
| Windows 3090 A | Troubleshooting | incomplete | 57.5 | 141.91 | 977.06 | 0 | 0 | No |
| Windows 3090 A | Image generation (SVG) | incomplete | 100 | 155.15 | 915.27 | 1 | 0 | Yes |
| Windows 3090 A | Dashboards | incomplete | 0 | 176.38 | 86.47 | 0 | 0 | Yes |
| Windows 3090 A | Object design | complete | 0 | 152.86 | 629.39 | 1 | 1 | No |
| Windows 3090 B | Coding | incomplete | 10 | 136.53 | 1569.19 | 0 | 2 | No |
| Windows 3090 B | Agentic | incomplete | 25 | 144.27 | 1051.18 | 1 | 0 | No |
| Windows 3090 B | Web search | incomplete | 0 | — | 59.57 | 0 | 0 | Yes |
| Windows 3090 B | Troubleshooting | complete | 43.5 | 149.38 | 487.61 | 1 | 0 | No |
| Windows 3090 B | Image generation (SVG) | complete | 95 | 140.59 | 871.87 | 0 | 0 | No |
| Windows 3090 B | Dashboards | incomplete | 0 | 167.95 | 72.78 | 0 | 0 | Yes |
| Windows 3090 B | Object design | incomplete | 0 | 140.24 | 803.54 | 1 | 2 | Yes |

## Why tasks stopped

No workflow reached its time limit. Six hit the Hermes repetition detector. The provider recorded nine full 32,768-token stops and eight shorter stops at the 64,000-token context boundary. Of 509 requests, 502 reported usage and 258 of those had inputs above 31,232 tokens, leaving less than the requested output allowance. Multiple calls can stop in the same task. The provider also recorded six disconnected streams and one HTTP 400.

The coding artifact on Windows 3090 B earned 10 points for a parseable function. An import outside the evaluator’s approved list prevented the hidden checks from running. Its contract correctness is unknown. The preliminary probe showed child requests on A only. No child request appeared in any of the 14 scored workflows. Both supervisors confirmed listener closure and restoration before the next test.

[Per-task criteria, timing, token counts, observed limits and exact revisions](dec22-cascade3-native-audit.json)
