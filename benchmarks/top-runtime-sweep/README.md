# Standalone serving runtime comparison

This runner reproduces the shared-code, typed-tool, Hermes dependency-stages and repository-context workloads used for cross-runtime tests on one 48 GiB Apple Silicon Mac. It uses Python 3.11+, the existing managed standalone installation and a separately installed, pinned Hermes CLI. All inference uses private loopback ports. The script stages no external software or weights. Inspect upstream releases and verify signed archives and artifact hashes before use. Copy `pins.example.json`, adjust the local paths and keep only the artifacts needed for the selected configurations. The example contains measured stock Qwen4 artifact hashes.

## Stock Qwen4 example

Run from the repository root with paths adjusted to your local independent benchmark installation. The production endpoint and service must match the managed standalone in the repository's setup scripts. Supply an isolated Hermes wrapper that invokes the pinned Hermes CLI while preserving the trial-specific `HERMES_HOME` set by the fixture. Run in a private scratch directory when recording raw evidence.

```sh
python3 benchmarks/top-runtime-sweep/bench-standalone-matrix.py \
  --repo . --installation-root /path/to/managed-standalone \
  --output results/stock-64k --lock /path/to/shared-benchmark.lock \
  --pins pins.example.json \
  --target assets/stock/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf \
  --model-id 'unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL' \
  --model-family qwen4 --alias mac-ai-qwen4 \
  --llama assets/llama-b13435/llama-server \
  --unsloth assets/llama-unsloth/llama-server \
  --gguf-draft assets/dflash-Qwen4-35B-A3B-Q4_K_M.gguf \
  --splash-runtime assets/splash-1.8.2 \
  --splash-draft assets/inco-dflash2 \
  --splash-metadata assets/verified-splash-metadata/key \
  --expert-memory-gib 16 --hermes /path/to/isolated-hermes \
  splash-dflash2 llama-fit-mtp4 llama-auto-moe-mtp4 llama-fit-dflash2 \
  unsloth-fit-mtp4 unsloth-fit-dflash2
```

For the existing stock metadata, copy the verified model-specific Splash `.metadata` directory with its `files.json` and exact key. All required configuration/tokenizer files must already be present and match the included digest manifest. The example pins the release and selected executable, not the entire unpacked archive. The verified official llama.cpp release archive SHA-256 is `b8fc9481304339d3cc5f65765c15a586ac23685a889e7f1c0d72a2e3218240b4`. The Unsloth release archive SHA-256 is `1ce367b45f09daf4028c6dcb383c8ab991033305fcba3485b938844f2e02fcbb`; the included binary reports build commit `cf15641df`. Preserve this distinction.

## Checkpoint variants

Use the following verified publisher revisions and artifact pins. For Qwen4 split checkpoints, the second PLE shard can be shared only after its SHA-256 and length match exactly. The second file must retain the expected companion filename in the selected checkpoint directory. Each row represents a distinct checkpoint and quantization.

| Checkpoint and source | Revision | SHA-256 of GGUF or first shard |
|---|---|---|
| [Ora 3.5bpw](https://huggingface.co/oracomputing/Qwen4-35B-A3B-Ora-GGUF) | `9ec7eff2ded6ad0ed4b62ed43c0de63f1065e07b` | `3073cfd6b0e88d4ee3130ce0dcf8cc6a2b472fe92a6e2f3ec15c44ea2ef9c857` |
| [Swift Qwen4 Q4_K_M](https://huggingface.co/ukisai/Swift-Qwen4-35B-A3B-GGUF) | `660ec6cb76afef682697c24d03c331ee2d9c0d05` | `0ff258f1acaa79f95d713c1e2b9fdb20bbe8d149ec5928cb4d30a5882916961a` |
| [Inkling-2-Mini UD-Q4_K_M](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) | `8078d149286eec7193795413b9e0643da6d11fa1` | `78fcedcf93c5d1bfe83e225513b71392bb52259be0eaa5f8899c856a2e5834ae` |
| [Swift Inkling-2-Mini Q4_K_M](https://huggingface.co/ukisai/Swift-Inkling-2-Mini-GGUF) | `9200a6d7c23bbc6f9c4438788855b07ec7a645eb` | `6b426776d230df8dadde11c8f241a1351f31520b43746e34aff8a0a3a2c74e0d` |
| [MiniCPM5-15B-A2.5B Q4_K_M](https://huggingface.co/openbmb/MiniCPM5-15B-A2.5B-GGUF) | `b88a7997e986940c7c55bb6f584ff73d2322ae66` | `658e7b698a9ad0a7bd061b9a676a48c5c6acc0cf8bb98e327d6b3c8b306cf523` |

For Ora or Swift Qwen4 select `--model-family qwen4`, the respective publisher model and quantization identifiers, and their GGUF path. For the matched 512K-cap Ora comparison set `--context 524288 --native-repeats 3 --repository-tiers 64K 512K --arm-budget 1700`. Omit the explicit expert memory flag for the historical automatic expert placement. Run the two pinned Splash releases serially with separate manifests and result directories. Splash 1.8.0 has release revision `9075511356aaa9e16cd5efcc52b75aff50b16e06`, launcher digest `c49a45e588ae44272f6bdaa9090826a60f28d32f3a1b0b2b3ea76fdddff6126b`, and the same embedded Python digest as 1.8.2.

For Inkling use `--model-family inkling --alias mac-ai-inkling`, the corresponding model ID, and the compatible separately verified draft. The published Inkling DSpark Q8_0 sidecar from the stock Unsloth revision has SHA-256 `3da00cf7c31bbe5662b3c0d373ecf782d74d32ef43990acc158ce60c2add72e0`. For the separately verified Inkling safetensors DFlash pack the model SHA-256 is `217980ab00d116693fa5946df7bbfd967caf5fac1f529afd541fbd470ddb54ee` and config SHA-256 is `d094e435eb939e01fca6297f637c5af35e3da4b552f8e1ab0a181cd278a1cefa`. Choose `llama-plain llama-dspark unsloth-plain unsloth-dspark splash-dflash2` only where the exact draft architecture and runtime admit. For MiniCPM select `--model-family minicpm --alias mac-ai-minicpm` and start with the plain arms. Explicitly record a blocked admission or unsupported draft. Use `--continue-after-tool-failure` only to collect independent measurements, and preserve the failed quality gate.

## Conditions and scoring

- One private inference server and one request slot. The harness checks the ready/idle production route, acquires the shared benchmark lock, suspends the idle service and verifies restoration after every arm.
- A 64K configured cap is not evidence of processing 64K input. Three synthetic shared-code repeats per tier use distinct input nonces, seed 321, temperature 0, output cap 128, and model-reported decode timings. A sample with fewer than 32 completion tokens is excluded from the decode median. Record actual token counts, TTFT, prefill, and request duration.
- Direct Qwen4 requests set reasoning Off and native Hermes uses Low. For Inkling direct requests use its `none` label. MiniCPM disables thinking through the template. These settings describe requested controls. Inspect runtime logs/receipts for the effective behavior.
- Typed tool round-trip, 10K identifier recall, native Hermes delegation and independent coding acceptance, and a real repository prompt with actual input/token limits. The 64K tier normally contains approximately 59K input tokens, actual tokenization varies. Repository tests use 384 output tokens and independent record IDs, code parsing and signature checks.
- llama.cpp and Unsloth explicit arms request all GPU layers with 2,048 batch, 512 microbatch and q8_0 K/V. Automatic MoE fit is a separate arm. Flash-attention may be disabled by the runtime and requested full offload may include additional host placement. Inspect actual logs, draft initialization and cache/weight placement.
- Splash uses INT8 K/V, 4 GiB disk cache allowance, a compatible two-model DFlash route, and 16 GiB expert budget for 64K matched arms. Automatic expert placement is separate. Disk-cache allowance does not establish actual SSD expert reads.
- The safeguard samples memory pressure every four seconds and cancels on critical or three consecutive warning samples. Failed admission, pressure stop, timeout, missing quality fields and incomplete context tiers remain in results.

The generated comparison and child logs are private working evidence. Publish sanitized metrics, versions, placements, checks and failure classes. Do not copy raw diagnostic paths, host identities, credentials, or incidental harness data into a public repository.
