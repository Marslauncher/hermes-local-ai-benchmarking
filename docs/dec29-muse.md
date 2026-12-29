# Muse Glimmer 1.5 on a standalone M5 Pro

## Muse Glimmer on two llama.cpp builds

The new llama.cpp build sped up short JSON requests. **Hermes took about 189 seconds on either build** to delegate a task and repair code. Both builds passed both workflows, and the median edit rate changed by just 0.3%.

Both builds returned all three JSON records correctly. With b13801, the two required field names appeared in all three rendered prompts. With b13758 they appeared in none. The new build took a median **3.17 seconds per record**, down from 5.99 seconds (47.0% less time). Its median input grew by 87 tokens, while generated output fell from 150 to 86 tokens. These are three different examples, each tested once. The shorter replies account for part of the time saved.

| Build | Direct checks (passed/6) | Edits (exact/3) | JSON records (correct/3) | Hermes tasks (passed/2) | Edit decode (tok/s) | Both Hermes tasks (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| b13758 | 6/6 | 3/3 | 3/3 | 2/2 | 45.02 | 188.70 |
| b13801 | 6/6 | 3/3 | 3/3 | 2/2 | 45.17 | 188.89 |

The six direct checks cover literal output, Python interval merging in an isolated grader, decimal arithmetic, structured tool arguments, recall of two records and integer arithmetic. Each of the three edits must preserve every character except the requested renames across 18 functions. The rate is the median provider decode speed for those edits, including any reasoning tokens. [Inspect the numeric results, hashes and memory summary](../results/architecture-sweep/dec29-muse.json)

## Does the schema reach the model?

A [change in llama.cpp](https://github.com/ggml-org/llama.cpp/pull/35795) targets JSON schema handling in Muse. Three synthetic job queues each specify a pool, an initial job count and a number completed. The request supplies two required property names only through its JSON schema. We checked whether both names appeared in the rendered prompt, whether the reply contained exactly one string and one integer with the right names, and whether both values were correct. Duplicate keys fail.

| Build | Keys visible in template (runs/3) | Valid shape (runs/3) | Correct values (runs/3) | Blocked (runs) | Input (tokens) | Generated (tokens) | Decode (tok/s) | Wall (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| b13758 | 0/3 | 3/3 | 3/3 | 0 | 181 | 150 | 30.72 | 5.99 |
| b13801 | 3/3 | 3/3 | 3/3 | 0 | 268 | 86 | 41.91 | 3.17 |

Times and counts are medians for requests that returned a response. Template visibility comes from the separate `/apply-template` endpoint. The generation server can constrain a reply independently. The input token count is the server’s measurement during generation. [Inspect the numeric results, hashes and memory summary](../results/architecture-sweep/dec29-muse.json)

## Hermes delegation and code repair

Delegation requires a real child task and a correct final result. Repair requires a changed implementation, unchanged fixtures and successful visible and independent checks. Both use a verified local provider. Each configuration ran each workflow once.

| Build | Workflow | Result | Parent calls (count) | Child calls (count) | Generated (tokens) | First chunk (s) | Wall (s) | End to end (tok/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| b13758 | Delegation | Pass | 3 | 2 | 364 | 12.49 | 80.61 | 4.51 |
| b13758 | Code repair | Pass | 5 | 0 | 716 | 14.29 | 108.09 | 6.62 |
| b13801 | Delegation | Pass | 3 | 2 | 364 | 12.49 | 81.24 | 4.48 |
| b13801 | Code repair | Pass | 5 | 0 | 716 | 14.27 | 107.65 | 6.65 |

End-to-end rates divide the tokens from all model calls by elapsed task time, including tool use. The first streamed chunk can arrive before visible text. The direct requests used nonstreaming responses, so they do not supply first-visible latency. [Inspect the numeric results, hashes and memory summary](../results/architecture-sweep/dec29-muse.json)

## Memory and test conditions for Muse

Each process started separately after at least a minute of stable memory. Peak resident set is the sampled sum across the server process tree and may count shared memory multiple times. Available memory and swap growth use the host’s measurements.

| Build | Startup (s) | Minimum available (GiB) | Peak process RSS (GiB) | Peak swap growth (MiB) | Warning samples (count) |
| --- | ---: | ---: | ---: | ---: | ---: |
| b13758 | 5.79 | 11.61 | 17.14 | 0.00 | 0 |
| b13801 | 7.39 | 11.22 | 17.45 | 0.00 | 0 |

Mac B used 48 GiB of unified memory, [Meta’s retained INT4 Q4_K and DFlash 2 draft](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa), four draft proposals, one 65,536-token slot, Q8 KV, Flash Attention and prompt caching disabled. Low rendered as strength 8 in both template checks. Direct requests used temperature zero, seed 42 and up to 32,768 generated tokens over 3,600 seconds. [Hermes 1.0.8](https://github.com/NousResearch/hermes-agent/tree/a6a705983d77be85fa50121eb5f7768f4f6c321d) was pinned for both runs to preserve the existing tool and delegation checks. Each task allowed 64 turns and 7,200 seconds. The native harness stopped repeated visible passages if detected.

The [b13758 control](https://github.com/ggml-org/llama.cpp/releases/tag/b13758) is a local static Release build. The [b13801 candidate](https://github.com/ggml-org/llama.cpp/releases/tag/b13801) is the attested Apple Silicon release package. Build packaging and source both changed. These results compare the two installations on this machine. A single run per workflow cannot establish a repeatable speed gain. The tests do not contribute to the standardized 54-case accuracy score. [Inspect the numeric results, hashes and memory summary](../results/architecture-sweep/dec29-muse.json)
