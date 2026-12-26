# December 26 · Local inference follow-up

**The merged Muse v5 checkpoint finished 16 code repairs in 43.0% less total agent time than standard Muse, with 16 passes for each.** The merged model generated 61.7% fewer tokens, enough to offset a slower decode rate. In a separate batch benchmark, llama.blood won on decode speed while tuned llama.cpp finished short jobs sooner.

These are exploratory measurements on two independent 48 GiB M5 Pro Macs. The tasks and budgets differ across sections. A pass means the stated checks succeeded. The trials do not establish a general intelligence score, a new production recommendation or an alert against the previously qualified best.

[Download the sanitized measurements, versions and digests](../results/architecture-sweep/dec26-runtime-followup.json)

## Native Hermes · Muse Glimmer 1.5 30B

The first table combines the two hosts. The times cover all attempts, including failures. The second table separates the results by Mac.

| Configuration | Repairs passed (/16) | Delegations passed (/2) | Generated (tokens) | Agent time (s) | Decode (tok/s) | Tool calls | Time per pass (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Standard | 16 | 2 | 26,466 | 1,668.487 | 23.25 | 153 | 104.28 |
| Standard + LoRA 0.625 | 15 | 2 | 13,928 | 1,106.374 | 23.10 | 98 | 73.76 |
| **Merged v5** | **16** | **2** | **10,135** | **951.549** | 21.37 | **74** | **59.47** |

| Host | Configuration | Repairs passed (/8) | Generated (tokens) | Agent time (s) | Decode (tok/s) | Tool calls |
|---|---|---:|---:|---:|---:|---:|
| Mac A | Standard | 8 | 12,677 | 836.736 | 22.67 | 73 |
| Mac A | Standard + LoRA | 8 | 6,133 | 533.749 | 22.48 | 44 |
| Mac A | Merged v5 | 8 | 4,743 | 478.533 | 20.76 | 34 |
| Mac B | Standard | 8 | 13,789 | 831.751 | 23.82 | 80 |
| Mac B | Standard + LoRA | 7 | 7,795 | 572.625 | 23.62 | 54 |
| Mac B | Merged v5 | 8 | 5,392 | 473.016 | 21.93 | 40 |

Each Mac ran four synthetic Python repairs at seeds 3407 and 5801 per variant. The cases covered inventory reconciliation, cache expiry, dependency ordering and release summaries. A pass required an implementation change, preserved fixtures, no unexpected files, both visible and independent acceptance checks, a final answer and clean termination. Each configuration also had one separate delegation check on each Mac requiring a file read, one genuine child agent and the correct answer.

For each variant, sum the wall time, generated tokens and tool calls for all repair attempts, including the miss. Divide summed tokens by summed provider generation seconds for decode. Divide summed wall time by passes for time per pass. The two machines ran independently, so total agent time sums their work. Delegation contributes only to its own count. The first recorded API chunk can precede visible text.

**Miss retained.** On Mac B the separate adapter fixed the cache and passed both code checks, but the agent completed 18 parent calls without a final answer. The observer rejected the next call. Token accounting covers completed calls only. A separate repeat with 64 turns allowed finished in seven calls and 73.459 s. It remains outside the totals. The shorter repeat leaves the cause unresolved. No individual reply hit the token ceiling.

**Setup.** [Hermes Agent a6a70598](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) with [llama.cpp b13721](https://github.com/ggml-org/llama.cpp/releases/tag/b13721) on Metal, 65,536 context tokens, one slot, Q8_0 KV, Flash Attention, temperature 0.4 and top-p 1. The observer verified the Low request. The effective internal effort was not independently measured. The manual runs allowed 7,200 seconds per task, 18 parent calls and 1,536 tokens per reply. Keep these controls separate from longer-budget qualification. The [standard IQ2_XXS_S file](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-GGUF/tree/3ec0864baaf8e239f13e7801732d3edd099e5726) was 7.95 GB. The [adapter and merged v5 file](https://huggingface.co/AtomicChat/Muse-Glimmer-1.5-30B-Hermes-Agent-LoRA/tree/98fe93ac60dda994f222c76671d2d0a9fc649f0e) were 58.8 MB and 9.21 GB respectively. Different file sizes confound attribution to tuning alone. [Atomic Chat’s claim](https://x.com/atomic_chat_hq/status/2136505425885356072) concerns a different SWE-bench workload.

## Shared prompts · Llama 3.2 3B

Rates sum all streams. Times include prompt processing and 64 generation steps per stream. The engines used different prompt content, so these timings only compare equal input lengths.

| Host | Streams | Blood (tok/s) | Stock (tok/s) | Tuned (tok/s) | Blood (s) | Stock (s) | Tuned (s) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 1 | 99.9 | 88.4 | 92.5 | 3.97 | 2.04 | 1.95 |
| Mac A | 8 | 562.9 | 359.8 | 430.5 | 4.31 | 2.72 | 2.47 |
| Mac A | 16 | 744.6 | 427.7 | 513.6 | 4.66 | 3.69 | 3.26 |
| Mac B | 1 | 102.4 | 92.9 | 97.5 | 3.63 | 1.90 | 1.84 |
| Mac B | 8 | 573.6 | 373.1 | 448.3 | 3.89 | 2.57 | 2.33 |
| Mac B | 16 | 779.8 | 461.2 | 543.4 | 4.31 | 3.42 | 3.07 |

At 16 streams [llama.blood v0.1.0](https://github.com/Heman10x-NGU/llama.blood/tree/1c1bb466807239ca7fb8699cfc79a92ddbfe9e65) averaged 46.5 and 48.7 tok/s **per stream** on Mac A and B respectively. Both hosts decoded 44–45% faster in aggregate than the tuned reference. The additional prompt processing time exceeded the savings for 64-token replies. The CLI was 44.46 times smaller by the [reported comparison](https://x.com/yam1c6a/status/2136624665754001645) counting nine reference libraries and excluding model weights.

For each of three rounds per width, divide total generated tokens by measured decode seconds. Sum prompt processing and decode seconds within each round, excluding startup. The table shows the median of each metric. The 54 measurements used the same [Q4_0 checkpoint](https://huggingface.co/bartowski/Llama-3.2-3B-Instruct-GGUF/blob/5ab33fa94d1d04e903623ae72c95d1696f09f9e8/Llama-3.2-3B-Instruct-Q4_0.gguf), 3,072 shared tokens and 64 generation steps per stream. Stock and tuned use [llama.cpp b13707](https://github.com/ggml-org/llama.cpp/releases/tag/b13707). Tuned disables KV row batching with `LLAMA_KV_ROWS_DISABLE=1`. Blood generated from fixed text, while the reference used random token IDs. This comparison measures throughput at matched lengths. It provides no task accuracy score.

## Refract · Muse Glimmer 1.5 30B HINT8 on Mac B

**Cascade increased the short single-request rate by 83.8%.** On the longer repeat, it finished 24.7% sooner yet took 12.05 seconds longer to show the first text.

| Draft mode | Checks passed (/8) | Total (tok/s) | First token (ms) | First visible text (s) | Visible replies (/3) | Peak swap increase (MiB) |
|---|---:|---:|---:|---:|---:|---:|
| Off | 8 | 10.29 | 443 | 14.80 | 3 | 0.00 |
| Cascade | 8 | 18.92 | 291 | 4.83 | 2 | 748.31 |

The eight synthetic checks covered arithmetic, structured output, a word problem, tool invocation, its follow-up and three lookups. The three short writing requests used one server slot and a 192-token allowance including reasoning. Total throughput is the median of output tokens divided by wall time per request. The first token can be reasoning. Visible delay is the median only among requests returning text. One Cascade response had no visible output.

### Same first request with 3,072 tokens available

| Draft mode | Generated (tokens) | Reasoning (tokens) | Answer (words) | Time (s) | First visible text (s) | Total (tok/s) |
|---|---:|---:|---:|---:|---:|---:|
| Off | 1,528 | 144 | 1,151 | 148.02 | 14.64 | 10.32 |
| Cascade | 1,653 | 409 | 1,002 | 111.42 | 26.69 | 14.84 |

Both runs reused 198 cached input tokens and stopped normally. Both exceeded the 600-word target. These are single observations. Word counts measure length and provide no prose quality grade.

### Eight-slot server diagnostics

| Draft mode | Prompt chunk (tokens) | Lowest available (GiB) | Peak swap increase (MiB) | Result |
|---|---:|---:|---:|---|
| Off | 512 | 5.42 | 0.50 | 10.28 / 16.17 / 32.34 / 63.57 tok/s total at 1 / 2 / 4 / 8 streams |
| Cascade | 512 | 3.43 | 571.25 | Memory guard stopped the run. Last reply cut off after 20 tokens. Exclude the 19.52 tok/s median. |
| Cascade | 128 | 3.70 | 102.44 | 18.91 tok/s for one stream. Headroom prevented a second two-stream repeat. Wider rates remain unranked. |

Drafting off produced visible text in 44 of 45 short requests. A repeat of the affected four-request batch with 3,072 tokens available recovered the blank reply, but that stream spent 2,473 tokens on reasoning and reached the cap. Three completed normally. Memory readings are system-wide. Starting conditions differed, so chunk size alone cannot explain swap changes.

[Refract 0.5.12 experimental](https://github.com/CerebralCoding/refract/releases/tag/v0.5.12-experimental) served [HINT8](https://huggingface.co/CerebralCoding/Muse-Glimmer-1.5-30B-Refract-HINT8/tree/968207df5d0d654973568375b46a143a92ff3e82) over the direct API at 4,096 context tokens, i8 KV, one cached prefix, temperature zero and requested Low effort. The matched single-slot pair used 128-token prompt chunks. The [source post](https://x.com/CerebralCoding_/status/2136802628889637115) links a comparison on a 128 GiB M5 Max. The [MLX Serve checkpoint](https://huggingface.co/ddalcu/Muse-Glimmer-30B-MLX-Serve-8bit/tree/5a2fc3f2b1ceec002894a6e80976ed09c3364ede) names a different Muse generation and its estimated residency plus operating reserve exceeded available headroom. No matched MLX comparison or Mac A Refract measurement was obtained.

## Other experiments on Mac A

- **[Kiroku 1.4.12](https://github.com/GBMilady/kiroku/releases/tag/v1.4.12)** passed 13 of 14 synthetic offline memory checks. Vector-only retrieval ranked the correct paraphrase first at 0.5696, below the 0.58 cutoff. Hybrid retrieval returned the correct item first. The checks included persistence, edit conflicts, visibility and historical recall.
- **Image scaling** was separate from Kiroku. Public VideoToolbox processed synthetic 1080p to 4K frames at 553.2 fps BGRA and 512.0 fps NV12 over 120 measured frames after 12 warmups. Both overshot the test edge by five grey levels. A different sharpening test reached 178.0 fps. The [private scaler, zero ringing and power claims](https://x.com/gbmilady/status/2136336299485200797) remain unverified.
- **[llm.asm](https://github.com/alesha-pro/llm.asm/tree/1313f42c46f1d0a7242eca694bdd542f2fe74730)** passed six of six CPU instruction-emulation checks. No GPU inference ran. The documented engine requires UEFI or low-level Linux access. The [RTX 3090 throughput claim](https://x.com/superalesha/status/2136513494153629927) remains unverified.
