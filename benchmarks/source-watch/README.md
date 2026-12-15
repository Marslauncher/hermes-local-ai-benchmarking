# Source version watch

Refresh the version table before selecting a model or runtime for a scheduled benchmark. The job discovers public GitHub and Hugging Face URLs in the repository's methodology, scripts, catalog and result files. Add known upstream sources that only appear in chat or handoff notes to [extra-sources.json](extra-sources.json). The inventory keeps every original URL, its referencing files and any pinned revisions. Repeated and renamed repository links share one table row.

```bash
python3 benchmarks/source-watch/check-sources.py
```

The check writes [the machine-readable report](../../docs/assets/source-watch.json). It includes the last attempt time, previous verified check, previous and current versions, status and up to 64 recent observations per source. The [sortable table](https://marslauncher.github.io/mac-hermes-local-ai/source-watch/) highlights any verified change in green. If a subsequent check is incomplete, the previous green state stays visible until the next successful check.

GitHub entries track the newest published release, its prerelease status, the latest stable release, the highest Git tag and the default branch commit. The same check looks up specifically referenced pull requests and branches. Hugging Face entries track the default commit and any named revisions referenced directly. A checkpoint can have several quant files or draft heads at the same revision. Review the manifest for the exact filenames, checksums and requirements before starting an experiment. [GitHub release metadata](https://docs.github.com/en/rest/releases/releases) · [Git remote references](https://git-scm.com/docs/git-ls-remote) · [Hugging Face API](https://huggingface.co/docs/hub/api)

Use `--strict` where the caller needs a nonzero exit code for an incomplete source check. The normal mode writes every outcome and lets the orchestrator proceed with sources it could verify. An unavailable source remains visible, with its last verified revision when available. A baseline scan fills the version columns. A later check identifies differences. Sources that require a sign-in or return rate limits remain visible as incomplete.

For larger inventories, the program uses `GH_TOKEN`, `GITHUB_TOKEN`, or the locally signed-in GitHub CLI for authenticated metadata reads. A CLI in a private bin directory can be supplied with `--gh /path/to/gh`. No token is written to the report. To discover references while offline, pass `--inventory-only`.

Use the most recent compatible release and checkpoint for each new test. Preserve the immutable revisions and tool versions in the benchmark receipt. A same-host historical control can still use its original revision when that is required for a measured comparison.

```bash
python3 -m unittest discover -s benchmarks/source-watch -p 'test_*.py'
```
