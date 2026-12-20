# Master context comparison

The [master table](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison) shows the recorded decode rate in tokens per second, the actual prompt size, and the number of samples contributing to each cell. Context labels identify the benchmark tiers. The token counts under each rate show what the model actually processed. The **Varied input** column holds workload aggregates that spanned several requests or lack recorded input counts.

## Matched workloads

Choose a workload in the table before comparing speeds. Each group shares a prompt fixture and cache protocol. Model tokenizers can produce different input counts for the same source text. Configuration and host columns show changes in runtimes, checkpoints, speculation, cache precision, and hardware. The table sorts within each workload. A dash marks a tier without a usable decode measurement. When a test reported a failure, the cell includes that reason.

The table highlights the fastest visible decode rate in each workload and input tier. Rates tied to two decimal places are highlighted together. A tier with one visible measurement is marked **Only rate**. The **Current best model** recommendation also considers verified Hermes tool use, delegation, code edits, and context recall. [Hermes deployment checks](local-ai-testing-and-deployment.md#production-standalone-verification) · [Long-context Hermes verification](large-context-testing-and-hermes.md#hermes-configuration-and-verification)

Short API and repository runs measure the streamed output interval after the first emitted token. Splash ledger sweeps report the median of growing and warm requests in the longer tiers. Warm Ornith tests keep cold and edited requests in separate groups. The llama.cpp generation microbenchmark reports the runtime's mean with zero input tokens. Engine aggregates from the Hermes coding suite have their own group.

Decode rate measures answer generation after prefill. Time to first token, exact recall, tool use, and task completion provide additional information in the linked raw results. For example, a 1M-tier run can maintain its decode rate while missing facts in the prompt.

Laya’s local routing test reports classification accuracy and latency. The hosted grading models contribute rubric scores through their provider APIs. Their reports use their respective task metrics. [Laya results](../results/laya/routing.json) · [Hosted grading method](hermes-capability-suite.md#blinded-adjudication)

[Standalone API method](solo-model-testing.md#methodology-and-acceptance-criteria) · [Splash context method](qwen4-nvfp4-and-swift.md#context-benchmark-method) · [Paired prefix method](paired-ornith-prefix-cache.md#workload-and-measurement) · [Hermes capability suite](hermes-capability-suite.md)

## Repository coding workload

[Open the matched repository coding results](https://marslauncher.github.io/hermes-local-ai-benchmarking/#master-comparison/repo-context).

The client sends the same inventory import bug fix to each local model through its chat API. The prompt includes the function to repair, the data contract, and an acceptance example. To grow the context, the driver adds synthetic Python source files, tests, and operational notes around those three parts. This exercises a repository-editing workload with reproducible inputs.

The client targets roughly 90% of each tier with headroom for the answer. It uses the server's counting endpoint where available and calibrates otherwise. Each request has a fresh leading nonce. The results preserve actual input and output tokens, any reported cache reuse, time to first token, decode rate, and wall time. The settings request thinking off, temperature zero, and a 384-token output cap. Rates require at least 32 output tokens.

Quality checks count the three cited record IDs and check whether the replacement parses as Python with the required function signature. These static checks show context retrieval and the shape of the proposed fix. The separate Hermes coding suites run independent correctness tests on edits.

Use a single warmed inference server on one Mac or one paired route. Supply each server's configured limit, and record which configuration was used. The client records failures and context-limit skips in the raw file.

```bash
python3 benchmarks/bench-repo-context.py \
  --endpoint http://127.0.0.1:8084 --model mac-ai-qwen4 \
  --levels 1K 3K 8K 10K 16K 32K 64K 128K 256K 512K 1M \
  --context-limit 512K --request-timeout 1200 \
  --out benchmark-runs/repo-context-qwen4.json
```

[Benchmark client](../benchmarks/bench-repo-context.py) · [Runtime setup and benchmark commands](../benchmarks/README.md)

## Swift context sweep

The Swift Q4_K_M GGUF uses the same Splash 1.8.0 build, Inco DFlash 2 draft, INT8 KV cache, and 1,048,576-token server limit as the stock GGUF INT8 ledger sweep. The driver tests the short control, the added 8K point, and the standard 64K through 1M tiers. Each longer tier pairs a growing ledger with an edited follow-up. The model catalog links both GGUF shards and the separately sourced draft.

On Mac A, Swift decoded at 106.55 tok/s at the 512K tier with 6/6 markers recovered. At the 1M tier, it decoded at 98.24 tok/s and recovered 3/6 markers. The 1M growing request used 996,109 input tokens and took 348.961 s to first token. Its edited follow-up reached the first token in 1.016 s. [Swift raw results](../results/long-context/primary-swift-int8.json)

```bash
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
swift="$PWD/.bench-assets/models/Swift-Qwen4-35B-A3B-GGUF/Q4_K_M/Swift-Qwen4-35B-A3B-Q4_K_M-00001-of-00002.gguf"
python3 benchmarks/long-context/splash-context-bench.py benchmark-runs/swift-context \
  --root "$root" --context 1048576 --levels 8192 65536 131072 262144 524288 1048576 \
  --model-id ukisai/Swift-Qwen4-35B-A3B-GGUF:Q4_K_M --model-path "$swift" \
  --model-revision 660ec6cb76afef682697c24d03c331ee2d9c0d05
```

[Native Hermes coding comparison](qwen4-nvfp4-and-swift.md#swift-hermes-coding-results) · [Swift checkpoint files](https://marslauncher.github.io/hermes-local-ai-benchmarking/#models/qwen4-swift-gguf)

## Paired repository coding runs

Before serving Ornith 122B, the two Macs verified a strict two-rank JACCL collective over their active Thunderbolt interfaces. The benchmark used a scratch copy of the legacy MLX-LM pipeline launcher with a 131,072-token serving cap and the deployed 8-bit KV policy. This allowed the 128K coding tier while retaining the full 384-token response budget.

The initial GPU-stream attempt hit a Metal watchdog during distributed RNG synchronization before timing began. The retry scheduled and evaluated JACCL collectives on CPU streams, including the initial reduction. The model forward pass still used both Metal GPUs and JACCL still carried traffic over Thunderbolt RDMA. The sequential retry timed seven tiers through 64K. At 128K, Metal ran out of memory in the distributed forward pass after reporting progress through 99,328 of 117,941 input tokens. The stream ended before enough usage was available to calculate decode throughput. The prefix-cache report documents the related CPU-stream workaround on the V2 server. [Paired setup](dual-model-testing.md#methodology-and-metrics) · [CPU-stream workaround](paired-ornith-prefix-cache.md#what-changed-between-arms) · [Initial watchdog report](../results/repo-context/paired-ornith122-gpu-watchdog.json)

For the retry, the scratch launcher's distributed initialization used the following wrapper after the strict rank check. The repository client then used `--context-limit 128K` and the same coding fixture. The launcher context cap was set in both the initial assignment and the mode-selection function.

```python
def on_cpu_stream(collective):
    def synchronized(*args, **kwargs):
        kwargs["stream"] = mx.cpu
        result = collective(*args, **kwargs)
        mx.eval(result)
        return result
    return synchronized

for name in ("all_sum", "all_gather", "send", "recv_like"):
    operation = getattr(mx.distributed, name)
    setattr(mx.distributed, name, on_cpu_stream(operation))
```

### Fresh paired Ornith at 128K

Both ranks restarted for a 128K-only retry. The retry kept 8-bit KV, disabled prompt retention between requests, and reduced prefill steps from 512 to 256 tokens. It processed 117,869 input tokens, reached the first token in 484.052 s, and decoded at 8.85 tok/s. It recovered all three record IDs and returned the required function signature. The sequential result and the fresh result retain their separate settings and outcomes. [Fresh 128K raw results](../results/repo-context/paired-ornith122-pipeline-131072-fresh.json) · [Sequential raw results](../results/repo-context/paired-ornith122-pipeline-131072.json)

### Qwen4 RPC comparison

The paired Qwen4 run used llama.cpp b13104, the stock Unsloth GGUF, MTP4, and Q8_0 KV with one 131,072-token slot. The launcher split layers 1:1 and confirmed RDMA negotiation at both ends with nonzero target KV buffers on each Mac. The coding workload used cold prompts and the same 384-token response cap as the standalone tests. At the 128K tier, the 117,885-token prompt reached the first token in 142.804 s and decoded at 80.24 tok/s with all three record IDs and the required function signature. [Raw paired coding results](../results/repo-context/paired-qwen4-rdma-mtp4.json) · [RPC launcher and transport method](large-context-offload-rdma.md#evidence-and-reproduction)
