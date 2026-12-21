# December 21 Seppia CUDA13.4 matched control

The original DFlash2 draft and Qwen4 weights were held fixed against the previous CUDA12.8 Seppia 0.8.2 release. Both RTX 3090 PCs used a fixed 64,000-token window, INT8 KV and mixed GPU/host placement; the runtime reported a pinned host PLE and host-backed MoE layers. The direct panel used the same 54 selected questions, explicit-answer grading and independent HumanEval+ tests.

| System | Reasoning | Correct / 54 | CUDA12.8 decode (tok/s) | CUDA13.4 decode (tok/s) | Change (%) |
|---|---|---:|---:|---:|---:|
| Windows 3090 A | Off | 44/54 | 519.58 | 498.42 | -4.07 |
| Windows 3090 A | Low | 45/54 | 498.77 | 501.55 | +0.56 |
| Windows 3090 A | High | 43/54 | 493.57 | 492.21 | -0.28 |
| Windows 3090 B | Off | 44/54 | 520.36 | 520.62 | +0.05 |
| Windows 3090 B | Low | 45/54 | 498.94 | 500.41 | +0.29 |
| Windows 3090 B | High | 43/54 | 493.04 | 495.54 | +0.51 |

Medium renders as High and is omitted as a distinct effort. All measured intelligence grades match the prior CUDA12.8 control. No >10% decode improvement emerged. The seven native Hermes tasks were executed and recorded; independent acceptance grading is pending. Shared-code preflight hit HTTP 404 on the llama.cpp-specific `/props` route. A Seppia-compatible preflight adapter is prepared; the frozen workload and nonce sequence remain unchanged.

The scoltzero v2 original artifact reached its loader but Seppia rejected null metadata. A separate header-only normalized derivative is queued on both PCs after the active earlier test and restoration. Actual speed and quality are pending.

See the [sanitized detailed receipt](dec21-seppia-cu134-control.json) and the [matched reasoning ledger](../../benchmarks/intelligence/reasoning-matrix.json).
