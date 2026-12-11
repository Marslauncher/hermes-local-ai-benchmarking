# Local coding AI on one or two M5 MacBook Pros

Recommendations checked December 9, 2026.

Splash with Qwen4 and DFlash 2 is the standalone Hermes default. The tested 512K setup uses a 393,216-token compaction trigger. The table below records the initial benchmark setup. [Long-context settings and verification](large-context-testing-and-hermes.md) · [Service and paired deployment](local-ai-testing-and-deployment.md)

| Configuration | Recommended checkpoint | Download | Use it for |
| --- | --- | --- | --- |
| One Mac, 48 GB | Nanbeige4.3-33B, 6-bit MLX | 26.9 GB | Day-to-day agentic coding, debugging, and repository edits |
| Two Macs, 48 GB each | Ornith-1.5-122B, 4-bit MLX | 69.6 GB on each Mac | A larger model for difficult repository work and long tool chains |
| Two independent Macs | Nanbeige4.3-33B, 6-bit MLX on each | 26.9 GB on each Mac | Two simultaneous coding sessions |

Nanbeige is a strong fit for 48 GB because its 6-bit checkpoint leaves room for macOS, your editor, and the model's working memory. Artificial Analysis measured the model at 29.3% on Terminal-Bench 4.1, and Nanbeige reports 65.5% on DeepSWE. These benchmarks describe the underlying model under the published evaluation conditions. The 6-bit build has its own smaller quantization validation. [Artificial Analysis model profile](https://artificialanalysis.ai/models/nanbeige4-3-33b) · [Independent Terminal-Bench score summary](https://gpuwerk.com/blog/best-open-weight-coding-models/) · [Nanbeige model card](https://huggingface.co/Nanbeige/Nanbeige4.3-33B) · [6-bit MLX files](https://huggingface.co/DJLougen/Nanbeige4.3-33B-MLX/tree/main/6bit)

Ornith is my pick to try first for paired inference. The lab reports 76.9% on its guarded SWE-bench Pro setup and 81.2% on Terminal-Bench 2.1 in Claude Code. Its publisher provides an MLX checkpoint based on Qwen3.5 MoE, and pinned MLX-LM includes both pipeline and tensor sharding for that architecture. Budget roughly 35 GB of weight storage in memory per Mac after sharding, plus overhead for replicated tensors, runtime buffers, and the KV cache. The benchmarks use different harnesses and settings. Expect deployment to be text-only with this script and measure quality and latency on your own tasks. [Ornith model card](https://huggingface.co/ornith-ai/Ornith-1.5-122B) · [Benchmark transcription](https://kinonn-bot.github.io/research-vault/research/models/ornith-ai--ornith-1.5-122b) · [Ornith MLX checkpoint](https://huggingface.co/ornith-ai/Ornith-1.5-122B-MLX-4bit/tree/main) · [MLX-LM sharding implementation](https://github.com/ml-explore/mlx-lm/blob/v0.32.2/mlx_lm/models/qwen3_5.py)

## Install on each Mac

Clone this repository on each Mac. Run the examples from the checkout root. Install native [Homebrew](https://brew.sh/) if needed. Run these in a native macOS Terminal under the account you plan to use for inference.

```bash
SETUP="$PWD/scripts/mac-local-ai.sh"
bash "$SETUP" install
```

The script installs Python 3.12 if needed, creates a virtual environment in `/Users/Shared/mac-local-ai`, and pins MLX 0.32.4 and MLX-LM 0.32.2. To use another location, export `MAC_AI_ROOT` in each terminal and use the same absolute, space-free path on both Macs. Model downloads need internet access. Budget about 35 GB of free SSD space before fetching standalone weights, 80 GB for the paired weights, or 110 GB if keeping both checkpoints on a Mac. Serving uses downloaded weights and loopback HTTP.

## One Mac or two independent Macs

On each Mac you want to use independently, run the first block. Leave the server running and run the second block from another terminal on that Mac.

```bash
SETUP="$PWD/scripts/mac-local-ai.sh"
bash "$SETUP" fetch solo
bash "$SETUP" serve solo
```

```bash
SETUP="$PWD/scripts/mac-local-ai.sh"
bash "$SETUP" smoke solo
```

Use `http://127.0.0.1:8080/v1` and model ID `default_model` for other OpenAI Chat Completions clients. Each Mac can use port 8080 independently. Stop the foreground server with Control-C.

## Standalone MoE models

Both alternatives serve Hermes from one Mac. Ornith 1.5 35B-A3B uses MLX at port 8082 and needs about 19.5 GB of checkpoint storage. Qwen4-35B-A3B uses the Unsloth `UD-Q4_K_XL` GGUF at port 8083 and needs about 36.2 GB of checkpoint storage. `install-llama` downloads and verifies the pinned Apple Silicon runtime beside MLX. Start one model per Mac when benchmarking or using long contexts. [Ornith MLX checkpoint](https://huggingface.co/ornith-ai/Ornith-1.5-35B-A3B-MLX-4bit) · [Unsloth Qwen4 checkpoint](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) · [llama.cpp build b13104](https://github.com/ggml-org/llama.cpp/releases/tag/b13104)

```bash
bash "$SETUP" fetch moe
bash "$SETUP" install-llama
bash "$SETUP" fetch qwen4
bash "$SETUP" hermes-setup moe
bash "$SETUP" hermes-setup qwen4
```

Run `bash "$SETUP" serve moe` or `bash "$SETUP" serve qwen4` in one terminal. From another terminal, run `bash "$SETUP" hermes-primary moe` or `bash "$SETUP" hermes-primary qwen4` to use the corresponding model. Qwen4 enables its embedded MTP head by default. `serve qwen4 mtp-off` runs the same weights and context settings with speculative decoding disabled. Both endpoints serve a 65,536-token window to Hermes.

From Mac A, `bash "$SETUP" worker-install --with-moe` copies both verified checkpoints to Mac B and installs the same runtimes. Configure the two named Hermes profiles on Mac B with its installed `/Users/Shared/mac-local-ai/mac-local-ai.sh`.

Run `bash "$SETUP" test-moe "$PWD/moe-results"` with no other inference servers running. It compares Nanbeige, Ornith 35B, and Qwen4 with MTP disabled and enabled. It verifies structured tool calls, retrieval at two context lengths, Hermes parent and child delegation, and an identical small coding task with independent tests. It checks llama.cpp's draft-token counters and records memory and swap snapshots. `MAC_AI_MOE_VARIANTS` can limit a run to a comma-separated list of `dense-baseline`, `ornith35`, `qwen4-mtp-off`, and `qwen4-mtp-on`. Use a fresh results directory when retrying.

### Standalone MoE results

On December 10, 2026, both Macs passed the full Ornith 35B and Qwen4 comparison. Their installed `mac-ai-moe` and `mac-ai-qwen4` Hermes profiles passed separate checks on the normal ports. Qwen4 with MTP decoded at 87–91 tokens/s across the measured workloads and accepted about 92% of its draft tokens. With MTP off, it decoded at about 54 tokens/s. Ornith 35B decoded at 68–86 tokens/s and started answering the approximately 9,700-token workload in about 5 seconds, compared with 9.5–10.5 seconds for Qwen4. Both models retrieved the exact value from prompts of approximately 61,800 tokens. See `standalone-moe-benchmarks.json` for the full samples and coding task timings.

## Two Macs over Thunderbolt 5 RDMA

### Mac A and Mac B

Keep the four scripts together. The configuration uses Mac A as rank 0 and Mac B as rank 1. Set `MAC_AI_WORKER_SSH` to the trusted worker SSH destination, such as `operator@mac-b.local`. Validate its host key before using the scripts. Set `MAC_AI_SSH_KEY` if SSH must use a specific identity file, or use your existing SSH agent.

From Mac A, fetch the checkpoints and install the worker. The installer copies the scripts to Mac B, installs the same pinned runtime, and synchronizes Mac A's verified checkpoints over SSH. Mac B fetches any missing checkpoint directly from its pinned source. Use `--with-solo` to enable standalone Nanbeige on Mac B as well. The default installs Ornith for paired use. `--runtime-only` installs the scripts and runtime. Homebrew must be available on both Macs. Mac B needs an SSH account that can run `sudo` for the later link configuration.

```bash
SETUP="$PWD/scripts/mac-local-ai.sh"
export MAC_AI_WORKER_SSH="operator@mac-b.local"
bash "$SETUP" fetch both
bash "$SETUP" worker-install --with-solo
```

On Mac B, run `bash /Users/Shared/mac-local-ai/mac-local-ai.sh test-solo` to measure its standalone inference and check its existing Hermes installation. Run `serve solo` from the same script to use the standalone model interactively.

On each Mac, search System Settings for **Enable RDMA over Thunderbolt**, enable it, and restart. If `rdma_ctl status` still reports `disabled`, use the Recovery procedure in the general setup below. On Mac A, `worker-config` looks for one active RDMA port per Mac. It assigns each physical port a temporary IPv4 address, which JACCL needs for RDMA, and uses the existing SSH route for JACCL coordination. After restarting either Mac, rerun `worker-config` to restore that Mac's temporary address. If `sudo` requires local authentication, run the command printed by the script in Terminal on the named Mac and retry. [Apple WWDC RDMA setup](https://developer.apple.com/videos/play/wwdc2026/233/?time=426) · [Apple's RDMA addressing notes](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)

```bash
bash "$SETUP" worker-config
bash "$SETUP" pair-check
bash "$SETUP" test-pair "$PWD/worker-results"
```

Stop any existing model servers on both Macs before the suite, which starts temporary servers and releases them after each mode. It verifies both RDMA ranks, measures 4 KiB round-trip latency and bidirectional 8 MiB transfers, then tests Ornith with pipeline and tensor sharding. Each mode measures time to first token, prompt processing and decode throughput on three input sizes, tests long-prompt retrieval, and checks both structured tool calling and real Hermes parent/child delegation. The report includes actual token counts and retains each sample. `MAC_AI_BENCH_REPEATS` defaults to three. `test-solo` runs the same model-facing checks against standalone Nanbeige for a baseline. Use a new results directory for each run.

### General setup for another pair of Macs

1. Confirm each Mac has **M5 Pro or M5 Max** and Thunderbolt 5. The base M5 14-inch MacBook Pro has Thunderbolt 4. Apple requires macOS 26.2 or newer for Thunderbolt RDMA. On **each** Mac, shut down, hold the power button until startup options appear, select Options, and open **Utilities → Terminal** in Recovery. Run `rdma_ctl enable` and restart normally. Connect one Thunderbolt 5 cable directly between the Macs. Keep both Macs on power with their lids open during setup and inference. [Apple MacBook Pro identification](https://support.apple.com/en-us/108052) · [Apple's RDMA technote](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt)
2. Keep both Macs connected to the same trusted Wi-Fi or Ethernet network for SSH. On both, enable **System Settings → General → Sharing → Remote Login** for the account you will use. Choose Mac A as the coordinator. From Mac A, set up public-key SSH to itself and Mac B. Substitute the actual account and Mac B's LAN hostname or address. If you already have a key, omit `ssh-keygen` and use the key you intend to use. If your key is passphrase-protected, load it into your SSH agent first with `ssh-add`. [Apple Remote Login instructions](https://support.apple.com/guide/mac-help/allow-a-remote-computer-to-access-your-mac-mchlp1066/mac) · [MLX launcher prerequisites](https://github.com/ml-explore/mlx/blob/v0.32.4/docs/src/usage/launching_distributed.rst)

   ```bash
   PRIMARY_SSH="$(id -un)@localhost"
   PEER_SSH="your-user@mac-b.local"

   # Run only if you need a new key.
   ssh-keygen -t ed25519

   ssh-copy-id "$PRIMARY_SSH"
   ssh-copy-id "$PEER_SSH"
   ssh -o BatchMode=yes "$PRIMARY_SSH" hostname
   ssh -o BatchMode=yes "$PEER_SSH" hostname
   ```

3. Install the runtime and fetch Ornith on **both** Macs. Use `fetch both` in place of `fetch pair` if you want to keep both modes available on each computer. Downloading the complete pinned checkpoint to each disk supports either sharding mode.

   ```bash
   SETUP="$PWD/scripts/mac-local-ai.sh"
   bash "$SETUP" install
   bash "$SETUP" fetch pair
   bash "$SETUP" doctor
   ```

4. From the Mac A terminal that has `PRIMARY_SSH` and `PEER_SSH` set, configure and test the link. The script discovers the physical ports, requires active RDMA at both ends, and uses standard `sudo` prompts to add dedicated /30 aliases to those ports while preserving the existing SSH path. The default is `10.42.0.0/30`. If it overlaps your existing network, set `MAC_AI_LINK_PREFIX` to the first three octets of an unused private subnet before this step. JACCL uses TCP 32323 for coordination and the RDMA devices for the inference data path. [Apple's RDMA addressing notes](https://developer.apple.com/documentation/technotes/tn3205-low-latency-communication-with-rdma-over-thunderbolt) · [MLX JACCL launcher](https://github.com/ml-explore/mlx/blob/v0.32.4/python/mlx/_distributed_utils/launch.py)

   ```bash
   bash "$SETUP" pair-config "$PRIMARY_SSH" "$PEER_SSH"
   bash "$SETUP" pair-check
   ```

   Look for `JACCL_OK_RANK_0` and `JACCL_OK_RANK_1`. Stop standalone model servers on both Macs before starting Ornith. Inference runs on both Macs and the HTTP server runs on Mac A.

   ```bash
   bash "$SETUP" serve pair
   ```

5. From a second terminal on Mac A, verify inference. The test checks a regular completion, typed tool arguments, and a second model turn using a simulated tool response. The API is `http://127.0.0.1:8081/v1` with model ID `mac-ai-ornith`.

   ```bash
   SETUP="$PWD/scripts/mac-local-ai.sh"
   bash "$SETUP" smoke pair
   ```

   If you want to use the paired model from Mac B while editing code there, create a local SSH forward on Mac B. Run `smoke pair` or OpenCode from a separate Mac B terminal while the tunnel runs.

   ```bash
   ssh -N -o ExitOnForwardFailure=yes -L 127.0.0.1:8081:127.0.0.1:8081 your-user@mac-a.local
   ```

## Use Hermes on Mac A

Mac A is the preferred **Hermes Primary**. It owns the Hermes session, tools, repository workspace, and delegated subagents. For the most direct path, make Mac A **Mac A** in the RDMA steps if it is one of the two inference Macs. Mac B then runs the other shard of Ornith. Hermes and its children send requests to the same API, so both ranks work on each request. [Hermes delegation](https://hermesagent.com/docs/user-guide/features/delegation) · [Custom inference providers](https://hermes-agent.nousresearch.com/docs/integrations/providers)

After starting the **updated** MLX server, run the appropriate set of commands on Mac A from the repository you want Hermes to work in. Run the smoke test before opening the interactive session. Allow several minutes for the first test because it includes multiple reasoning and tool turns.

```bash
SETUP="$PWD/scripts/mac-local-ai.sh"

# Mac A running Nanbeige by itself. Start serve solo in a separate terminal.
bash "$SETUP" hermes-setup solo
bash "$SETUP" hermes-smoke solo
bash "$SETUP" hermes-primary solo

# Mac A as Mac A with Ornith. Start serve pair in a separate terminal.
bash "$SETUP" hermes-setup pair
bash "$SETUP" hermes-smoke pair
bash "$SETUP" hermes-primary pair
```

The script creates the `mac-ai-solo` or `mac-ai-pair` profile in your existing Hermes installation. You can also select that profile in Hermes Desktop when its endpoint is available. To configure an existing Hermes profile with its current skills, tools, and sessions, explicitly pass its name, for example `hermes-setup pair my-coding-agent`. Add `--profile my-coding-agent` to the corresponding launch and smoke commands. The setup backs up that profile's `config.yaml` before changing its model, delegation, and compression settings. Start a fresh session after switching a profile's route. [Hermes agents and profiles](https://hermesagent.com/docs/user-guide/profiles)

### Select another Primary or keep Mac A separate from inference

Run `hermes-setup pair` on whichever host should own the harness. The host needs Hermes, Bash, Python 3, curl, key-based SSH access to Mac A, and access to the repository it will work on. The two inference Macs still do their own JACCL setup. On the selected Primary, pass `--via` to send model traffic through a loopback SSH tunnel to Mac A. This also works on Mac A if Mac A isn't the inference coordinator.

```bash
bash "$SETUP" hermes-setup pair
bash "$SETUP" hermes-smoke pair --via your-user@mac-a.local
bash "$SETUP" hermes-primary pair --via your-user@mac-a.local
```

The script opens the tunnel for the command's lifetime. For a foreground Hermes gateway under that profile, append `-- gateway run`. Configure the profile's gateway channels separately if you use them. To move the Primary role, close the session or gateway on the old host, then launch it on the chosen host. Hermes stores sessions and tools on the host running the profile, so use Hermes's profile export/import if you need to move that state too. When launching from a remote client, SSH into the selected Primary and run the launcher there so its files and terminal tools are available to the agent. [Hermes agent commands](https://hermesagent.com/docs/reference/profile-commands)

The paired profile uses Hermes's native `delegate_task` with one concurrent child. The child runs on the Primary, with its own context, and uses Ornith across the two Macs. Delegate one well-defined subtask at a time, including relevant file paths and a clear result to return. The smoke test checks that the parent reads a local file, the child reads a different file, and the parent reports both values. Main inference, delegation, and compression use the selected local endpoint. Other configured auxiliaries, tools, MCP servers, and messaging channels follow the profile's own configuration. These server modes provide text generation and structured tool calls. Image analysis, voice, and other media features require their own compatible routes. [Hermes auxiliary models](https://hermesagent.com/docs/user-guide/configuring-models)

Hermes local routes need at least 64,000 tokens of context. Nanbeige and paired Ornith advertise 65,536 total tokens and reserve up to 8,192 for output. Nanbeige uses a 4-bit KV cache and Ornith uses an 8-bit KV cache. Their Hermes profiles use a 32,768-token compaction cap. Standalone Splash uses the per-host settings installed by `install-hermes-context.sh`. OpenCode users can generate a project config with `agent-config solo` or `agent-config pair`. [Hermes local provider guidance](https://hermesagent.com/docs/integrations/providers) · [Splash settings and benchmark data](large-context-testing-and-hermes.md)

## Troubleshooting and switching modes

- **RDMA is missing or inactive.** Run `bash "$SETUP" doctor` on both Macs. Check that each Mac lists an `rdma_enN` with `PORT_ACTIVE` for the plugged-in port. Check Recovery, the direct Thunderbolt 5 connection, and any accessory approval prompt.
- **No two-rank result.** Verify normal SSH from Mac A to both destinations. Keep the SSH control path on Wi-Fi or Ethernet. Confirm the direct subnet is unused by your LAN and JACCL can reach Mac A on TCP 32323. After a reboot, cable move, or link reconfiguration, rerun `pair-config` and `pair-check`. The interface changes are session settings. Reboot both Macs or re-enable Thunderbolt Bridge in Network settings when you need the usual macOS bridge.
- **High memory pressure or sluggish prefill.** Stop any other model servers on both Macs, start with a small prompt, and watch Activity Monitor on both. Choose smaller repository inputs first. A 96 GB aggregate provides two separate memory budgets. A larger model or longer context can hit the limit on one Mac even if the other still has spare memory.
- **Compare pipeline and tensor modes.** Start with `serve pair`, which uses pipeline sharding and splits layers between Macs. After it passes the tool smoke test, you can stop it and try `serve pair tensor`, which splits work within layers and exchanges data more frequently. Repeat the smoke test and compare time on an actual repository task, including a long prompt. To go back to independent use, stop the paired launcher with Control-C, then start `serve solo` on whichever Macs you need.

### Installation and test results

Both checkpoints are installed on Mac B under `/Users/Shared/mac-local-ai`. The 42 checkpoint files matched Mac A by size and SHA-256. The `mac-ai-solo` Hermes profile is configured on both Macs and Mac A has the `mac-ai-pair` profile for Ornith.

Standalone Nanbeige passed chat, structured tool calls, retrieval from an approximately 11,100-token prompt, and native Hermes delegation on both Macs. See `primary-baseline.json` and `worker-baseline.json` for timing samples and results.

The two-rank JACCL check passed on both Macs. The active device was `rdma_en1` on each Mac, with temporary addresses `10.42.0.1` on Mac A and `10.42.0.2` on Mac B. JACCL measured 9.007 GB/s from Mac A to Mac B and 9.001 GB/s in reverse with 8 MiB transfers. The 4 KiB round trip took 43.89 µs.

Ornith passed chat, structured tool calls, retrieval from an approximately 9,700-token prompt, and native Hermes delegation in both sharding modes. Mac A's installed `mac-ai-pair` profile also passed a separate delegation check on its standard port, 8081. Pipeline remains the default for this pair. It decoded at 30.5–35.8 tokens/s across the three workloads. Tensor reached 21.0–25.1 tokens/s and returned the first token sooner on the shortest prompt. See `primary-worker-rdma-benchmark.json` for the two runs per workload and the full prefill, latency, and decode results.
