#!/bin/bash
# Allocate a layer-sharded Qwen4 context on two connected Macs and check exact retrieval.
set -euo pipefail
umask 077

usage() {
    printf '%s\n' 'Usage: test-qwen4-rdma-context.sh SSH_DESTINATION WORKER_RDMA_IPV4 RESULT_DIRECTORY' \
        'WORKER_RDMA_IPV4 is the worker’s dedicated private Thunderbolt address.' \
        'Use a trusted SSH alias or user@host. The optional MAC_AI_SSH_KEY selects an existing identity.'
}
case "${1:-}" in -h|--help) usage; exit 0 ;; esac
[[ $# == 3 ]] || { usage >&2; exit 2; }
peer=$1
[[ "$peer" =~ ^([A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9_][A-Za-z0-9_.-]*$ ]] || { usage >&2; exit 2; }
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
[[ "$root" =~ ^/[-A-Za-z0-9_./]+$ && -O "$root" && ! -L "$root" && -x "$root/venv/bin/python" ]] || {
    echo 'Run the setup script and use an owned MAC_AI_ROOT without spaces on both Macs.' >&2; exit 1;
}
rpc_address=$2
"$root/venv/bin/python" - "$rpc_address" <<'PY'
import ipaddress
import sys

try:
    address = ipaddress.IPv4Address(sys.argv[1])
except ValueError:
    raise SystemExit('Supply a valid IPv4 address for the worker’s dedicated Thunderbolt port.')
if not address.is_private or address.is_loopback or address.is_multicast or address.is_unspecified or address.is_reserved:
    raise SystemExit('Supply the private IPv4 address on the worker’s dedicated Thunderbolt port.')
PY
mkdir -p "$3"
results=$(cd -- "$3" && pwd)
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
bin="$root/llama-b13104"
model="$root/models/qwen4-unsloth-3260a77/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
[[ -x "$bin/llama-server" && -s "$model" && -s "${model/00001-of/00002-of}" && -x "$root/mac-ai-splash.sh" ]] || {
    echo 'The pinned llama.cpp, Qwen4 GGUF and Splash launchers must already be installed.' >&2; exit 1;
}
ssh_options=(-4 -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=8 -o IPQoS=none
             -o ControlMaster=no -o ControlPath=none -o ServerAliveInterval=15 -o ServerAliveCountMax=3)
if [[ -n "${MAC_AI_SSH_KEY:-}" ]]; then ssh_options+=(-i "$MAC_AI_SSH_KEY" -o IdentitiesOnly=yes); fi
if [[ -n "${MAC_AI_SSH_HOST_KEY_ALIAS:-}" ]]; then ssh_options+=(-o "HostKeyAlias=$MAC_AI_SSH_HOST_KEY_ALIAS"); fi
worker_pid='' primary_pid='' previous_primary='' previous_worker=''

cleanup() {
    local status=$?
    trap - EXIT INT TERM
    set +e
    if [[ -n "$primary_pid" ]]; then kill "$primary_pid" 2>/dev/null; wait "$primary_pid" 2>/dev/null; fi
    if [[ -n "$worker_pid" ]]; then kill "$worker_pid" 2>/dev/null; wait "$worker_pid" 2>/dev/null; fi
    if [[ "$previous_primary" == suspended ]]; then "$root/mac-ai-splash.sh" start || status=1; fi
    if [[ "$previous_worker" == suspended ]]; then
        /usr/bin/ssh "${ssh_options[@]}" -n "$peer" "$root/mac-ai-splash.sh start" || status=1
    fi
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

if /usr/sbin/lsof -nP -iTCP:18083 -sTCP:LISTEN >/dev/null; then
    echo 'The local benchmark port is already in use.' >&2; exit 1
fi
/usr/bin/ssh "${ssh_options[@]}" -n "$peer" \
    'if /usr/sbin/lsof -nP -iTCP:50552 -sTCP:LISTEN >/dev/null; then echo "The RPC benchmark port is already in use." >&2; exit 1; fi'
previous_worker=$(/usr/bin/ssh "${ssh_options[@]}" -n "$peer" "$root/mac-ai-splash.sh suspend")
previous_primary=$("$root/mac-ai-splash.sh" suspend)
/usr/bin/ssh "${ssh_options[@]}" -n -tt "$peer" \
    "exec /usr/bin/perl -e 'alarm shift; exec @ARGV' 1800 /usr/bin/env -u GGML_RPC_NO_RDMA GGML_RPC_DEBUG=1 '$bin/ggml-rpc-server' -d MTL0 -H '$rpc_address' -p 50552" \
    > "$results/worker.log" 2>&1 &
worker_pid=$!
for ((attempt=0; attempt<60; attempt++)); do
    kill -0 "$worker_pid" 2>/dev/null || exit 1
    if /usr/bin/grep -Eiq 'starting rpc server|listening' "$results/worker.log"; then break; fi
    sleep 0.25
done
(( attempt < 60 )) || { echo 'RPC worker readiness timed out.' >&2; exit 1; }

/usr/bin/env -u GGML_RPC_NO_RDMA GGML_RPC_DEBUG=1 "$bin/llama-server" --model "$model" --alias mac-ai-qwen4 \
    --host 127.0.0.1 --port 18083 --rpc "$rpc_address:50552" \
    --split-mode layer --tensor-split 1,1 --load-mode none --n-gpu-layers all \
    --ctx-size 131072 --parallel 1 --batch-size 512 --ubatch-size 512 \
    --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on --jinja --no-webui --metrics \
    --spec-type draft-mtp --spec-draft-n-max 4 --reasoning off --verbose > "$results/primary.log" 2>&1 &
primary_pid=$!
for ((attempt=0; attempt<180; attempt++)); do
    kill -0 "$primary_pid" 2>/dev/null || exit 1
    if /usr/bin/curl --noproxy '*' -fsS --max-time 1 http://127.0.0.1:18083/health >/dev/null 2>&1; then break; fi
    sleep 1
done
(( attempt < 180 )) || { echo 'Qwen4 RPC readiness timed out.' >&2; exit 1; }
for side in worker primary; do
    if ! /usr/bin/grep -Eim 1 'transport: *RDMA' "$results/$side.log" ||
        /usr/bin/grep -Eiq 'transport: *TCP' "$results/$side.log"; then
        echo "Could not confirm RDMA-only transport on $side." >&2; exit 1
    fi
done
/usr/bin/grep -E '(MTL0|RPC0).*KV buffer' "$results/primary.log" || true
"$root/venv/bin/python" -u "$source_dir/llama-context-bench.py" "$results/requests.json" \
    --label qwen4-rdma-mtp4-128k --port 18083 --timeout 600 --levels 640 61800 124500
