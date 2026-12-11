# Public sources and pinned assets for local AI testing

December 11, 2026

This index covers the public sources used in the local model project’s setup, methodology, deployment, standalone and paired test reports, research, and authored inference scripts. Release archives and immutable checkpoint links identify the exact assets used. Research candidates, reference benchmarks, and social posts describe their own workloads and hardware. The grouped sections form a deduplicated list of public URLs, with separately cited release pages, pinned revisions, chapter timestamps, and original short links preserved.

## Pinned runtime archives

SHA-256 values are from the downloaded archives. The publisher asset listings for the three binary distributions report the same hashes.

| Asset | Role | SHA-256 | Public files |
|---|---|---|---|
| Splash 1.8.0, Apple Silicon | Standalone Qwen4 and Inco DFlash 2 serving | `b7c16546f663a8ba40270951248db0ee7c72ec482f644fa574cac30e80a9255a` | [Runtime archive](https://github.com/incoai/splash/releases/download/1.8.0/splash-1.8.0-arm64-macos26.tar.gz) · [Publisher assets and digests](https://github.com/incoai/splash/releases/expanded_assets/1.8.0) |
| Upstream llama.cpp b13104, commit `60caf033b`, Apple Silicon | Qwen4 no-draft and MTP controls, TCP and RDMA RPC | `559333ba5472d4fad64994eb354db987545db9347bb1cf30948b400c6effd009` | [Runtime archive](https://github.com/ggml-org/llama.cpp/releases/download/b13104/llama-b13104-bin-macos-arm64.tar.gz) · [Publisher assets and digests](https://github.com/ggml-org/llama.cpp/releases/expanded_assets/b13104) |
| Unsloth llama.cpp `b13121-mix-3cb2ae4`, runtime-reported commit `274bb18ba`, Apple Silicon | Matched MTP4 and Q4_K_M DFlash 2 comparison | `6ee51f15805d395d50d1d4026f17fb7cf950d20cae479a49d66065df7b31f216` | [Runtime archive](https://github.com/unslothai/llama.cpp/releases/download/b13121-mix-3cb2ae4/llama-b13121-mix-3cb2ae4-bin-macos-arm64.tar.gz) · [Publisher assets and digests](https://github.com/unslothai/llama.cpp/releases/expanded_assets/b13121-mix-3cb2ae4) |
| Merc source, commit `5ee41ef9b55a1d4e90a1a2e1b3fb788919b847a4` | Local CLI and hardware preflight | `a0ef34a3f942bf4cf5c6696bf9f8d24fb60195bbbf3b5e7f4f1f3fe207d846f9` | [Source tree](https://github.com/ayaangazali/merc/tree/5ee41ef9b55a1d4e90a1a2e1b3fb788919b847a4) |

## Model weights and drafts used in testing

| Asset | Version or revision and role | Public source |
|---|---|---|
| Unsloth Qwen4-35B-A3B `UD-Q4_K_XL` | `3260a77d6f04ad2a5b227b1915b6a1d148140fad`. Shared target weights across llama.cpp, RPC and Splash tests | [Model card](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) · [Pinned revision](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad) |
| Inco Qwen4 DFlash 2 BF16 | `c5a9152602aa9af9165e518f1df3aa09688217fe`. Splash draft | [Pinned revision](https://huggingface.co/incoai/Qwen4-35B-A3B-DFlash2/tree/c5a9152602aa9af9165e518f1df3aa09688217fe) |
| Unsloth Qwen4 DFlash 2 `Q4_K_M` | `MTP/dflash-Qwen4-35B-A3B-Q4_K_M.gguf` at the same Qwen4 revision. Unsloth llama.cpp comparison draft | [Pinned sidecar directory](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/MTP) |
| Ornith 1.5 122B MLX 4-bit | `06a57aba4fbae218efc9716bcdf7d6b3035331c8`. Paired pipeline and tensor sharding | [Pinned checkpoint](https://huggingface.co/ornith-ai/Ornith-1.5-122B-MLX-4bit/tree/06a57aba4fbae218efc9716bcdf7d6b3035331c8) |
| Ornith 1.5 35B-A3B MLX 4-bit | `19504d912fa8fc7622bf6b1de3db5d5d890b1f02`. Standalone MLX comparator | [Pinned checkpoint](https://huggingface.co/ornith-ai/Ornith-1.5-35B-A3B-MLX-4bit/tree/19504d912fa8fc7622bf6b1de3db5d5d890b1f02) |
| Nanbeige4.3-33B MLX 6-bit | `8fc9935b9d1960b625145d6477ed816424bceb2f`, `6bit/` subdirectory. Historical standalone baseline | [Pinned checkpoint](https://huggingface.co/DJLougen/Nanbeige4.3-33B-MLX/tree/8fc9935b9d1960b625145d6477ed816424bceb2f/6bit) |
| Thinking Machines Inkling 2 Mini | `fcd43a4241eb71e9f56f5f4d4bb125438cc613d9`. Greedy and bundled DSpark comparator | [Pinned checkpoint](https://huggingface.co/thinkingmachines/Inkling-2-Mini/tree/fcd43a4241eb71e9f56f5f4d4bb125438cc613d9) |
| Inco Inkling 2 Mini DFlash 2 | `4f9088ea66c21f2b99ed657d1941c306b03e84d2`. External Inkling draft | [Pinned checkpoint](https://huggingface.co/incoai/Inkling-2-Mini-DFlash2/tree/4f9088ea66c21f2b99ed657d1941c306b03e84d2) |
| Laya multilingual MLX classifier | `f2b4faf51023039425946074e2cf1361d2db11d5`. Closed-label router evaluation | [Pinned checkpoint](https://huggingface.co/aac6fef/laya-multilingual-mlx/tree/f2b4faf51023039425946074e2cf1361d2db11d5) |

### SHA-256 for the Qwen4 target and drafts

| File | Bytes | SHA-256 |
|---|---:|---|
| `Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf` | 24,719,106,144 | `df7f699db92f4950ec820c89925eb40d912ea6a4c3f0388610b37ffe8a9421e6` |
| `Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf` | 11,520,258,240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| Inco draft `config.json` | 2,072 | `62812584d0cb5a1824a8141d7996cd546a97df952fe785a8e6e0c07e96a0801f` |
| Inco draft `model.safetensors` | 790,326,328 | `9b707b7f542bedc150929ccaa303f1d9a86214d9ea8dabdb24f09189373881a1` |
| Unsloth `dflash-Qwen4-35B-A3B-Q4_K_M.gguf` | 240,357,440 | `6105d5449d575c797247cd624b72fe8c36f5507d371285ce1036a902edb8b4ca` |

## Hermes, setup, and Apple Thunderbolt RDMA

- Native package and agent setup [Homebrew](https://brew.sh/) · [OpenCode configuration schema](https://opencode.ai/config.json)
- Hermes profiles and model routing [Profiles](https://hermesagent.com/docs/user-guide/profiles) · [Profile commands](https://hermesagent.com/docs/reference/profile-commands) · [Configuring models](https://hermesagent.com/docs/user-guide/configuring-models) · [Local provider configuration](https://hermesagent.com/docs/integrations/providers) · [Nous Research provider documentation](https://hermes-agent.nousresearch.com/docs/integrations/providers) · [Native delegation](https://hermesagent.com/docs/user-guide/features/delegation)
- Apple setup and framework references [Apple MacBook Pro technical specifications](https://support.apple.com/en-us/108052) · [macOS Remote Login](https://support.apple.com/guide/mac-help/allow-a-remote-computer-to-access-your-mac-mchlp1066/mac) · [Apple TN3205 on Thunderbolt RDMA](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt) · [WWDC26: distributed inference on Apple silicon](https://developer.apple.com/videos/play/wwdc2026/233/) · [WWDC26 Thunderbolt chapter](https://developer.apple.com/videos/play/wwdc2026/233/?time=426)

## MLX and distributed inference runtimes

- MLX and MLX-LM pins and setup [MLX 0.32.4 package](https://pypi.org/project/mlx/0.32.4/) · [MLX-LM 0.32.2 package](https://pypi.org/project/mlx-lm/0.32.2/) · [Distributed inference documentation](https://ml-explore.github.io/mlx/build/html/usage/distributed.html) · [Pinned JACCL launch guide](https://github.com/ml-explore/mlx/blob/v0.32.4/docs/src/usage/launching_distributed.rst) · [Pinned JACCL launcher source](https://github.com/ml-explore/mlx/blob/v0.32.4/python/mlx/_distributed_utils/launch.py)
- Model sharding implementations [Pinned MLX-LM Qwen3.5 model](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/models/qwen3_5.py) · [Pinned Qwen3-Coder-Next pipeline implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/models/qwen3_next.py#L354) · [MLX-LM server source](https://github.com/ml-explore/mlx-lm/blob/main/mlx_lm/server.py) · [MLX-LM release history](https://github.com/ml-explore/mlx-lm/releases)
- MLX follow-up work [MLX 0.32.5 release](https://github.com/ml-explore/mlx/releases/tag/v0.32.5) · [Metal synchronization issue](https://github.com/ml-explore/mlx/issues/3142) · [JACCL large-transfer PR](https://github.com/ml-explore/mlx/pull/5103)
- llama.cpp RPC and Metal [Official release history](https://github.com/ggml-org/llama.cpp/releases) · [Upstream b13104 release](https://github.com/ggml-org/llama.cpp/releases/tag/b13104) · [RPC transport overview](https://github.com/ggml-org/llama.cpp/blob/master/tools/rpc/README.md#rdma-transport) · [Apple RDMA implementation](https://github.com/ggml-org/llama.cpp/pull/26421) · [RPC Metal mmap report](https://github.com/ggml-org/llama.cpp/issues/27667)
- Additional cluster options considered [EXO](https://github.com/exo-explore/exo) · [EXO M5/RDMA release](https://github.com/exo-explore/exo/releases/tag/v1.0.71) · [oMLX experimental cluster](https://github.com/jundot/omlx/blob/main/docs/experimental/distributed-cluster.md) · [oMLX separate prefill accelerator](https://github.com/jundot/omlx/blob/main/docs/experimental/prefill-accelerator.md) · [ds4 distributed backend](https://github.com/antirez/ds4/blob/main/docs/DISTRIBUTED.md) · [DeepSeek V4 Flash Q2 and draft information](https://dwarfstar.sh/docs/deepseek-v4-flash/)

## Models, quantization, and larger-model research

- Nanbeige 33B checkpoint and reported benchmark context [Nanbeige publisher model card](https://huggingface.co/Nanbeige/Nanbeige4.3-33B) · [Community MLX 6-bit files](https://huggingface.co/DJLougen/Nanbeige4.3-33B-MLX/tree/main/6bit) · [Artificial Analysis model profile](https://artificialanalysis.ai/models/nanbeige4-3-33b) · [GPUwerk open-weight coding summary](https://gpuwerk.com/blog/best-open-weight-coding-models/)
- Ornith official benchmarks and MLX assets [Ornith 122B model card](https://huggingface.co/ornith-ai/Ornith-1.5-122B) · [Benchmark transcription](https://kinonn-bot.github.io/research-vault/research/models/ornith-ai--ornith-1.5-122b) · [Ornith 122B MLX card](https://huggingface.co/ornith-ai/Ornith-1.5-122B-MLX-4bit) · [Ornith 122B MLX file listing](https://huggingface.co/ornith-ai/Ornith-1.5-122B-MLX-4bit/tree/main) · [Ornith 35B MLX card](https://huggingface.co/ornith-ai/Ornith-1.5-35B-A3B-MLX-4bit)
- Alternate 122B quantizations and draft [Official Ornith GGUF](https://huggingface.co/ornith-ai/Ornith-1.5-122B-GGUF) · [Community IQ2 MTP GGUF](https://huggingface.co/dongnhdev/Ornith-1.5-122B-MTP-GGUF) · [Community Ornith DFlash 2 draft](https://huggingface.co/kaivoss/Ornith-1.5-122B-DFlash2-GGUF) · [Mixed 4.46-bit MLX checkpoint and evaluation](https://huggingface.co/ezoushen/ornith-1.5-122b-mlx-mixed-4.46bpw)
- Qwen3-Coder-Next and SSD expert paging [Model card](https://huggingface.co/Qwen/Qwen3-Coder-Next) · [MLX 4-bit tensor index](https://huggingface.co/mlx-community/Qwen3-Coder-Next-4bit/blob/main/model.safetensors.index.json) · [MLX 6-bit tensor index](https://huggingface.co/mlx-community/Qwen3-Coder-Next-6bit/blob/main/model.safetensors.index.json) · [PagedMoE](https://github.com/noahclark556/paged-moe) · [Independent throughput submissions](https://llamaperf.com/model/qwen3-coder-next?sort=slowest)
- Qwen3.8 Flash Next SSD-backed embedding research [Ordinary MLX 4-bit index](https://huggingface.co/mlx-community/Qwen3.8-Flash-Next-4bit/blob/main/model.safetensors.index.json) · [TensorFold SSD mapping recipe](https://github.com/ashhart/TensorFold/blob/main/docs/recipes/qwen3.8-flash-next.md) · [oMLX experiment](https://github.com/jundot/omlx/issues/5032) · [oMLX implementation PR](https://github.com/jundot/omlx/pull/5033)

## Speculative decoding, runtime tuning, and memory optimization

- Splash and published DFlash benchmarks [Splash 1.8.0 release and benchmark](https://github.com/incoai/splash/releases/tag/1.8.0) · [Splash 1.7.6 reference release](https://github.com/incoai/splash/releases/tag/1.7.6) · [Splash cluster feature discussion](https://github.com/incoai/splash/issues/607)
- Long context and SSD placement [Splash 1.8.0 memory planner](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#memory-and-context) · [KV precision](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#kv-cache-precision) · [KV on SSD](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#kv-on-the-ssd) · [Streamed experts](https://github.com/incoai/splash/blob/1.8.0/docs/server.md#streamed-experts) · [Hermes context compression](https://hermesagent.com/docs/user-guide/configuration#context-compression)
- Peer cache transfer and other runtimes [mlx-serve KV snapshot transfer](https://github.com/ddalcu/mlx-serve/blob/main/docs/api.md#kv-cache-transfer) · [NIXL supported platforms](https://github.com/ai-dynamo/nixl#supported-platforms)
- Unsloth GGUF quantization and draft work [Qwen4 guide](https://unsloth.ai/docs/models/qwen4) · [Qwen4 MTP README](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/blob/main/MTP/README.md) · [Current sidecar file listings](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/main/MTP) · [Unsloth fork release note](https://github.com/unslothai/llama.cpp/releases/tag/b13121-mix-3cb2ae4) · [Metal optimization](https://github.com/unslothai/llama.cpp/pull/499) · [DFlash 2 feature-tap fix](https://github.com/unslothai/llama.cpp/pull/544) · [Unsloth repository](https://github.com/unslothai/unsloth) · [Desktop beta release](https://github.com/unslothai/unsloth/releases/tag/v0.1.932-beta)
- oMLX release candidate and reference workloads [oMLX release history](https://github.com/jundot/omlx/releases) · [oMLX DFlash 2 release candidate](https://github.com/jundot/omlx/releases/tag/v0.8.6rc1) · [Qwen4 oQ4e-MTP checkpoint](https://huggingface.co/mlx-community/Qwen4-35B-A3B-oQ4e-mtp) · [Inkling on M5 Pro benchmark](https://omlx.ai/benchmarks/performance/hcdak8yh)
- Inkling 2 Mini and DSpark [mlx-dspark 0.21.4](https://pypi.org/project/mlx-dspark/0.21.4/) · [mlx-dspark project](https://github.com/ARahim3/mlx-dspark) · [Inkling implementation and reference benchmark](https://arahim.dev/mlx-dspark/models/inkling-2-mini/)
- Laya local classification [laya-mlx 0.12.0](https://pypi.org/project/laya-mlx/0.12.0/) · [Laya MLX implementation](https://github.com/mizorewww/laya-mlx)
- Rapid-MLX preflight and published adaptive-loop work [Rapid-MLX 1.1.7 package](https://pypi.org/project/rapid-mlx/1.1.7/) · [Adaptive Qwen4 card](https://huggingface.co/rapid-mlx/Adaptive-Looped-Qwen4-35B-A3B-4bit-MLX) · [Adaptive Qwen4 checkpoint pin](https://huggingface.co/rapid-mlx/Adaptive-Looped-Qwen4-35B-A3B-4bit-MLX/tree/839839f81b4032e5c6df73314e6331b006493480) · [Adaptive implementation PR](https://github.com/raullenchai/Rapid-MLX/pull/6137) · [1.1.5 changelog](https://rapidmlx.com/changelog/1.1.5) · [1.1.5 release assets and notes](https://github.com/raullenchai/Rapid-MLX/releases/tag/v1.1.5) · [1.1.6 prefill improvement](https://github.com/raullenchai/Rapid-MLX/releases/tag/v1.1.6) · [1.1.7 release](https://github.com/raullenchai/Rapid-MLX/releases/tag/v1.1.7) · [Hermes integration](https://rapidmlx.com/docs/agents/)
- Merc SSD-backed KV cache [Published benchmark and exactness conditions](https://github.com/ayaangazali/merc#headline-numbers)

## Original public posts and short-link provenance

| Topic | Original source | Short link and recorded destination |
|---|---|---|
| Inkling 2 Mini custom implementation on M2 Ultra | [MyCharmSpace post](https://x.com/mycharmspace/status/2129810052353823104) | — |
| Laya game routing performance | [Laya MLX author post](https://x.com/mizorewww/status/2101473552956555427) | — |
| Rapid-MLX adaptive Qwen4 | [Rapid-MLX model post](https://x.com/rapidmlx/status/2130780341887733813) | [Original short link](https://t.co/M5OAoNse6n) leads to the adaptive Qwen4 model card above. |
| Rapid-MLX v1.1.5 | [Rapid-MLX changelog post](https://x.com/rapidmlx/status/2129304014483607705) | [Original short link](https://t.co/GVK1h4XpQ0) leads to the 1.1.5 changelog above. |
| Unsloth Dynamic GGUF quantization | [Unsloth model post](https://x.com/UnslothAI/status/2128672937003917660) | [Original short link](https://t.co/WsaDRrkHfu) leads to the Unsloth Qwen4 guide above. |
| Unsloth Desktop | [Unsloth Desktop post](https://x.com/UnslothAI/status/2128689257980260573) | — |
| Merc 400K context storage and timing | [Merc repost](https://x.com/chasers24k/status/2131184692569489573) · [Merc author post](https://x.com/ayaangazali/status/2130821040444236276) | — |
