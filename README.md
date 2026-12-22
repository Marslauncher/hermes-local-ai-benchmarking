# Local coding models for Hermes on Apple Silicon

[Evening test results](results/architecture-sweep/dec21-evening-testing.md) · [Standalone continuation and RTX 3090 results](results/architecture-sweep/dec21-continuation.md) · [December 21 evening source sweep and ranked test leads](docs/dec21-evening-lead-sweep.md) · [Pinned qualification queue](benchmarks/architecture-sweep/dec21-evening-lead-queue.json). External claims await local measurement.

[19 Dec 2026 · Paired adapter and fleet controls](https://marslauncher.github.io/hermes-local-ai-benchmarking/paired-controls/) · [Method, pins and offline replay](docs/paired-controls/README.md). Partial coverage; separate from the seven-category comparison.

[Seven-category Hermes capability comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/) · Frontier cloud and standalone RTX 3090 models, matched task scores and timing.

Benchmark results and reproducible setup for two M5 Pro MacBook Pros with 48 GiB of unified memory each, tested independently and over Thunderbolt 5 RDMA.

[Browse the sortable benchmark tables on GitHub Pages](https://marslauncher.github.io/hermes-local-ai-benchmarking/) · [Master context comparison](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison) · [Model catalog](https://marslauncher.github.io/hermes-local-ai-benchmarking/#models)

[Reasoning modes](#qwen4-reasoning-modes-in-hermes) · [Runtime and checkpoint comparisons](#qwen4-runtime-and-checkpoint-comparisons) · [Context scaling](#standalone-context-scaling) · [NVFP4](#qwen4-nvfp4-at-512k-and-1m) · [Paired inference](#paired-inference-over-thunderbolt-5) · [SSD offload](#ssd-expert-offload) · [Setup](#standalone-setup)

[New inference upgrade benchmarks](docs/inference-watch.md) · [Optimization source sweep and tests](docs/optimization-paths.md) · [RTX 3090 placement and macOS optimization](docs/windows-placement-and-mac-optimization.md)

[Architecture sweep and pinned trial queue](https://marslauncher.github.io/hermes-local-ai-benchmarking/#architecture-sweep) · [Research and measured receipts](docs/architecture-sweep.md) · [Fleet benchmarks](https://marslauncher.github.io/hermes-local-ai-benchmarking/#fleet) · [Source update table](https://marslauncher.github.io/hermes-local-ai-benchmarking/source-watch/) · [Network dashboard lab](https://marslauncher.github.io/hermes-local-ai-benchmarking/fleet-dashboard/)

## Benchmark comparisons

### Qwen4 reasoning modes in Hermes

| Run | Reasoning | Suite score (/100) | Median wall (s) | Median first visible (s) | Visible answers (count) |
| --- | --- | ---: | ---: | ---: | ---: |
| Baseline | Off | 79 | 8.35 | 0.34 | 30/30 |
| Baseline | Low | 97 | 24.50 | 15.86 | 30/30 |
| Expanded | Off | 78 | 7.68 | 0.22 | 30/30 |
| Expanded | Low | 97 | 13.80 | 8.87 | 30/30 |
| Expanded | High / Medium alias | **99** | 31.50 | 20.70 | 30/30 |

Medium resolves to High on the tested Qwen4 checkpoint. The expanded run used 32,768 total output tokens and a 24,576-token thinking cap per request. [Per-prompt results and method](docs/hermes-capability-suite.md) · [Questions and answer keys](docs/hermes-capability-questions.md) · [All visible model answers](results/hermes-capability/answers/)

### Verified Hermes deployments

| Deployment | Configured window (tokens) | Short decode (tok/s)<br>~420 input tokens | Medium decode (tok/s)<br>~2,800 input tokens | Long decode (tok/s)<br>~9,750 input tokens |
|---|---:|---:|---:|---:|
| Mac A · Splash Qwen4 + DFlash 2 | **524,288** | 217.15 | 232.80 | 246.05 |
| Mac B · Splash Qwen4 + DFlash 2 | **524,288** | 250.31 | 211.84 | 226.19 |
| Mac A + Mac B · Ornith 122B JACCL pipeline | 65,536 | 35.96 | 33.78 | 30.27 |

Decode rates are medians. All three routes passed tool calls, native delegation, and coding tests. Splash and Ornith use different checkpoints and serving engines. [Mac A samples](results/long-context/primary-throughput.json) · [Mac B samples](results/long-context/worker-throughput.json) · [Paired Ornith samples](results/deployment/pair/throughput.json) · [512K verification](docs/large-context-testing-and-hermes.md#hermes-configuration-and-verification)

### Qwen4 runtime and checkpoint comparisons

Splash and `mlx-exl3` are serving runtimes. Unsloth supplied the stock Qwen4 GGUF and the b13121 mix build. Swift is a Qwen4 checkpoint variant. DFlash 2 and MTP4 are speculative decoding configurations. Each table records the checkpoint, workload, and settings that were compared.

#### Matched Qwen4 runtimes

Mac A ran the same stock Unsloth `UD-Q4_K_XL` GGUF with thinking Off, two repeats per input size, and 128 output tokens per sample. MTP4 used a four-token draft.

| Serving stack | Median decode (tok/s)<br>649 input tokens | Median decode (tok/s)<br>2,791 input tokens | Median decode (tok/s)<br>9,722 input tokens | Median first token (s)<br>9,722 input tokens | Median total time (s)<br>9,722 input tokens |
|---|---:|---:|---:|---:|---:|
| llama.cpp b13104 · MTP4 | 103.23 | 99.97 | 95.50 | 10.455 | 11.786 |
| Unsloth b13121 mix · MTP4 | 111.33 | 101.39 | 102.93 | 10.080 | 11.314 |
| Unsloth b13121 mix · DFlash 2 | 155.34 | 130.24 | 136.86 | 10.177 | 11.105 |
| **Splash 1.8.0 · DFlash 2** | **232.73** | **212.01** | **218.70** | **3.538** | **4.120** |

Within Unsloth b13121 mix, DFlash 2 raised decode throughput by 28–40% over MTP4. At 9,722 input tokens, total time fell by 1.8% because prefill dominated. Splash led both decode and total time at every matched size. The DFlash 2 stacks used different drafts, with a Q4_K_M sidecar for Unsloth and Inco’s BF16 draft for Splash. [Matched test, settings, and raw samples](docs/solo-model-testing.md#matched-qwen-serving-stack-comparison-on-mac-a) · [MTP depth tuning](docs/solo-model-testing.md#mac-b-draft-depth-tuning)

#### Swift Qwen4 on Hermes

On Mac B, the stock and Swift GGUFs ran the same four coding fixtures twice using Hermes Low, Splash 1.8.0 with DFlash 2, INT8 KV, and a 524,288-token window.

| Checkpoint | Coding trials (passed/attempted) | Native delegation (passed/attempted) | Total agent wall time (s) | Generated tokens (count) | Engine decode (tok/s) |
|---|---:|---:|---:|---:|---:|
| Stock Qwen4 · UD-Q4_K_XL | 8/8 | 2/2 | 234.55 | 22,747 | 162.70 |
| Swift Qwen4 · Q4_K_M | 8/8 | 2/2 | **214.80** | **20,282** | 158.34 |

Swift completed the fixture set 8.4% sooner. It generated 10.8% fewer tokens and made 65 model requests, compared with 74 for stock. [Task breakdown, settings, and raw results](docs/qwen4-nvfp4-and-swift.md#swift-hermes-coding-results)

#### Qwen4 EXL3 on Mac A

The `mlx-exl3` test used the separate Qwen4 EXL3 2.5 bits-per-weight checkpoint, thinking Off, and a 192-token response limit. Each size has one observation per setting. The native MTP arm used a two-token draft.

| Input (tokens) | Ordinary decode (tok/s) | Native MTP decode (tok/s) | Ordinary first token (s) | Native MTP first token (s) |
|---:|---:|---:|---:|---:|
| 921 | 73.65 | 90.79 | 1.739 | 1.869 |
| 7,481 | 63.55 | 84.03 | 10.009 | 16.372 |
| 58,936 | 39.33 | 54.73 | 88.542 | 137.590 |

At 58,936 input tokens, MTP improved decode by 39.2% and increased total request time from 93.41 to 141.08 s. Both modes recovered all three markers at each size. Peak MLX process allocation was 16.82 GiB for ordinary decode and 15.84 GiB with MTP. The MTP route also passed Hermes file access and native delegation. [EXL3 setup, raw results, and Hermes checks](docs/mlx-exl3-testing.md)

### Standalone context scaling

**512K was the largest tier with full recall on both Macs in the INT8 baseline.** At 498,041 input tokens, both Macs stayed within 3% of their 64K decode baselines. The warmed prompts produced their first tokens in 0.39–0.56 seconds.

| Window tier (tokens) | Actual input (tokens) | Mac A decode (tok/s) | Mac B decode (tok/s) | Exact recall (found/total)<br>Mac A · Mac B |
|---|---:|---:|---:|---:|
| 64K | 61,760 | 114.91 | 113.81 | 6/6 · 6/6 |
| 128K | 124,490 | 123.55 | 110.99 | 6/6 · 6/6 |
| 256K | 249,007 | 123.68 | 114.37 | 6/6 · 6/6 |
| **512K** | **498,041** | **112.34** | **116.49** | **6/6 · 6/6** |
| 1M | 996,109 | 112.22 | 99.23 | 5/6 · 3/6 |

Decode is the median of the growing and warm requests. Recall counts three markers per request. At 512K, growing the prefix took 138–210 seconds to first token. [Full timings, memory, and recall](docs/large-context-testing-and-hermes.md#standalone-context-sweep)

### Qwen4 NVFP4 at 512K and 1M

| Serving target | Window tier (tokens) | Actual input (tokens) | Mac A decode (tok/s) | Mac B decode (tok/s) | Exact recall (found/total)<br>Mac A · Mac B |
|---|---:|---:|---:|---:|---:|
| GGUF · INT8 | 512K | 498,041 | 112.34 | 116.49 | 6/6 · 6/6 |
| GGUF · NVFP4 | 512K | 498,041 | 111.22 | 106.12 | 6/6 · 6/6 |
| MLX · NVFP4 | 512K | 498,041 | 97.53 | 100.94 | 6/6 · 6/6 |
| GGUF · INT8 | 1M | 996,109 | 112.22 | 99.23 | 5/6 · 3/6 |
| GGUF · NVFP4 | 1M | 996,109 | 109.92 | 108.14 | 4/6 · 4/6 |
| MLX · NVFP4 | 1M | 996,109 | 85.17 | 95.81 | 4/6 · 4/6 |

NVFP4 reduced target KV page size by 42%. MLX reduced planned fixed runtime memory from 25.17 to 22.29 GiB. Every configuration passed all recall checks at 512K. [All five context tiers, memory, latency, and raw results](docs/qwen4-nvfp4-and-swift.md)

### Paired inference over Thunderbolt 5

**Dual Thunderbolt 5 transport (December 18):** strict MLX/JACCL 0.33.0 recorded 16.46 GB/s forward and 16.36 GB/s reverse at 16 MiB, +84.73% and +82.27% versus the faster matched single-cable controls. [Dual-link comparison and methodology](https://marslauncher.github.io/hermes-local-ai-benchmarking/dual-tb5/) · [Raw samples from both ranks](results/dual-tb5-2026-12-18/receipt.json). The test measured transport throughput.

| Ornith 122B sharding | Median decode (tok/s)<br>~420 input tokens | Median decode (tok/s)<br>~2,800 input tokens | Median decode (tok/s)<br>~9,750 input tokens |
|---|---:|---:|---:|
| **JACCL pipeline** | **35.78** | **35.35** | **30.53** |
| JACCL tensor | 25.08 | 24.70 | 20.99 |

Pipeline had lower median completion time at all three sizes. Tensor reached the first token sooner on the short and medium requests. [Paired sharding comparison](docs/dual-model-testing.md#ornith-15-122b-over-jaccl)

#### Ornith shared-prefix follow-ups

| Shared prefix (tokens) | Deployed first token (s) | V2 parent first token (s) | PR #2154 first token (s) | PR cached input (tokens) |
|---:|---:|---:|---:|---:|
| 16,384 | 14.63 | 33.18 | **0.739** | **16,384** |
| 32,768 | 32.90 | 58.08 | **1.208** | **32,768** |

The V2 builds returned identical visible replies for the matched tests. The 32K V2 values come from one fresh-server repeat per build after both builds hit Metal memory limits in the sequential suite. [Warm-cache benchmark, setup differences, and samples](docs/paired-ornith-prefix-cache.md)

| Qwen4 MTP4 over RDMA<br>Input (tokens) | Time to first token (s) | Decode (tok/s) | Exact recall (found/total) |
|---:|---:|---:|---:|
| 669 | 0.912 | 87.61 | 3/3 |
| 61,809 | 71.335 | 86.30 | 3/3 |
| **124,511** | 149.047 | 78.04 | **3/3** |

The Qwen4 RPC test used a 131,072-token slot with layers and their KV cache split across the Macs. [Long-context RPC methods](docs/large-context-testing-and-hermes.md#combining-the-macs-over-thunderbolt-5) · [Solo, RDMA, and TCP controls](docs/dual-model-testing.md#qwen4-35b-a3b-over-llamacpp-rpc) · [Transport evidence](results/long-context/paired-rdma-evidence.md)

### SSD expert offload

| Routed expert budget (GiB) | Fixed runtime memory (GiB) | Mac A decode (tok/s)<br>Change vs. resident (%) | Mac B decode (tok/s)<br>Change vs. resident (%) |
|---|---:|---:|---:|
| All resident | 25.16 | 117.50 | 118.59 |
| **16** | **21.19** | 111.15 (−5.4%) | 109.25 (−7.9%) |
| 12 | 17.19 | 97.61 (−16.9%) | 87.23 (−26.4%) |

Decode rates are medians at 61.8K input tokens. Both Macs passed all recall checks at every expert budget. [Cold and warm timings, memory, and file reads](docs/large-context-testing-and-hermes.md#local-ssd-expert-offload)

## Reports and sources

- [Shared methodology, live verification, and rollback](docs/local-ai-testing-and-deployment.md)
- [Standalone comparisons](docs/solo-model-testing.md), including Nanbeige, Ornith 35B, four Qwen serving stacks, MTP depth, Inkling, and Laya
- [Dual-Mac comparisons](docs/dual-model-testing.md), including Ornith pipeline and tensor modes, JACCL measurements, and the Qwen4 RPC controls with and without speculation
- [SSD offload and RDMA cache placement](docs/large-context-offload-rdma.md), including measured expert streaming and cache allocations on each rank
- [External resources and pinned dependencies](docs/external-resources.md), including upstream projects, model cards, release assets, and the original public posts
- [Original setup guide](docs/mac-local-ai-setup.md) and [standalone research](docs/single-mac-optimization-research.md)

## Standalone setup

Run these commands from a native Apple Silicon Terminal in the checkout. Install Homebrew and Hermes Agent first. Splash 1.8.0 needs macOS 26.4 or later. The tested Macs ran macOS 27.2.1. Install and start the LaunchAgent under the account that will run Hermes. [Homebrew](https://brew.sh/) · [Hermes setup](https://hermesagent.com/docs/user-guide/) · [Splash 1.8.0](https://github.com/incoai/splash/releases/tag/1.8.0)

```bash
export MAC_AI_ROOT=/Users/Shared/mac-local-ai
bash scripts/mac-local-ai.sh install
for file in mac-local-ai.sh mac-ai-bench.py mac-ai-splash.sh mac-ai-verify.py; do
  install -m 700 "scripts/$file" "$MAC_AI_ROOT/$file"
done
"$MAC_AI_ROOT/mac-local-ai.sh" fetch qwen4

assets_dir=$(mktemp -d)
draft_revision=c5a9152602aa9af9165e518f1df3aa09688217fe
curl -fL --retry 2 https://github.com/incoai/splash/releases/download/1.8.0/splash-1.8.0-arm64-macos26.tar.gz \
  -o "$assets_dir/splash.tar.gz"
for file in config.json model.safetensors; do
  curl -fL --retry 2 "https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/resolve/$draft_revision/$file" \
    -o "$assets_dir/$file"
done
"$MAC_AI_ROOT/mac-ai-splash.sh" install "$assets_dir/splash.tar.gz" "$assets_dir"
"$MAC_AI_ROOT/mac-ai-splash.sh" start
"$MAC_AI_ROOT/mac-ai-splash.sh" activate
# On a tested 48 GiB configuration, apply the measured 512K Hermes profile.
bash scripts/install-hermes-context.sh 524288 int8 24G 393216
hermes
```

The installer verifies the release archive and both draft files before use. The `activate` command selects `mac-ai-splash` as the sticky default for bare `hermes` sessions and records the prior selection. This profile routes inference, delegation, and compression to loopback at `127.0.0.1:8084`. The context installer applies the 524,288-token window with a 393,216-token compaction trigger and backs up the previous configuration. `mac-ai-splash.sh rollback` restores the prior profile selection and stops the login service. Gateway and already-open Desktop sessions have their own routing. [Service lifecycle](docs/local-ai-testing-and-deployment.md#standalone-service-and-hermes-routing)

Re-run API, native delegation, coding, performance, and exact-recall checks with a new output directory.

```bash
"$MAC_AI_ROOT/venv/bin/python" "$MAC_AI_ROOT/mac-ai-verify.py" \
  splash "$(mktemp -d)" --active --throughput
```

## Paired setup over Thunderbolt 5

Enable RDMA over Thunderbolt on both Macs and connect them directly. Enable Remote Login on the worker. Use an existing SSH destination, authenticate with your SSH key or agent, and verify the worker's host key before running the scripts. Use the same absolute runtime root on both Macs. The example uses a spare `10.42.0.0/30` subnet for the physical RDMA interfaces. Set `MAC_AI_LINK_PREFIX` to a different free three-octet prefix if needed. The alias configuration retains the existing SSH path. [Apple RDMA setup](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt) · [MLX distributed](https://ml-explore.github.io/mlx/build/html/usage/distributed.html)

```bash
# Run on Mac A. Replace the example with your trusted worker SSH destination.
export MAC_AI_WORKER_SSH="operator@mac-b.local"
export MAC_AI_LINK_PREFIX=10.42.0
# Optional when SSH cannot select the right key automatically.
# export MAC_AI_SSH_KEY="$HOME/.ssh/id_ed25519"

bash scripts/mac-local-ai.sh fetch pair
bash scripts/mac-local-ai.sh worker-install
bash scripts/mac-local-ai.sh worker-config
bash scripts/mac-local-ai.sh pair-check
bash scripts/mac-local-ai.sh rdma-probe
bash scripts/mac-local-ai.sh hermes-setup pair
bash scripts/mac-local-ai.sh serve pair pipeline
```

In a second Mac A terminal, use `bash scripts/mac-local-ai.sh hermes-primary pair`. The paired launcher unloads the managed Splash services while Ornith runs, then reloads the services it paused when the paired server exits. The pair uses approximately 69.6 GB of checkpoint storage on each Mac, with separately allocated weights and caches in memory. [Paired operation and test details](docs/local-ai-testing-and-deployment.md#paired-ornith)

## Benchmark files

- `scripts/` holds the setup, model-serving, benchmark, Splash service, and Hermes acceptance entry points.
- `benchmarks/` contains the focused matched-runtime, draft tuning, Inkling, Laya, and llama.cpp RPC drivers. See [benchmark reproduction](benchmarks/README.md) for their dependencies and controls.
- `results/` contains the numerical samples, summarized preflights, and selected RPC transport evidence. Host labels and addresses in the reports are examples. Model archives and weights are linked to their original publishers and retain their upstream terms.

Run the full benchmark suite on isolated servers and scratch repositories. The published coding fixture checks visible and independent tests. The recorded test inputs are synthetic, and the data includes per-request context size, prefill, decode, end-to-end time, and pass status where tested.

The offline tests cover portable SSH and RDMA setup, worker installation, and the response contracts for Splash and llama.cpp.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```
