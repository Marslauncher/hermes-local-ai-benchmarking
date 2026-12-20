# Benchmark reproduction

Run these commands from the repository root on the supported Apple Silicon Macs. The scripts use synthetic fixtures and local inference. Run one model and one timed request at a time on each participating Mac. Use the setup guide to install the pinned base runtime and Qwen4 GGUF, and choose a test window without a competing inference service. The optional benchmark drivers create fresh directories under `benchmark-runs/`. Their downloaded assets go in `.bench-assets/`. [Setup guide](../docs/mac-local-ai-setup.md) · [Version pins and publisher assets](../docs/external-resources.md)

## Benchmark website

The GitHub Pages site serves `docs/` on `main`. Regenerate the benchmark tables, evidence index, and context comparison from the checked-in reports and raw results. The master table groups rates by workload and cache protocol and shows the actual input tokens and sample count.

```bash
python3 benchmarks/build-pages.py
python3 benchmarks/build-master-comparison.py
python3 -m http.server 8765 --bind 127.0.0.1 --directory docs
```

[Live benchmark website](https://marslauncher.github.io/hermes-local-ai-benchmarking/) · [Local preview](http://127.0.0.1:8765/)

Run the [repository coding workload](../docs/master-comparison-methodology.md#repository-coding-workload) against a single loopback inference server to compare decode, first-token latency, and static code and recall checks across context tiers.

## Matched Qwen4 serving stacks

The four cases share the same Qwen4 GGUF target. They measure 14-, 65-, and 230-function prompts with a 128-token output cap and two repeats per size. Each case warms its runtime, probes structured tool selection and writes the individual observations to JSON. `--recall` adds the extended-context recall fixture, and `--hermes` adds the tool-result round trip, delegation, and repository-editing tests in a temporary Hermes home. The experimental ports are loopback only.

```bash
bash scripts/mac-local-ai.sh install-llama
python3 benchmarks/fetch-models.py drafts --plan
python3 benchmarks/fetch-models.py drafts
```

The fetch helper uses the Hugging Face revisions, file sizes, and content digests in [model-manifest.json](model-manifest.json). Check the publisher archive digests against the external resources table before unpacking. Place the unmodified Splash archive's extracted `splash-1.8.0-arm64-macos26` directory in `.bench-assets/splash/`. Place the Unsloth archive's extracted `llama-b13121-mix-3cb2ae4` directory in `.bench-assets/unsloth-runtime/`. The upstream b13104 build comes from the regular install procedure. Use `--assets` and `--runtime` to override these paths. [Pinned vendor releases and checksums](../docs/external-resources.md)

```bash
python3 benchmarks/bench-qwen.py upstream-mtp4 unsloth-mtp4 unsloth-dflash2 splash-dflash2
python3 benchmarks/bench-qwen.py splash-dflash2 --recall --hermes
```

For the historical standalone four-draft validation, the wrapper copies the launcher into a scratch directory and changes its embedded draft depth from two to four. It runs the pinned Qwen4 suite with the standard cold-prefix workloads and isolated Hermes profiles. This covers the full-suite validation, while the separate three-arm tuning run in the report used repeated prefixes and different acceptance measurements. [Standalone report](../docs/solo-model-testing.md)

```bash
bash benchmarks/validate-mtp4.sh "benchmark-runs/mtp4-$(date +%Y%m%d-%H%M%S)"
```

## Inkling and Laya

The Inkling driver uses the original pinned checkpoint and Inco draft. It runs greedy baseline versus bundled DSpark, then a separate greedy baseline versus DFlash 2, with three trials and 128 generated tokens. It expects native arm64 Python on macOS and an `mlx-dspark` installation that supports Inkling. The Laya driver measures a local warmed 15-case routing fixture with 45 timed predictions. Use a separate Python environment for runtime package tests. [Model pins and upstream projects](../docs/external-resources.md)

```bash
python3 -m venv .bench-work/inkling
.bench-work/inkling/bin/python -m pip install 'mlx-dspark==0.21.4'
python3 benchmarks/fetch-models.py inkling --plan
python3 benchmarks/fetch-models.py inkling
python3 benchmarks/inkling-ab.py --cli .bench-work/inkling/bin/mlx-dspark

python3 -m venv .bench-work/laya
.bench-work/laya/bin/python -m pip install 'laya-mlx==0.12.0'
python3 benchmarks/fetch-models.py laya
.bench-work/laya/bin/python benchmarks/bench-laya.py
```

The `merc` fetch group is available for separate research on SSD-backed KV. The report records a runtime preflight and the publisher's inference measurements. [Research report](../docs/single-mac-optimization-research.md)

## Qwen4 llama.cpp RPC

The standalone controls work without a worker. The split cases require a second Mac you manage, a trusted noninteractive SSH connection, and the worker's private IPv4 address on the dedicated Thunderbolt interface. Install matching b13104 binaries. Configure the SSH alias through your normal OpenSSH settings, or pass `--ssh-key` with a local identity path. The helper refuses unknown SSH host keys, binds RPC to the one supplied worker interface and checks that the worker port is released after the run. The chat API always binds to loopback.

```bash
python3 benchmarks/rpc/run-split.py
python3 benchmarks/rpc/run-mtp.py

# Set both variables to the values configured for your authorized worker.
python3 benchmarks/rpc/run-split.py --peer "$SSH_PEER" --rpc-address "$WORKER_RDMA_IP" \
    --mode rdma --mode tcp
python3 benchmarks/rpc/run-mtp.py --peer "$SSH_PEER" --rpc-address "$WORKER_RDMA_IP" --split
```

The native microbenchmark isolates 512-token prefill and 128-token generation, three repetitions of each. Its split path uses a 1:1 layer allocation, Flash Attention and `q8_0` cache. TCP is forced with `GGML_RPC_NO_RDMA=1` on both endpoints. A split run checks the recorded transport and the nonzero local and remote Metal loads. The distinct MTP4 chat benchmark serves a 4,096-token window and uses three short synthetic prompts in each arm. It requires successful RDMA negotiation and nonzero speculative token acceptance. [Paired methods and raw results](../docs/dual-model-testing.md)

## Long context and SSD expert offload

Install the pinned standalone Splash service and run one benchmark server per Mac. Use fresh output directories. The driver temporarily pauses that Mac's Splash service, starts the benchmark on loopback, and restores the service when done. Its 1,048,576-token configuration measures growing and repeated synthetic prefixes at the 64K, 128K, 256K, 512K, and 1M tiers. The 131,072-token SSD comparison changes only the expert budget and uses the same 7.7K and 61.8K workloads in each arm. [Method, measured results, and limitations](../docs/large-context-testing-and-hermes.md)

### Qwen4 INT8 and NVFP4

Stage the pinned MLX weights and Qwen's compatibility tokenizer before timing. Copying the official tokenizer into the MLX directory lets Splash load the model offline with its data-only tokenizer path. The NVFP4 sweeps reuse the original GGUF INT8 prompts, one request lane, automatic memory placement, and the same Inco DFlash 2 draft.

```bash
assets="$PWD/.bench-assets"
python3 benchmarks/fetch-models.py qwen4-mlx --assets "$assets"
mlx="$assets/models/Qwen4-35B-A3B-oQ4e-mtp"
cp -R "$assets/models/Qwen4-35B-A3B/tokenizer-compat" "$mlx/"
run_dir=$(mktemp -d)
python3 benchmarks/long-context/splash-context-bench.py "$run_dir/gguf-int8" --kv int8
python3 benchmarks/long-context/splash-context-bench.py "$run_dir/gguf-nvfp4" --kv nvfp4
python3 benchmarks/long-context/splash-context-bench.py "$run_dir/mlx-nvfp4" --kv nvfp4 \
  --model-id mlx-community/Qwen4-35B-A3B-oQ4e-mtp --model-path "$mlx" \
  --model-revision b2ba2a33a33b9885ec2795ad418bcf54735499d1
```

### Expert budgets and Hermes context verification

```bash
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
python="$root/venv/bin/python"
run_dir=$(mktemp -d)
"$python" benchmarks/long-context/splash-context-bench.py "$run_dir/context" \
  --root "$root" --context 1048576
for cap in off 16G 12G; do
  "$python" benchmarks/long-context/splash-context-bench.py "$run_dir/experts-$cap" \
    --root "$root" --context 131072 --levels 8192 65536 --expert-memory "$cap"
done

bash scripts/install-hermes-context.sh 524288 int8 24G 393216
"$python" "$root/mac-ai-verify.py" splash "$run_dir/hermes" --active --context 524288 --throughput
config=$(hermes -p mac-ai-splash config path)
"$(brew --prefix hermes-agent)/libexec/bin/python3" scripts/hermes-context-smoke.py \
  "$config" "$run_dir/hermes/compaction.json"
```

For a source-managed Hermes installation, use its installed virtual-environment interpreter for the final command. Set `PYTHONPATH` to the Hermes checkout when the interpreter loads its modules from that checkout.

### Swift Hermes coding

Fetch the pinned Swift GGUF before measuring. The runner compares it with the installed stock Qwen4 GGUF on the same Splash 1.8.0 and Inco DFlash 2 runtime. It runs four tasks twice for each model in fresh Hermes homes with the same `low` reasoning setting. The runner pauses and restores the installed standalone service and verifies edits with independent tests. [Measured results](../docs/qwen4-nvfp4-and-swift.md#swift-hermes-coding-results)

```bash
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
assets="$PWD/.bench-assets"
python3 benchmarks/fetch-models.py swift-qwen4 --assets "$assets"
swift="$assets/models/Swift-Qwen4-35B-A3B-GGUF/Q4_K_M/Swift-Qwen4-35B-A3B-Q4_K_M-00001-of-00002.gguf"
hermes_cli="$HOME/.hermes/hermes-agent/.venv/bin/hermes"
run_dir=$(mktemp -d)
MAC_AI_ROOT="$root" "$root/venv/bin/python" benchmarks/swift/bench-swift-hermes.py \
  "$swift" "$run_dir/swift" --runtime-root "$root" --hermes "$hermes_cli" --host-label worker
```

Set `hermes_cli` to the direct installed executable for your Hermes distribution. For a source-managed install, use the virtual-environment executable shown above so that the launcher can resolve its dependencies with an isolated `HERMES_HOME`. The public result is `swift-hermes-coding.json` in the output directory.

### mlx-exl3

Use Apple Silicon and Python 3.12. The staged Qwen4 EXL3 preset downloads the five shards containing the language-model tensors, then reuses the pinned stock GGUF's IQ4_NL n-gram table. The runner checks the index and confirms attachment before taking measurements. It runs two modes on the same EXL3 weights with separate loopback servers, then restores the stock Splash service. [Results and runtime limits](../docs/mlx-exl3-testing.md)

```bash
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
assets="$PWD/.bench-assets"
runtime="$(mktemp -d)/mlx-exl3"
git clone https://github.com/Weschera/mlx-exl3.git "$runtime"
git -C "$runtime" checkout --detach 399ca6b02c6c5fda347d6d63cda7cd14bee5ba38
(cd "$runtime" && uv sync --locked --no-editable --extra dev --python 3.12)
python3 benchmarks/fetch-models.py exl3-qwen4 --assets "$assets"
ple="$root/models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf"
run_dir=$(mktemp -d)
"$runtime/.venv/bin/python" benchmarks/bench-exl3-qwen4.py "$run_dir/qwen4" \
  --runtime-root "$root" --model "$assets/models/Qwen4-35B-A3B-EXL3-2.5bpw" --ple "$ple"
```

Add `--hermes /path/to/direct/hermes` to test a local file read and native delegation on the MTP route. The test uses a temporary Hermes home. For the 1B smoke test, fetch `exl3-llama-smoke`, serve the staged model with `mlx-exl3 serve MODEL_PATH --host 127.0.0.1 --port 18184 --model-id exl3-llama-1b-smoke --speculative none --mem-limit-gb 4`, and pass the running server PID and an output filename to the [API smoke driver](exl3-api-smoke.py) as `python3 benchmarks/exl3-api-smoke.py results.json SERVER_PID`. The smoke driver also checks the configured production Splash window. Run `uv run --locked pytest -q -ra` in the pinned runtime checkout for the upstream suite.

### Paired Qwen4 long context

Install the same pinned llama.cpp b13104 binaries on both Macs. Set `SSH_PEER` to the trusted worker SSH target and `WORKER_RDMA_IP` to that Mac's dedicated Thunderbolt IPv4 address. The launcher pauses both standalone services, starts a 131,072-token Qwen4 slot on the coordinator's loopback API, and checks RDMA logs from both ranks before sending the 640-, 61.8K-, and 124.5K-class requests. It restores the paused services when finished. [Transport and buffer evidence](../results/long-context/paired-rdma-evidence.md)

```bash
bash benchmarks/long-context/test-qwen4-rdma-context.sh \
  "$SSH_PEER" "$WORKER_RDMA_IP" "$(mktemp -d)"
```

### Paired Ornith warm prefix cache

This test measures reuse when two requests share a 16,384- or 32,768-token ledger and change the question after it. Each arm runs two trials per size and records cached input, time to first token, decode, and exact-marker recall. The v2 control and candidate differ by one upstream commit. Both use the same Ornith checkpoint, MLX 0.32.5, a synchronized two-rank JACCL pipeline, BF16 KV, a single decode lane, 512-token prefill steps, ten prompt-cache entries, and a 4 GiB cache cap. The installed legacy reference uses MLX 0.32.4, 8-bit KV, and one cache entry. [Warm-cache report](../docs/paired-ornith-prefix-cache.md) · [MLX-LM PR #2154](https://github.com/ml-explore/mlx-lm/pull/2154)

Set up the paired Ornith route first. On the coordinator, stage the pinned sources and dependencies without changing the installed MLX 0.32.4 environment. Copy the resulting directory to the same absolute path on the worker. The checkout archives need a generated version module because they are loaded directly without a package build.

```bash
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
stage="$root/ornith-prefix-bench"
mkdir -p "$stage"
"$root/venv/bin/python" -m pip install --only-binary=:all: --target "$stage/v2-deps" \
  fastapi==0.167.0 uvicorn==0.56.0 pillow==13.0.0 pydantic==2.14.4
"$root/venv/bin/python" -m pip install --only-binary=:all: --target "$stage/mlx-0325" mlx==0.32.5
while read -r arm repository commit; do
  mkdir -p "$stage/$arm"
  curl -fL --retry 2 "https://codeload.github.com/$repository/tar.gz/$commit" \
    -o "$stage/$arm.tar.gz"
  tar -xzf "$stage/$arm.tar.gz" --strip-components=1 -C "$stage/$arm"
  printf '__version__ = "0.0.0+%s"\n' "${commit:0:7}" > "$stage/$arm/mlx_lm/_version.py"
done <<'PINS'
v2-base ml-explore/mlx-lm 3c5fda5c25b7a0822fbd5db7d4b9223a6f9a18ca
v2-pr mahimn01/mlx-lm 37aac53aa48d96e2d67d5afec6a69dc0f72e8628
PINS
cp benchmarks/long-context/run-ornith-v2.py "$stage/"
```

Run one arm at a time. The legacy launcher pauses and restores the installed Splash services. Before running either v2 arm, suspend Splash on both Macs with `"$root/mac-ai-splash.sh" suspend` and record which services were active. After stopping the last v2 arm, restore those services with `"$root/mac-ai-splash.sh" start`. `pair-check` verifies the link and prepares the trusted SSH wrapper.

```bash
# Legacy reference, in the coordinator's server terminal.
MAC_AI_PAIR_PORT=18181 bash scripts/mac-local-ai.sh serve pair pipeline

# Experimental server, in place of the legacy server. Repeat with v2-pr.
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
stage="$root/ornith-prefix-bench"
arm=v2-base
bash scripts/mac-local-ai.sh pair-check
runtime_path="$stage/$arm:$stage/v2-deps:$stage/mlx-0325"
PATH="$root/ssh-bin:$PATH" PYTHONPATH="$runtime_path" "$root/venv/bin/mlx.launch" \
  --backend jaccl --hostfile "$root/jaccl.json" --cwd "$root" \
  --env HF_HUB_OFFLINE=1 --env TRANSFORMERS_OFFLINE=1 \
  --env "PYTHONPATH=$runtime_path" -- \
  "$root/venv/bin/python" "$stage/run-ornith-v2.py" \
  --model "$root/models/ornith-06a57ab" --port 18181 --prompt-cache-size 10 \
  --pipeline-sync --cpu-rdma
```

With the selected server running, run the same client in another coordinator terminal. Set `arm` to `baseline`, `v2-base`, or `v2-pr` to match the server. The v2 wrapper keeps the measured context limit at 65,536 tokens.

```bash
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
arm=baseline
"$root/venv/bin/python" benchmarks/long-context/ornith-warm-cache.py \
  "benchmark-runs/ornith-prefix-$arm.json" --arm "$arm" \
  --model-path "$root/models/ornith-06a57ab" --port 18181 --repeats 2
```

For the fresh-server 32K comparison, restart each V2 arm and run the client with `--levels 32768 --repeats 1 --first-trial 2`. Save these measurements to separate files from the sequential suite.

## Paired Ornith and production verification

The production scripts also cover the strict JACCL collective, the 4 KiB and 8 MiB link probes, the pipeline versus tensor comparison, and the active deployment checks. To check an already launched Ornith API and named Hermes profile, use a fresh output directory for the verifier. [Dual-Mac deployment](../docs/local-ai-testing-and-deployment.md#paired-ornith) · [Shared methodology](../docs/local-ai-testing-and-deployment.md#shared-methodology)

```bash
scripts/mac-local-ai.sh pair-check
scripts/mac-local-ai.sh rdma-probe
MAC_AI_BENCH_REPEATS=2 scripts/mac-local-ai.sh test-pair \
    "benchmark-runs/ornith-$(date +%Y%m%d-%H%M%S)"

# Run after the paired endpoint and named profile are available.
python3 scripts/mac-ai-verify.py pair "benchmark-runs/pair-acceptance-$(date +%Y%m%d-%H%M%S)" --throughput
```
