# December 21 continuation source review

At 02:34:42 UTC on December 22, the authenticated watcher covered all 292 previous entries. Compared with 01:28:26 UTC, 272 remained current, 17 changed and three returned HTTP 401. The 17 include this benchmark repository. The three failures retain the previous verified state where available. The user-directed model exclusion remains in force. No model or executable was fetched for this review.

## Implications for existing trials

* [oMLX PR 6841](https://github.com/jundot/omlx/pull/6841) reports 14% faster decoding on M5 Max and 25% on M5 Ultra with Glimmer DFlash2 at approximately 13.5K input. The change splits large verification batches only for unquantized global attention. These vendor results do not establish a gain on M5 Pro with Splash and INT8 KV. Compare the parent and merged MLX builds at identical cache precision separately.
* [FLYX 0.4.2](https://github.com/enwove/flyx/releases/tag/v0.4.2) adds Cascade-3 GGUF support. A future check needs native Ampere loader confirmation, actual CUDA residency and a matched placement comparison. [llama.cpp b13594](https://github.com/ggml-org/llama.cpp/releases/tag/b13594) is a prerelease whose five commits since b13589 target OpenCL. Keep b13589 for resumed tests. The [llamAmpere binary and release tag](https://github.com/JakeATX/llamAmpere/compare/f7076bb73bee1f16f9b3704eb5b5488951e99b99...v0.9.2) differ by the release documentation and merge.
* [vLLM Metal PR 1667](https://github.com/vllm-project/vllm-metal/pull/1667) removes a synchronization point in MPS MoE inference. Its trace came from an earlier implementation on Granite. No Qwen4 performance claim follows.
* The [original X link](https://x.com/liljomrh/status/2134534066200305726) surfaced in a [public RTX 3090 comparison](https://www.reddit.com/r/LocalLLM/comments/1yp8i9y/glimmer_15_is_3x_slower_than_qwen_4_35b_in/). Direct X retrieval was unavailable. The author changed runtime and worker count between Qwen4 and Glimmer. Compare single-worker task completion time and pass rate before testing multi-worker throughput. No external speed claim was counted as a fleet measurement.
* [Terminal-Bench](https://www.tbench.ai/leaderboard/terminal-bench/2.1) and [SWE-bench](https://www.swebench.com/) provide agent benchmark context. No public entry established a matched local model, quantization, runtime, tool harness and reasoning comparison. No scores were imported.

## Revision checks

| Project | Previous → current | Interpretation |
|---|---|---|
| [ashhart/TensorFold](https://github.com/ashhart/TensorFold/compare/b8506031727b557085630cce48fd1b5ba41ab2d2...45d4c2e90a0ba6700e676d98656d17fa5eaf5379) | b850603172 → 45d4c2e90a | DeepSeek Metal numeric parity and timing work. Outside the retained Mac model scope. |
| [ddalcu/mlx-serve](https://github.com/ddalcu/mlx-serve/compare/e1897262df67fce0d14f0034906dedaf12d7cf63...dc95f491e45198b3f9c5f8bea8e3c3df7148ff8c) | e1897262df → dc95f491e4 | Image and avatar features. No matched text decode evidence. |
| [enwove/flyx](https://github.com/enwove/flyx/releases/tag/v0.4.2) | v0.4.1 → v0.4.2 | Native Nemotron-H GGUF and prompt reuse fixes. Verify the CUDA 13 Windows loader with existing Cascade-3 weights before comparing. |
| [ggml-org/llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b13594) | b13589 → b13594 | Five changes targeting OpenCL. The current CUDA and Metal controls remain pinned. |
| [google-deepmind/gbench](https://github.com/google-deepmind/gbench/compare/34738b7f2fae9f001d77b81b1dd15921b39917e3...ecc76890dce903b7d32a3341764d9fa0e2391fb7) | 34738b7f2f → ecc76890dc | macOS test isolation support. Preserve the calibrated grader. |
| [jesdga95/basalt](https://github.com/jesdga95/basalt/compare/559bbe58b971153520db3045a3fc2ae5814ade3c...99ea07f395ee651ff662ed1153217342bdef4e47) | 559bbe58b9 → 99ea07f395 | AVX2 sparse projections for Mistral 5 Nano. No change to the active runs. |
| [jundot/omlx](https://github.com/jundot/omlx/compare/6581c2b4ccdc914665674c2d2575adae214b8942...a1df4a17ac59562ea748cebc63861e9fea21ac56) | 6581c2b4cc → a1df4a17ac | Glimmer long-context attention optimization. Requires an independent MLX comparison. |
| [Marslauncher/hermes-local-ai-benchmarking](https://github.com/Marslauncher/hermes-local-ai-benchmarking/compare/65afe5a3034cad5e50bc38399294137937a28cb2...5fb83858527a5583beb416e1165bb4eecfb980cd) | 65afe5a303 → 5fb8385852 | The project published the earlier benchmark results. Exclude this change from upstream lead counts. |
| [michael-denyer/gorilla-alloy](https://github.com/michael-denyer/gorilla-alloy/compare/78ef5698d422ea49601cda2ef60f7ec02f6f2330...c91b6fff56bb3bf04c95ab9bcab7a92fd5d7ca7a) | 78ef5698d4 → c91b6fff56 | Documentation and CI updates. |
| [ml-explore/mlx](https://github.com/ml-explore/mlx/compare/05f5bd85b480837c44e91275d5a6acd2b307b57f...5f50585850b0dea0691b7c87c3cbefabb40f464b) | 05f5bd85b4 → 5f50585850 | Metal SVD. No direct text-generation measurement. |
| [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent/compare/05c4b8c8030fb4787fdbfdb7714df3bdd7e52973...7d0cdf6b342c21e04e886f792ef838a974d3a5fe) | 05c4b8c803 → 7d0cdf6b34 | Test worker scheduling, state database race and plugin timing. Stable Hermes remains 1.0.8. |
| [raullenchai/Rapid-MLX](https://github.com/raullenchai/Rapid-MLX/compare/0ae638427c84ec0e5c68086d267dba2911483e07...8d3a2ee1d5b345520ca515780a3fe6e1cbd76b80) | 0ae638427c → 8d3a2ee1d5 | Detection of occupied ports. No direct speed evidence. |
| [sunjeewa/amperegen](https://github.com/sunjeewa/amperegen/compare/18f0535d984f6f68a539a2bbe38bc08e3f4b6f4d...0646802ac6095ea60c7fc906e81ce4bc68eb0628) | 18f0535d98 → 0646802ac6 | Qwen4 NVFP4 numerical overflow and router bounds fixes. Check output validity before measuring speed. |
| [turbo-tan/tqllm](https://github.com/turbo-tan/tqllm/compare/3735aee37e5daf48cb27c305d9a0fff8c5264b27...0469059ff746d56d227bec7996845cfce11437b4) | 3735aee37e → 0469059ff7 | Muse projector discovery and NemoChonk quantization work. No matched text decode evidence. |
| [unslothai/unsloth](https://github.com/unslothai/unsloth/compare/2518ec71be649966d141772d5cc790c6df777fe0...44efc419b19be66ab0ce4fc123be9e0820d0190b) | 2518ec71be → 44efc419b1 | Studio and offload changes. No new target weights established. |
| [vllm-project/vllm-metal](https://github.com/vllm-project/vllm-metal/releases/tag/v0.35.0.dev20261222022045) | v0.35.0.dev20261221101335 → v0.35.0.dev20261222022045 | MPS expert offsets stay on device. The published trace used an earlier implementation and a different model. |
| [GetAwen/Qwen4-35B-A3B-VQ64-GGUF](https://huggingface.co/GetAwen/Qwen4-35B-A3B-VQ64-GGUF/commits/f1a4c86dbe1d71530a920865f23fea35a758de24) | d21d26e2e2 → f1a4c86dbe | Two training files changed. All 39 GGUF file digests were unchanged in this snapshot. |

## Model cards and revision histories

The upstream [Qwen4](https://huggingface.co/Qwen/Qwen4-35B-A3B/commits/main) and [Unsloth GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/commits/main) heads remain `c93e56b887` and `3260a77d6f`. The [RadixArk draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/162f0a55c9d0649a91eaf7d4514df15f6c5c95c8) is a separate format. The official [Glimmer target](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-GGUF/commits/main) and [BF16 assistant](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B-assistant/commits/main) remain at `916bf4e673` and `f8417c127e`. The [NVIDIA Cascade-3 card](https://huggingface.co/nvidia/Nemotron-Labs-Cascade-3-30B-A3B/tree/69f8b672dd1512d2c3025183798d2276ef400c52) provides architecture context. Keep the Windows quant pinned independently.

## Unavailable sources

* [GetAwen/Qwen4-35B-A3B-VQ64](https://huggingface.co/GetAwen/Qwen4-35B-A3B-VQ64) returned HTTP 401. No new revision was accepted.
* [catonooka/Qwen4-35B-A3B-Heretic-Abliterated-EXL3-4bpw-HyperFold](https://huggingface.co/catonooka/Qwen4-35B-A3B-Heretic-Abliterated-EXL3-4bpw-HyperFold) returned HTTP 401. No new revision was accepted.
* [mlx-community/Qwen4-35B-A3B-oQ3h-mtp](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ3h-mtp) returned HTTP 401. No new revision was accepted.

## Release metadata

Selected distribution hashes from GitHub release metadata. Verification against actual bytes remains mandatory before staging.

| Distribution | Published SHA-256 |
|---|---|
| flyx-0.4.2-py3-none-win_amd64.whl | `38e4fd415e0ff4d42fb0bf73e51a459440bf8100d06f35843491733de1a9c936` |
| flyx-0.4.2-windows-x86_64-cuda13.zip | `6e64d478a2f4916c27a91530b11c1e1fac6df77915c00cc7794c29eda47b0f9b` |
| cudart-llama-bin-win-cuda-12.4-x64.zip | `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6` |
| llama-b13594-bin-macos-arm64.tar.gz | `43def5ba93f1866b8a3b76dd0c1b3bced4b27d43def3027118e9474c8c4b2587` |
| llama-b13594-bin-win-cuda-12.4-x64.zip | `893939731cb967ae4554481385c417c805135b1b1ceb49d4cee77608b4517b6c` |
| vllm_metal-0.35.0.dev20261222022045-cp312-cp312-macosx_15_0_arm64.whl | `1b3982f35049c1d9bf936de1bf04dce929a1b864b71bf321ca8596bf78fe5397` |
| vllm_metal-0.35.0.dev20261222022045-cp313-cp313-macosx_15_0_arm64.whl | `052ef86404a53f035bff7a1db0ec91f731ce52154d9b83e229cdb808b0004c6f` |
