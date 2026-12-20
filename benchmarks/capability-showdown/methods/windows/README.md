# Independent RTX 3090 capability testing

Each standalone Windows 3090 hosts one tested model at a time. Both run the same seven synthetic tasks as cloud baselines through actual native Hermes CLI. The first pass requests Medium reasoning, a 300-second agent budget, 330-second timeout and 20 tool turns. The agentic task additionally enables native delegation. Each case starts an isolated Hermes home and fresh fixture directory. Tools operate only on supplied synthetic data; the WebSearch case can fetch specified public RFCs. Independent graders assess the actual outputs.

## Matched harness

The two Windows systems downloaded the exact [Hermes source revision 519585b780c9f94c7b128702f645b0b8ea858447](https://github.com/NousResearch/hermes-agent/commit/519585b780c9f94c7b128702f645b0b8ea858447), matching the cloud baseline source revision. Official codeload archive SHA256 `104981fb5bd641db455e4de18bae1262b03659a6b650d96672b5f90a5ebd55c0` matched on both. Verified source-file SHA256s:

| File | SHA256 |
|---|---|
| hermes_cli/main.py | 8c90ca0f742ec4062c904d31bc12dd92695fa821f8ecc1e00c5d8b6152ede9f4 |
| hermes_bootstrap.py | 39e072b4e22712096618283a3f380dfe0d6e5767a80867c6330d748e853e0058 |
| agent/chat_completion_helpers.py | 356ff108ce7bec50cdcf6bffea1534f48155f1424bf11975772bdece10ea3f74 |
| hermes_cli/config.py | d9e263cab93b77510cb5e7791f0a27ba060aae94ef56824c406dd293e08bdddf |
| pyproject.toml | f0aea0738d8cdab17dca5b0a9ccc7ed2c16a99dc348148e7a937ae760e368edd |
| uv.lock | d62b333e2f7dd30426cfe25f4d03edb3b9bca63253a48c00e68926c188af7494 |
| run_agent.py | 1009174433e4c962171df436ee2ea6620904e77a76040d143a2b47731ffc42c6 |

Use the existing verified Windows Hermes dependency environments as temporary source overlays. A uses Python 3.14.9/OpenAI SDK 2.54.0; B uses Python 3.11.15/OpenAI SDK 2.24.0. The orchestration process uses Python 3.14 on both. Source files remain private to the isolated benchmark and production configuration is preserved. Both hosts passed the model-free `overlay-smoke.py` native tool-call test (two mock endpoint calls, `read_file` executed, requested Medium verified, final marker, exit zero). This smoke is not a scored trial.

Stage the archive `hermes-source-519585b.tar.gz` and extract under `hermes-source-overlay/` next to the runner. The previous verified Windows interpreter pointer files in the local benchmark tree are `cuda-dec14/hermes-python.ready` (A) and `architecture-sweep-b13435/native-runner/hermes-python.ready` (B). They contain an absolute dependency interpreter path and are private local configuration. The runner checks the smoke result and archive before use.

## Selected model placement and pins

| Model | Exact model revision/quant | Serving configuration | Effective reasoning |
|---|---|---|---|
| Qwen4-35B-A3B | [Packed UD-IQ4_XS 19470ce](https://huggingface.co/chenwainuo/Qwen4-35B-A3B-qwen4_fast/tree/19470ce0e2f23c891123b288879d9396980a437e) | [qwen4_fast v0.4.1 647a9a6](https://github.com/chenwainuo/qwen4_fast/releases/tag/v0.4.1), hybrid DFlash2, CUDA experts with host PLE, embeddings and codebooks, INT8 KV, four host prefix states | Medium aliases High |
| SelfForge 35B Gen3.2 | [Q4_K_M 7bad7ad](https://huggingface.co/joshuaswarren/SelfForge-35B/tree/7bad7ad6fdcc9b4e78c652d69016644efc3ee17d) | [llama.cpp b13265](https://github.com/ggml-org/llama.cpp/releases/tag/b13265) CUDA12.4, 26 CPU expert layers, host PLE, Q8 KV | Medium requested, effective unverified |
| MiniCPM5-15B-A2.5B | [Q8_0 b88a799](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/tree/b88a7997e986940c7c55bb6f584ff73d2322ae66) | [llama.cpp b13435](https://github.com/ggml-org/llama.cpp/releases/tag/b13435), full CUDA requested, Q8 KV | Medium requested, effective unverified |
| LFM2.5-24B-A2B | [QAD Q4_0 d790f11](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B-GGUF/tree/d790f111166905bfb36a81e12a403701ac23a1ca) | llama.cpp b13435, full CUDA requested, Q8 KV | Always thinking |
| DeepSeek V4.1 Flash 1214 | [GSQ-RCO-IQ2_XXS + Q3_K Engram fa6c9f4](https://huggingface.co/AtomicChat/DeepSeek-V4.1-Flash-1214-Uncensored-GSQ-RCO-GGUF/tree/fa6c9f4c3e5963f9242eb331b457d9f6e44e0baa) | [Abyss v1.3.266 b69a647](https://github.com/zephel01/Abyss/tree/b69a647e8642e1c2ffadac2d34029c190a7698a6), isolated DSML fix, 48 GiB host allocation, GPU+RAM+SSD | Medium requested, server 256-token thinking cap |

All local serving configurations advertise a 65,536-token context. The script includes exact artifact sizes and SHA256 values for model, runtime, draft, tokenizer, separate PLE and bridge. DeepSeek rechecks the original seven-shard pinned total and sidecar hash rather than rehashing the 223 GB model data in every trial. The previous full verified residency and native acceptance of this route remain in the [standalone inference report](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/docs/inference-watch.md#deepseek-1214-abyss-preparation-on-windows-3090-b).

## Setup and execution

Arrange existing runtime/weight staging trees described by the [architecture sweep](https://marslauncher.github.io/hermes-local-ai-benchmarking/#architecture-sweep) and [Windows placement study](https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/docs/windows-placement-and-mac-optimization.md). Place the selected seven-case suite's `cases/` and `manifest.json` under `suite/` next to the runner. Set private roots and run with the following general commands:

```powershell
$env:CAPABILITY_WINDOWS_BASE='<private benchmark root>'
$env:CAPABILITY_WINDOWS_SECONDARY='<second SSD benchmark root>'
py -3.14 overlay-smoke.py A
.\run-lane.ps1 -HostAlias A -Models 'qwen4-35b,minicpm5-15b,self-forge-35b'
# Other independent 3090:
py -3.14 overlay-smoke.py B
.\run-lane.ps1 -HostAlias B -Models 'lfm25-24b,deepseek-1214'
# Separate longer-budget recovery with first-pass evidence retained:
.\run-lane-recovery.ps1 -HostAlias B -Models 'deepseek-1214' -RunId recovery-900 -Deadline 900 -MaxTurns 40 -Cases 'coding,agentic'
```

The script acquires the existing host benchmark lock, waits for idle GPU and RAM, then opens a private localhost listener with the pinned runtime. It monitors GPU temperature/VRAM and host RAM at runtime, stops owned processes on guard triggers, and releases the listener. The wrapper only pauses authorized competing Docker Desktop workloads on A. It captures original running container IDs, and restores and verifies their health afterward. It leaves unrelated VM workers available. The output bundle contains selected synthetic artifacts and sanitized trial measurements. The native provider decode is weighted by per-request output and decode time. End-to-end throughput divides Hermes aggregate generated tokens by complete workflow wall time. Report actual unsupported telemetry blank.


After each CASE_READY event, run `export-with-inputs.py <run-id> <model-id> <case>` to preserve all actual post-run fixture inputs inside the output ZIP transport. The remote input bytes are graded against the immutable manifest, so modified input files cannot appear verified just because the collector still has copies of the originals. Run `export-route.py <run-id> <model-id>` after MODEL_DONE to retain sanitized runtime buffer-placement and teardown evidence. Separate recovery artifacts retain their original run ID.

### Native continuation

Where a first-pass timeout left real actions or partial artifacts, the recovery runner can use `-ContinueFrom initial -RunId continuation-<model> -Deadline 300 -MaxTurns 20 -Cases '<comma-separated cases>'`. Hermes gateway resumes the original isolated root session with its frozen launch policy, including cwd and provider endpoint. The runner preserves a first-pass case copy and a consistent SQLite backup before resuming, verifies the original private port is free, rebinds the same pinned model route to it, and invokes `--resume` without creation overrides. The supported model-free continuation test executed a real file read in the old synthetic profile and observed Medium on two mock requests before a successful final marker. After a forced stop, Hermes may fence the lost admission as unknown. The first recovery returned exit 3 without sending the continuation to the model. The supported `sessions discard <root-id> --yes` control acknowledges only unknown admissions after the backup while retaining the transcript and filesystem. The formerly lost input is never replayed automatically. The unpause control duration is recorded separately from the additional scored model turn. The original first-pass receipt/raw logs remain intact. Continued actual case outputs are copied into the new run directory. Usage is measured as the difference between the original and cumulative Hermes session totals, and both added and cumulative wall/token metrics are retained. A resumed synthetic action sequence never overwrites first-pass published evidence or enters its leaderboard score.

The original runner had a Windows SQLite WAL read race after a forcibly timed-out agent. It erased the case receipt collection and caused a model-wide abort. Recovery preserves actual previously exported outputs and raw first-pass statuses, uses the independently recovered committed DB and provider logs for attempted cases, and retries transient database read errors. A case-level infrastructure error does not abort subsequent cases while the private serving process is healthy. Unattempted categories are retried in an otherwise identical 300-second/20-turn first-pass recovery lane, whereas a longer or resumed model attempt remains separate.

### DeepSeek expert-tier measurements

Run `deepseek-boundary.py <run-id> <case>` immediately after each case receipt to align the per-request provider/engine decode observations to the persisted native Hermes response token and API call counts. Run `deepseek-telemetry.py <run-id> <case>` for the same boundary to export verified numeric engine measurements. The helper matches request order and independently rounded decode rate, and weights the completed-request metrics by generated tokens. Canceled requests are preserved separately. SSD wait milliseconds per generated token and CPU expert-lane milliseconds per generated token can overlap, so their sum should not be taken as a decomposition of decode latency. VRAM hits are percentages, reads/waits/promotions/fetches are counts per generated token, and occupied expert-cache slots are counts. Placement proof and per-request receipts distinguish a model that is usable across GPU, RAM and SSD from one resident entirely in GPU memory.

`deepseek-progress.py <run-id> <case>` exports per-request numeric stream-progress and confirmed 256-token closure markers, aligned to the provider boundary. The runtime progress label may say `thinking` even after an explicit closure marker and is retained only as a progress count. For an unfinished final request, a separately recorded final partial progress count is kept outside committed Hermes outputs and completed decode rate. In the extended dashboard test this distinguished 220 committed tokens (two complete responses) from 10,343 partial streamed tokens in the interrupted final request.

## Muse Glimmer 1.5 30B (RTX 3090 B)

The December 18 model addition used the official [Meta GGUF revision 916bf4e](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa), a dense QAD INT4 checkpoint in Q4_K with 27.85B text GGUF parameters and a separate DFlash2 draft. The 15,686,273,440-byte target and 1,883,980,192-byte drafter were checked against their published SHA256 values. No vision projector was loaded because the identical seven-case suite uses text artifacts including SVG. The native 1,048,576-token model was tested at the same 65,536-token configured window as other Windows trials.

The [official getting-started guide](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B/blob/main/GETTING_STARTED.md) specifies Q4_K for pre-Blackwell CUDA, F16 KV, native DFlash with 15 maximum draft tokens and recommended sampling (temperature 1, top-p 0.95, top-k 64). The latest published [llama.cpp b13468, commit 87a9305f](https://github.com/ggml-org/llama.cpp/releases/tag/b13468), CUDA 12.4 x64, was chosen for its native Windows route. The launch used `--spec-type draft-dflash`; the engine resolved the official checkpoint's DFlash2 candidate-selector variant, confirmed by the runtime log. The new vision PR was outside this release and the hybrid mixed-KV PR was still open, so the measured text-only route uses F16 KV for both global and sliding-window layers. The target logged all 53/53 GPU layers and the draft 6/6, with both contexts allocated at 65,536 tokens. Target buffer 14,947.08 MiB, draft 1,784.23 MiB, target KV 832 + 87.75 MiB, draft KV 45 MiB, and 5,530 MiB GPU free after loading provide actual placement evidence.

Run `stage-muse-windows.ps1 -StageRoot '<private SSD directory>'` to reproduce exact artifact staging and hash checks, then configure the unchanged Hermes 519585b source overlay described above:

```powershell
$env:CAPABILITY_MUSE_STAGE='<private SSD directory>'
$env:CAPABILITY_MUSE_KV='f16'
$env:CAPABILITY_MUSE_DFLASH='1'
.\run-lane-muse.ps1 -HostAlias B -Models 'muse-glimmer-15' -RunId 'muse-glimmer-primary' -Deadline 300 -MaxTurns 20
```

Before scoring, `run-muse-hermes.py` applied a fixed synthetic request to the runtime prompt renderer, verified that explicit Medium corresponded to the model's learned numeric strength 32, and passed a real isolated native Hermes typed `read_file` smoke with an exact file marker and visible final response. Strength 32 is a learned setting, not a 32-token reasoning cap. The same artifact fixture prompts, native toolsets, 300-second/20-turn limits and independent graders then ran all seven cases. The provider did not report independently countable reasoning tokens in aggregate usage; the configured effort and actual prompt-render marker provide evidence of reasoning configuration. Do not interpret the reported zero reasoning-token telemetry as an absence of reasoning.

Use `muse-telemetry.py muse-glimmer-primary <case-id>` to export sanitized per-request DFlash2 generated/accepted draft counts, decode timing and scope. Each trial's boundary independently agrees with both its engine receipt and committed Hermes output; the aggregate reranking does not include the separate native smoke. The benchmark did not change production Hermes, VM workers, or schedules. All seven tasks produced actual outputs and closed normally; the wrapper released the private listener, all owned processes, and GPU memory after completion.

## December 19 Muse native expansion coding

The [separate coding result](../../../../results/capability-showdown/muse-glimmer-15/coding/dec19-expansion-native-v1/receipt.json) completes one pending native-v1 case using [Hermes source 364f6582](https://github.com/NousResearch/hermes-agent/commit/364f6582025d4c9c85690e1030924699f175b02d) and the [immutable capability fixture and grader commit 75654ed5](https://github.com/Marslauncher/hermes-local-ai-benchmarking/tree/75654ed5c7d29e70df8ecfdfc33f850321bb3685/benchmarks/capability-showdown). It preserves the original model and runtime artifact pins while verifying the expansion protocol of Medium rendered strength 32, temperature 0, seed 42, one 65,536-token slot, 4,096 generated tokens per request, 12 tool turns, 420 seconds for the native job and a 425-second outer timeout. The native probe has separate time and token accounting. Exactly nine measured requests passed wire-control verification and completed. The fixture grader passed all 12 hidden tests.

The source archive was created from the pinned revision already present in the local Git repository and verified during deployment with SHA-256 `bed591576149748b9b8bb4308a4ddb4e90fbc13740f9437e6dc2571e6938e1e1`. The native dependency environment reported Python 3.11.15, OpenAI SDK 2.24.0 and aiohttp 3.14.3. The [official model checkpoint](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/tree/916bf4e6737f6e99751310a7d4c569f21da516aa) and [llama.cpp b13468](https://github.com/ggml-org/llama.cpp/releases/tag/b13468) target/draft/runtime digests are stored in the result receipt. Server logs verified 53/53 CUDA target layers, 6/6 CUDA draft layers and F16 KV.

Use the checked-in [expansion runner](run-expansion-muse-coding.py), with only the stage paths generalized and the draft path omitted from receipt flags. Copy the existing `run-muse-hermes.py` and `run-local-hermes-recovery.py` into the chosen showdown root along with the exact suite directory and its unchanged fixtures. Supply an isolated stage containing the exact Git archive `hermes-364f6582.zip`, extracted under `source/`, and an empty `isolated-env/` folder. Verify the immutable revision and file hashes. The archive hash binds the measured bytes; a separately regenerated archive with different bytes must be verified as a new staging artifact before substituting it.

```powershell
$env:CAPABILITY_EXACT_STAGE = '<private expansion stage>'
$env:CAPABILITY_SHOWDOWN_ROOT = '<private showdown runner and suite root>'
$env:CAPABILITY_WINDOWS_BASE = '<local Hermes benchmark lock and metadata root>'
$env:CAPABILITY_WINDOWS_SECONDARY = '<model/runtime staging root>'
# CAPABILITY_MUSE_STAGE can explicitly select the verified official Muse assets.
py -3.14 run-expansion-muse-coding.py
```

The script uses the existing native interpreter and the isolated pinned source, refuses a conflicting benchmark lock or inadequate idle GPU/RAM headroom, verifies model/runtime SHA-256s, and starts only private loopback listeners. The model uses the same official DFlash 2 target and draft, with no vision projector. A per-request proxy verifies the numerical reasoning template and fixes the wire sampling and output parameters. After the case it stops its owned route and releases both benchmark locks. The stage paths are operator-specific; production configuration and other workloads are preserved.

The independent scorer takes the generated results with the original synthetic prompt and input copied intact. Code output is stored as text in the [run artifact directory](../../../../results/capability-showdown/muse-glimmer-15/coding/dec19-expansion-native-v1/), and the recorded grader SHA-256 is `a28e1ba467467629d2e19d6479edc08a22dde0f5cb43d02fb059ea0a3ff42379`. First-token latency was not separately instrumented. The single trial is a secondary model-card result and is excluded from the original 300-second, 20-turn matched benchmark ranking.
