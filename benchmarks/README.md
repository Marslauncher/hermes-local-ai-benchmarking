# Benchmark reproduction

Run these commands from the repository root on the supported Apple Silicon Macs. The scripts use synthetic fixtures and local inference. Run one model and one timed request at a time on each participating Mac. Use the setup guide to install the pinned base runtime and Qwen4 GGUF, and choose a test window without a competing inference service. The optional benchmark drivers create fresh directories under `benchmark-runs/`. Their downloaded assets go in `.bench-assets/`. [Setup guide](../docs/mac-local-ai-setup.md) · [Version pins and publisher assets](../docs/external-resources.md)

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

### Paired Qwen4 long context

Install the same pinned llama.cpp b13104 binaries on both Macs. Set `SSH_PEER` to the trusted worker SSH target and `WORKER_RDMA_IP` to that Mac's dedicated Thunderbolt IPv4 address. The launcher pauses both standalone services, starts a 131,072-token Qwen4 slot on the coordinator's loopback API, and checks RDMA logs from both ranks before sending the 640-, 61.8K-, and 124.5K-class requests. It restores the paused services when finished. [Transport and buffer evidence](../results/long-context/paired-rdma-evidence.md)

```bash
bash benchmarks/long-context/test-qwen4-rdma-context.sh \
  "$SSH_PEER" "$WORKER_RDMA_IP" "$(mktemp -d)"
```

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
