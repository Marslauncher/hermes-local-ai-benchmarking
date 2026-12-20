# Matched Windows runtime repeat and Swift standalone results

## Windows RTX 3090 matched shared-code

Both systems measured the pinned Xylolabs 24GB-FULL target (SHA-256 d4190078a44418aca3f7573ee8e8446904e7d03d0763d098b7907cd6feb20d0d). Four independent runtime arms used 64,000 context, Q4_0 KV, no draft, graph defaults, full CUDA weight/PLE/token placement, and the same independently verified Off renderer. Each tier used exactly three independent requests with the same fixed nonce, same actual input count, 13 cached tokens and 128 generated tokens in every arm. All four completed the separate 9,721-input exact recall check and restored the prior workload state.

| System | Input tier | llama.cpp b13535 tok/s | Repaired Unsloth b13171 tok/s | Decode gain |
|---|---|---:|---:|---:|
| Windows 3090 A | Short | 102.04 | 129.76 | +27.17% |
| Windows 3090 A | Medium | 102.40 | 130.17 | +27.12% |
| Windows 3090 A | Long | 101.70 | 130.06 | +27.89% |
| Windows 3090 B | Short | 98.12 | 125.55 | +27.96% |
| Windows 3090 B | Medium | 102.77 | 132.01 | +28.45% |
| Windows 3090 B | Long | 99.59 | 128.59 | +29.12% |

The geometric mean across the six paired decode ratios is **+27.95%**. Whole-request median time decreased by 5.6–20.6% across the same tiers. First-token latency varied by tier and system. The earlier b13526 B-only full-CUDA graph-default short/medium/long results were 97.37/100.38/99.20 tok/s. The earlier nonces were randomized, so those measurements provide historical context. The fresh b13535 arm supplies the frozen matched comparator.

The 54-case standardized pilot and native task evaluation use separate fixtures. Repaired Unsloth retained or improved the Low pilot score on both hosts (45/54 versus 44/54) while High scored 41 versus 42. Coding and agentic native acceptance passed. The independent targeted retry of Windows B's originally timed-out image-generation task produced a valid SVG and scored **100/100**; the earlier timeout and grade0 remain in the original receipt.

The object-design fixture dropped from 100 to 85 on Windows B. The candidate produced a 60×32×12mm object instead of the accepted 60×32×18mm baseline, earning no required bounding-height points and 10/15 side-support points. Windows A object-design scored 85 versus 89.33. This fails the 90% quality-retention gate on the Windows B workflow. The improvement is scoped to validated work such as coding, and no global best-runtime promotion or threshold notification is recorded.

- [Raw matched four-arm receipts and quality comparison](../results/architecture-sweep/dec20-windows-unsloth-b13535-matched-shared-final.json)
- [Fixed-nonce wrapper](../benchmarks/architecture-sweep/run-shared-code-matched.py) and [original exact fixture](../scripts/mac-ai-bench.py)
- [Matched 54-case same-target panel analysis](../results/architecture-sweep/dec20-continuation-unsloth-b13535-matched-panel.json)
- [Original image timeout](../results/intelligence/dec20-windows-b-unsloth-cuda-deps-runtime-recovery-native-image_generation.json) and [native retry](../results/intelligence/dec20-windows-b-unsloth-shared-matched-candidate-final-native-image_generation.json)

## Swift on Mac B

The pinned Swift Q4_K_M, Splash 1.9.0 and official DFlash2 route used 64K INT8, 12GiB routed expert budget, 22GiB Metal cap and no prefix disk cache. All artifacts were verified before admission. Three independent shared-code repeats per tier measured **201.33 / 197.18 / 211.42 tok/s**, with first token 0.634 / 1.017 / 3.018 seconds. Exact recall at 9,720 input tokens passed, along with both independent native acceptance fixtures and the typed-tool round trip. Both native task wall times were measured: inventory 16.320 seconds and dependency delegation 62.695 seconds. Production was restored.

| Requested effort | Correct /54 | Strict score (separately retained) | Median generated tok/s |
|---|---:|---:|---:|
| Off | 41 | 31 | 132.100 |
| Low | 43 | 36 | 134.232 |
| Medium → High alias | 45 | 34 | 127.144 |
| High | 43 | 32 | 135.590 |

The Medium and High request labels produced the identical verified High renderer SHA. They are independent measured runs of the same effective effort. Independent Medium is unsupported. The earlier full-size MLX route remains a distinct checkpoint/configuration.

- [Shared code and recall](../results/architecture-sweep/dec20-supplement-mac-b-swift-shared-code.json)
- [Native acceptance](../results/architecture-sweep/dec20-supplement-mac-b-swift-native.json)
- [Exact lifecycle and renderer proof](../results/architecture-sweep/dec20-supplement-mac-b-swift-lifecycle.json)
- [Off](../results/intelligence/reasoning-mac-b-swift-splash12-off.json), [Low](../results/intelligence/reasoning-mac-b-swift-splash12-low.json), [Medium alias](../results/intelligence/reasoning-mac-b-swift-splash12-medium.json), [High](../results/intelligence/reasoning-mac-b-swift-splash12-high.json)
