# User-directed model exclusions

The model registry records candidates explicitly excluded from the inference benchmark fleet. A listed repository is excluded at every revision, along with explicitly identified mirror artifacts. The scheduled benchmark watch checks the registry before candidate admission, acquisition, template loading, conversion, or inference. Ordinary version metadata and previously published evidence can remain in the source inventory.

| Excluded repository | Scope | Evidence |
| --- | --- | --- |
| `AmbreAi/Qwen4-35B-A3B-Uncensored-GGUF` | All revisions and explicitly identified artifact copies | User-directed exclusion after a public report alleging a potentially malicious embedded chat template. The allegation remains independently unverified by this project. [Original post](https://x.com/MagNornsX/status/2133771310711066881) |

Use `python3 benchmarks/source-watch/check-model-blacklist.py OWNER/REPOSITORY` before staging a Hugging Face model. Exit code 2 indicates exclusion. An unlisted repository still requires the project's usual artifact and runtime verification. The rest of the tested Qwen4 family is unaffected by this exact-repository exclusion.
