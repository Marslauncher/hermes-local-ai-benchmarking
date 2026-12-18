# Hermes capability comparison

[Live comparison and model cards](https://marslauncher.github.io/mac-hermes-local-ai/capability-showdown/)

The shared suite evaluates coding, agentic work, web research, troubleshooting, image design, dashboard design and parametric object design. A model must work through the real Hermes Agent harness in an isolated case directory. Use the provided prompt and fixtures unchanged. The cloud baselines use the exact GPT-6.3 Astra and Claude Fable 5.2 identifiers with requested Medium effort. Subsequent standalone RTX 3090 runs use the same prompts, tools and grading, with requested and effective reasoning recorded separately. Each model has fresh case directories and separate sessions. The published inputs are synthetic, and real networks are never used for the lab dashboard or fleet simulation.

Results are scored independently from model-written claims. A capability score represents the task rubric, expressed out of 100. The total score averages seven complete categories equally. Report actual generation speed from provider/engine telemetry only when measured. End-to-end throughput includes tooling, prefill and all wall time. Missing telemetry stays blank. Image generation records direct raster availability separately from the mandatory shared vector artifact. The WebSearch tool retrieves fixed public RFC sources and logs whether the result came from a live request or an offline fallback.

The [result directory](../../results/capability-showdown/) includes audited synthetic outputs, receipts and timing details. The Pages comparison refreshes its data automatically. Early single-trial results are exploratory and may be supplemented with matched repetitions.
