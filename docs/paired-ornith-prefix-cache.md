# Paired Ornith prefix-cache benchmark

December 11, 2026 · Two 48 GiB M5 Pro MacBook Pros · Thunderbolt 5 RDMA

## Results

**At a shared 16,384-token prefix, the PR cut median edited-follow-up time to first token from 33.18 s to 0.739 s against its matched V2 parent**, a **44.9×** speedup to first token. The installed Ornith route took 14.63 s on the same two edited questions, about **19.8×** the adapted candidate's latency. Both candidate follow-ups reused exactly 16,384 input tokens. The V2 builds returned byte-identical visible replies for all four 16K requests across cold and edited phases. Each scored 5/6 on the edited recall markers.

| Shared prefix (tokens) | Serving arm | Cold first token (s) | Edited first token (s) | Edited cached input (tokens) | Edited decode (tok/s) | Edited recall (found/total) |
|---:|---|---:|---:|---:|---:|---:|
| 16,384 | Deployed Ornith | 14.92 | 14.63 | 0 | 28.51 | 6/6 |
| 16,384 | V2 parent | 32.10 | 33.18 | 0 | 31.42 | 5/6 |
| 16,384 | **V2 with PR #2154** | 31.04 | **0.739** | **16,384** | 28.23 | 5/6 |
| 32,768 | Deployed Ornith | 35.17 | 32.90 | 0 | 23.29 | 3/6 |
| 32,768 | V2 parent | 89.86 | 88.25¹ | 0¹ | 11.17¹ | 3/3¹ |
| 32,768 | V2 with PR #2154 | Metal out of memory | — | — | — | — |

The table uses medians over two trials, except where marked. ¹ The V2 parent completed its first 32K edited request. Metal ran out of memory on the second edited request. The candidate reached the same allocator error on its first 32K cold request after finishing the 16K trials. These rows describe the sequential suite, which retains cache state across the two prefix sizes. [Deployed samples](../results/paired-ornith/warm-cache/legacy.json) · [V2 parent samples](../results/paired-ornith/warm-cache/v2-parent.json) · [V2 candidate samples](../results/paired-ornith/warm-cache/v2-pr.json)

### Fresh-server 32K repeat

Each V2 arm restarted before running the same 32,768-token trial and its edited follow-up. The PR reused the entire shared prefix and reached the first token **48.1×** faster. Total edited-request time fell from **61.541 s to 5.914 s**. The two arms returned byte-identical visible replies for both questions.

| Serving arm | Cold first token (s) | Edited first token (s) | Edited cached input (tokens) | Edited decode (tok/s) | Edited recall (found/total) |
|---|---:|---:|---:|---:|---:|
| V2 parent | 56.142 | 58.083 | 0 | 27.48 | 3/3 |
| **V2 with PR #2154** | 60.220 | **1.208** | **32,768** | 20.19 | 3/3 |

Fresh-run MLX allocator peaks were **34.60 / 34.60 GiB** on the primary and worker for the parent and **35.23 / 35.20 GiB** for the candidate. These are allocator high-water marks. The sequential suite had less memory headroom by the end of its runs. Both default Splash services resumed with a 524,288-token window, and the installed two-rank JACCL collective passed again after testing. [Parent fresh run](../results/paired-ornith/warm-cache/v2-parent-fresh-32k.json) · [Candidate fresh run](../results/paired-ornith/warm-cache/v2-pr-fresh-32k.json) · [Startup and memory evidence](../results/paired-ornith/warm-cache/runtime-evidence.json)

## What changed between arms

| Arm | MLX | MLX-LM source | Serving path | Attention KV | Prompt cache entries |
|---|---|---|---|---|---:|
| Deployed Ornith | 0.32.4 | Installed MLX-LM 0.32.2 | Original server, strict two-rank JACCL pipeline | 8-bit from token 1,024 | 1 |
| V2 parent | 0.32.5 | [Commit `3c5fda5`](https://github.com/ml-explore/mlx-lm/commit/3c5fda5c25b7a0822fbd5db7d4b9223a6f9a18ca) | `server_v2`, strict two-rank JACCL pipeline | Unquantized | 10 |
| V2 with PR #2154 | 0.32.5 | [Commit `37aac53`](https://github.com/mahimn01/mlx-lm/commit/37aac53aa48d96e2d67d5afec6a69dc0f72e8628) | `server_v2`, strict two-rank JACCL pipeline | Unquantized | 10 |

All arms used the same Ornith 1.5 122B MLX 4-bit checkpoint at `06a57aba4fbae218efc9716bcdf7d6b3035331c8`, a 65,536-token window, 512-token prefill steps, and a 4 GiB prompt-cache byte cap. Requests ran one at a time. The V2 parent is the candidate's immediate parent, so that comparison isolates the single-commit patch under the same runtime settings. Comparing the candidate with the deployed stack also includes the V2 engine, MLX version, communication scheduling, KV precision, and cache entry budget. The V2 batch-serving path needs mergeable KV caches. The deployed 8-bit cache class lacks that operation. [PR design and upstream benchmark](https://github.com/ml-explore/mlx-lm/pull/2154) · [PR changes](https://github.com/ml-explore/mlx-lm/pull/2154/files) · [Ornith checkpoint](https://huggingface.co/ornith-ai/Ornith-1.5-122B-MLX-4bit/tree/06a57aba4fbae218efc9716bcdf7d6b3035331c8)

Both unadapted V2 revisions hit the same Metal watchdog during the startup forward pass under MLX 0.32.4 and 0.32.5. A synchronized one-token probe with the legacy generation stream also hit the watchdog. The adapted launcher additionally schedules and evaluates JACCL send, receive, and gather on CPU streams to keep communication waits out of Metal command buffers. Model computations use the GPU, and JACCL still carries traffic over Thunderbolt RDMA. Both V2 arms use the same adaptation. [Related upstream JACCL timeout and workaround](https://github.com/ml-explore/mlx/issues/3207#critical-workaround-1-use-streammxcpu-for-all-sendrecv)

## Workload and measurement

Each trial sent a synthetic project ledger inside a single user message. The first request asked for a release checklist and the immediately following request used the same ledger with a changed question about rollback. The tokenizer verified exactly 16,384 or 32,768 common leading token IDs for each cold and edited pair. Formatted requests contained 16,452 or 32,836 tokens, respectively. Each trial used a new leading label and requested three exact identifiers from early, middle, and late records. The API requests used temperature zero, explicit thinking-off template settings, and up to 96 output tokens. Each arm warmed up the model with a separate short request before the timed trials.

Time to first token is client wall time to the first streamed output. Decode rate excludes that interval. Cached input tokens come from the server's final usage record. The result files preserve individual samples, the common-prefix hashes, and response-text hashes. The cold and edited questions differ, so recall markers provide a common check across both requests. Conditional cache behavior is measured separately from the earlier [cold-prefix Ornith benchmarks](dual-model-testing.md#inference-performance).

The installed pipeline served the legacy arm. Each V2 arm ran from an isolated extraction of the corresponding upstream source with identical dependency wheels and the same launcher. The wrapper sets strict JACCL, the API alias, and request limits. The compared upstream commits supply the cache and inference code. [Benchmark commands](../benchmarks/README.md#paired-ornith-warm-prefix-cache) · [Request fixture](../benchmarks/long-context/ornith-warm-cache.py) · [Isolated V2 launcher](../benchmarks/long-context/run-ornith-v2.py)
