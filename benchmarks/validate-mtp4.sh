#!/bin/bash
# Reproduce the historical four-draft Qwen4 cold-prefix and Hermes validation.
set -euo pipefail
umask 077

if [[ $# == 1 && ( "$1" == --help || "$1" == -h ) ]]; then
    printf 'Usage: bash %s FRESH_RESULT_DIRECTORY\n' "${0##*/}"
    exit 0
fi
[[ $# == 1 && ! -e "$1" ]] || { printf 'Pass one fresh result directory.\n' >&2; exit 2; }

scripts=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../scripts" && pwd)
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
python="$root/venv/bin/python"
[[ -x "$python" ]] || { printf 'Install the pinned runtime first.\n' >&2; exit 2; }
stage=$(mktemp -d "${TMPDIR:-/tmp}/mtp4-benchmark.XXXXXX")
trap 'rm -rf -- "$stage"' EXIT
cp "$scripts/mac-ai-bench.py" "$stage/"
"$python" - "$scripts/mac-local-ai.sh" "$stage/mac-local-ai.sh" <<'PY'
from pathlib import Path
import sys

source, destination = map(Path, sys.argv[1:])
base = source.read_text()
flag = '--spec-draft-n-max 2'
if base.count(flag) != 1:
    raise SystemExit('Expected a single pinned two-token draft setting.')
destination.write_text(base.replace(flag, '--spec-draft-n-max 4'))
PY
bash -n "$stage/mac-local-ai.sh"
MAC_AI_ROOT="$root" MAC_AI_MOE_VARIANTS=qwen4-mtp-on MAC_AI_BENCH_REPEATS=2 \
    PYTHONDONTWRITEBYTECODE=1 bash "$stage/mac-local-ai.sh" test-moe "$1"
