# Local AI testing and deployment

December 10, 2026 · Mac A and Mac B · Apple M5 Pro with 48 GiB unified memory each

The December 11 follow-up verified 512K standalone Hermes, SSD-backed expert budgets and longer Qwen4 inference over RDMA. This page records the December 10 deployment and its original 64K results. [Long-context follow-up](large-context-testing-and-hermes.md)

## Reports and evidence

| Report | Coverage |
|---|---|
| [Standalone model testing](solo-model-testing.md) | Nanbeige, Ornith 35B, Qwen4 with MTP disabled or enabled, Mac B's two-, three-, and four-draft experiments, the matched Unsloth and Splash tests, and Inkling and Laya. Includes input sizes, prefill, decode, first-token time, total request time, tool and coding checks, and raw evidence. |
| [Dual-Mac model testing](dual-model-testing.md) | Strict JACCL and link goodput, Ornith 122B pipeline vs tensor, Qwen4 in llama.cpp with solo/RDMA/TCP controls, and paired MTP4. Includes exact model pins, transport settings, cases that lacked a test, and raw evidence. |
| [Long-context follow-up](large-context-testing-and-hermes.md) | Per-Mac 64K–1M context sweeps, resident and SSD-backed experts, paired 128K Qwen4 RPC, and 512K Hermes acceptance and compaction. |
| [Production verification data](../results/hermes-deployment-verification.json) | Fresh raw timing samples, pass checks for both standalone defaults and the paired profile, and proof that both standalone services recovered after the paired run. |
| [Standalone research and source checks](single-mac-optimization-research.md) | Findings from all supplied links, Rapid-MLX and Merc preflights, and experimental candidates. |
| [Dual-Mac research and source checks](dual-mac-optimization-research.md) | Sharding engines, model fit, and candidates that remain outside the measured comparison. |

## Shared methodology

The reports distinguish inference microbenchmarks, streamed API tests, and Hermes workflow tests. Compare results in the same experimental group first. The Qwen4 runtime comparison used identical target GGUF shards, 649, 2,791, and 9,722 input tokens, and 128 output tokens. It measures the complete serving stack, including draft, Metal engine, cache format, and stream behavior. The Ornith pipeline vs tensor comparison uses one checkpoint and the same cable, with slight prompt-token differences from the per-request labels. The Qwen4 RPC microbenchmark and the paired chat API benchmark measure separate conditions.

1. **Record the test configuration.** List machine, runtime build, model and draft revisions, sharding mode, cache type, context and output caps, transport, run count, and whether the model is already loaded. Verify archive or checkpoint checksums when staging assets. Keep one model loaded per participating Mac and one request in flight for latency tests. Startup and model load are separate from timed inference.
2. **Warm the runtime, then measure the intended cache condition.** Submit a short untimed warm-up. Use distinct leading labels for the cold-prefix series and deliberately repeat a prefix for the warm series. Record server-reported cached input tokens. Compare actual input and output token counts alongside each time. Report median values for streamed tests and the measured means and standard deviations for the specified microbenchmarks.
3. **Separate prefill, decode, and task time.** Time to first token starts with client submission and ends with the first streamed content or reasoning delta. Client decode throughput uses the remaining output tokens divided by the time between the first and last content-bearing deltas. Total request time includes the completed stream. Server prefill throughput uses the server's prompt timing or prefill progress. Report draft counters separately. Hardware, cache state, tokenization, and engine streaming can change these metrics independently.
4. **Verify the route.** Inspect the loopback model listing for the expected ID and configured context. A claimed RDMA result must include successful strict JACCL ranks or an RPC RDMA handshake and nonzero Metal allocations on both Macs. Compare RPC RDMA with a forced TCP control using the same devices and layer split. A working Thunderbolt Bridge address alone establishes IP reachability.
5. **Verify behavior.** Send a structured tool call with known arguments, submit the tool result, and assert that the model uses the exact returned value. The Hermes delegation fixture distinguishes a parent file read from a delegated child file read and checks their exact values in the final response. The coding fixture measures the terminal and file workflow and checks the edit with the original visible tests and separate acceptance cases. Inspect the exact recall result at the measured context. Treat single-run fixture times as examples of task time, rather than a model capability score.
6. **Check after the test.** Record the report and raw samples, stop experimental servers, and confirm the intended background services and profile selections. A reported context limit describes configured capacity. Report the longest tested input separately. Compare standalone and paired models by task success as well as speed.

Only the production acceptance runs below exercise the actual selected standalone Hermes profile. Previous laboratory runs used separate profiles or temporary Hermes homes. The [benchmark and fixture source](../scripts/mac-ai-bench.py), [verification runner](../scripts/mac-ai-verify.py), and [runtime launcher](../scripts/mac-local-ai.sh) define the requests and acceptance checks.

## Standalone service and Hermes routing

The standalone service is a user LaunchAgent, `local.mac-ai.hermes-splash`, and serves `mac-ai-qwen4` from `http://127.0.0.1:8084/v1` on each Mac. It reuses the installed Unsloth `UD-Q4_K_XL` GGUF at `3260a77d6f04ad2a5b227b1915b6a1d148140fad`. Splash is pinned to 1.8.0 and its DFlash 2 BF16 draft is pinned to Inco's `c5a9152602aa9af9165e518f1df3aa09688217fe`. The installer checks SHA-256 for the runtime archive, draft config, and draft weights. The service runs text-only and offline. The original deployment used 65,536 tokens, INT8 KV, and a 4 GiB disk cache budget. The tested 512K setting uses a 24 GiB budget. [512K settings and acceptance](large-context-testing-and-hermes.md#hermes-configuration-and-verification) · [Pinned Splash build](https://github.com/incoai/splash/releases/expanded_assets/1.8.0) · [Pinned DFlash draft](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe)

Bare `hermes` uses the sticky `mac-ai-splash` profile. That profile sends the main model, delegation, and compression to the Mac's own loopback endpoint. `hermes -p mac-ai-splash` selects it explicitly. The Hermes gateway uses its own named profile. An already-running Desktop backend has its own session routing. The default change verified here is for bare Hermes CLI sessions.

```bash
# Each Mac, run these locally.
/Users/Shared/mac-local-ai/mac-ai-splash.sh status
hermes

# Restart the service if it was explicitly stopped.
/Users/Shared/mac-local-ai/mac-ai-splash.sh start

# Run the production checks again with a fresh report directory.
/Users/Shared/mac-local-ai/venv/bin/python /Users/Shared/mac-local-ai/mac-ai-verify.py \
  splash "$PWD/splash-verification" --active --throughput
```

The launcher's `rollback` command restores the previous sticky profile, stops the owned service, and takes its plist out of the login service directory. It retains the runtime files and the new named profile for reuse. The previous profile selection is saved before activation in `/Users/Shared/mac-local-ai/splash-state/previous-hermes-profile`. [Splash launcher and installer](../scripts/mac-ai-splash.sh)

When running a different standalone model on the same Mac, stop Splash first to free its model memory, then start it again when the other server exits.

## Production standalone verification

Both Macs completed the checks from their normal default Hermes profile after activation. The harness verified that the bare `hermes` config path matched `mac-ai-splash` before the native delegation and coding calls. Hermes edited a fresh repository fixture and passed the visible and independent tests on both machines.

| Check | Mac A | Mac B |
|---|---:|---:|
| Splash loopback alias and 65,536-token context | Pass | Pass |
| Structured API tool call and result round trip | Pass, 0.73 s | Pass, 0.80 s |
| Native Hermes parent tool call and delegation | Pass, 11.09 s | Pass, 36.97 s |
| Native coding with independent acceptance tests | Pass, 7.15 s | Pass, 25.11 s |
| Exact extended recall | Pass at 61,803 input, first token in 24.89 s | Pass at 61,802 input, first token in 29.24 s |

The coding and delegation times are individual workflow measurements, so they include tool and agent processing time. The performance figures below are medians of two streamed samples per size, with 128 generated tokens per sample. The test used the standard short fixture, which is shorter than the 649-token fixture in the earlier matched serving-stack comparison.

| Host | Actual median input tokens, short / medium / long | Prefill tok/s | First token, s | Decode tok/s | Total request, s |
|---|---:|---:|---:|---:|---:|
| Mac A | 429.5 / 2,825 / 9,753.5 | 1,995.13 / 2,727.93 / 2,723.84 | 0.218 / 1.039 / 3.589 | 232.18 / 221.83 / 240.45 | 0.766 / 1.613 / 4.117 |
| Mac B | 432 / 2,822.5 / 9,753.5 | 1,952.88 / 2,555.80 / 2,406.92 | 0.224 / 1.108 / 4.062 | 231.01 / 212.51 / 234.52 | 0.777 / 1.706 / 4.604 |

[Mac A acceptance checks](../results/deployment/primary/summary.json) · [Mac A samples](../results/deployment/primary/throughput.json) · [Mac B acceptance checks](../results/deployment/worker/summary.json) · [Mac B samples](../results/deployment/worker/throughput.json)

## Paired Ornith

Run the paired server on Mac A with the existing authorized Mac B SSH identity. The paired launcher temporarily unloads the managed Splash service on both Macs, starts the same JACCL Ornith 122B checkpoint, and reloads the services it paused when paired inference exits. Within a separate Mac A terminal, use `mac-ai-pair` for Hermes. The shell default still selects the standalone profile, whose endpoint is paused while the two GPUs run Ornith.

```bash
# On Mac A, in the existing workspace with the authorized SSH identity.
export MAC_AI_SSH_KEY="$HOME/.ssh/id_ed25519"
/Users/Shared/mac-local-ai/mac-local-ai.sh serve pair pipeline

# In a second Mac A terminal, while the paired server is running.
/Users/Shared/mac-local-ai/mac-local-ai.sh hermes-primary pair --profile mac-ai-pair
```

Use Control-C on the paired server to return to standalone service. If the paired launcher is forcibly killed or the cable disconnects during shutdown, confirm the paired rank processes have exited and run `mac-ai-splash.sh start` locally on the affected Mac. The dedicated RDMA addresses and the existing hostfile are documented in the setup guide. [Paired setup and troubleshooting](mac-local-ai-setup.md) · [Apple Thunderbolt RDMA technote](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)

### Post-deployment paired verification

Both JACCL ranks passed after the standalone promotion. The link measured **42.14 µs** for a 4 KiB round trip, **9.073 GB/s** from Mac A to Mac B, and **9.024 GB/s** in reverse. The paired launcher reported that it suspended each Splash service before starting both ranks. Through Mac A's installed `mac-ai-pair` profile, Ornith passed the structured tool round trip in **16.09 s**, native delegation in **26.32 s**, and the coding fixture with independent acceptance tests in **34.52 s**. Exact retrieval passed at **9,711 input tokens**.

| Paired Ornith pipeline | Actual median input tokens | Prefill tok/s | First token, s | Decode tok/s | Total request, s |
|---|---:|---:|---:|---:|---:|
| Short | 419.5 | 576.97 | 0.736 | 35.955 | 4.268 |
| Medium | 2,813.5 | 1,111.96 | 2.543 | 33.775 | 6.304 |
| Long | 9,742.5 | 1,219.37 | 8.052 | 30.270 | 12.252 |

After paired shutdown, both Macs again reported `mac-ai-splash` as their sticky default and listened only on their own `127.0.0.1:8084` for this deployment. The temporary paired listener on port 8081 closed. [Paired acceptance checks](../results/deployment/pair/summary.json) · [Raw paired samples](../results/deployment/pair/throughput.json) · [RDMA probe](../results/deployment/pair/rdma.json) · [Standalone restoration](../results/deployment/pair/standalone-restored.json)
