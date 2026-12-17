# Seppia 0.7.0 on a single Windows RTX 3090

The official CUDA 13.4 package is staged privately and passed SHA-256 and ZIP CRC checks. `seppia.exe` and both DLLs have x86-64 PE headers. The pinned build workflow targets `86;89;120`, and the executable contains the `sm_86` label. The release lists driver R580 or newer for this archive. The executable has not been run during archive verification. [Release](https://github.com/sfumato-ai/seppia/releases/tag/v0.7.0) · [Build workflow at `ea2a4aa`](https://github.com/sfumato-ai/seppia/blob/ea2a4aa69062453cefc7d5fa1efde0d4d4524f96/.github/workflows/release.yml) · [Artifact](https://github.com/sfumato-ai/seppia/releases/download/v0.7.0/seppia-windows-x86_64-cu134.zip)

| File | Size (bytes) | SHA-256 |
| --- | ---: | --- |
| `seppia-windows-x86_64-cu134.zip` | 637,422,845 | `97a28fb28d96733ba9d960a4210e58d3d3d2e48f79b1a1725af455deb3ef68d1` |
| `bin/seppia.exe` | 402,541,056 | `a908629b3eacd321a3c63f95dcc02ceab9ccec49fd1687edf8e7f538bac947ce` |
| `Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf` | 20,516,282,464 | `9ac1d6d207656af457571f7acd06896f0af1a71c40cd14ea1c99d2c1d2bd1832` |
| `Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf` | 11,520,258,240 | `419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4` |
| `DFlash2/model.safetensors` | 790,326,352 | `50dd263ecee4e8e8ec26c1a7c3d3b9630450305483c35cad2f4b60cb7ad3dc9d` |

The two IQ4_XS shards need about 29.84 GiB of disk. The optional draft requires another 0.74 GiB and the pinned `config.json`. The PLE shard is byte-identical in the pinned Unsloth UD-Q4_K_XL and UD-IQ2_XXS variants, so a verified local copy can satisfy the second IQ4_XS shard under its canonical basename. The first IQ4_XS shard and a compatible DFlash 2 model directory still need their own identity checks. [Pinned IQ4_XS files](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-IQ4_XS) · [Pinned RadixArk draft](https://huggingface.co/RadixArk/Qwen4-35B-A3B-Dflash2/tree/e2d573467f835d61d460885e34eb2b0fdd52f187)

The upstream 3090 test uses host embedding and PLE, with the IQ4_XS trunk approximately 19.11 GiB on disk. The supported PLE I/O options read via host RAM or from a file, so this recipe supplies a **GPU + RAM** 35B placement test, including when all specialists are GPU-resident. Use stock Unsloth IQ4_XS for the matched arms. The earlier fleet `ggml-org` Q4_K_M result has different weights. The already verified Unsloth UD-Q4_K_XL is a documented alternate serving path, but its larger 23.02 GiB trunk has less VRAM headroom. Record the actual fallback or expert placement as separate data. For a later strict all-device probe, use a compatible checkpoint without a large host PLE requirement and verify all tensors, active KV, and draft memory. [Upstream 24 GiB recipe](https://github.com/sfumato-ai/seppia/blob/ea2a4aa69062453cefc7d5fa1efde0d4d4524f96/README.md#3-quantized-gguf-on-24-gib-gpus-rtx-3090--rtx-4090) · [Independent Windows result](https://github.com/sfumato-ai/seppia/issues/21) · [Pinned CLI options](https://github.com/sfumato-ai/seppia/blob/ea2a4aa69062453cefc7d5fa1efde0d4d4524f96/docs/CLI.md)

## Isolated 16K admission

Use one RTX 3090, about 23 GiB free VRAM for a 22 GiB capped run, and at least 20 GiB free RAM to start the host PLE arm. Record actual load headroom and guard the machine's unrelated workloads. Windows needs room for the ZIP and its roughly 0.84 GiB expanded contents. The target shards stay side by side in their original names. The source recipe passes the first shard and discovers the second. An explicit PLE-path override may duplicate its tensor on versions that discover PLE automatically. [Override behavior report](https://github.com/sfumato-ai/seppia/issues/267)

Set `$root` to a dedicated benchmark directory and `$model` to the full path of the verified first target shard. Set `$draft` to the verified RadixArk model directory. Run one arm at a time. These commands use a private loopback port.

```powershell
$zip = Join-Path $root 'seppia-windows-x86_64-cu134.zip'
$sha = '97a28fb28d96733ba9d960a4210e58d3d3d2e48f79b1a1725af455deb3ef68d1'
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $sha) {
  throw 'Seppia archive digest mismatch'
}
$runtime = Join-Path $root 'runtime'
Expand-Archive -LiteralPath $zip -DestinationPath $runtime
$exe = Join-Path $runtime 'bin\seppia.exe'
$expectedExe = 'a908629b3eacd321a3c63f95dcc02ceab9ccec49fd1687edf8e7f538bac947ce'
if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne $expectedExe) {
  throw 'Seppia executable digest mismatch'
}
$common = @(
  'serve', $model, '--device', '0', '--profile', '3090',
  '--host', '127.0.0.1', '--port', '18083', '--model-id', 'mac-ai-qwen4',
  '--ctx', '16384', '--quant', 'kv=int8', '--vision', 'off',
  '--vram-budget', '22gb', '--embed-host', 'on', '--ple-io', 'ram',
  '--kv-host-budget', 'off', '--kv-disk', 'off',
  '--qcache-dir', (Join-Path $root 'qcache')
)
& $exe @common --drafter none
```

After the plain arm has exited and released VRAM, run the alternate arm against identical settings. Verify actual fixed cap and live CUDA allocation, the selected PLE path and GPU-vs-host expert slots, then run the same held-out Qwen requests. Capture uncached and repeated-prefix TTFT, accepted proposals, decode, and full Hermes Low tool/coding time. `GET /v1/models` confirms the advertised route. Observe during the test whether both arms use equivalent cache residency and record any differences. Avoid using a default profile as proof of placement.

```powershell
& $exe @common --drafter dflash2 --drafter-path $draft --draft-tokens 4
```

A follow-up that changes placement uses the no-draft arm first, with `--ple-io direct` and the same `--ple-cache` sizing for each SSD repeat. Capture actual model-file reads and physical disk I/O. Keep KV disk parking off for that comparison, so the PLE result can be interpreted independently. Another follow-up can toggle `--moe-host-mb off` only when the PLE and expert footprint can satisfy the same GPU guard. Both settings use host or SSD PLE placement. [Pinned PLE flags](https://github.com/sfumato-ai/seppia/blob/ea2a4aa69062453cefc7d5fa1efde0d4d4524f96/docs/CLI.md#2-engine--model-loading-flags) · [Independent PLE I/O report](https://github.com/sfumato-ai/seppia/issues/134)
