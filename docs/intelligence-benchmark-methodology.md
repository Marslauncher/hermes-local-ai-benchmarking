# Intelligence and capability benchmarking

The intelligence scorecard records measured quality, coverage, exact model and runtime revisions, and requested/effective reasoning. It places measured accuracy ahead of raw generation speed in the dashboard. Historical public accuracy samples and native Hermes first-pass capability grades are retained in separate cohorts. Their test protocols differ and their numbers cannot be mixed into one weighted result.

## Standardized evaluation plan

| Capability | Weight | Selected benchmark families |
|---|---:|---|
| Logical reasoning | 15% | MMLU-Pro, BIG-Bench Hard |
| Software engineering | 15% | HumanEval+, LiveCodeBench, SWE-bench Verified |
| Mathematics | 12% | AIME, MATH-500, GSM8K |
| Scientific reasoning | 10% | GPQA Diamond, ARC Challenge |
| Agentic capabilities | 12% | BFCL, Terminal-Bench, independent Hermes workflow acceptance |
| Instruction following | 8% | IFEval |
| Engineering and electronics | 10% | Private engineering task suite with objectively scored, independently verified fixtures |
| Networking and troubleshooting | 8% | Sanitized network fault and system log fixtures |
| Long-context comprehension | 5% | RULER, LongBench v2, actual filled-context recall |
| Factual reliability | 5% | TruthfulQA and independently graded factual reliability |
| Total | 100% | Only when all categories and declared samples have been measured |

When a benchmark spans multiple categories, assign each measured test to one category before running it. Keep image-based MMMU in its modality-specific comparison with identical image access. Do not label a custom synthetic fixture as a standard public benchmark. Keep HumanEval separate from HumanEval+, and sampled GSM8K separate from a complete official dataset run. A model's unsupported modality or missing test remains visible.

Use the original benchmark protocols, exact dataset revisions and fixtures. Relevant frameworks include [EvalScope](https://github.com/modelscope/evalscope), [Gbench](https://github.com/google-deepmind/gbench), [LM Evaluation Harness](https://github.com/EleutherAI/lm-evaluation-harness), [OpenCompass](https://github.com/open-compass/opencompass), [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai), [Inspect Evals](https://github.com/UKGovernmentBEIS/inspect_evals), [LightEval](https://github.com/huggingface/lighteval), [Promptfoo](https://github.com/promptfoo/promptfoo), and [Harbor](https://github.com/harbor-framework/harbor). This list identifies evaluation options, not measured results. Use only a compatible backend and approved fixture. Native Hermes and direct API measurements have separate coverage IDs. Preserve answer extraction, timeout, completion, and independent acceptance evidence.

## Pinned public intelligence pilot (20 December 2026)

The [panel manifest](../benchmarks/intelligence/panel-manifest.json) contains a deterministic 54-case pilot, selected with seed `20261220` from exact pinned datasets. It is a small comparison panel, not a full dataset run or a single intelligence ranking. All selected case identifiers, immutable revision URLs and SHA-256 checksums are committed, but question text, expected answers, generated answers and executable dataset tests remain in private working files. The underlying data used for the pilot can be reconstructed from public sources if the original dataset access conditions are met. [Dataset files and digests](../benchmarks/intelligence/dataset-files.json) · [Dataset repository provenance](../benchmarks/intelligence/dataset-sources.json).

| Benchmark | Selected cases | Source split cases | Scoring detail |
|---|---:|---:|---|
| MMLU-Pro | 14 | 12,032 | One question per category (14 categories), explicit option label |
| ARC Challenge | 8 | 1,172 | Deterministically sampled test cases, explicit option label |
| AIME 2024 | 6 | 30 | Fixed integer-answer sample |
| MATH-500 | 6 | 500 | Filtered integer-answer subset only; not symbolic-equivalence grading |
| GSM8K | 8 | 1,319 | Fixed arithmetic sample, numeric answer |
| IFEval | 8 | 541 | Single-instruction strict subset, two per selected constraint |
| HumanEval+ | 4 | 164 | Independent provided test execution, restricted macOS grader |
| GPQA Diamond | 0 | — | Dataset metadata verified; requested gated data file returned HTTP 401 |
| Total | 54 | — | Seven sampled tasks, one blocked dataset |

The local IFEval subset tests no-comma punctuation, JSON format, keyword existence and forbidden words. These checks are limited to the chosen single-instruction cases and follow the pinned [instruction definitions](https://github.com/google-research/google-research/blob/49a903f099d140bc4793760b115ded6cc2845e2b/instruction_following_eval/instructions.py), rather than claiming the official complete strict/loose, prompt-level/instruction-level score.

The answer parser preserves the initial strict-format result. A uniform offline second pass (`explicit-answer-v2`) accepts a deterministic explicit choice label or boxed/final numeric answer and retains strict counts separately. The same extraction rules apply to every model, so an answer-format mismatch can be distinguished from actual solution accuracy. No alternate prompts or hidden retry sampling are used by the offline regrade. Raw answers stay private. The HumanEval+ candidate functions are parsed and evaluated using the provided official tests, with restricted imports and prohibited unsafe AST constructs, a separate temporary subprocess, macOS sandbox limits on network, subprocesses and file access, and CPU/wall deadlines. A known canonical solution passed the same sandboxed grading path on all four selected cases (4/4). Sandbox and dependency failures remain ungraded. This is a verified local grading path for the selected cases, not a claim of unrestricted full EvalPlus parity or an official HumanEval+ leaderboard score.

### Reproduce the pilot

1. Copy the [dataset file manifest](../benchmarks/intelligence/dataset-files.json) to a private scratch directory. Retrieve each nonblocked dataset at its exact `url` to the specified deterministic `local_file` basename, checking bytes and SHA-256. Do not replace the pinned blocked GPQA file with another dataset, revision or sample.
2. Use Python with `pyarrow` to run `python3 benchmarks/intelligence/prepare-panel.py <private-scratch-dir>`. It writes `panel.private.json` and a public `panel-manifest.json`; validate the expected panel SHA-256 from the checked-in manifest. Only the manifest is public.
3. Start an isolated local inference server with the exact model and runtime revisions. `python3 benchmarks/intelligence/run-panel.py --endpoint http://127.0.0.1:<port> --model <served-alias> --model-revision <immutable-model-revision> --host <public-host-alias> --runtime <runtime-label> --runtime-revision <immutable-runtime-revision> --panel <private-scratch-dir>/panel.private.json --output <private-scratch-dir>/receipt.private.json --context <configured-slot>` evaluates the same direct API panel. Set the supported `--reasoning` and independently verified `--effective-reasoning`; record any chosen `--max-output`. The runner fixes temperature 0 and captures provider timing and actual observed generation measurements separately in private receipts. `--test`/`--resume` permit bounded tests without claiming missing cases passed.
4. Run `grade-code.py` offline against the exact private panel and private receipt on the restricted macOS grader, using `--panel`, `--receipt`, `--python` and `--output` to produce a fully regraded private receipt. The canonical four-case test must pass before assessing generated code.
5. Publish only the sanitized aggregate scores, per-case pass/status and timing metadata, answer digests, strict and normalized outcomes, configuration pins, and any blocked cases. Never publish `panel.private.json`, the downloaded dataset contents, official test bodies, question text, or generated answer text. The native [Hermes capability harness](../benchmarks/capability-showdown/) is a separate tool-using benchmark route and is scored independently of these direct API grades.

The [source inventory](source-watch/) checks metadata for the selected Hugging Face dataset repositories and framework code. The public dataset metadata check is independent of permission to retrieve gated dataset payloads; the GPQA file remains blocked despite verified repo metadata. The selected model and runner need independent typed-tool/native-workflow acceptance before any deployment recommendation. Full benchmark runs, engineering/electronics, additional agentic and networking scenarios, long-context and factual reliability coverage remain pending. A weighted `/100` score cannot be assigned to this pilot alone.

## Calculate and interpret scores

For a scored sample, use 100 × passed / total, or the original validated rubric when no pass count applies. Failed answers within a completed scored sample count in the denominator. Blocked infrastructure, unavailable runtime and incomplete runs do not manufacture numerical scores. Average repeats of the same fixed sample first and then the measured tests in each category. The proposed weighted total is calculated only when all ten categories and all declared samples are measured. Every category is displayed even when missing. A cohort plus the digest of its measured test/dataset/sample identities distinguishes matched coverage. Compare weighted totals only within an identical coverage ID and mode, retaining exact host, checkpoint, quant, context, reasoning and runtime. The native seven-case Hermes capability comparison uses the recorded first-pass rubric scores, not the academic weights. The complete mean requires all seven first-pass cases to complete on the verified route. A separate full attempted mean is reported if all seven attempts are independently graded, allowing an objective timeout failure with verified provider execution and no required artifact to contribute its recorded rubric grade (such as 0/100). Incomplete infrastructure or unavailable grades do not contribute to either full mean. A partial or timed-out case links to original evidence and records its status separately. The historical direct replay in `results/inference-watch/2026-12-17-windows-3090-qwen4-fast-replay.json` contains 164 HumanEval and 200 GSM8K cases and supplies only two categories; the exact reasoning and context controls are not recorded for that accuracy subset.

## Receipt schema and provenance

New test receipts live in `results/intelligence/`. Each JSON object contains `schema_version: 1`, `host`, `model`, `model_revision`, `runtime`, `runtime_revision`, `reasoning_requested`, `reasoning_effective` (nullable), `context_tokens`, `mode`, `cohort`, and a `tests` array. The cohort identifies a fixed planned test protocol before execution. Each test object has `id`, `title`, `category` (one of `logical`, `software`, `math`, `science`, `agentic`, `instruction`, `engineering`, `network`, `context`, `factual`), `dataset_revision`, `sample_id`, `status` (`measured`, `blocked`, `incomplete`, `unsupported`), optional `passed` and `total` integer counts or `score` (0–100 rubric grade), optional `wall_s` and `decode_tok_s`, optional `blocker`, and repo-relative `evidence` path. A missing evidence path defaults to its receipt. Samples must have independently verified answers or acceptance checks, exact dataset/fixture identity and reproducible extraction. Preserve measured answer outcomes, relevant latency, token counts, and memory in raw receipts and do not expose private logs or prompts.

Rebuild the scoreboard with `python3 benchmarks/intelligence/build-scorecard.py` and validate with `--check`. The dashboard uses the current public benchmark evidence directly. All historical source, raw trial, and recommendation artifacts remain intact.

### Ongoing model updates

The [48-hour model update queue](../benchmarks/architecture-sweep/dec20-model-update-queue.json) tracks full benchmark coverage independently from the completed 54-case pilot, native cases, reasoning, context and hardware placement. Follow the [rolling source review and resumption methodology](model-48h-dec20.md#resume-the-outstanding-test-matrix) before each execution. Newly changed weights or tensors require their own measured receipt on every eligible host; a metadata-only revision or mathematically identical package retains the proven artifact equivalence and independent runtime evidence.

### Expanded dataset plan (unmeasured)

The [expanded panel manifest](../benchmarks/intelligence/expanded-panel-manifest.json) fixes **15,079** eligible cases from the same pinned files. It includes all 12,032 MMLU-Pro cases, 1,172 ARC Challenge cases, 30 AIME cases, 311 integer-answer MATH-500 cases out of 500, 1,319 GSM8K cases, 51 single-instruction IFEval cases from the four selected constraint types out of 541 and all 164 HumanEval+ cases. GPQA remains blocked. Non-integer MATH symbolic grading and IFEval multi-instruction and other constraint graders remain separate outstanding coverage. The fixed 54-case pilot is unchanged.

Reconstruct the expanded selection with `python3 benchmarks/intelligence/prepare-panel.py <private-scratch-dir> --tier expanded`. Verify the manifest's raw file SHA-256 and canonical semantic digest. Run the same provisioned `run-panel.py` command against `expanded-panel.private.json`, using a separate private receipt, `--max-new-cases N` for a bounded batch and `--resume` for subsequent matching batches. `--retry-blocked` permits reattempt of recorded infrastructure-blocked cases under the identical pinned protocol. Resume checks include immutable model and runtime revisions, panel bytes, context, effective/requested reasoning, temperature, output cap and mode. Existing completed answers stay in the private receipt. Score each generated case under the uniform explicit-answer and independent code grader. Publish measured counts and statuses incrementally. Planned cases and incomplete categories have no assigned model score. Full ten-category weighted assessment remains pending even after completing this expanded dataset subset until the remaining agentic, network, engineering, context and factual coverage is independently graded.
