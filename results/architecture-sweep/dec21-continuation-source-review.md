# December 21 continuation source review

The existing daily cycle refreshed 261 tracked canonical GitHub and Hugging Face sources. The refresh recorded 233 current, 25 updated and three gated checks. See the [version inventory](../../docs/assets/source-watch.json) for previous and current versions and check times.

Eligible future runtime candidates include:

- [llama.cpp b13578](https://github.com/ggml-org/llama.cpp/releases/tag/b13578), with DFlash copy-path changes for validation.
- [llamAmpere v0.9.2](https://github.com/JakeATX/llamAmpere/releases/tag/v0.9.2), with Ampere and additional model support, pending compatibility verification.
- [oMLX v0.8.8](https://github.com/jundot/omlx/releases/tag/v0.8.8), with Glimmer and Mistral runtime changes.
- [Strata Metal 0.3.11](https://github.com/RiccardoTOTI/strata-metal/releases/tag/v0.3.11-metal.1) and [tqllm 3.6.0](https://github.com/turbo-tan/tqllm/releases/tag/v3.6.0) are recorded in the source inventory for compatible retained checkpoint qualification.

The current continuation completed earlier pinned trials. New releases remain prospective candidates until exact pinned benchmarks and independent native acceptance are measured. The Mac retention policy restricts future downloads to Qwen4 and Muse Glimmer 1.5 families. The existing Windows model inventory remains eligible. Recent X searches yielded no distinct corroborated candidate beyond the verified source inventory.
