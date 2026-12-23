# Cascade-3 and Qwen4 on standalone RTX 3090s

December 22, 2026 · [Direct and native receipts](../results/architecture-sweep/dec22-cascade3-final.json) · [Qwen4 native control](../results/architecture-sweep/dec22-qwen4-extended-native.json) · [Rubrics and fixtures](../benchmarks/capability-showdown/)

**Qwen4 Low finished the seven Hermes workflows cleanly on both PCs and earned 1,345.5 of 1,400 rubric points.** Each Cascade-3 compaction setting finished just three of 14 workflows cleanly. Moving the requested compression threshold to 24,576 tokens reduced context stops. It did not recover the required coding, artwork or object files.

## Why faster generation took longer

Each 54-item [direct pilot](../benchmarks/intelligence/) awards one point for each accepted answer. The four HumanEval+ items use independent functional tests. The other 50 items also have a separate strict-format result. Blank answers count as misses. Cascade-3 averaged 415,846 generated tokens per panel, including reasoning. Qwen4 used 95,734. The extra generation made Cascade-3 take roughly three times as long to finish a panel despite its higher decode rate.

| Windows 3090 | Configuration | Correct / attempts | Accuracy (%) | Blank (count) | Decode (tok/s) | First token (s) | First visible (s) | Time per panel (min) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| A | Cascade-3 · binary On | 112/162 | 69.14 | 21 | 156.03 | 0.14 | 9.94 | 47.30 |
| A | Qwen4 · Low | 50/54 | 92.59 | 0 | 108.88 | 1.07 | 1.99 | 15.79 |
| B | Cascade-3 · binary On | 112/162 | 69.14 | 21 | 145.57 | 0.16 | 10.78 | 50.59 |
| B | Qwen4 · Low | 50/54 | 92.59 | 0 | 104.10 | 1.16 | 1.89 | 16.02 |

Each host repeated the **same 54 items** under three Cascade-3 seeds and one Qwen4 control. Decode and first-token columns are medians across requests. First-visible timing covers the 141 replies per Cascade-3 host and all 54 Qwen4 replies. Each panel time sums request durations, averaged across runs on the host. The results describe this bounded sample. A full weighted intelligence score remains unavailable.

### Per-run accuracy and receipts

Both hosts recorded the counts below. Each link opens the individual timings and grades. The four function tests contribute to the main score and are excluded from the strict-format denominator.

| Sampling | Correct (/54) | Blank (/54) | Strict format (/50) | HumanEval+ (/4) | Per-case evidence |
|---|---:|---:|---:|---:|---|
| Cascade-3 · 20261222 | 39 | 5 | 34 | 3 | [A](../results/intelligence/reasoning-win-a-cascade3-b13589-32768-nvidia-seed20261222-on.json) · [B](../results/intelligence/reasoning-win-b-cascade3-b13589-32768-nvidia-seed20261222-on.json) |
| Cascade-3 · 20261223 | 40 | 7 | 37 | 3 | [A](../results/intelligence/reasoning-win-a-cascade3-b13589-32768-nvidia-seed20261223-on.json) · [B](../results/intelligence/reasoning-win-b-cascade3-b13589-32768-nvidia-seed20261223-on.json) |
| Cascade-3 · 20261224 | 33 | 9 | 28 | 4 | [A](../results/intelligence/reasoning-win-a-cascade3-b13589-32768-nvidia-seed20261224-on.json) · [B](../results/intelligence/reasoning-win-b-cascade3-b13589-32768-nvidia-seed20261224-on.json) |
| Qwen4 · temperature 0 | 50 | 0 | 42 | 4 | [A](../results/intelligence/reasoning-win-a-llamampere092-qsa-32768-low.json) · [B](../results/intelligence/reasoning-win-b-llamampere092-qsa-32768-low.json) |

For MMLU-Pro item 7462, the three Cascade-3 seeds produced a correct reply, a blank and a wrong reply in order on each host. Item 11910 stayed blank across all three seeds. A [separate 49,152-token diagnostic](../results/architecture-sweep/dec22-cascade3-repeats.json) did not recover the original item. Qwen4 correctly answered both. Diagnostics remain outside the pilot score.

## Native Hermes work

Each host attempted each workflow once per configuration. A clean exit requires a successful process and a final event. The [independent grader](../benchmarks/capability-showdown/grade.py) checks fixture integrity, the exported files and tool actions against 100 points per task. Native decode is the median of available task-level provider rates. Wall time includes tool execution. First-token timing was unavailable in these native trials.

| Windows 3090 | Configuration | Clean exits (/7) | Earned / assessed (points) | Tool errors (count) | Decode (tok/s) | Total time (min) |
|---|---|---:|---:|---:|---:|---:|
| A | Cascade-3 · standard | 1 | 25 / 700 | 86 | 126.97 | 105.11 |
| A | Cascade-3 · earlier | 2 | 10 / 700 | 146 | 134.18 | 108.01 |
| A | Qwen4 · Low | 7 | 669.5 / 700 | 10 | 108.37 | 26.55 |
| B | Cascade-3 · standard | 2 | 18.5 / 645 | 135 | 118.17 | 159.39 |
| B | Cascade-3 · earlier | 1 | 55.5 / 700 | 43 | 127.02 | 99.73 |
| B | Qwen4 · Low | 7 | 676 / 700 | 8 | 107.82 | 23.08 |

### Workflow points

| Task | A standard (/100) | A earlier (/100) | A Qwen4 (/100) | B standard (/100) | B earlier (/100) | B Qwen4 (/100) |
|---|---:|---:|---:|---:|---:|---:|
| Coding | 0 | 0 | 100 | 0 | 0 | 100 |
| Agentic | 0 | 0 | 100 | 0 | 0 | 100 |
| Web search | 25 | 10 | 100 | 0 | 20 | 100 |
| Troubleshooting | 0 | 0 | 95 | 12.5 | 35.5 | 91 |
| Image generation (SVG) | 0 | 0 | 100 | 0 | 0 | 100 |
| Dashboard | 0 | 0 | 77 | 6 of 45 assessed | 0 | 100 |
| Printable object | 0 | 0 | 97.5 | 0 | 0 | 85 |

**The dashboard on B was only partially graded.** The standard Cascade-3 preflight returned a different answer than expected. The dashboard earned six static points. An unclosed script tag prevented the primary browser test from returning a receipt, leaving 55 points unassessed. Repeating the assertions before the malformed script found no device rows, counts, graphs or required controls. That diagnostic leaves the original partial grade intact.

All 28 Cascade-3 workflows emitted visible final events. The exports included 27 final text files, with the earlier B SVG text missing. Neither clean SVG exit produced the required artwork. The grader found no required coding or object-design files in any Cascade-3 attempt. The four matched archive checks agreed on all 108 inspected paths. No native delegation requests appeared on the Cascade-3 routes.

### Compaction and comparability

Earlier compaction reduced context-limited provider calls from 18 to 7 and repetition stops from 4 to 2 across both hosts. Calls reaching 32,768 generated tokens increased from 12 to 18. Nine workflows with the earlier setting registered ineffective compression. The configured threshold alone cannot establish that compression succeeded.

The [Cascade-3 checkpoint](https://huggingface.co/Jpluethe/Nemotron-Labs-Cascade-3-30B-A3B-GGUF/tree/9f05e941b64ea074ffef4bc4db71739ec5228a4d) used llama.cpp b13589 with temperature 1.0, top-p 0.95, top-k 0 and min-p 0. Native tests used seed 20261222. Hermes requested Low, with only binary template states verified per call. [Qwen4](../results/architecture-sweep/dec22-qwen4-extended-native.md) used llamAmpere 0.9.2 with verified Low. The checkpoint, sampling, runtime and placement differ. Each PC used its own Hermes revision throughout the native comparison.

The shared limits were 64,000 context tokens, up to 32,768 generated tokens per call including reasoning, 3,600 seconds per question and 7,200 seconds or 64 turns per workflow. Inputs above 31,232 tokens leave less than the full generation allowance. The measurements compare complete configurations and support a local task choice. They do not isolate a causal model or hardware advantage.
