# llama.cpp b13409 Windows CUDA 12.4 staging

The official b13409 pre-release published December 17, 2026 at 05:23 UTC, at commit `e2dd959dea2a65f86019e6e99ad0c593d58eded1`. GitHub's stable `v1.2.0` has one asset, `nightly-tag.txt`, pointing to older `b13368`. The two b13409 Windows x64 archives passed the upstream SHA-256 and ZIP CRC checks and are ready in private staging. The release workflow builds the CUDA backend with `GGML_NATIVE=OFF`, and pinned CMake includes `86-real` in that configuration. The package's CUDA DLL, server and benchmark executables have x86-64 PE headers. This staging step verified package integrity and ABI. Runtime execution is pending. [b13409](https://github.com/ggml-org/llama.cpp/releases/tag/b13409) · [Stable pointer](https://github.com/ggml-org/llama.cpp/releases/tag/v1.2.0) · [Windows packaging](https://github.com/ggml-org/llama.cpp/blob/e2dd959dea2a65f86019e6e99ad0c593d58eded1/.github/workflows/release.yml#L1203-L1280) · [Default CUDA targets](https://github.com/ggml-org/llama.cpp/blob/e2dd959dea2a65f86019e6e99ad0c593d58eded1/ggml/src/ggml-cuda/CMakeLists.txt)

| Artifact | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| `llama-b13409-bin-win-cuda-12.4-x64.zip` | 390,102,479 | `bca96a6734b4a03e6229bc773047752a70a337951311450c339402c9fee24fba` |
| `cudart-llama-bin-win-cuda-12.4-x64.zip` | 391,443,627 | `8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6` |
| `ggml-cuda.dll` | 797,264,384 | `f0e35b164ea094bb9fe88c80d2a8d08becaaf934f10046ad2c9f7ff6cd50c724` |
| `llama-server.exe` | 10,240 | `e9e32a9aefb7cb81fbf7ae9186fb8733e9903b98048f88c7ea7b51b3c12cde34` |
| `llama-server-impl.dll` | 10,595,328 | `b96ccbce3c6d41f5536e3a5c03b5b2d67a70bbfd8066085a409888b596be7940` |

The CUDA runtime archive has the same digest as b13373. Expand both archives into one fresh directory, keeping that directory's binaries and dependencies together. Record `--version` and `--list-devices` from the extracted server before model admission. An existing NVIDIA driver compatible with CUDA 12.4 is required. The two expanded archives occupy about 1.35 GiB. [CUDA release notes](https://docs.nvidia.com/cuda/archive/12.4.0/cuda-toolkit-release-notes/index.html) · [b13373 package](https://github.com/ggml-org/llama.cpp/releases/tag/b13373)

## CUDA and Qwen4 changes since b13373

| Merged change | Practical test |
| --- | --- |
| Qwen4 DFlash 2 now reads the draft's requested attention mixing feature tap. [PR 33695](https://github.com/ggml-org/llama.cpp/pull/33695) | Convert the same RadixArk or Inco draft with the pinned converter and verify `dflash.target_feature_tap=attn_input`. Compare a no-draft control, previous conversion, and corrected conversion. The upstream speed demonstration used Blackwell. |
| CUDA one-column routed-expert mat-vec stores now honor the expert row bound. [PR 32159](https://github.com/ggml-org/llama.cpp/pull/32159) | Use a one-slot greedy fixture and compare exact outputs. This is a correctness fix. |
| CUDA expert-cache scheduling reduces empty work and moves small mixed CPU shares into the CUDA graph. [PR 34173](https://github.com/ggml-org/llama.cpp/pull/34173) · [PR 34267](https://github.com/ggml-org/llama.cpp/pull/34267) | Hold expert-cache size and CPU miss share fixed in a GPU + RAM arm. A strict all-VRAM transcript does not exercise host expert misses. |
| The Inkling 2 CUDA depth-mix fusion retains its inputs across graph allocations. [PR 34883](https://github.com/ggml-org/llama.cpp/pull/34883) | Screen with the same Inkling quant and batch shape after the primary Qwen benchmark. This is specific to Inkling's graph. |
| Oversized mmap prefetch guards seek to avoid evicting early model shards during load. [PR 34074](https://github.com/ggml-org/llama.cpp/pull/34074) | Measure cold loading separately from actual model-file reads during inference. |

## Full VRAM control

Use a verified checkpoint that fits the available device with the input weights, active KV, compute workspaces, and a driver margin. With `-ngl all`, pinned source still assigns input tensors to CPU by default. Force `token_embd.weight` onto CUDA when testing strict placement and check startup model-buffer, KV and recurrent-state receipts. For Qwen4 with a separate PLE tensor, disable lazy loading and use an extra tensor override for the specific PLE weight if it fits. The stock Unsloth UD-IQ4_XS trunk and PLE together occupy 32,036,540,704 bytes on disk, so that unmodified stock GGUF is appropriate for a GPU plus RAM control on a 24 GiB device. [Input assignment](https://github.com/ggml-org/llama.cpp/blob/e2dd959dea2a65f86019e6e99ad0c593d58eded1/src/llama-model.cpp#L1978-L1988) · [Tensor overrides](https://github.com/ggml-org/llama.cpp/blob/e2dd959dea2a65f86019e6e99ad0c593d58eded1/src/llama-model-loader.cpp#L1389-L1424) · [Command options](https://github.com/ggml-org/llama.cpp/blob/e2dd959dea2a65f86019e6e99ad0c593d58eded1/tools/server/README.md)

```powershell
$exe = Join-Path $runtime 'llama-server.exe'
& $exe --version
& $exe --list-devices
$common = @(
  '--model', $model, '--alias', 'mac-ai-qwen4', '--host', '127.0.0.1',
  '--port', '18083', '--ctx-size', '4096', '--parallel', '1',
  '--device', 'CUDA0', '--split-mode', 'none', '--n-gpu-layers', 'all',
  '--fit', 'off', '--load-mode', 'none', '--lazy-mode', 'off',
  '--kv-offload', '--cache-type-k', 'q8_0', '--cache-type-v', 'q8_0',
  '--cache-ram', '0', '--ctx-checkpoints', '0', '--flash-attn', 'on',
  '--no-context-shift', '--jinja', '--reasoning', 'off', '--offline',
  '--override-tensor', '^token_embd\.weight$=CUDA0'
)
# For a PLE checkpoint, use the following addition only if it fits the device.
# $common += @('--override-tensor', '^per_layer_token_embd\.(weight|scale)$=CUDA0')
& $exe @common --spec-type none
```

Run the existing b13373 on the same checkpoint, fixture, KV format, context and placement in its original separate directory. Reproduce the same cap at b13409 before testing new options. The CUDA model and KV buffers, plus any named CPU weight buffers, are stronger placement evidence than a layer-count line. Capture first token, decode, total time, recall, and native tool acceptance.

## Corrected DFlash 2 comparison

Use a Qwen4 target that supports the Qwen4Exp attention-input tap and a matching draft. On the pinned conversion checkout, convert from the draft Safetensors directory and the original matching target directory holding the necessary tokenizer and embedding source. Verify `dflash.target_feature_tap=attn_input` in the GGUF metadata. BF16 is the documented conversion, and the upstream PR used a separate Q8_0 draft arm. Measure fits for the model and draft together, then run the exact same prompt and sampling settings. [Pinned draft documentation](https://github.com/ggml-org/llama.cpp/blob/e2dd959dea2a65f86019e6e99ad0c593d58eded1/docs/speculative.md#dflash2-draft-dflash2) · [Tap implementation](https://github.com/ggml-org/llama.cpp/pull/33695)

```powershell
python .\convert_hf_to_gguf.py $draftHf --target-model-dir $targetHf --outtype bf16 --outfile $draftGguf
# Run this arm after the no-draft listener has exited and the GPU is available.
& $exe @common --spec-type draft-dflash2 --spec-draft-model $draftGguf `
  --spec-draft-device CUDA0 --spec-draft-ngl all --spec-draft-n-max 4
```

Before interpreting speed, confirm the selected DFlash 2 backend initialized and reported proposed and accepted tokens. If the RadixArk model uses host-backed PLE on the chosen stock target, compare both drafting modes with that exact placement. Keep the strict full-VRAM baseline a separate, valid placement case.
