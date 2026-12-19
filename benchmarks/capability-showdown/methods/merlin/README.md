# MiniCPM5 on the 32 GiB Apple M2 Pro

The standalone Mac C arm uses the exact seven shared Hermes capability cases and their grading rules, a 65,536-token context, Medium requested reasoning, 20 native agent turns and a 300-second Hermes budget with a 330-second outer limit. Each case starts with its own isolated native Hermes profile and unchanged synthetic fixture. The provider route is loopback-only and no cloud fallback is configured. Model loading and isolated gateway shutdown are outside measured trial time.

## Checkpoints and engines

| Route | Source and revision | Artifact | Engine and placement |
| --- | --- | --- | --- |
| `mac-minicpm5-15b` | [Official MLX checkpoint](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-MLX/tree/233b013dd0f63b6797f6df964957da157bc35287) | 9,220,689,496 bytes model.safetensors, SHA-256 `ca6168b04de886fe174293a7d00181f6931d54683daace054a024837663943d1`, 4-bit affine/group128 | [MLX-VLM 0.8.5](https://pypi.org/project/mlx-vlm/0.8.5/) + [MLX 0.33.0](https://pypi.org/project/mlx/0.33.0/) + transformers 5.27.1, native Metal unified memory, KV8/group64 |
| `mac-minicpm5-15b-gguf` | [Official GGUF checkpoint](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF/tree/b88a7997e986940c7c55bb6f584ff73d2322ae66) | 9,115,883,936 bytes Q4_K_M, SHA-256 `658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523` | [llama.cpp b13468](https://github.com/ggml-org/llama.cpp/releases/tag/b13468), source `87a9305f08205364d0b1c3fcee77ef72f6477501`, official arm64 archive 17,826,253 bytes SHA-256 `933d0ac3a2725b55c5a672f616f2169a35ef071d559323f1de818e7eaeb99b3e`, Q8_0 K/V |

The MLX startup health response confirmed effective context 65,536 and the `minicpm5` native tool parser. The checkpoint template supports binary thinking control, so the requested Medium is recorded and the effective strength is unverified. GGUF has a separate route ID, separate typed native qualification, and its own actual route receipt. The engine's full Metal layer-offload and context evidence are recorded at startup, along with the probe outcome.

## Reproduction

Use the common seven-case runner and its provider boundary measurement module with the same suite directory. Use a private short APFS scratch path even if checkpoint data lives on an external drive. Long private gateway paths and foreign filesystems can fail native gateway admission. No production model settings are edited by these benchmark scripts. Install native Hermes and verify its current source revision and Python dependencies before either route.

Populate the stage folder with this layout, verifying every pinned artifact before execution.

```text
runner/
  run-mac-hermes.py
  run-mac-hermes-merlin-cooldown.py
  provider_metrics.py
  suite/
minicpm-model/
minicpm-model-pins.json
minicpm-gguf/
  MiniCPM5-15B-A2.5B-Q4_K_M.gguf
llama-b13468/
  llama-b13468-bin-macos-arm64.tar.gz
  llama-b13468/
```

The MLX model pin manifest accompanies the actual route result. Use a Python 3.12 environment named `minicpm-vlm-085-venv` in the chosen cache root, install the exact runtime packages above, and confirm `mlx.core.metal.is_available()`. The GGUF run requires the verified official Apple Silicon tarball and its extracted executables.

```sh
export CAPABILITY_MAC_STAGE=/path/to/private/benchmark-stage
export CAPABILITY_MAC_CACHE=/path/to/runtime-cache
export CAPABILITY_MERLIN_RUN_ID=mlx1
python3.12 run-minicpm-mlx-clean-admission.py

# Start only after the previous engine and its isolated gateway processes exit.
export CAPABILITY_MERLIN_RUN_ID=gguf1
python3.12 run-minicpm-gguf.py
```

For the full MLX suite set `CAPABILITY_MERLIN_CASES=coding,agentic,websearch,troubleshooting,image_generation,dashboards,object_design`. Each run identifier must be unique; use the exact subset only when an infrastructure interruption prevented a provider request or invalidated a trial.

The initial native run coincided with the production Hermes updater refreshing its launch services. The interrupted actual Agentic attempt and subsequent zero-provider WebSearch startup are retained separately. The initial Dashboard startup also exited with SIGKILL before contacting the provider immediately after another case's native process terminated; the exact cause is unconfirmed. The recovery runner allows the private gateway 35 seconds to exit after each case, verifies no process remains with that case's exact private HERMES_HOME, terminates only surviving benchmark-owned processes if required, and verifies idle llama.cpp slots before the subsequent case. The cooldown is outside the actual per-case time budget. The original scored model outputs remain in the primary cohort, while only externally interrupted or unattempted cases get fresh matched trials.

The runner logs pressure and free space before admission and after owned server cleanup. It refuses admission under a low-memory/disk threshold and stops its owned processes in the event of sustained pressure. Large checkpoint weights can be staged to a separate disk, but Hermes profile and Unix gateway socket remain on the internal APFS temporary volume. The benchmark uses native model tools throughout and engine timing for active decode when available, preserving end-to-end throughput separately.
