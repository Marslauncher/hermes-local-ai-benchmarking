# Source version watch

Refresh the version table before selecting a model or runtime for a scheduled benchmark. The job discovers public GitHub and Hugging Face URLs in the repository's methodology, scripts, catalog and result files. Add known upstream sources that only appear in chat or handoff notes to [extra-sources.json](extra-sources.json). The inventory keeps every original URL, its referencing files and any pinned revisions. Repeated and renamed repository links share one table row.

```bash
python3 benchmarks/source-watch/check-sources.py --gh /path/to/gh
```

The check writes [the machine-readable report](../../docs/assets/source-watch.json). It includes the last attempt time, previous verified check, previous and current versions, status and up to 64 recent observations per source. The [sortable table](https://marslauncher.github.io/hermes-local-ai-benchmarking/source-watch/) highlights any verified change in green. If a subsequent check is incomplete, the previous green state stays visible until the next successful check.

GitHub entries track the newest published release, its prerelease status, the latest stable release, the highest Git tag and the default branch commit. The same check looks up specifically referenced pull requests and branches. Hugging Face entries track the default commit and any named revisions referenced directly. A checkpoint can have several quant files or draft heads at the same revision. Review the manifest for the exact filenames, checksums and requirements before starting an experiment. [GitHub release metadata](https://docs.github.com/en/rest/releases/releases) · [GitHub API references](https://docs.github.com/en/rest/git/refs) · [Hugging Face API](https://huggingface.co/docs/hub/api)

Use `--strict` where the caller needs a nonzero exit code for an incomplete source check. The normal mode writes every outcome and lets the orchestrator proceed with sources it could verify. An unavailable source remains visible, with its last verified revision when available. A baseline scan fills the version columns. A later check identifies differences. Sources that require a sign-in or return rate limits remain visible as incomplete.

The program uses `GH_TOKEN`, `GITHUB_TOKEN`, or the locally signed-in GitHub CLI for authenticated public GitHub REST API reads. A CLI in a private bin directory can be supplied with `--gh /path/to/gh`. It checks repository visibility before resolving commits, branches, tags and pull requests, peels annotated tags to their commits, and does not use Git transport. No token is written to the report. If authentication is unavailable, the affected GitHub entries retain their last verified state and the report records the failure. To discover references while offline, pass `--inventory-only`.

A cloud-backed checkout may be slow to hydrate. If a scan stalls on file reads, fetch the immutable public `main` commit from the authenticated GitHub API, extract its archive in a local temporary directory, and run that snapshot’s watcher against a copy of the last published report using `--output /path/to/report.json`. Verify the new report before atomically copying it into the canonical checkout. This preserves full discovery and all earlier references, aliases, pins and version history without fetching old private working files.

Use the most recent compatible release and checkpoint for each new test. Preserve the immutable revisions and tool versions in the benchmark receipt. A same-host historical control can still use its original revision when that is required for a measured comparison.

```bash
python3 -m unittest discover -s benchmarks/source-watch -p 'test_*.py'
```

## Candidate exclusions

Check [the exclusion registry](model-blacklist.json) before acquiring or running any model. Use `python3 benchmarks/source-watch/check-model-blacklist.py OWNER/REPOSITORY`; a blocked ID returns exit code 2. See [the user-directed exclusions](../../docs/model-exclusions.md).
