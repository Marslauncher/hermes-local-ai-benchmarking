# Local coding models for Hermes on Apple Silicon

Reproducible setup and benchmark results for two M5 Pro MacBook Pros with 48 GiB of unified memory each. Each Mac can run Qwen4 independently through Splash. A direct Thunderbolt 5 link lets the two Macs run Ornith 122B together with MLX and JACCL.

| Tested deployment | Decode across three streamed prompt sizes | Hermes verification |
|---|---:|---|
| Mac A, Qwen4 with Splash and DFlash 2 | 221.83–240.45 tok/s | Tool round trip, native delegation, coding, and exact recall at 61,803 input tokens |
| Mac B, Qwen4 with Splash and DFlash 2 | 212.51–234.52 tok/s | Tool round trip, native delegation, coding, and exact recall at 61,802 input tokens |
| Mac A + Mac B, Ornith 122B pipeline over strict JACCL | 30.27–35.96 tok/s | Tool round trip, native delegation, coding, and exact recall at 9,711 input tokens |

The tables report measured throughput for these workloads. The larger model uses a different checkpoint, engine, and decoding strategy. See the matched and historical comparisons for the appropriate controls. [Production verification samples](results/hermes-deployment-verification.json)

## Long-context results

The December 11 follow-up tested 64K, 128K, 256K, 512K, and 1M tiers on each Mac. Both passed all recall checks at **498,041 input tokens** while decoding at **112.34 and 116.49 tok/s**. Near 1M, both stayed within 25% of their 64K decode baseline and missed some recall identifiers. A 16 GiB SSD-backed expert budget freed about 4 GiB of fixed runtime memory with a 5–8% decode cost at 61.8K. The paired Qwen4 RPC test passed recall at **124,511 input tokens** over confirmed Thunderbolt RDMA. [Full report and result files](docs/large-context-testing-and-hermes.md)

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
