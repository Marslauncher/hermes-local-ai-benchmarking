# Qwen4 native Hermes workflows on two RTX 3090s

**Both hosts finished all seven tasks.** The [task rubrics](../../benchmarks/capability-showdown/README.md) awarded 669.5 of 700 points on Windows 3090 A and 676 of 700 on B. All 700 points were assessed on each host. Each task has 100 available points. These are workflow checks, separate from the [54-question intelligence pilot](dec22-qwen4-3090-32768.json).

Coding, agentic work, web search and SVG generation earned full marks on each host. The agentic task exercised native delegation on both systems. The web search task used fixture tools. SVG scoring assesses vector illustration. These tests do not establish live web access or raster image generation.

| Task | A points / 100 | B points / 100 | A decode (tok/s) | B decode (tok/s) | A wall time (s) | B wall time (s) | A tool errors (count) | B tool errors (count) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Coding | 100 | 100 | 108.37 | 108.61 | 261.93 | 184.85 | 1 | 1 |
| Agentic | 100 | 100 | 108.22 | 107.82 | 171.48 | 158.97 | 1 | 1 |
| Web search | 100 | 100 | 104.16 | 99.98 | 174.40 | 123.83 | 2 | 1 |
| Troubleshooting | 95 | 91 | 111.21 | 108.96 | 88.29 | 121.11 | 2 | 2 |
| Image generation (SVG) | 100 | 100 | 110.32 | 101.91 | 174.34 | 433.73 | 1 | 2 |
| Dashboards | 77 | 100 | 104.26 | 106.09 | 516.57 | 196.66 | 1 | 1 |
| Object design | 97.5 | 85 | 109.68 | 110.50 | 206.06 | 165.35 | 2 | 0 |

## What the checks found

On A, the dashboard missed the initial six-row check, the history graph check and the offline toggle. B passed every dashboard check. The first browser launch returned no test receipt on either host. A second, isolated offline browser check evaluated both original files without regenerating them. Both designs lost points for side walls and cable support, and B also missed the required dimensions. Both troubleshooting responses lost points on unnecessary network or driver changes. B received partial credit for supporting evidence.

Hermes requested Low reasoning. All 139 calls carried Low, passed the thinking template check and had matching provider marker counts. The two agentic tasks used one delegation apiece, with three child requests on A and two on B. All calls requested 32,768 generation tokens within 64,000 context tokens. Five B prompts left less than the full output allowance, but none stopped at the context boundary. One generation on A reached the cap during dashboard work. Neither host recorded a task timeout or repetition stop. Tool errors still count even when the agent recovers.

## Measurement details

The two machines ran the [Xylolabs 24GB-VRAM-FULL checkpoint](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF/tree/ab0db1d219ad7c6b5cc2893de2182edabf336d58) under llamAmpere v0.9.2 with SET_ROWS fallback, Q4_0 KV and no speculation. The runtime offloaded 41 of 41 layers and placed both embedding tables and KV on CUDA. CPU-mapped model buffers were also present, so full VRAM residency remains unverified. Hermes revisions differed. Each task ran once per host. Small differences cannot establish a memory or hardware advantage.

Wall time includes tools and other workflow overhead. The seven tasks took 26.55 minutes on A and 23.08 minutes on B in total. Decode measures provider generation only. The workflow allowed 7,200 seconds and 64 agent turns, with 3,600 seconds per provider request. Both supervisors closed their listeners and confirmed restoration.

[Per-criterion grades, measured tokens, request limits and exact revisions](dec22-qwen4-extended-native.json) · [Related Cascade-3 native trials](dec22-cascade3-native-audit.md)
