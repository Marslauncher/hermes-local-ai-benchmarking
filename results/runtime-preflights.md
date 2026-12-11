# Verified runtime preflights

## Rapid-MLX

The Apple Silicon host loaded Rapid-MLX 1.1.7 in an isolated environment. The `serve` help exposed `--loop` and `--loop-adaptive`. `--loop 1` disables extra passes. Running with looping active disables speculation and cross-request prefix reuse. The preflight loaded no model weights. [Release and source](https://github.com/raullenchai/Rapid-MLX/releases/tag/v1.1.7)

## Merc

`merc doctor` confirmed Apple M5 Pro, 48.0 GiB unified memory, macOS 27.2.1, Python 3.12.16, MLX 0.32.5, MLX-LM `0.32.3.dev26+g3c5fda5c2`, the C compiler and a 37.4 GiB recommended Metal working set. The vendored research code reported revision `2342a04`. The preflight loaded no model weights. [Pinned Merc source](https://github.com/ayaangazali/merc/tree/5ee41ef9b55a1d4e90a1a2e1b3fb788919b847a4)
