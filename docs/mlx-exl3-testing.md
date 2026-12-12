# mlx-exl3 on the M5 Pro Macs

The test pinned mlx-exl3 0.1.0 at `399ca6b02c6c5fda347d6d63cda7cd14bee5ba38`, with MLX and MLX Metal 0.32.5 and mlx-lm 0.32.2. Each Mac used a separate Python 3.12 environment. Models served only on loopback. [Runtime source](https://github.com/Weschera/mlx-exl3/tree/399ca6b02c6c5fda347d6d63cda7cd14bee5ba38)

## Runtime and API checks on Mac B

The Llama 3.2 1B EXL3 4.0 bpw checkpoint passed CLI generation, nonstreaming completion, and three streaming responses with complete token accounting. Those streams used 47–55 input tokens and produced 96 output tokens each. The CLI reported 211.50 tok/s and the streaming median was 210.31 tok/s after the first content event, with a median 39.15 ms to first text. The stock 512K Splash server remained reachable before, during, and after the 1B tests. [Pinned Llama checkpoint](https://huggingface.co/turboderp/Llama-3.2-1B-Instruct-exl3/tree/0d6cbb561e8a7b4786eeb56cd51a530389d77678) · [CLI output](../results/exl3/worker-llama-cli.txt) · [API samples](../results/exl3/worker-llama-api.json)

Unmodified upstream pytest reported **179 passed, one failed, and one skipped**. The skipped test needs a cached GLM-5.3-Flash checkpoint. The synthetic GLM bit-exact logit comparison failed in both isolated repeats. All 89 parameter arrays matched between the standard and `F_NOCACHE` readers. Repeated forwards within the same model instance also differed, with a maximum absolute logit difference of 0.000244140625. This test exposes numerical variation in that GLM fixture. [Upstream test result](../results/exl3/worker-pytest.txt) · [Repeated-forward measurements](../results/exl3/worker-glm-forward.json)

## Qwen4 2.5 bpw on Mac A

The Mia-AiLab EXL3 preset loaded all five shards holding language-model tensors. That required 19.46 GB of new files, including the index and tokenizer. The runner verified the checkpoint index and reused the existing 11.52 GB IQ4_NL n-gram sidecar from the pinned stock GGUF. EXL3 confirmed attachment of the single expected PLE table in each arm. The two arms used identical synthetic project ledgers and a 192-token response limit, with greedy sampling and thinking disabled. The only serving setting varied was native MTP, using a two-token draft when enabled. [Pinned EXL3 checkpoint](https://huggingface.co/Mia-AiLab/Qwen4-35B-A3B-EXL3-2.5bpw/tree/4b07b1e7bfd866da9dfba015050ce1fc77465528) · [Runner](../benchmarks/bench-exl3-qwen4.py)

| Input (tokens) | Ordinary decode (tok/s) | MTP decode (tok/s) | MTP decode change (%) | Ordinary TTFT (s) | MTP TTFT (s) | Recall (found/total)<br>Ordinary · MTP |
|---:|---:|---:|---:|---:|---:|---:|
| 921 | 73.65 | 90.79 | +23.3 | 1.739 | 1.869 | 3/3 · 3/3 |
| 7,481 | 63.55 | 84.03 | +32.2 | 10.009 | 16.372 | 3/3 · 3/3 |
| 58,936 | 39.33 | 54.73 | +39.2 | 88.542 | 137.590 | 3/3 · 3/3 |

MTP raised decode throughput on each fixture. It increased time to first token in this sequence, so the 58,936-token MTP request took longer overall. The three greedy reply hashes differed across the arms even though each marker check passed. The largest MLX allocation peak recorded was 16.82 GiB with ordinary decode and 15.84 GiB with MTP. These are MLX process allocation counters. The Splash tests report planned runtime memory and sampled system-wide memory, which use different accounting.

Both EXL3 modes completed a structured OpenAI-compatible function call and consumed its synthetic tool result. The MTP route also passed a fresh Hermes file read and native delegation check in 47.34 s. The parent returned both verification codes, including the child’s result. The test server shut down and the 512K standalone Splash route resumed. [Qwen4 EXL3 samples](../results/exl3/primary-qwen4.json)

The Qwen4 EXL3 route fits in 48 GiB and uses less compressed-weight storage when it reuses the n-gram table. At similar input sizes, the Splash Qwen4 context tests decoded around 114 tok/s and provided verified recall through 512K. EXL3 was evaluated through 58,936 input tokens in this comparison. The pinned Weschera runtime exposes single-host serving, and these tests use no distributed backend. [Qwen4 context comparison](qwen4-nvfp4-and-swift.md) · [Reproduction commands](../benchmarks/README.md#mlx-exl3)
