# December 21 runtime qualification continuation

The isolated runs completed on both RTX 3090 hosts. The three Nano trials completed before the Mac retention change and are preserved as historical results.

## Fixed 54-case intelligence pilot

| Host | Runtime | Effort | Correct / 54 | Median decode (tok/s) |
|---|---|---|---:|---:|
| Mac A | Magnitude 0.3.47 ICN · Metal · SSD expert streaming | Low | 45/54 | 42.16 |
| Mac A | Magnitude 0.3.47 ICN · Metal · SSD expert streaming | High | 43/54 | 42.88 |
| Mac B | Magnitude 0.3.46 ICN · Metal · SSD expert streaming | Low | 45/54 | 31.95 |
| Mac B | Magnitude 0.3.46 ICN · Metal · SSD expert streaming | High | 39/54 | 44.75 |
| Mac B | Magnitude 0.3.47 ICN · Metal · SSD expert streaming | Low | 46/54 | 43.96 |
| Mac B | Magnitude 0.3.47 ICN · Metal · SSD expert streaming | High | 43/54 | 44.37 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 | Off | 44/54 | 498.42 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 | Low | 45/54 | 501.55 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 | High | 43/54 | 492.21 |
| Windows 3090 A | llama.cpp b13569 CUDA12.4 | Off | 44/54 | 104.19 |
| Windows 3090 A | llama.cpp b13569 CUDA12.4 | Low | 44/54 | 103.50 |
| Windows 3090 A | llama.cpp b13569 CUDA12.4 | High | 42/54 | 104.17 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | Off | 44/54 | 518.40 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | Low | 44/54 | 509.87 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | High | 42/54 | 489.11 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 | Off | 44/54 | 520.62 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 | Low | 45/54 | 500.41 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 | High | 43/54 | 495.54 |
| Windows 3090 B | llama.cpp b13569 CUDA12.4 | Off | 43/54 | 101.62 |
| Windows 3090 B | llama.cpp b13569 CUDA12.4 | Low | 44/54 | 101.22 |
| Windows 3090 B | llama.cpp b13569 CUDA12.4 | High | 42/54 | 101.44 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | Off | 45/54 | 537.09 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | Low | 44/54 | 518.49 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | High | 42/54 | 498.73 |

## Matched Windows shared-code runs

| Host | Runtime | Short (tok/s) | Medium (tok/s) | Long (tok/s) |
|---|---|---:|---:|---:|
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 | 665.03 | 594.04 | 600.53 |
| Windows 3090 A | llama.cpp b13569 CUDA12.4 | 100.96 | 100.30 | 100.81 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | 691.84 | 602.18 | 640.27 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 | 680.78 | 586.25 | 598.74 |
| Windows 3090 B | llama.cpp b13569 CUDA12.4 | 95.48 | 97.90 | 97.29 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | 714.85 | 600.21 | 636.56 |

## Native Hermes task rubric

| Host | Runtime | Coding | Agentic | Web search | Troubleshooting | SVG | Dashboard | Object |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 | 100 | 100 | 100 | 87.0 | 100 | 100 | 87.5 |
| Windows 3090 A | llama.cpp b13569 CUDA12.4 | 15 | 100 | 100 | 95 | 100 | 100 | 100 |
| Windows 3090 A | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | 100 | 100 | 100 | 87.0 | 100 | 100 | 85.0 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 | 100 | 100 | 100 | 95 | 100 | 100 | 88.67 |
| Windows 3090 B | llama.cpp b13569 CUDA12.4 | 100 | 100 | 100 | 95 | 100 | 100 | 87.5 |
| Windows 3090 B | Seppia v0.8.2 CUDA13.4 DFlash2 scoltzero v2 metadata-normalized | 93.75 | 100 | 100 | 95 | 100 | 100 | 100 |

Scores are independently assessed against the fixed task rubric out of 100. The 54-case pilot is an unweighted fixed-sample accuracy measure and is distinct from native artifact grading. Medium was rejected by llama.cpp and aliases High in Seppia; Nano Off and Medium lacked distinct verified effective efforts. No weighted intelligence score is inferred.

The original scoltzero draft was rejected by the loader; the independently checked header-only derivative completed both Windows routes. See [detailed measurements](dec21-runtime-continuation.json) and the [reasoning matrix](../../benchmarks/intelligence/reasoning-matrix.json).
