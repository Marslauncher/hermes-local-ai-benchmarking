# Exact cloud baselines through Hermes Agent

Both models use a real Hermes Agent turn per case. The exact model and subscription route are validated against the isolated Hermes state database's `session_model_usage` records. Every candidate receives the same synthetic fixture and case cwd. Each case starts a fresh session with separate fixture files and no imported memory or project instructions.

| Model | Hermes provider | Exact model ID | Reasoning requested |
| --- | --- | --- | --- |
| OpenAI Astra 6.3 | `openai-codex` | `gpt-6.3-astra` | Medium |
| Anthropic Fable 5.2 | `claude-subscription-directsdk-experimental` (v0.5.5) | `claude-fable-5-2[1m]` | Medium |

Hermes source was `519585b780c9` (canary build 1.0.4+1472). The CLI used `chat --cli --oneshot --ignore-rules --format stream-json --in CASE --provider PROVIDER --model MODEL --reasoning medium --max-turns 20 -t file,terminal --query-file CASE/prompt.txt`. The agentic case adds `delegation` to the toolsets. The supplied test tools provide synthetic state changes and RFC retrieval. The isolated `config.yaml` sets `agent.run_budget_seconds=300`, `agent.max_turns=20`, local terminal, empty MCP and fallback providers, and the same provider/model for single-child native delegation. The outer watchdog is 330 seconds.

Astra uses a disposable authenticated named Hermes profile with `gateway.standalone: true`. On this Hermes build, an uppercase temporary profile identifier delayed gateway admission and was interrupted before reaching a provider. A subsequent first coding attempt encountered repeated Codex SSE idle timeouts at the 12-second default. The corrected standalone profile sets the supported `HERMES_CODEX_EVENT_STALE_TIMEOUT_SECONDS=90` only for its isolated gateway process, retaining the same 300-second workflow budget. The interrupted coding attempt is recorded as recovery evidence. The completed comparable coding case uses a fresh fixture copy. Fable uses the installed authenticated Claude DirectSDK plugin in a disposable standalone home. Authentication is handled by the existing subscriptions and macOS keychain. Published artifacts exclude credentials or private profile state.

The original Astra image case reached its 330-second outer timeout without `artwork.svg`. Two API requests succeeded (100 and 77 generated tokens, 3.1 and 3.4 seconds). One shell command was blocked by normal single-query approval and a separate environment check returned a nonzero exit status. The next provider request returned a generic API error after an extended wait. Two retries hit the 90-second stream timeout and a remaining-budget 60-second timeout, then Hermes ended during an interrupted API call. Its common-budget result retains the timeout and missing artifact, while a separate extended recovery uses the identical prompt and model on a 900-second workflow budget, 930-second outer limit and 240-second SSE idle threshold. The extended result is recorded separately from the comparable first pass.

The exact-model adapter mapping was tested offline using the same native Medium reasoning configuration. The installed Codex route resolver returns `('medium', True)` for Astra. Fable DirectSDK constructs adaptive thinking with `output_config.effort=medium` for Fable 5.2. Native CLI requested Medium on both runs. Independent server effective-effort telemetry is unavailable, and the reported Hermes reasoning-token counter may be zero when the provider does not separately expose those tokens. See `effort-route-proof.json`.

## Measured metrics

- Workflow wall seconds include the real model loop, tool processing and initial CLI/gateway overhead. End-to-end rate is the Hermes final stream result's generated tokens divided by complete workflow wall time. Incomplete trials display their partial token telemetry separately.
- Input, output and cache counts are Hermes provider-reported fields. Cache accounting can differ by provider. Delegated output-token counts are recorded separately where present.
- Provider request rate is the sum of completed request output tokens divided by the sum of logged API durations (including prefill and logged delegated calls). Engine-only decode rate is unavailable for either cloud provider.
- First visible text time comes from native stream JSON event timestamps. Hermes may produce tool calls before final visible text.
- Local deterministic grading is identical across the two cloud baselines and local models. Grade JSON records checks, points, hashes and output evidence. Quality, inference throughput and total task time are independently reported.

The separate Astra image recovery completed with a valid SVG and 100/100 deterministic points. Actual wall time was 134.759 seconds, with 5,622 generated tokens, 41.719 workflow tok/s, 43.548 provider-request tok/s, and 142 Hermes-recorded reasoning tokens, all from the exact Astra provider route. Although the recovery allowed additional transport headroom, its actual elapsed time stayed below the common case budget. The primary comparable result retains the earlier timeout. The recovery is additional evidence of tested SVG creation capability.
