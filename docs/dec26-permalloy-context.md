# Permalloy IQ3 on two 48 GiB M5 Pro Macs

**Start with Exact and Low reasoning at 256K for long, structured tasks.** Both Macs found 12/12 records, made 2/2 exact edits, matched the complete answer twice and passed both Hermes tasks. With 248,805 input tokens, decode reached 248.87 and 254.12 tok/s. Peak server footprint was 23.91 GiB on each Mac. The systems wrote 1.125 and about 1.06 MiB of pages to swap. The first request took about 164–170 seconds to start answering. A follow-up using the same ledger started in about a second.

**For shorter work, use 128K.** With Low, Exact decoded at 293.93 and 302.65 tok/s. The initial wait fell to 68–71 seconds. For strict text output, Off matched both complete references at 128K. Low found all the records and made both edits but produced one whole-response mismatch per run.

**Use 512K only when the task needs a single large input.** Exact with Low kept full recall and both correct edits. Its tuned 512K rate fell about 29–30% from the matched 64K control. The fresh request took over seven minutes to its first token. Changing the question against an intact prefix took about 1.5 seconds. With 8,192 tokens reserved for the reply, Exact passed both Hermes checks on both Macs with zero swap writes in those runs. The first Fast attempt with the smaller reservation on Mac B still stopped for swap growth.

[All measurements](../results/architecture-sweep/dec26-permalloy-context.json) · [Long-context test](../benchmarks/architecture-sweep/permalloy-context.py) · [Runtime patch](../benchmarks/architecture-sweep/permalloy-context.patch) · [Earlier 64K capability tests](dec26-permalloy.md)

## Throughput and answer quality

Each Mac ran independently on its own 48 GiB of memory. For each reasoning level the rate is the median of two requests, one fresh and one with a shared prefix and different target records. The edits favor prompt copying. For estimates of original coding work, see the [earlier generation tests](dec26-permalloy.md). A dash means no completed measurement. Interrupted trials remain in the results.

- **Recall** counts exact record ID and code pairs across two disjoint sets of six. A duplicate or conflicting answer for an ID earns no credit.
- **Edits** counts a correct 18-function rename with the required whitespace at the end of each answer.
- **Strict** counts complete answers matching the ordered reference, separator and edit after trimming exterior whitespace. A response can contain all correct records and a correct edit and still have extra text or spacing.
- **Hermes** counts two separate short jobs at the indicated configured window, delegation and code repair. Those jobs use Low. The long ledger tests call the engine directly.
- **Peak** is sampled server physical footprint. **Swap out** counts new system-wide pages swapped out during that server run, including all its tested efforts and Hermes jobs.

| Mac | Window (tokens) | Profile | Build | Off (tok/s) | Off recall (/12) | Low (tok/s) | Low recall (/12) | Low edits (/2) | Low strict (/2) | Hermes (/2) | Peak (GiB) | Swap out (MiB) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | Exact | Tuned | 300.31 | 12/12 | 298.84 | 12/12 | 2/2 | 2/2 | 2/2 | 18.94 | 0.00 |
| Mac B | 64K | Exact | Tuned | 308.83 | 12/12 | 309.16 | 12/12 | 2/2 | 2/2 | 2/2 | 18.94 | 1.12 |
| Mac A | 64K | Fast | Tuned | 292.24 | 12/12 | 312.53 | 12/12 | 2/2 | 2/2 | 2/2 | 18.86 | 0.56 |
| Mac B | 64K | Fast | Tuned | 301.97 | 12/12 | 323.90 | 12/12 | 2/2 | 2/2 | 2/2 | 18.86 | 0.00 |
| Mac A | 128K | Exact | Tuned | 281.03 | 12/12 | 293.93 | 12/12 | 2/2 | 1/2 | 2/2 | 20.60 | 0.00 |
| Mac B | 128K | Exact | Tuned | 293.83 | 12/12 | 302.65 | 12/12 | 2/2 | 1/2 | 2/2 | 20.60 | 0.50 |
| Mac A | 128K | Fast | Tuned | 284.21 | 12/12 | 275.97 | 12/12 | 2/2 | 1/2 | 2/2 | 20.51 | 0.50 |
| Mac B | 128K | Fast | Tuned | 286.71 | 12/12 | 287.92 | 12/12 | 2/2 | 1/2 | 2/2 | 20.51 | 0.00 |
| Mac A | 256K | Exact | Tuned | 252.91 | 11/12 | 248.87 | 12/12 | 2/2 | 2/2 | 2/2 | 23.91 | 1.12 |
| Mac B | 256K | Exact | Tuned | 259.27 | 11/12 | 254.12 | 12/12 | 2/2 | 2/2 | 2/2 | 23.91 | 1.06 |
| Mac A | 256K | Fast | Tuned | 248.18 | 11/12 | 250.75 | 12/12 | 2/2 | 2/2 | 2/2 | 23.83 | 0.81 |
| Mac B | 256K | Fast | Tuned | 251.44 | 11/12 | 250.11 | 12/12 | 2/2 | 2/2 | 2/2 | 23.83 | 0.00 |
| Mac A | 512K | Exact | Tuned | 205.46 | 6/12 | 213.29 | 12/12 | 2/2 | 1/2 | 2/2 | 30.54 | 51.31 |
| Mac B | 512K | Exact | Tuned | 211.27 | 6/12 | 215.19 | 12/12 | 2/2 | 1/2 | 2/2 | 30.55 | 10.56 |
| Mac A | 512K | Exact | 8K reply | — | — | 197.10 | 12/12 | 2/2 | 1/2 | 2/2 | 30.14 | 0.00 |
| Mac B | 512K | Exact | 8K reply | — | — | 207.89 | 12/12 | 2/2 | 1/2 | 2/2 | 30.15 | 0.00 |
| Mac A | 512K | Exact | 512 rows | 207.83 | 8/12 | 210.77 | 11/12 | 2/2 | 0/2 | 2/2 | 30.03 | 0.00 |
| Mac B | 512K | Exact | 512 rows | 214.38 | 8/12 | 216.81 | 11/12 | 2/2 | 0/2 | 2/2 | 30.02 | 0.00 |
| Mac A | 512K | Fast | Tuned | 189.27 | 6/12 | — | — | — | — | — | 30.45 | 356.38 |
| Mac B | 512K | Fast | Tuned | 191.90 | 6/12 | 204.03 | 12/12 | 2/2 | 1/2 | 1/2 | 30.45 | 0.00 |
| Mac A | 512K | Fast | 8K reply | — | — | 197.56 | 12/12 | 2/2 | 1/2 | 2/2 | 30.06 | 0.00 |
| Mac B | 512K | Fast | 8K reply | — | — | — | — | — | — | — | 29.81 | 2,504.00 |
| Mac B | 512K | Fast | 8K retry | — | — | 198.34 | 12/12 | 2/2 | 1/2 | 2/2 | 30.07 | 0.00 |
| Mac A | 512K | Fast | 512 rows | 191.56 | 8/12 | 193.13 | 11/12 | 2/2 | 0/2 | 2/2 | 29.94 | 0.50 |
| Mac B | 512K | Fast | 512 rows | 195.70 | 8/12 | 201.06 | 11/12 | 2/2 | 0/2 | 2/2 | 29.94 | 0.00 |

At 256K with reasoning Off, both tuned profiles on both Macs missed the second lookup on the follow-up, about one-fifth of the way through the ledger. Low recovered it on all four runs. At 512K with 1,024-row blocks, Off returned only two of six on the first request and four of six on the follow-up. Both edits still passed. At 512K Low, the completed 8K-reply runs passed the record and edit checks but only one of two strict comparisons.

## Memory and speed tradeoffs

The original and tuned builds use identical weights, a single text slot, on-demand reads of the n-gram table and the model's own draft head. At 128K the tuned build saved 5.39–5.40 GiB per run. Low decode varied by −1.4% to +0.7% versus the original.

| Mac | Window (tokens) | Profile | Original (GiB) | Tuned (GiB) | Saved (GiB) | Original Low (tok/s) | Tuned Low (tok/s) | Rate change (%) | Original recall (/12) | Tuned recall (/12) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 128K | Exact | 25.99 | 20.60 | 5.39 | 291.91 | 293.93 | 0.7 | 12/12 | 12/12 |
| Mac B | 128K | Exact | 26.00 | 20.60 | 5.39 | 303.33 | 302.65 | -0.2 | 12/12 | 12/12 |
| Mac A | 128K | Fast | 25.91 | 20.51 | 5.40 | 277.33 | 275.97 | -0.5 | 12/12 | 12/12 |
| Mac B | 128K | Fast | 25.91 | 20.51 | 5.40 | 292.05 | 287.92 | -1.4 | 12/12 | 12/12 |
| Mac A | 256K | Exact | 30.17 | 23.91 | 6.26 | 245.03 | 248.87 | 1.6 | 12/12 | 12/12 |
| Mac B | 256K | Exact | 30.17 | 23.91 | 6.26 | 257.48 | 254.12 | -1.3 | 12/12 | 12/12 |
| Mac A | 256K | Fast | 30.10 | 23.83 | 6.27 | 246.76 | 250.75 | 1.6 | 12/12 | 12/12 |
| Mac B | 256K | Fast | 30.10 | 23.83 | 6.27 | 256.01 | 250.11 | -2.3 | 12/12 | 12/12 |

At 256K, Fast saved 6.27 GiB per Mac. Exact saved 6.26 GiB per Mac and reduced follow-up time to first token from 2.6–2.8 seconds to about one second. The original runs wrote no pages to swap at 256K. The measured benefit was increased available memory. The tuned runs wrote at most 1.125 MiB per trial. Low rates stayed within 2.3% of the corresponding original build at 256K. After seeing memory stops even with tuning, we limited original-build comparisons to 128K and 256K. The 512K data compare tested memory settings within the patched runtime.

The tuned build caps prompt blocks at 1,024 rows and spaces periodic snapshots every quarter window. The pilot used the same settings and the original 256-token tail snapshot. At 64K that snapshot fell inside the changed instruction. The engine reused only 79.0% of the input. Moving the same snapshot 1,024 tokens back for prompts of at least 32,768 tokens raised reuse to 98.3%. Follow-up time to first token fell from 7.1–7.4 to about 0.7 seconds. This benefit depends on the size and position of the edit. A change near the beginning can invalidate most of the cache.

- **512 rows** keeps the dense copies but halves the prompt block at 512K. It saved roughly half a GiB. Low missed one record per run and the first prompt took longer to process.
- **No copies** removes optional dense projection copies while retaining the packed experts and draft head. At 512K it reduced peak footprint to 28.91–29.22 GiB. Low retained full recall, but decode dropped to 136–148 tok/s.
- **8K reply** changes only the direct request's output limit. The 497,593-token Low input stayed identical. The actual allocation fell from 524,288 to 507,904 tokens. All completed pairs finished within the limit. Use the 8K allowance only when it accommodates the expected answer and reasoning.

| Mac | Window (tokens) | Profile | Build | Off (tok/s) | Off recall (/12) | Low (tok/s) | Low recall (/12) | Low edits (/2) | Low strict (/2) | Hermes (/2) | Peak (GiB) | Swap out (MiB) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | Exact | Pilot | 296.40 | 12/12 | 295.16 | 12/12 | 2/2 | 2/2 | 2/2 | 18.94 | 0.00 |
| Mac B | 64K | Exact | Pilot | 309.16 | 12/12 | 306.99 | 12/12 | 2/2 | 2/2 | 1/2 | 18.94 | 0.00 |
| Mac A | 64K | Fast | Pilot | 290.31 | 12/12 | 316.31 | 12/12 | 2/2 | 2/2 | 2/2 | 18.86 | 0.00 |
| Mac B | 64K | Fast | Pilot | 300.18 | 12/12 | 322.02 | 12/12 | 2/2 | 2/2 | 2/2 | 18.86 | 0.00 |
| Mac A | 512K | Exact | No copies | 141.61 | 6/12 | 144.48 | 12/12 | 2/2 | 1/2 | 2/2 | 28.91 | 0.00 |
| Mac B | 512K | Exact | No copies | 144.97 | 6/12 | 147.98 | 12/12 | 2/2 | 1/2 | 2/2 | 28.92 | 9.88 |
| Mac A | 512K | Fast | No copies | 138.10 | 6/12 | 135.72 | 12/12 | 2/2 | 1/2 | 2/2 | 29.21 | 0.00 |
| Mac B | 512K | Fast | No copies | 142.56 | 6/12 | 140.14 | 12/12 | 2/2 | 1/2 | 2/2 | 29.22 | 0.00 |

## What stopped or failed

The memory monitor closed Mac A's tuned Fast 512K server during Low after less than 4 GiB remained available for 30 seconds. Its completed Off trial remains valid. Mac B's first Fast 8K-reply trial stopped at the swap-growth threshold. Its physical server footprint was about 29.81 GiB when host swap rose sharply, and system-wide page-outs totaled 2,504 MiB through teardown. These observations do not identify which process caused the increase. After memory recovered and the swap-out counter stabilized, the one retry completed. The original stop and retry are separate rows. The completed Fast 8K-reply attempt on each Mac passed all lookups and both agent jobs. A zero in the swap column describes one observation and does not guarantee that the next run will stay out of swap.

Some Hermes runs started a real child session and still failed the final task check. The Mac B pilot Exact run at 64K returned an incorrect final answer. The tuned Fast run on Mac B at 512K completed both tasks but failed the delegation rubric.

## Splitting a large ledger

The [four-range diagnostic](../benchmarks/architecture-sweep/permalloy-split.py) kept the same 12,122 records as the 512K test. Each turn used four serial 128K requests, routing the requested IDs by the boundaries of each sorted block and including the edit in the final block. All rows were processed, and the grader concatenated the returned answers in order. This tests a partitionable workload. Tasks requiring attention across blocks still need an integrated context or a separate synthesis step. The table shows full wall time per turn and output tokens divided by summed generation time across eight requests.

| Mac | Profile | Largest input (tokens) | First turn (s) | Second turn (s) | Decode (tok/s) | Recall (/12) | Edits (/2) | Strict (/2) | Peak (GiB) | Swap out (MiB) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | Exact | 124,830 | 289.37 | 288.47 | 255.12 | 11/12 | 2 | 1/2 | 20.59 | 0.00 |
| Mac B | Exact | 124,830 | 277.00 | 274.49 | 271.45 | 11/12 | 2 | 1/2 | 20.60 | 38.86 |
| Mac A | Fast | 124,830 | 289.14 | 288.09 | 265.04 | 11/12 | 2 | 1/2 | 20.51 | 0.00 |
| Mac B | Fast | 124,830 | 276.03 | 274.28 | 280.06 | 11/12 | 2 | 1/2 | 20.51 | 0.00 |

Processing the same ledger in four blocks reduced the peak to 20.51–20.60 GiB. First-turn completion took 276–289 seconds. Each run missed one lookup, and reading the blocks again took 274–289 seconds. For repeated questions, the integrated 512K Exact + Low route returned a complete second response in under five seconds.

## Reproduction and limits

1. Use [Permalloy revision 1f27138](https://github.com/0xbyt4/permalloy/tree/1f271380469ae04d461389d03a1b9ee9104951c8) with Zig 0.17.1. Use the [IQ3_XXS first shard and BF16 n-gram table](https://huggingface.co/ISTA-DASLab/Qwen4-35B-A3B-GSQ-RCO-GGUF/tree/5b8788d17dd22efd7ba0b78c05ac2d02ce35a121), 56.50 GB total on disk. Place the table in the ngram subdirectory. The test is text-only.
2. Build the original source, or apply the [1,024-row patch](../benchmarks/architecture-sweep/permalloy-context.patch) to a clean checkout with `git apply` before building. The pilot omits the state.zig change. For 512 rows, apply the [alternative patch](../benchmarks/architecture-sweep/permalloy-context-512.patch) to a fresh checkout. That version uses 512 rows for a single slot with table warmup disabled at 524,288 tokens and above. Both final builds passed 268 upstream checks each in benchmark and product mode plus the CPU quantization check.
3. Start a fresh server on loopback for each profile and window. Set `--profile exact` or `--profile fast`, `--ctx` to 65536, 131072, 262144 or 524288, and `--slots 1 --no-vision --no-warm`. For the no-copies variant only, use the 1,024-row patch with `PERMALLOY_COMPACT_DENSE=1`. Leave that environment variable unset for other runs. The upstream generic warning about unknown settings still prints for this patched option. Check for the explicit dense-copy diagnostic and absence of the packed dense weight allocation.
4. Run the published test with `--base` set to the local URL without a version suffix, `--model` set to the advertised ID, `--ctx` and `--profile` matching the server, `--effort off` or `--effort low` and `--out` set to a new directory. Use temperature zero, seed 321, slot zero and a 3,600-second request deadline. The first Low inputs were 62,255, 124,452, 248,805 and 497,593 tokens. Off adds one input token to each. The script calibrates to 94–95% of capacity, checks server input counts and reserves up to 32,768 tokens within the remaining space. For the 8K diagnostic only, change `cap = min(32768, ctx - max(counts) - 1)` to `cap = min(8192, ctx - max(counts) - 1)`. The four-range script uses the unchanged test file beside it with `--ctx 131072 --effort low`.
5. Keep the slot between the first and follow-up requests. Erase it between reasoning modes and before the short Hermes checks. Fresh refers to zero reused prompt tokens. The OS file cache may persist. Decode divides completion tokens including reasoning by wall time after the first generated token. Visible-answer time, provider counters and separate prompt, generation and wall times are in the JSON. K denotes 1,024 tokens.
6. Sample macOS memory about every two seconds and at phase boundaries. Measure physical footprint with process resource usage, host swap usage with `vm.swapusage`, and the change in `vm_stat` swap-out pages times page size. Compressed pages and pages read from the model are distinct from swap. Peak growth uses the prelaunch swap usage on that host as its floor. The monitor permits ordinary warnings and stops for critical pressure, serious thermal state, less than 2 GiB available, 30 seconds below 4 GiB or observed swap growth over 1,536 MiB. A rapid change can exceed that threshold between samples.

There were 45 server starts and 2 memory stops. Across the direct single-window tests, 150/150 completed edits were correct. Hermes passed 76/78 separately scored tasks. The suite uses deterministic synthetic records and a small coding fixture. Repeated runs on the same ledger do not count as independent evidence of general intelligence. Small rate differences are descriptive. No production profile was replaced.

<details>
<summary>Fresh and reused prompts, both reasoning settings</summary>

| Mac | Window (tokens) | Profile | Build | Effort | Input (tokens) | First token (s) | Follow-up first token (s) | Reuse (%) | First decode (tok/s) | Follow-up decode (tok/s) | First recall (/6) | Follow-up recall (/6) | Edits (/2) | Strict (/2) |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | Exact | Pilot | Off | 62,256 | 31.51 | 7.40 | 78.95 | 280.64 | 312.15 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Exact | Pilot | Low | 62,255 | 31.81 | 7.36 | 78.95 | 284.73 | 305.59 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Exact | Pilot | Off | 62,256 | 30.53 | 7.13 | 78.95 | 292.16 | 326.17 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Exact | Pilot | Low | 62,255 | 30.42 | 7.09 | 78.95 | 296.60 | 317.38 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Exact | Tuned | Off | 62,256 | 31.43 | 0.69 | 98.28 | 288.02 | 312.60 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Exact | Tuned | Low | 62,255 | 31.83 | 0.69 | 98.28 | 290.56 | 307.12 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Exact | Tuned | Off | 62,256 | 30.61 | 0.66 | 98.28 | 294.21 | 323.44 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Exact | Tuned | Low | 62,255 | 30.36 | 0.67 | 98.28 | 300.88 | 317.45 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Fast | Pilot | Off | 62,256 | 31.85 | 7.34 | 78.95 | 297.38 | 283.24 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Fast | Pilot | Low | 62,255 | 31.47 | 7.39 | 78.95 | 308.32 | 324.30 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Fast | Pilot | Off | 62,256 | 30.33 | 7.09 | 78.95 | 311.63 | 288.72 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Fast | Pilot | Low | 62,255 | 30.69 | 7.10 | 78.95 | 311.03 | 333.02 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Fast | Tuned | Off | 62,256 | 31.52 | 0.69 | 98.28 | 301.41 | 283.07 | 6 | 6 | 2 | 2/2 |
| Mac A | 64K | Fast | Tuned | Low | 62,255 | 31.61 | 0.68 | 98.28 | 301.27 | 323.79 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Fast | Tuned | Off | 62,256 | 30.45 | 0.67 | 98.28 | 311.55 | 292.38 | 6 | 6 | 2 | 2/2 |
| Mac B | 64K | Fast | Tuned | Low | 62,255 | 30.61 | 0.69 | 98.28 | 315.56 | 332.24 | 6 | 6 | 2 | 2/2 |
| Mac A | 128K | Exact | Original | Off | 124,453 | 70.44 | 1.07 | 98.74 | 270.11 | 298.78 | 6 | 6 | 2 | 2/2 |
| Mac A | 128K | Exact | Original | Low | 124,452 | 70.86 | 1.05 | 98.74 | 286.33 | 297.48 | 6 | 6 | 2 | 1/2 |
| Mac B | 128K | Exact | Original | Off | 124,453 | 68.18 | 1.05 | 98.74 | 270.52 | 303.55 | 6 | 6 | 2 | 2/2 |
| Mac B | 128K | Exact | Original | Low | 124,452 | 67.20 | 1.02 | 98.74 | 297.58 | 309.07 | 6 | 6 | 2 | 1/2 |
| Mac A | 128K | Exact | Tuned | Off | 124,453 | 70.86 | 0.79 | 99.15 | 271.39 | 290.67 | 6 | 6 | 2 | 2/2 |
| Mac A | 128K | Exact | Tuned | Low | 124,452 | 70.80 | 0.80 | 99.15 | 288.67 | 299.20 | 6 | 6 | 2 | 1/2 |
| Mac B | 128K | Exact | Tuned | Off | 124,453 | 68.61 | 0.77 | 99.15 | 281.99 | 305.67 | 6 | 6 | 2 | 2/2 |
| Mac B | 128K | Exact | Tuned | Low | 124,452 | 68.09 | 0.77 | 99.15 | 296.57 | 308.74 | 6 | 6 | 2 | 1/2 |
| Mac A | 128K | Fast | Original | Off | 124,453 | 70.24 | 1.08 | 98.74 | 285.69 | 269.56 | 6 | 6 | 2 | 2/2 |
| Mac A | 128K | Fast | Original | Low | 124,452 | 69.85 | 1.07 | 98.74 | 282.44 | 272.22 | 6 | 6 | 2 | 1/2 |
| Mac B | 128K | Fast | Original | Off | 124,453 | 68.14 | 1.04 | 98.74 | 289.59 | 277.78 | 6 | 6 | 2 | 2/2 |
| Mac B | 128K | Fast | Original | Low | 124,452 | 67.38 | 1.02 | 98.74 | 293.43 | 290.67 | 6 | 6 | 2 | 1/2 |
| Mac A | 128K | Fast | Tuned | Off | 124,453 | 70.79 | 0.79 | 99.15 | 289.75 | 278.68 | 6 | 6 | 2 | 2/2 |
| Mac A | 128K | Fast | Tuned | Low | 124,452 | 70.88 | 0.81 | 99.15 | 270.21 | 281.73 | 6 | 6 | 2 | 1/2 |
| Mac B | 128K | Fast | Tuned | Off | 124,453 | 68.70 | 0.77 | 99.15 | 297.04 | 276.37 | 6 | 6 | 2 | 2/2 |
| Mac B | 128K | Fast | Tuned | Low | 124,452 | 67.88 | 0.76 | 99.15 | 291.34 | 284.50 | 6 | 6 | 2 | 1/2 |
| Mac A | 256K | Exact | Original | Off | 248,806 | 173.19 | 2.75 | 98.78 | 240.07 | 253.83 | 6 | 5 | 2 | 1/2 |
| Mac A | 256K | Exact | Original | Low | 248,805 | 172.19 | 2.76 | 98.78 | 253.57 | 236.50 | 6 | 6 | 2 | 2/2 |
| Mac B | 256K | Exact | Original | Off | 248,806 | 164.98 | 2.64 | 98.78 | 244.22 | 265.95 | 6 | 5 | 2 | 1/2 |
| Mac B | 256K | Exact | Original | Low | 248,805 | 162.03 | 2.58 | 98.78 | 266.73 | 248.23 | 6 | 6 | 2 | 2/2 |
| Mac A | 256K | Exact | Tuned | Off | 248,806 | 170.64 | 1.04 | 99.57 | 243.78 | 262.05 | 6 | 5 | 2 | 1/2 |
| Mac A | 256K | Exact | Tuned | Low | 248,805 | 169.90 | 1.03 | 99.57 | 260.46 | 237.29 | 6 | 6 | 2 | 2/2 |
| Mac B | 256K | Exact | Tuned | Off | 248,806 | 165.13 | 1.00 | 99.57 | 247.81 | 270.74 | 6 | 5 | 2 | 1/2 |
| Mac B | 256K | Exact | Tuned | Low | 248,805 | 163.65 | 1.01 | 99.57 | 262.35 | 245.90 | 6 | 6 | 2 | 2/2 |
| Mac A | 256K | Fast | Original | Off | 248,806 | 172.15 | 2.74 | 98.78 | 245.91 | 233.33 | 6 | 5 | 2 | 1/2 |
| Mac A | 256K | Fast | Original | Low | 248,805 | 171.45 | 2.72 | 98.78 | 242.48 | 251.03 | 6 | 6 | 2 | 2/2 |
| Mac B | 256K | Fast | Original | Off | 248,806 | 164.54 | 2.63 | 98.78 | 252.82 | 240.85 | 6 | 5 | 2 | 1/2 |
| Mac B | 256K | Fast | Original | Low | 248,805 | 162.49 | 2.60 | 98.78 | 252.78 | 259.23 | 6 | 6 | 2 | 2/2 |
| Mac A | 256K | Fast | Tuned | Off | 248,806 | 170.06 | 1.03 | 99.57 | 256.73 | 239.64 | 6 | 5 | 2 | 1/2 |
| Mac A | 256K | Fast | Tuned | Low | 248,805 | 169.90 | 1.03 | 99.57 | 245.76 | 255.73 | 6 | 6 | 2 | 2/2 |
| Mac B | 256K | Fast | Tuned | Off | 248,806 | 164.71 | 1.00 | 99.57 | 256.47 | 246.41 | 6 | 5 | 2 | 1/2 |
| Mac B | 256K | Fast | Tuned | Low | 248,805 | 163.86 | 1.01 | 99.57 | 252.01 | 248.21 | 6 | 6 | 2 | 2/2 |
| Mac A | 512K | Exact | Tuned | Off | 497,594 | 449.56 | 1.53 | 99.78 | 197.38 | 213.54 | 2 | 4 | 2 | 0/2 |
| Mac A | 512K | Exact | Tuned | Low | 497,593 | 448.29 | 1.49 | 99.78 | 212.42 | 214.16 | 6 | 6 | 2 | 1/2 |
| Mac B | 512K | Exact | Tuned | Off | 497,594 | 435.94 | 1.47 | 99.78 | 201.04 | 221.50 | 2 | 4 | 2 | 0/2 |
| Mac B | 512K | Exact | Tuned | Low | 497,593 | 433.14 | 1.46 | 99.78 | 214.24 | 216.14 | 6 | 6 | 2 | 1/2 |
| Mac A | 512K | Exact | 8K reply | Low | 497,593 | 454.65 | 1.54 | 99.78 | 188.60 | 205.60 | 6 | 6 | 2 | 1/2 |
| Mac B | 512K | Exact | 8K reply | Low | 497,593 | 442.15 | 1.48 | 99.78 | 200.82 | 214.96 | 6 | 6 | 2 | 1/2 |
| Mac A | 512K | Exact | 512 rows | Off | 497,594 | 486.79 | 1.62 | 99.78 | 199.23 | 216.42 | 4 | 4 | 2 | 0/2 |
| Mac A | 512K | Exact | 512 rows | Low | 497,593 | 486.42 | 1.58 | 99.78 | 212.36 | 209.18 | 6 | 5 | 2 | 0/2 |
| Mac B | 512K | Exact | 512 rows | Off | 497,594 | 470.43 | 1.53 | 99.78 | 207.26 | 221.50 | 4 | 4 | 2 | 0/2 |
| Mac B | 512K | Exact | 512 rows | Low | 497,593 | 467.82 | 1.53 | 99.78 | 218.11 | 215.50 | 6 | 5 | 2 | 0/2 |
| Mac A | 512K | Exact | No copies | Off | 497,594 | 452.51 | 1.52 | 99.78 | 138.04 | 145.18 | 2 | 4 | 2 | 0/2 |
| Mac A | 512K | Exact | No copies | Low | 497,593 | 449.94 | 1.52 | 99.78 | 143.58 | 145.39 | 6 | 6 | 2 | 1/2 |
| Mac B | 512K | Exact | No copies | Off | 497,594 | 439.13 | 1.48 | 99.78 | 141.74 | 148.20 | 2 | 4 | 2 | 0/2 |
| Mac B | 512K | Exact | No copies | Low | 497,593 | 436.00 | 1.46 | 99.78 | 146.78 | 149.17 | 6 | 6 | 2 | 1/2 |
| Mac A | 512K | Fast | Tuned | Off | 497,594 | 450.03 | 1.55 | 99.78 | 195.84 | 182.71 | 2 | 4 | 2 | 0/2 |
| Mac B | 512K | Fast | Tuned | Off | 497,594 | 435.66 | 1.47 | 99.78 | 188.74 | 195.07 | 2 | 4 | 2 | 0/2 |
| Mac B | 512K | Fast | Tuned | Low | 497,593 | 433.34 | 1.47 | 99.78 | 197.04 | 211.01 | 6 | 6 | 2 | 1/2 |
| Mac A | 512K | Fast | 8K reply | Low | 497,593 | 453.06 | 1.56 | 99.78 | 187.00 | 208.12 | 6 | 6 | 2 | 1/2 |
| Mac B | 512K | Fast | 8K retry | Low | 497,593 | 435.75 | 1.48 | 99.78 | 187.39 | 209.29 | 6 | 6 | 2 | 1/2 |
| Mac A | 512K | Fast | 512 rows | Off | 497,594 | 487.65 | 1.61 | 99.78 | 203.20 | 179.92 | 4 | 4 | 2 | 0/2 |
| Mac A | 512K | Fast | 512 rows | Low | 497,593 | 486.84 | 1.57 | 99.78 | 189.18 | 197.08 | 6 | 5 | 2 | 0/2 |
| Mac B | 512K | Fast | 512 rows | Off | 497,594 | 469.62 | 1.54 | 99.78 | 203.32 | 188.08 | 4 | 4 | 2 | 0/2 |
| Mac B | 512K | Fast | 512 rows | Low | 497,593 | 466.45 | 1.52 | 99.78 | 200.98 | 201.13 | 6 | 5 | 2 | 0/2 |
| Mac A | 512K | Fast | No copies | Off | 497,594 | 455.52 | 1.52 | 99.78 | 145.54 | 130.66 | 2 | 4 | 2 | 0/2 |
| Mac A | 512K | Fast | No copies | Low | 497,593 | 450.85 | 1.56 | 99.78 | 131.76 | 139.69 | 6 | 6 | 2 | 1/2 |
| Mac B | 512K | Fast | No copies | Off | 497,594 | 434.86 | 1.46 | 99.78 | 151.31 | 133.82 | 2 | 4 | 2 | 0/2 |
| Mac B | 512K | Fast | No copies | Low | 497,593 | 431.56 | 1.47 | 99.78 | 139.42 | 140.85 | 6 | 6 | 2 | 1/2 |

</details>

<details>
<summary>Memory pressure, compression and swap by server run</summary>

| Mac | Window (tokens) | Profile | Build | Peak (GiB) | Min available (GiB) | Initial swap (MiB) | Peak growth (MiB) | Swap out (MiB) | Swap in (MiB) | Peak compressor growth (MiB) | Warnings (samples/total) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | Exact | Pilot | 18.94 | 14.54 | 5,245.56 | 0.00 | 0.00 | 0.19 | 1,391.47 | 0/64 |
| Mac B | 64K | Exact | Pilot | 18.94 | 14.91 | 5,109.56 | 0.00 | 0.00 | 0.62 | 2,968.23 | 0/62 |
| Mac A | 64K | Exact | Tuned | 18.94 | 14.64 | 5,245.56 | 0.00 | 0.00 | 0.83 | 545.05 | 0/56 |
| Mac B | 64K | Exact | Tuned | 18.94 | 15.26 | 5,101.56 | 1.13 | 1.12 | 0.31 | 1,607.05 | 0/59 |
| Mac A | 64K | Fast | Pilot | 18.86 | 14.90 | 5,245.56 | 0.00 | 0.00 | 0.53 | 378.39 | 0/63 |
| Mac B | 64K | Fast | Pilot | 18.86 | 14.89 | 5,109.56 | 0.00 | 0.00 | 3.34 | 457.33 | 0/68 |
| Mac A | 64K | Fast | Tuned | 18.86 | 14.89 | 5,245.56 | 0.56 | 0.56 | 10.83 | 130.06 | 0/55 |
| Mac B | 64K | Fast | Tuned | 18.86 | 15.03 | 5,102.69 | 0.00 | 0.00 | 18.00 | 1,370.45 | 0/65 |
| Mac A | 128K | Exact | Original | 25.99 | 7.89 | 5,230.62 | 0.00 | 0.00 | 0.38 | 1,132.73 | 0/98 |
| Mac B | 128K | Exact | Original | 26.00 | 7.38 | 5,071.19 | 0.00 | 0.00 | 0.75 | 2,483.74 | 0/103 |
| Mac A | 128K | Exact | Tuned | 20.60 | 13.16 | 5,238.12 | 0.00 | 0.00 | 1.25 | 136.53 | 0/96 |
| Mac B | 128K | Exact | Tuned | 20.60 | 13.17 | 5,094.69 | 0.00 | 0.50 | 4.88 | 286.25 | 0/101 |
| Mac A | 128K | Exact | 4 × 128K | 20.59 | 13.39 | 5,433.19 | 0.00 | 0.00 | 2.69 | 60.25 | 0/290 |
| Mac B | 128K | Exact | 4 × 128K | 20.60 | 13.85 | 6,476.38 | 0.00 | 38.86 | 135.62 | 1,018.47 | 0/276 |
| Mac A | 128K | Fast | Original | 25.91 | 8.12 | 5,230.62 | 0.44 | 0.44 | 0.50 | 742.28 | 0/95 |
| Mac B | 128K | Fast | Original | 25.91 | 7.56 | 5,071.19 | 0.00 | 0.00 | 0.83 | 3,980.31 | 0/103 |
| Mac A | 128K | Fast | Tuned | 20.51 | 13.36 | 5,238.12 | 0.50 | 0.50 | 0.84 | 374.55 | 0/94 |
| Mac B | 128K | Fast | Tuned | 20.51 | 13.51 | 5,087.19 | 0.00 | 0.00 | 9.81 | 1,859.80 | 0/96 |
| Mac A | 128K | Fast | 4 × 128K | 20.51 | 13.38 | 5,425.19 | 0.00 | 0.00 | 3.08 | 494.17 | 0/289 |
| Mac B | 128K | Fast | 4 × 128K | 20.51 | 13.77 | 6,334.44 | 0.00 | 0.00 | 136.16 | 2,074.19 | 0/276 |
| Mac A | 256K | Exact | Original | 30.17 | 4.58 | 5,425.19 | 0.00 | 0.00 | 1.36 | 1,790.03 | 155/200 |
| Mac B | 256K | Exact | Original | 30.17 | 4.66 | 6,198.38 | 0.00 | 0.00 | 20.30 | 4,131.59 | 76/192 |
| Mac A | 256K | Exact | Tuned | 23.91 | 10.13 | 5,231.06 | 1.13 | 1.12 | 0.81 | 702.34 | 0/194 |
| Mac B | 256K | Exact | Tuned | 23.91 | 9.94 | 5,071.19 | 1.06 | 1.06 | 5.42 | 1,946.91 | 0/193 |
| Mac A | 256K | Fast | Original | 30.10 | 4.87 | 5,425.19 | 0.00 | 0.00 | 2.08 | 1,487.95 | 122/198 |
| Mac B | 256K | Fast | Original | 30.10 | 4.37 | 6,182.38 | 0.00 | 0.00 | 10.38 | 2,540.20 | 53/196 |
| Mac A | 256K | Fast | Tuned | 23.83 | 10.37 | 5,232.19 | 0.81 | 0.81 | 0.94 | 655.94 | 0/193 |
| Mac B | 256K | Fast | Tuned | 23.83 | 9.51 | 5,064.25 | 0.00 | 0.00 | 2.86 | 2,289.67 | 0/192 |
| Mac A | 512K | Exact | Tuned | 30.54 | 3.58 | 5,233.00 | 51.31 | 51.31 | 73.31 | 1,798.66 | 450/471 |
| Mac B | 512K | Exact | Tuned | 30.55 | 3.76 | 5,064.25 | 10.56 | 10.56 | 11.14 | 2,690.84 | 420/452 |
| Mac A | 512K | Exact | 8K reply | 30.14 | 4.17 | 5,489.19 | 0.00 | 0.00 | 44.47 | 1,547.84 | 228/249 |
| Mac B | 512K | Exact | 8K reply | 30.15 | 4.75 | 6,876.38 | 0.00 | 0.00 | 409.69 | 3,287.92 | 91/252 |
| Mac A | 512K | Exact | 512 rows | 30.03 | 4.77 | 5,497.19 | 0.00 | 0.00 | 2.56 | 1,449.53 | 484/510 |
| Mac B | 512K | Exact | 512 rows | 30.02 | 4.50 | 5,012.69 | 0.00 | 0.00 | 9.48 | 3,452.69 | 337/489 |
| Mac A | 512K | Exact | No copies | 28.91 | 5.61 | 5,496.69 | 0.00 | 0.00 | 8.52 | 1,914.45 | 17/475 |
| Mac B | 512K | Exact | No copies | 28.92 | 4.82 | 5,026.81 | 9.88 | 9.88 | 6.98 | 3,095.95 | 70/455 |
| Mac A | 512K | Fast | Tuned | 30.45 | 3.32 | 5,212.31 | 356.38 | 356.38 | 40.39 | 1,146.30 | 443/449 |
| Mac B | 512K | Fast | Tuned | 30.45 | 4.17 | 5,074.81 | 0.00 | 0.00 | 15.89 | 3,624.91 | 421/447 |
| Mac A | 512K | Fast | 8K reply | 30.06 | 4.78 | 5,497.19 | 0.00 | 0.00 | 14.44 | 1,614.91 | 227/246 |
| Mac B | 512K | Fast | 8K reply | 29.81 | 3.12 | 5,004.69 | 2,504.00 | 2,504.00 | 13.09 | 4,118.77 | 106/115 |
| Mac B | 512K | Fast | 8K retry | 30.07 | 5.52 | 7,300.62 | 0.00 | 0.00 | 411.66 | 3,299.08 | 0/237 |
| Mac A | 512K | Fast | 512 rows | 29.94 | 4.58 | 5,496.69 | 0.50 | 0.50 | 2.47 | 2,052.19 | 485/509 |
| Mac B | 512K | Fast | 512 rows | 29.94 | 4.19 | 5,020.69 | 0.00 | 0.00 | 8.92 | 4,010.78 | 423/480 |
| Mac A | 512K | Fast | No copies | 29.21 | 4.67 | 5,528.69 | 0.00 | 0.00 | 12.61 | 1,136.73 | 260/476 |
| Mac B | 512K | Fast | No copies | 29.22 | 5.55 | 5,034.81 | 0.00 | 0.00 | 12.89 | 2,789.61 | 17/447 |

</details>

<details>
<summary>Hermes delegation and coding results</summary>

The pinned [Hermes harness](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) used Low, isolated workspaces and a verified local provider. Delegation requires one successful child call, reading the fixture and returning the exact requested result. Inventory repair requires a real source change, preserved fixtures, no extra files, and both public and independent test passes. Agent decode uses completion tokens divided by combined provider generation time across calls. Wall time includes tool use.

| Mac | Window (tokens) | Profile | Build | Delegate | Wall (s) | Delegate (tok/s) | Repair | Wall (s) | Repair (tok/s) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| Mac A | 64K | Exact | Pilot | Pass | 14.74 | 196.00 | Pass | 18.63 | 238.47 |
| Mac B | 64K | Exact | Pilot | Fail | 13.93 | 187.37 | Pass | 18.77 | 213.73 |
| Mac A | 64K | Exact | Tuned | Pass | 15.52 | 170.75 | Pass | 13.58 | 244.51 |
| Mac B | 64K | Exact | Tuned | Pass | 14.00 | 170.55 | Pass | 20.91 | 216.52 |
| Mac A | 64K | Fast | Pilot | Pass | 14.43 | 210.67 | Pass | 16.55 | 251.92 |
| Mac B | 64K | Fast | Pilot | Pass | 13.06 | 202.64 | Pass | 16.66 | 239.41 |
| Mac A | 64K | Fast | Tuned | Pass | 15.52 | 191.74 | Pass | 13.31 | 256.01 |
| Mac B | 64K | Fast | Tuned | Pass | 15.47 | 179.17 | Pass | 19.80 | 229.70 |
| Mac A | 128K | Exact | Original | Pass | 14.63 | 190.01 | Pass | 18.32 | 233.61 |
| Mac B | 128K | Exact | Original | Pass | 13.74 | 203.48 | Pass | 18.84 | 201.69 |
| Mac A | 128K | Exact | Tuned | Pass | 15.01 | 183.64 | Pass | 16.61 | 233.10 |
| Mac B | 128K | Exact | Tuned | Pass | 12.91 | 205.51 | Pass | 17.95 | 228.76 |
| Mac A | 128K | Fast | Original | Pass | 14.18 | 215.68 | Pass | 13.17 | 261.92 |
| Mac B | 128K | Fast | Original | Pass | 22.74 | 185.44 | Pass | 11.82 | 263.16 |
| Mac A | 128K | Fast | Tuned | Pass | 14.48 | 201.04 | Pass | 12.78 | 257.12 |
| Mac B | 128K | Fast | Tuned | Pass | 13.79 | 193.36 | Pass | 12.21 | 265.38 |
| Mac A | 256K | Exact | Original | Pass | 14.91 | 173.69 | Pass | 13.45 | 242.91 |
| Mac B | 256K | Exact | Original | Pass | 14.28 | 177.11 | Pass | 17.85 | 211.77 |
| Mac A | 256K | Exact | Tuned | Pass | 16.79 | 178.72 | Pass | 12.78 | 254.75 |
| Mac B | 256K | Exact | Tuned | Pass | 13.31 | 182.75 | Pass | 18.14 | 220.97 |
| Mac A | 256K | Fast | Original | Pass | 14.42 | 208.34 | Pass | 13.18 | 250.09 |
| Mac B | 256K | Fast | Original | Pass | 20.16 | 181.99 | Pass | 15.05 | 238.46 |
| Mac A | 256K | Fast | Tuned | Pass | 14.73 | 177.50 | Pass | 12.79 | 257.52 |
| Mac B | 256K | Fast | Tuned | Pass | 14.56 | 195.26 | Pass | 17.69 | 224.77 |
| Mac A | 512K | Exact | Tuned | Pass | 17.54 | 177.91 | Pass | 12.80 | 254.89 |
| Mac B | 512K | Exact | Tuned | Pass | 13.54 | 178.30 | Pass | 18.61 | 218.32 |
| Mac A | 512K | Exact | 8K reply | Pass | 15.25 | 172.36 | Pass | 16.84 | 219.49 |
| Mac B | 512K | Exact | 8K reply | Pass | 13.64 | 178.81 | Pass | 18.47 | 222.76 |
| Mac A | 512K | Exact | 512 rows | Pass | 21.86 | 167.81 | Pass | 13.96 | 244.55 |
| Mac B | 512K | Exact | 512 rows | Pass | 15.11 | 163.10 | Pass | 22.78 | 203.95 |
| Mac A | 512K | Exact | No copies | Pass | 16.70 | 131.38 | Pass | 14.49 | 157.96 |
| Mac B | 512K | Exact | No copies | Pass | 17.26 | 128.55 | Pass | 24.15 | 147.77 |
| Mac B | 512K | Fast | Tuned | Fail | 13.93 | 190.96 | Pass | 12.10 | 263.87 |
| Mac A | 512K | Fast | 8K reply | Pass | 14.93 | 197.56 | Pass | 13.16 | 258.97 |
| Mac B | 512K | Fast | 8K retry | Pass | 15.29 | 164.56 | Pass | 18.64 | 218.12 |
| Mac A | 512K | Fast | 512 rows | Pass | 17.00 | 191.69 | Pass | 13.71 | 259.32 |
| Mac B | 512K | Fast | 512 rows | Pass | 14.39 | 196.97 | Pass | 21.19 | 221.16 |
| Mac A | 512K | Fast | No copies | Pass | 15.20 | 138.32 | Pass | 14.52 | 179.29 |
| Mac B | 512K | Fast | No copies | Pass | 14.18 | 141.88 | Pass | 17.52 | 167.65 |

</details>
