#!/bin/bash
set -eu
: "${HERMES_BENCH_INTERPRETER:?Set to the existing verified isolated Hermes interpreter}"
: "${HERMES_BENCH_SOURCE:?Set to the verified 1.0.7 source directory}"
: "${HERMES_BENCH_OVERLAY:?Set to the isolated lock-pinned filelock 4.3.2 wheel extraction directory}"
export PYTHONPATH="$HERMES_BENCH_SOURCE:$HERMES_BENCH_OVERLAY"
if [[ "${1:-}" == "-m" ]]; then
  exec "$HERMES_BENCH_INTERPRETER" "$@"
fi
exec "$HERMES_BENCH_INTERPRETER" -m hermes_cli.main "$@"
