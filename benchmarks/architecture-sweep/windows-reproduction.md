# Windows 3090 architecture qualification

The test hosts are independent RTX 3090 systems with 64 GiB DDR5 (A) and 128 GiB DDR4 (B). Use the benchmark scripts with an isolated Windows Python 3.14 environment, localhost endpoints, a fresh output folder per arm, and sufficient free memory. Keep each host idle for a trial. Record GPU driver, physical memory, temperatures, actual model and cache buffers, and the state of any competing workloads. Restore those workloads after the trial.

## Pinned inputs

The shared fixture epoch is repository commit `4d1ab5d3f7e74cab302b1aef686dac88de37f9d3`. Copy the following committed files into the `--legacy` fixture directory using the destination names. Verify their SHA-256 before starting.

| Source | Local destination | SHA-256 |
|---|---|---|
| [scripts/mac-ai-bench.py](https://github.com/Marslauncher/mac-hermes-local-ai/blob/4d1ab5d3f7e74cab302b1aef686dac88de37f9d3/scripts/mac-ai-bench.py) | public-shared-code.py | `995c5f3df70f2fde6173d206cbda938d7bcf0512f465628ed55cfb5f326dbd83` |
| [benchmarks/bench-repo-context.py](https://github.com/Marslauncher/mac-hermes-local-ai/blob/4d1ab5d3f7e74cab302b1aef686dac88de37f9d3/benchmarks/bench-repo-context.py) | public-repo-context.py | `97bb4ee622192e49abd819c340d40feb3445c12e3d737da83cf99a513c881ba5` |
| [benchmarks/long-context/splash-context-bench.py](https://github.com/Marslauncher/mac-hermes-local-ai/blob/4d1ab5d3f7e74cab302b1aef686dac88de37f9d3/benchmarks/long-context/splash-context-bench.py) | public-context-ledger.py | `8865a718292a35f73e8a1574c45cf3d80499a40626d6eaea9a34d96d25cc4167` |
| [Native coding fixture](https://github.com/Marslauncher/mac-hermes-local-ai/blob/main/benchmarks/swift/swift_coding_fixtures.py) | public-swift-coding-fixtures.py | `598615a9b45a400f4a5ad24cc5c403f73bcc78d123b840b34bf11bfd87568ddf` |
| [Native Hermes runner](https://github.com/Marslauncher/mac-hermes-local-ai/blob/main/benchmarks/windows/native-hermes.py) | native-hermes-architecture-pinned.py | `7b1e0c660cf308b02f53096e7f23ec50e5b988e6558d4ad99c057e42567c1d72` |

Copy [bench-cuda.py](https://github.com/Marslauncher/mac-hermes-local-ai/blob/main/benchmarks/windows/bench-cuda.py) into that same directory. Initialize its one-byte runner.lock file for an exclusive Windows file lock. Supply the existing valid benchmark-only Hermes Python interpreter path in `hermes-python.ready` if the Hermes launcher requires a committed dependency environment. This file is local configuration, and must not be published. The B isolated-native recovery uses a separate runtime-local `native-runner` directory for the same exact fixture, native runner, and dependency interpreter pointer. The native runner dynamically verifies its pinned content and replaces its subprocess deadline with the recorded 180 seconds in memory.

Stage [llama.cpp b13435](https://github.com/ggml-org/llama.cpp/releases/tag/b13435), commit `0c93da0d76cbbb62489684e048407cfeff73bd31`, and matching Windows CUDA 12.4 archives into a private runtime directory. Record package, CUDA dependency, and executable SHA-256 in `runtime-pins.json`. Benchmark receipts carry the exact values. Runtime binary is placed at `runtime/llama-server.exe` under that directory. The package SHA-256 is `e40bfae9707afcbc0fb2568e51aa475be055bee84f2c80c09da86b1fc11c59a5` and the CUDA dependency SHA-256 is `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6`.

## b13435 expert fit

Store the exact three [stock Qwen4 Q4_K_M shards](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF/tree/3491e7cd686ae33d406931faf76db98fc6cb9c06) in `--legacy/weights`; the fit runner validates every file length and digest. Run `windows-fit-ab.py --legacy <fixture-directory> --runtime <runtime-directory> --out <new-results-directory> --host "Windows 3090 A"` on A; use the B alias on B. Add `--disable-cuda-graphs` for the explicitly separate graph-off recovery. A run uses the 16,384-token limit, Q8 KV, no drafting, reasoning Off, 128 generated token ceiling and 3 repetitions per input size. Manual uses 26 CPU expert layers plus host PLE. Auto invokes `--moe-cache-fit` and records whether the planner activates an expert cache. Both measured automatic configurations retained CPU-mapped PLE and embedding buffers, so they are hybrid.

## Model qualification

The primary artifact source and revision, byte size, SHA-256, context, exact runtime flags, direct output cap and memory evidence are stored inside each matching result file.

| Model | Artifact | Expected full-GPU test |
|---|---|---|
| [LFM2.5-24B-A2B](https://huggingface.co/LiquidAI/LFM2.5-24B-A2B-GGUF/tree/d790f111166905bfb36a81e12a403701ac23a1ca) | QAD-Q4_0, 13,578,190,880 bytes | 65,536 token Q8 KV, always reasoning |
| [MiniCPM5-15B-A2.5B](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/tree/b88a7997e986940c7c55bb6f584ff73d2322ae66) | Q8_0, 15,971,711,008 bytes | 65,536 token Q8 KV, Off and requested Thinking |

All architecture runners take `--model <exact GGUF file> --repository <model repository ID> --revision <commit> --sha <artifact SHA-256> --bytes <size> --legacy <fixture directory> --runtime <runtime directory> --out <fresh result directory> --host <public host alias> --reasoning <off or always>`. For LFM's initial run use `windows-architecture-qualify.py` and `--reasoning always`. Its larger-budget repeat uses `windows-architecture-qualify-budget.py` with `--output-cap 4096 --recall-cap 2048 --tool-cap 2048`. The model has no Off setting. The fixture measures generated versus visible-text first-token latency separately and keeps usage fields unsupported by the provider blank.

The isolated LFM native recovery uses `windows-architecture-qualify-tools-isolated.py`, with `--tool-only --output-cap 4096 --recall-cap 2048 --tool-cap 4096`. The initial MiniCPM run uses `windows-architecture-qualify.py --reasoning off`. The MiniCPM tool and native repeat uses `windows-architecture-qualify-minicpm-tools-corrected.py --reasoning off --tool-only --output-cap 128 --recall-cap 128 --tool-cap 2048`. The latter records default server sampling parameters from [the publisher's deployment guide](https://github.com/OpenBMB/MiniCPM/blob/main/docs/deployment/minicpm5-15b-a2.5b/llama_cpp.md), compares Off and Thinking direct tool modes and runs native Hermes with requested Low. A throughput record and a separate tool/native rescue must not be presented as identical serving settings or as a repeated native mean.

The original LFM direct tool grader performed a substring match for `2718`, which incorrectly rejected the correct formatted answer `2,718`. The corrected verifier accepts either numeric presentation with digit boundaries and still requires no redundant final tool call. Historical trial outputs were independently rescored against the visible synthetic server response. The original verdict is retained in the receipts; the larger-budget arm's recall and typed tool checks pass, while the 512-token arm still lacks visible throughput answers and fails exact recall. This adjustment fixes the grader without changing model output or measured timing.

Scripts preserve incomplete attempts, actual placement and context, and observed reasoning. A native tool or coding acceptance failure disqualifies a new deployment recommendation. A direct throughput result under one reasoning/output budget is independent of the native agent workflow and must be labeled accordingly.

## llamAmpere v0.9.1 native replay

Stage the [Windows CUDA 12 release](https://github.com/JakeATX/llamAmpere/releases/tag/v0.9.1) with `stage-llamampere-v091.py --out <runtime-directory>`. The release source revision is `eb035d1442fcf5068c5104d55a38a25d3cd510cf`, archive SHA-256 `6567f8be78880eb9b468f49da5ab0def7883a6ad7263563b3c033ff062d64177`, and server executable SHA-256 `ba211b9d6201c8afe5138810e882d926bf77999b63e47e565c0813f527c97a64`. The binary identifies itself as build 15656, internal commit `bcc2a60d4`. The staging runner validates the release artifact before extracting the isolated ZIP; it does not run an installer.

Use `native-xylolabs-llamampere-v091.py --weights <pinned-target-and-draft-directory> --server <verified-release-executable> --harness <pinned-native-runner> --lock <benchmark-lock-file> --out <new-out-directory> --host <public-host-alias> --repeats 3`. This preserves the prior 64,000-token slot, explicit Q4 KV, standalone target and optional MTP3 draft and native Hermes Low workflow. The exact [Xylolabs checkpoint](https://huggingface.co/Xylolabs/Qwen4-35B-A3B-GGUF/tree/4b9f97b8dfdef0a8ab95b4bc22293dac5bfc462e) is independently checked in the runner.

The Q4 KV configuration hit the runtime's QSA raw-cache type assertion during admission. [Pinned source ggml.c](https://github.com/JakeATX/llamAmpere/blob/eb035d1442fcf5068c5104d55a38a25d3cd510cf/ggml/src/ggml.c#L8875) requires F16 or Q8_0 for that path. The Q8 recovery runner `native-xylolabs-llamampere-v091-q8.py` changes only the cache quantization and disables automatic host MoE arena/cache and KV tiering to attempt the requested strict GPU residency. It records the exact new flags. Treat the Q8 case as a separate configuration, and compare it only against equivalent cache and placement settings. The prior Q4 failure remains visible.
