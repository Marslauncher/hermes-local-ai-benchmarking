#!/bin/bash
# Standalone and two-Mac coding inference on Apple Silicon.
set -euo pipefail
umask 077
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.local/bin:$PATH"

root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
python="$root/venv/bin/python"
hostfile="$root/jaccl.json"
link_prefix=${MAC_AI_LINK_PREFIX:-10.42.0}
solo_port=${MAC_AI_SOLO_PORT:-8080}
pair_port=${MAC_AI_PAIR_PORT:-8081}
moe_port=${MAC_AI_MOE_PORT:-8082}
qwen4_port=${MAC_AI_QWEN4_PORT:-8083}
splash_port=${MAC_AI_SPLASH_PORT:-8084}
worker_ssh=${MAC_AI_WORKER_SSH:-}
ssh_key=${MAC_AI_SSH_KEY:-}
ssh_destination='^([A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9_][A-Za-z0-9_.-]*$'
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
context_length=65536
max_model_output=8192
solo_dir="$root/models/nanbeige-8fc9935"
pair_dir="$root/models/ornith-06a57ab"
moe_dir="$root/models/ornith35-19504d9"
qwen4_dir="$root/models/qwen4-unsloth-3260a77"
qwen4_file="$qwen4_dir/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
llama_build=b13104
llama_server="$root/llama-$llama_build/llama-server"
llama_sha256=559333ba5472d4fad64994eb354db987545db9347bb1cf30948b400c6effd009
mlx_version=0.32.4
mlx_lm_version=0.32.2
nanbeige_revision=8fc9935b9d1960b625145d6477ed816424bceb2f
ornith_revision=06a57aba4fbae218efc9716bcdf7d6b3035331c8
moe_revision=19504d912fa8fc7622bf6b1de3db5d5d890b1f02
qwen4_revision=3260a77d6f04ad2a5b227b1915b6a1d148140fad

error() { printf 'Error: %s\n' "$*" >&2; exit 1; }

usage() {
    cat <<'USAGE'
Usage: bash mac-local-ai.sh <command>

  install                            Install Python and pinned MLX dependencies
  install-agent                      Install OpenCode 2 via Homebrew
  fetch solo|pair|both|moe|qwen4     Download the selected pinned checkpoints
  install-llama [ARCHIVE]            Install the pinned Apple Silicon llama.cpp server
  doctor                             Show Mac, Metal, runtime and RDMA information
  pair-config PRIMARY_SSH WORKER_SSH  Configure JACCL from the primary Mac with explicit SSH destinations
  pair-check                         Verify a two-rank JACCL collective from Mac A
  worker-install [--with-solo|--with-moe|--runtime-only]
                                     Install the worker bundle and select checkpoints
  worker-config                      Configure JACCL using the existing worker SSH connection
  test-pair [RESULT_DIR]             Test RDMA, pipeline and tensor inference, and Hermes
  test-solo [RESULT_DIR]             Measure standalone inference and Hermes on this Mac
  test-moe [RESULT_DIR]              Compare standalone MoEs and Qwen4 MTP on/off
  benchmark MODE [REPORT]           Measure the running server with cold prompt prefixes
  serve solo                         Start Nanbeige on this Mac, port 8080
  serve pair [pipeline|tensor]       Start Ornith on both Macs from Mac A, port 8081
  serve moe                          Start Ornith 35B on this Mac, port 8082
  serve qwen4 [mtp-off|mtp-on]        Start Qwen4 on this Mac, port 8083
  serve splash                       Start Splash with Qwen4 and DFlash 2, port 8084
  smoke MODE                         Check chat and a complete tool-call round trip
  hermes-setup MODE [PROFILE]         Configure a Hermes profile on the harness host
  hermes-primary MODE [OPTIONS]       Launch Hermes here, with an SSH tunnel if needed
  hermes-smoke MODE [OPTIONS]         Verify Hermes tool calls and native delegation
  agent-config solo|pair             Print OpenCode 2 project JSON with this default

MODE is solo, pair, moe, qwen4 or splash. Hermes options: --profile PROFILE, --via USER@INFERENCE_MAC.
Set MAC_AI_WORKER_SSH to a verified SSH alias or user@host for worker commands.
Set MAC_AI_SSH_KEY to use a specific identity, or configure SSH normally.
After --, hermes-primary accepts a Hermes command such as gateway run.
The accompanying setup guide covers Recovery, SSH and the direct Thunderbolt link.
USAGE
}

mac_only() {
    [[ "$(uname -s)" == Darwin && "$(uname -m)" == arm64 ]] ||
        error "Run from a native Apple Silicon macOS Terminal."
}

need_runtime() {
    [[ -x "$python" ]] || error "Run install first on this Mac."
}

need_brew() {
    command -v brew >/dev/null ||
        error "Install native Homebrew from https://brew.sh/ and run this command again."
}

need_hermes() {
    command -v hermes >/dev/null || error "Install Hermes Agent on the selected harness host."
}

install_runtime() {
    mac_only
    need_brew
    [[ -x /opt/homebrew/bin/python3.12 ]] || brew install python@3.12
    mkdir -p "$root"
    [[ -O "$root" && ! -L "$root" ]] || error "$root must be an owned, non-symlink directory."
    [[ -x "$python" ]] || /opt/homebrew/bin/python3.12 -m venv "$root/venv"
    "$python" -m pip install "mlx==$mlx_version" "mlx-lm==$mlx_lm_version"
    "$python" -m pip check
    "$python" -c 'import mlx.core as mx; print(mx.array([1, 2]).sum().item(), mx.default_device())'
    printf 'Runtime installed in %s\n' "$root"
}

install_llama() (
    mac_only
    [[ ! -x "$llama_server" ]] || exit 0
    mkdir -p "$root"
    [[ -O "$root" && ! -L "$root" ]] || error "$root must be an owned, non-symlink directory."
    local archive=${1:-} staging
    staging=$(mktemp -d "$root/.llama-install.XXXXXX")
    trap 'rm -rf -- "$staging"' EXIT
    if [[ -z "$archive" ]]; then
        archive="$staging/llama.tar.gz"
        /usr/bin/curl -fLsS --retry 2 -o "$archive" \
            "https://github.com/ggml-org/llama.cpp/releases/download/$llama_build/llama-$llama_build-bin-macos-arm64.tar.gz"
    fi
    [[ "$(/usr/bin/shasum -a 256 < "$archive" | awk '{print $1}')" == "$llama_sha256" ]] ||
        error "The llama.cpp archive failed its pinned SHA-256 check."
    /usr/bin/tar -xzf "$archive" -C "$staging"
    "$staging/llama-$llama_build/llama-server" --version
    "$python" -c 'import os,sys; os.rename(*sys.argv[1:])' \
        "$staging/llama-$llama_build" "$root/llama-$llama_build" || [[ -x "$llama_server" ]]
)

set_mode() {
    context_length=65536
    compression_cap=32768
    case "$1" in
        solo) model_path="$solo_dir/6bit"; port="$solo_port"; model_id=mac-ai-nanbeige ;;
        pair) model_path="$pair_dir"; port="$pair_port"; model_id=mac-ai-ornith ;;
        moe) model_path="$moe_dir"; port="$moe_port"; model_id=mac-ai-ornith35 ;;
        qwen4) model_path="$qwen4_dir"; port="$qwen4_port"; model_id=mac-ai-qwen4 ;;
        splash)
            model_path="$qwen4_dir"; port="$splash_port"; model_id=mac-ai-qwen4
            if [[ -f "$root/splash-state/context-settings" ]]; then
                local settings kv disk_quota
                settings=$("$root/mac-ai-splash.sh" context-settings)
                read -r context_length kv disk_quota compression_cap <<< "$settings"
            fi
            ;;
        *) error "Expected solo, pair, moe, qwen4 or splash." ;;
    esac
    [[ "$port" =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) ||
        error "Invalid HTTP port: $port"
}

fetch_model() {
    set_mode "$1"
    mkdir -p "$root/models"
    "$python" - "$1" "$solo_dir" "$pair_dir" "$moe_dir" "$qwen4_dir" \
        "$nanbeige_revision" "$ornith_revision" "$moe_revision" "$qwen4_revision" <<'PY'
import fnmatch
import shutil
import sys
from pathlib import Path
from huggingface_hub import HfApi, snapshot_download

mode, solo_dir, pair_dir, moe_dir, qwen4_dir, solo_rev, pair_rev, moe_rev, qwen4_rev = sys.argv[1:]
repo, revision, directory, prefix = {
    "solo": ("DJLougen/Nanbeige4.3-33B-MLX", solo_rev, solo_dir, "6bit/"),
    "pair": ("ornith-ai/Ornith-1.5-122B-MLX-4bit", pair_rev, pair_dir, ""),
    "moe": ("ornith-ai/Ornith-1.5-35B-A3B-MLX-4bit", moe_rev, moe_dir, ""),
    "qwen4": ("unsloth/Qwen4-35B-A3B-GGUF", qwen4_rev, qwen4_dir, "UD-Q4_K_XL/"),
}[mode]
destination = Path(directory)
suffixes = ("*.gguf",) if mode == "qwen4" else (
    "*.json", "*.jinja", "merges.txt", "tokenizer.model", "*.safetensors"
)
patterns = [prefix + name for name in suffixes]

info = HfApi().model_info(repo, revision=revision, files_metadata=True)
selected = {}
for item in info.siblings:
    name = item.rfilename
    if "/" in name.removeprefix(prefix) or not any(fnmatch.fnmatch(name, pat) for pat in patterns):
        continue
    if item.size is None:
        raise SystemExit(f"No size returned by Hugging Face for {name}.")
    selected[name] = item.size
if not any(name.endswith((".safetensors", ".gguf")) for name in selected):
    raise SystemExit("The pinned revision returned no weights.")

def valid_file(name, size):
    path = destination / name
    return path.is_file() and path.stat().st_size == size

remaining = sum(size for name, size in selected.items() if not valid_file(name, size))
reserve = 5 * 1024**3
free = shutil.disk_usage(destination.parent).free
if remaining and free < remaining + reserve:
    raise SystemExit(
        f"Need {remaining / 1e9:.1f} GB to finish the download plus "
        f"{reserve / 1e9:.1f} GB of working space. Free space is {free / 1e9:.1f} GB."
    )
if remaining:
    snapshot_download(
        repo_id=repo, revision=revision, local_dir=destination,
        allow_patterns=list(selected), max_workers=4,
    )
for name, size in selected.items():
    if not valid_file(name, size):
        raise SystemExit(f"Missing or incomplete download: {name}. Run fetch again.")
(destination / ".checkpoint-revision").write_text(info.sha + "\n", encoding="utf-8")
print(f"Ready: {destination / prefix} ({sum(selected.values()) / 1e9:.1f} GB)")
PY
}

require_model() {
    local marker="$model_path/.checkpoint-revision" required="$model_path/config.json"
    [[ "$1" == solo ]] && marker="$solo_dir/.checkpoint-revision"
    [[ "$1" == qwen4 ]] && required="$qwen4_file"
    [[ -s "$marker" && -s "$required" ]] ||
        error "Run fetch $1 on this Mac first."
}

doctor() {
    mac_only
    /usr/bin/sw_vers
    /usr/sbin/sysctl -n machdep.cpu.brand_string hw.memsize 2>/dev/null || true
    if [[ -x "$python" ]]; then
        "$python" -c 'import importlib.metadata as m; import mlx.core as mx; print("MLX", mx.__version__, "MLX-LM", m.version("mlx-lm")); print(mx.device_info())'
    fi
    if command -v ibv_devices >/dev/null; then
        ibv_devices
        ibv_devinfo
    else
        printf 'No ibverbs utilities in PATH. Check macOS and the Recovery RDMA setting.\n'
    fi
}

set_ssh_command() {
    ssh_command=(/usr/bin/ssh -4 -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=8)
    if [[ -n "$ssh_key" ]]; then
        [[ -r "$ssh_key" ]] || error "Cannot read MAC_AI_SSH_KEY: $ssh_key"
        ssh_command+=(-i "$ssh_key" -o IdentitiesOnly=yes)
    fi
}

ssh_batch() {
    local -a ssh_command
    set_ssh_command
    "${ssh_command[@]}" "$@"
}

prepare_cluster_ssh() {
    [[ -z "$ssh_key" || -r "$ssh_key" ]] || error "Cannot read MAC_AI_SSH_KEY: $ssh_key"
    export MAC_AI_SSH_KEY="$ssh_key"
    mkdir -p "$root/ssh-bin"
    local temporary
    temporary=$(mktemp "$root/ssh-bin/ssh.XXXXXX")
    cat > "$temporary" <<'SH'
#!/bin/sh
if [ -n "${MAC_AI_SSH_KEY:-}" ]; then
    set -- -i "$MAC_AI_SSH_KEY" -o IdentitiesOnly=yes "$@"
fi
exec /usr/bin/ssh -4 -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=8 "$@"
SH
    chmod 700 "$temporary"
    mv -f "$temporary" "$root/ssh-bin/ssh"
}

check_worker() {
    local local_name remote_name
    mac_only
    [[ "$worker_ssh" =~ $ssh_destination ]] ||
        error "Set MAC_AI_WORKER_SSH to a verified SSH alias or user@host."
    local_name=$(/usr/sbin/scutil --get LocalHostName | tr '[:upper:]' '[:lower:]')
    remote_name=$(ssh_batch "$worker_ssh" /usr/sbin/scutil --get LocalHostName | tr '[:upper:]' '[:lower:]') ||
        error "Key-based SSH to $worker_ssh with a verified host key is required."
    [[ -n "$local_name" && -n "$remote_name" && "$local_name" != "$remote_name" ]] ||
        error "The primary and worker Macs need distinct LocalHostName values."
}

worker_install() {
    local checkpoint_mode="$1"
    local file
    local -a bundle=(mac-local-ai.sh mac-ai-splash.sh mac-ai-bench.py mac-ai-verify.py)
    check_worker
    for file in "${bundle[@]}"; do
        [[ -f "$script_dir/$file" && ! -L "$script_dir/$file" ]] || error "Missing bundle file: $file."
    done
    # Install by rename so a running shell can finish reading the previous version.
    COPYFILE_DISABLE=1 /usr/bin/tar -C "$script_dir" -cf - "${bundle[@]}" |
        ssh_batch "$worker_ssh" "/bin/bash -c 'set -euo pipefail; umask 077; mkdir -p \"$root\";
            test -O \"$root\" && test ! -L \"$root\";
            staging=\$(mktemp -d \"$root/.worker-stage.XXXXXX\");
            trap \"rm -rf -- \$staging\" EXIT;
            tar -xf - -C \"\$staging\";
            for file in ${bundle[*]}; do
                test -f \"\$staging/\$file\" && test ! -L \"\$staging/\$file\" || exit 1;
                test ! -L \"$root/\$file\" && { test ! -e \"$root/\$file\" || test -f \"$root/\$file\"; } || exit 1;
            done;
            /bin/bash -n \"\$staging/mac-local-ai.sh\" ;
            /bin/bash -n \"\$staging/mac-ai-splash.sh\" ;
            for file in ${bundle[*]}; do chmod 700 \"\$staging/\$file\"; mv -f \"\$staging/\$file\" \"$root/\$file\"; done'"
    ssh_batch "$worker_ssh" "MAC_AI_ROOT='$root' /bin/bash '$root/mac-local-ai.sh' install"
    if [[ "$checkpoint_mode" != --runtime-only && "$checkpoint_mode" != --with-moe ]]; then
        install_worker_checkpoint pair "$pair_dir" "$ornith_revision"
    fi
    if [[ "$checkpoint_mode" == --with-solo ]]; then
        install_worker_checkpoint solo "$solo_dir" "$nanbeige_revision"
    fi
    if [[ "$checkpoint_mode" == --with-moe ]]; then
        ssh_batch "$worker_ssh" "MAC_AI_ROOT='$root' /bin/bash '$root/mac-local-ai.sh' install-llama"
        install_worker_checkpoint moe "$moe_dir" "$moe_revision"
        install_worker_checkpoint qwen4 "$qwen4_dir" "$qwen4_revision"
    fi
    printf 'Installed the worker bundle in %s.\n' "$root"
}

install_worker_checkpoint() {
    local mode="$1" model_dir="$2" revision="$3"
    local marker="$model_dir/.checkpoint-revision"
    if [[ ! -s "$marker" || "$(cat "$marker")" != "$revision" ]]; then
        ssh_batch "$worker_ssh" "MAC_AI_ROOT='$root' /bin/bash '$root/mac-local-ai.sh' fetch $mode"
        return
    fi
    need_runtime
    prepare_cluster_ssh
    ssh_batch "$worker_ssh" "umask 077; mkdir -p '$model_dir' && test -O '$model_dir' && test ! -L '$model_dir'"
    "$python" -c '
import json, sys
from pathlib import Path
source = Path(sys.argv[1])
files = {}
for path in source.rglob("*"):
    relative = path.relative_to(source)
    if path.is_file() and not any(part.startswith(".") for part in relative.parts):
        files[str(relative)] = path.stat().st_size
print(json.dumps(files))
' "$model_dir" | ssh_batch "$worker_ssh" "'$python' -c '
import json, shutil, sys
from pathlib import Path
target = Path(sys.argv[1])
spec = json.load(sys.stdin)
largest = max(spec.values())
expected = sum(size for name, size in spec.items()
               if not (target / name).is_file() or (target / name).stat().st_size != size)
free = shutil.disk_usage(target).free
if expected and free < expected + largest:
    raise SystemExit(f\"The worker needs {(expected + largest) / 1e9:.1f} GB free for the remaining files and staging; {free / 1e9:.1f} GB is available.\")
' '$model_dir'"
    printf 'Synchronizing the verified %s checkpoint to the worker.\n' "$mode"
    /usr/bin/rsync -a --partial --progress --stats --exclude=/.cache --exclude=/.checkpoint-revision \
        -e "$root/ssh-bin/ssh" "$model_dir/" "$worker_ssh:$model_dir/"
    ssh_batch "$worker_ssh" "umask 077; printf '%s\\n' '$revision' > '$marker.new' &&
        mv -f '$marker.new' '$marker'"
}

active_rdma() {
    awk '/hca_id:/ {device=$2} /state:.*PORT_ACTIVE/ && device ~ /^rdma_en[0-9]+$/ {print device}'
}

worker_config() {
    local primary_status worker_status primary_dev peer_dev primary_ip peer_ip coordinator_ip
    local primary_if peer_if missing=0
    check_worker
    need_runtime
    primary_status=$(/usr/bin/rdma_ctl status)
    worker_status=$(ssh_batch "$worker_ssh" /usr/bin/rdma_ctl status)
    printf 'RDMA status: primary %s, worker %s\n' "$primary_status" "$worker_status"
    [[ "$primary_status" == enabled && "$worker_status" == enabled ]] ||
        error "Enable RDMA over Thunderbolt on both Macs and restart before configuring JACCL."
    primary_dev=$(/usr/bin/ibv_devinfo | active_rdma)
    peer_dev=$(ssh_batch "$worker_ssh" /usr/bin/ibv_devinfo | active_rdma)
    [[ "$primary_dev" =~ ^rdma_en[0-9]+$ && "$peer_dev" =~ ^rdma_en[0-9]+$ ]] ||
        error "Expected exactly one active RDMA port on each Mac. Check the direct cable."
    "$python" -c 'import ipaddress,sys; ipaddress.IPv4Network(sys.argv[1] + ".0/30")' "$link_prefix"
    primary_ip="$link_prefix.1"
    peer_ip="$link_prefix.2"
    primary_if=${primary_dev#rdma_}
    peer_if=${peer_dev#rdma_}

    # The direct SSH source is already reachable from the worker. Keep it for
    # the control connection while the cable's aliases identify the RDMA ports.
    coordinator_ip=$(ssh_batch "$worker_ssh" 'printf "%s\n" "${SSH_CONNECTION%% *}"')
    "$python" -c 'import ipaddress,sys; ipaddress.IPv4Address(sys.argv[1])' "$coordinator_ip"
    /sbin/ifconfig -a | awk -v ip="$coordinator_ip" '$1=="inet" && $2==ip {f=1} END {exit !f}' ||
        error "The worker does not see an address on this Mac. Use a direct IPv4 SSH connection."

    if ! /sbin/ifconfig "$primary_if" inet | awk -v ip="$primary_ip" '$1=="inet" && $2==ip {f=1} END {exit !f}' &&
       ! /usr/bin/sudo -n /sbin/ifconfig "$primary_if" inet "$primary_ip" netmask 255.255.255.252 alias; then
        printf 'On the primary Mac run: sudo /sbin/ifconfig %s inet %s netmask 255.255.255.252 alias\n' "$primary_if" "$primary_ip" >&2
        missing=1
    fi
    if ! ssh_batch "$worker_ssh" /sbin/ifconfig "$peer_if" inet |
        awk -v ip="$peer_ip" '$1=="inet" && $2==ip {f=1} END {exit !f}' &&
       ! ssh_batch "$worker_ssh" /usr/bin/sudo -n /sbin/ifconfig "$peer_if" inet "$peer_ip" netmask 255.255.255.252 alias; then
        printf 'On the worker Mac run: sudo /sbin/ifconfig %s inet %s netmask 255.255.255.252 alias\n' "$peer_if" "$peer_ip" >&2
        missing=1
    fi
    [[ "$missing" == 0 ]] || error "Rerun worker-config after adding the missing aliases."
    write_hostfile "$worker_ssh" "$coordinator_ip" "$peer_ip" "$primary_if" "$peer_if"
}

pair_config() {
    mac_only
    local primary="$1" worker_ssh="$2" detected
    [[ "$primary" =~ $ssh_destination && "$worker_ssh" =~ $ssh_destination && "$primary" != "$worker_ssh" ]] ||
        error "Supply distinct SSH destinations, such as user@localhost and user@mac-b.local."
    detected=$(ssh_batch "$primary" /usr/sbin/scutil --get LocalHostName) ||
        error "Set up key-based SSH to $primary first."
    [[ -n "$detected" && "$detected" == "$(/usr/sbin/scutil --get LocalHostName)" ]] ||
        error "Run on the primary Mac and put its SSH destination first."
    worker_config
}

write_hostfile() {
    "$python" - "$hostfile" "$@" <<'PY'
import ipaddress
import json
import sys
from pathlib import Path

path, peer, primary_ip, peer_ip, primary_if, peer_if = sys.argv[1:]
ipaddress.IPv4Address(primary_ip)
ipaddress.IPv4Address(peer_ip)
hostfile = Path(path)
topology = {
    "backend": "jaccl",
    "hosts": [
        {"ssh": "127.0.0.1", "ips": [primary_ip], "rdma": [None, "rdma_" + primary_if]},
        {"ssh": peer, "ips": [peer_ip], "rdma": ["rdma_" + peer_if, None]},
    ],
}
temporary = hostfile.with_suffix(".tmp")
temporary.write_text(json.dumps(topology, indent=2) + "\n", encoding="utf-8")
temporary.replace(hostfile)
print(f"Saved {hostfile}. Run pair-check next.")
PY
}

launch_pair() {
    [[ -s "$hostfile" ]] || error "Run worker-config on the primary Mac first."
    prepare_cluster_ssh
    PATH="$root/ssh-bin:$PATH" "$root/venv/bin/mlx.launch" --backend jaccl --hostfile "$hostfile" --cwd "$root" \
        --env HF_HUB_OFFLINE=1 --env TRANSFORMERS_OFFLINE=1 --env PYTHONUNBUFFERED=1 -- "$@"
}

pair_check() {
    local result
    result=$(launch_pair "$python" -c '
import mlx.core as mx
group = mx.distributed.init(backend="jaccl", strict=True)
if group.size() != 2:
    raise SystemExit("Expected two JACCL ranks.")
total = mx.distributed.all_sum(mx.array([group.rank() + 1] * 4096), group=group)
if not (total == 3).all().item():
    raise SystemExit("JACCL returned an incorrect collective result.")
print(f"JACCL_OK_RANK_{group.rank()}", flush=True)
' 2>&1) || { printf '%s\n' "$result" >&2; error "JACCL launch failed."; }
    printf '%s\n' "$result"
    [[ "$result" == *JACCL_OK_RANK_0* && "$result" == *JACCL_OK_RANK_1* ]] ||
        error "The collective must succeed on both ranks."
}

launch_pair_with_splash_paused() (
    local peer="$1" local_state=inactive remote_state=inactive
    shift
    local helper="$root/mac-ai-splash.sh"
    if [[ ! -x "$helper" ]]; then
        launch_pair "$@"
        return
    fi
    local lease="$root/.paired-inference"
    mkdir "$lease" || error "Another paired launch owns $lease."
    restore_splash() {
        if [[ "$remote_state" == suspended ]]; then
            ssh_batch "$peer" "$helper resume" || printf 'Resume Splash on %s with %s start.\n' "$peer" "$helper" >&2
        fi
        if [[ "$local_state" == suspended ]]; then
            "$helper" resume || printf 'Resume local Splash with %s start.\n' "$helper" >&2
        fi
        rmdir "$lease"
    }
    trap restore_splash EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    local_state=$("$helper" suspend) || error "Could not suspend local Splash."
    remote_state=$(ssh_batch "$peer" "if test -x '$helper'; then '$helper' suspend; else printf 'inactive\\n'; fi") ||
        error "Could not suspend Splash on $peer."
    printf 'Standalone Splash while paired inference runs: local %s, worker %s.\n' "$local_state" "$remote_state"
    launch_pair "$@"
)

serve() {
    local mode="$1" parallelism="$2" temperature=0.6
    local template='{}' kv_bits=8
    local server_code peer remote_revision
    local -a args
    set_mode "$mode"
    if [[ "$mode" == splash ]]; then
        [[ -x "$root/mac-ai-splash.sh" ]] || error "Install mac-ai-splash.sh on this Mac first."
        exec env MAC_AI_SPLASH_PORT="$port" "$root/mac-ai-splash.sh" serve
    fi
    require_model "$mode"
    if [[ "$mode" == qwen4 ]]; then
        [[ -x "$llama_server" ]] || error "Run install-llama first."
        args=(--model "$qwen4_file" --alias "$model_id" --host 127.0.0.1 --port "$port"
              --ctx-size "$context_length" --n-predict "$max_model_output" --parallel 1
              --n-gpu-layers all --flash-attn on --jinja --no-webui --metrics
              --cache-type-k q8_0 --cache-type-v q8_0 --reasoning-effort low)
        if [[ "$parallelism" == mtp-on ]]; then
            args+=(--spec-type draft-mtp --spec-draft-n-max 2)
        else
            args+=(--spec-type none)
        fi
        exec /usr/bin/caffeinate -i "$llama_server" "${args[@]}"
    fi
    if [[ "$mode" == solo ]]; then
        temperature=1.0
        kv_bits=4
        template='{"preserve_thinking":true,"tool_call_format":"xml"}'
    fi
    args=(--model "$model_path" --host 127.0.0.1 --port "$port"
          --allowed-origins "http://127.0.0.1:$port"
          --decode-concurrency 1 --prompt-concurrency 1 --prefill-step-size 512
          --prompt-cache-size 1 --prompt-cache-bytes 4294967296
          --kv-bits "$kv_bits" --quantized-kv-start 1024 --max-tokens "$max_model_output"
          --top-p 0.95)
    if [[ "$mode" == pair && "$parallelism" == pipeline ]]; then
        args+=(--pipeline)
    fi
    args+=(--temp "$temperature" --chat-template-args "$template")

    server_code='
import json
import os
import sys
from pathlib import Path

import mlx.core as mx
if os.environ.get("MLX_JACCL_COORDINATOR"):
    world = mx.distributed.init(backend="jaccl", strict=True)
    if world.size() != 2:
        raise SystemExit("Expected exactly two JACCL ranks.")
    print(f"Starting JACCL rank {world.rank()} of {world.size()}.", flush=True)

from mlx_lm import server
from mlx_lm.tokenizer_utils import load as load_tokenizer

model_id, context_length, max_output = sys.argv[1:4]
del sys.argv[1:4]
context_length = int(context_length)
max_output = int(max_output)
model = Path(sys.argv[sys.argv.index("--model") + 1])
tokenizer = load_tokenizer(model, {"trust_remote_code": False})
if not tokenizer.has_tool_calling:
    raise SystemExit(f"No tool parser was recognized for {model}.")
del tokenizer

# The API returns reasoning under "reasoning". Both templates read history
# from "reasoning_content". Preserve it when a client sends it back.
process_content = server.process_message_content
def normalize_content(messages, *args, **kwargs):
    for message in messages:
        if message.get("role") == "assistant" and isinstance(message.get("reasoning"), str):
            message.setdefault("reasoning_content", message["reasoning"])
    return process_content(messages, *args, **kwargs)

server.process_message_content = normalize_content

# Publish the served model and its working window for Hermes discovery,
# including when a delegated child resolves the endpoint on its own.
init_provider = server.ModelProvider.__init__
def init_provider_with_alias(self, cli_args):
    init_provider(self, cli_args)
    self._model_map[model_id] = cli_args.model

def describe_model(self):
    card = {
        "id": model_id, "object": "model", "owned_by": "local", "created": self.created,
        "context_length": context_length, "max_output_tokens": max_output,
    }
    if self.path.rstrip("/") == "/v1/models":
        payload = {"object": "list", "data": [card]}
        status = 200
    elif self.path.rsplit("/", 1)[-1] in (model_id, "default_model"):
        payload, status = card, 200
    else:
        payload, status = {"error": "Unknown model"}, 404
    self._set_completion_headers(status)
    self.end_headers()
    self.wfile.write(json.dumps(payload).encode())

validate_request = server.APIHandler.validate_model_parameters
def validate_with_output_cap(self):
    validate_request(self)
    self.max_tokens = min(self.max_tokens, max_output)

tokenize_request = server.ResponseGenerator._tokenize
def tokenize_with_context_limit(self, tokenizer, request, args):
    result = tokenize_request(self, tokenizer, request, args)
    prompt_length = len(result[0])
    if prompt_length + args.max_tokens > context_length:
        if prompt_length >= context_length:
            raise ValueError(f"Maximum context length is {context_length} tokens. Input has {prompt_length}.")
        args.max_tokens = context_length - prompt_length
    return result

server.ModelProvider.__init__ = init_provider_with_alias
server.APIHandler.handle_models_request = describe_model
server.APIHandler.validate_model_parameters = validate_with_output_cap
server.ResponseGenerator._tokenize = tokenize_with_context_limit
server.main()
'
    printf 'Starting %s on http://127.0.0.1:%s/v1\n' "$mode" "$port"
    if [[ "$mode" != pair ]]; then
        exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 /usr/bin/caffeinate -i \
            "$python" -c "$server_code" "$model_id" "$context_length" "$max_model_output" "${args[@]}"
    fi
    [[ -s "$hostfile" ]] || error "Run worker-config on the primary Mac first."
    peer=$("$python" -c 'import json,sys; print(json.load(open(sys.argv[1]))["hosts"][1]["ssh"])' "$hostfile")
    [[ "$peer" =~ $ssh_destination ]] || error "The JACCL hostfile has an invalid worker SSH destination."
    remote_revision=$(ssh_batch "$peer" "test -x '$python' && cat '$pair_dir/.checkpoint-revision'") ||
        error "Run install and fetch pair on $peer with the same MAC_AI_ROOT."
    [[ "$remote_revision" == "$(cat "$pair_dir/.checkpoint-revision")" ]] ||
        error "The Ornith checkpoint revisions differ. Run fetch pair on both Macs."
    launch_pair_with_splash_paused "$peer" /usr/bin/caffeinate -i "$python" -c "$server_code" \
        "$model_id" "$context_length" "$max_model_output" "${args[@]}"
}

smoke() {
    set_mode "$1"
    "$python" - "$port" "$model_id" "$1" <<'PY'
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener

base_url = f"http://127.0.0.1:{sys.argv[1]}"
model_id, mode = sys.argv[2:]
client = build_opener(ProxyHandler({}))

def request(path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    query = Request(base_url + path, data=data, headers={"Content-Type": "application/json"})
    try:
        with client.open(query, timeout=180) as response:
            return json.load(response)
    except HTTPError as exc:
        raise SystemExit(f"{path}: HTTP {exc.code}: {exc.read().decode(errors='replace')}") from exc
    except (URLError, TimeoutError) as exc:
        raise SystemExit(f"{base_url} is unavailable or timed out. Check server logs: {exc}") from exc

def chat(messages, tools=None, require_tool=False):
    payload = {
        "model": model_id if mode in ("qwen4", "splash") else "default_model", "messages": messages, "temperature": 0.0,
        "max_tokens": 384, "chat_template_kwargs": {"enable_thinking": False},
    }
    if tools is not None:
        payload["tools"] = tools
    if mode in ("qwen4", "splash"):
        del payload["chat_template_kwargs"]
        payload["reasoning_effort"] = "low" if tools else "off"
        payload["tool_choice"] = "required" if require_tool else "auto"
    return request("/v1/chat/completions", payload)["choices"][0]["message"]

request("/health")
hello = chat([{"role": "user", "content": "What is 2 plus 2? Reply with just the digit."}])
if (hello.get("content") or "").strip().rstrip(".") != "4":
    raise SystemExit(f"Chat sanity check failed: {hello}")
print("Chat completion passed.")

tools = [{"type": "function", "function": {
    "name": "lookup_ticket", "description": "Look up the exact status code of a ticket.",
    "parameters": {
        "type": "object", "properties": {"ticket_id": {"type": "string"}}, "required": ["ticket_id"]
    },
}}]
messages = [{"role": "user", "content": (
    "Use lookup_ticket with ticket_id ABC-123 to obtain the status code. "
    "After you get the result, repeat the status code exactly."
)}]
assistant = chat(messages, tools, require_tool=True)
calls = assistant.get("tool_calls") or []
if len(calls) != 1 or calls[0]["function"]["name"] != "lookup_ticket":
    raise SystemExit(f"Expected one structured lookup_ticket call: {assistant}")
call = calls[0]
if json.loads(call["function"]["arguments"]) != {"ticket_id": "ABC-123"}:
    raise SystemExit(f"Tool arguments did not match: {call}")
messages.extend([assistant, {
    "role": "tool", "tool_call_id": call["id"], "content": "Status code: ZEBRA-7294."
}])
followup = chat(messages, tools)
if "ZEBRA-7294" not in (followup.get("content") or ""):
    raise SystemExit(f"Model did not use the tool result: {followup}")
print("Structured tool call and tool-result follow-up passed.")
PY
}

hermes_route() {
    set_mode "$1"
    remote_port="$port"
    port=${MAC_AI_HARNESS_PORT:-$port}
    [[ "$port" =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) ||
        error "Invalid local harness port: $port"
    base_url="http://127.0.0.1:$port/v1"
    profile="mac-ai-$1"
}

check_profile_name() {
    [[ "$profile" =~ ^[a-z0-9][a-z0-9_-]*$ ]] || error "Invalid Hermes profile name."
}

hermes_setup() {
    local mode="$1" base_url remote_port profile config backup key value
    local compression_options='{"chat_template_kwargs":{"enable_thinking":false}}'
    need_hermes
    hermes_route "$mode"
    profile=${2:-$profile}
    check_profile_name

    if ! config=$(hermes -p "$profile" config path 2>/dev/null); then
        hermes profile create "$profile" --no-alias
        config=$(hermes -p "$profile" config path)
    fi
    if [[ -f "$config" ]]; then
        backup=$(mktemp "$config.before-mac-ai.XXXXXX")
        cp -p "$config" "$backup"
        printf 'Saved config backup to %s\n' "$backup"
    fi
    if hermes -p "$profile" config get fallback_model >/dev/null 2>&1; then
        hermes -p "$profile" config unset fallback_model
    fi
    # The delegation plugin reads this key even on builds that omit it from the CLI schema.
    hermes -p "$profile" config set --force delegation.backend default
    if [[ "$mode" == qwen4 || "$mode" == splash ]]; then
        compression_options='{"reasoning_effort":"off"}'
    fi

    while IFS='|' read -r key value; do
        hermes -p "$profile" config set "$key" "$value"
    done <<SETTINGS
model.provider|custom
model.default|$model_id
model.base_url|$base_url
model.api_mode|chat_completions
model.api_key|mac-ai-loopback
model.context_length|$context_length
fallback_providers|[]
delegation.provider|custom
delegation.base_url|$base_url
delegation.api_mode|chat_completions
delegation.api_key|mac-ai-loopback
delegation.model|$model_id
delegation.fallback_providers|[]
delegation.max_concurrent_children|1
compression.enabled|true
compression.threshold_tokens|$compression_cap
auxiliary.compression|{"provider":"custom","model":"$model_id","base_url":"$base_url","api_key":"mac-ai-loopback","timeout":900,"no_progress_timeout":300,"extra_body":$compression_options}
SETTINGS
    if [[ "$mode" == splash && -f "$root/splash-state/context-settings" ]]; then
        hermes -p "$profile" config set compression.threshold 0.80
        hermes -p "$profile" config set compression.tail_mode lean
        hermes -p "$profile" config set compression.min_tail_user_messages 2
    fi
    if [[ "$mode" == qwen4 || "$mode" == splash ]]; then
        hermes -p "$profile" config set agent.reasoning_effort low
    fi
    printf '\nHermes profile %s is configured for %s on %s.\n' "$profile" "$model_id" "$(hostname -s)"
}

stop_hermes_tunnel() {
    if [[ -n "$tunnel_pid" ]]; then
        kill "$tunnel_pid" 2>/dev/null || true
        wait "$tunnel_pid" 2>/dev/null || true
    fi
}

check_hermes_endpoint() {
    curl --noproxy '*' --silent --fail --connect-timeout 1 --max-time 4 "$base_url/models" |
        python3 -c '
import json, sys
from urllib.request import ProxyHandler, build_opener

model_id, context, base_url = sys.argv[1:]
models = json.load(sys.stdin)["data"]
match = next((m for m in models if m.get("id") == model_id), {})
window = match.get("context_length", 0)
if match and model_id == "mac-ai-qwen4" and not window:
    with build_opener(ProxyHandler({})).open(base_url.removesuffix("/v1") + "/props", timeout=4) as response:
        window = json.load(response)["default_generation_settings"]["n_ctx"]
if window != int(context):
    raise SystemExit("Wrong model or context window at the local endpoint.")
' "$model_id" "$context_length" "$base_url"
}

hermes_launch() {
    local action="$1" mode="$2" base_url remote_port profile configured_url configured_model configured_context
    local ssh_host='' attempt tunnel_pid='' scratch primary_value worker_value
    shift 2
    need_hermes
    command -v python3 >/dev/null || error "Python 3 is required on the harness host."
    hermes_route "$mode"
    while [[ $# -gt 0 ]]; do
        case "$1" in
            --profile) [[ $# -ge 2 ]] || error "Missing Hermes profile name."; profile="$2"; shift 2 ;;
            --via) [[ $# -ge 2 ]] || error "Missing the inference Mac SSH destination."; ssh_host="$2"; shift 2 ;;
            --) shift; break ;;
            *) error "Expected --profile PROFILE, --via USER@HOST, or -- before Hermes arguments." ;;
        esac
    done
    check_profile_name
    local -a profile_args=(-p "$profile")
    if [[ "${MAC_AI_VERIFY_ACTIVE_HERMES:-0}" == 1 ]]; then
        [[ "$(hermes config path)" == "$(hermes -p "$profile" config path)" ]] ||
            error "The active Hermes profile is not $profile."
        profile_args=()
    fi
    configured_url=$(hermes ${profile_args[@]+"${profile_args[@]}"} config get model.base_url) || error "Run hermes-setup first."
    configured_model=$(hermes ${profile_args[@]+"${profile_args[@]}"} config get model.default) || error "Run hermes-setup first."
    [[ "$configured_url" == "$base_url" && "$configured_model" == "$model_id" ]] ||
        error "Profile $profile is not set to $model_id at $base_url. Run hermes-setup for this mode."
    if [[ "$mode" == splash ]]; then
        configured_context=$(hermes ${profile_args[@]+"${profile_args[@]}"} config get model.context_length) ||
            error "Run hermes-setup to set the Splash context."
        [[ "$configured_context" == "$context_length" ]] ||
            error "Splash and Hermes context settings differ. Run hermes-setup for this profile."
    fi

    if [[ -n "$ssh_host" ]]; then
        [[ "$ssh_host" =~ $ssh_destination ]] || error "Use a valid SSH destination."
        if check_hermes_endpoint >/dev/null 2>&1; then
            error "A model already serves port $port. Omit --via to use it or set MAC_AI_HARNESS_PORT to a free port and rerun hermes-setup."
        fi
        local -a ssh_command
        set_ssh_command
        "${ssh_command[@]}" -n -N -T -o ExitOnForwardFailure=yes \
            -o ControlMaster=no -o ControlPath=none -o ServerAliveInterval=15 -o ServerAliveCountMax=3 \
            -L "127.0.0.1:$port:127.0.0.1:$remote_port" "$ssh_host" &
        tunnel_pid=$!
        # The trap is reset before the local tunnel_pid variable goes out of scope.
        trap stop_hermes_tunnel EXIT
        trap 'exit 130' INT
        trap 'exit 143' TERM
        for ((attempt=0; attempt<15; attempt++)); do
            kill -0 "$tunnel_pid" 2>/dev/null || error "SSH forwarding failed. Check SSH and the local port."
            if check_hermes_endpoint >/dev/null 2>&1; then break; fi
            sleep 1
        done
    fi
    check_hermes_endpoint || error "Run the updated serve $mode command on the inference Mac and check its port."
    # Keep model requests on loopback even on hosts with a configured HTTP proxy.
    export NO_PROXY="127.0.0.1,localhost${NO_PROXY:+,$NO_PROXY}"
    export no_proxy="127.0.0.1,localhost${no_proxy:+,$no_proxy}"
    printf 'Hermes Primary %s using %s at %s\n' "$(hostname -s)" "$model_id" "$base_url" >&2

    local result=0
    if [[ "$action" == hermes-primary ]]; then
        if [[ $# == 0 ]]; then set -- chat; fi
        hermes ${profile_args[@]+"${profile_args[@]}"} "$@" || result=$?
    else
        [[ $# == 0 ]] || error "hermes-smoke takes no extra Hermes arguments."
        scratch=$(mktemp -d "${TMPDIR:-/tmp}/mac-ai-hermes.XXXXXX")
        primary_value=$(python3 -c 'import secrets; print("P-" + secrets.token_hex(8))')
        worker_value=$(python3 -c 'import secrets; print("W-" + secrets.token_hex(8))')
        printf '%s\n' "$primary_value" > "$scratch/primary.txt"
        printf '%s\n' "$worker_value" > "$scratch/worker.txt"
        hermes ${profile_args[@]+"${profile_args[@]}"} chat --cli --oneshot --in "$scratch" -t file,delegation \
            --format stream-json -q 'Run this read-only check. Read primary.txt using read_file. Use delegate_task to have one subagent read worker.txt and return its contents. After the child finishes, report both codes exactly. Do not read worker.txt yourself. Do not edit anything.' \
            > "$scratch/session.jsonl" || error "Hermes failed; see $scratch/session.jsonl"
        python3 - "$scratch/session.jsonl" "$primary_value" "$worker_value" <<'PY' || error "Tool or delegation verification failed; see $scratch/session.jsonl"
import json
import sys
from pathlib import Path

path, primary, worker = sys.argv[1:]
events = []
for line in Path(path).read_text(encoding="utf-8").splitlines():
    try:
        event = json.loads(line)
    except json.JSONDecodeError:
        continue
    if isinstance(event, dict):
        events.append(event)
if not any(e.get("type") == "tool_result" and e.get("name") == "read_file"
           and not e.get("is_error") and primary in e.get("output", "") for e in events):
    raise SystemExit("Hermes did not report a successful read_file result.")
if not any(e.get("type") == "tool_result" and e.get("name") == "delegate_task"
           and not e.get("is_error") and worker in e.get("output", "") for e in events):
    raise SystemExit("Hermes did not report the code from its delegated child.")
if not any(e.get("type") == "result" and e.get("exit_code") == 0
           and primary in e.get("text", "") and worker in e.get("text", "") for e in events):
    raise SystemExit("Hermes did not return both codes in its final answer.")
print("Hermes read a local file, delegated one child, and returned both codes.")
PY
        printf 'Smoke transcript: %s/session.jsonl\n' "$scratch"
    fi
    if [[ -n "$tunnel_pid" ]]; then
        stop_hermes_tunnel
        trap - EXIT INT TERM
    fi
    return "$result"
}

agent_config() {
    set_mode "$1"
    "$python" - "$1" "$solo_port" "$pair_port" "$moe_port" "$qwen4_port" <<'PY'
import json
import sys

mode, solo_port, pair_port, moe_port, qwen4_port = sys.argv[1:]
providers = {}
for key, port, display_name, model_id, reasoning_field in (
    ("solo", solo_port, "Nanbeige4.3-33B 6-bit", "default_model", "reasoning"),
    ("pair", pair_port, "Ornith-1.5-122B 4-bit", "default_model", "reasoning"),
    ("moe", moe_port, "Ornith-1.5-35B-A3B 4-bit", "mac-ai-ornith35", "reasoning"),
    ("qwen4", qwen4_port, "Qwen4-35B-A3B Unsloth 4-bit", "mac-ai-qwen4", "reasoning_content"),
):
    port = int(port)
    if not 1 <= port <= 65535:
        raise SystemExit(f"Invalid {key} port: {port}")
    providers[key] = {
        "name": display_name,
        "package": "@opencode/ai/providers/openai-compatible",
        "settings": {"baseURL": f"http://127.0.0.1:{port}/v1"},
        "models": {"coder": {
            "modelID": model_id,
            "name": display_name,
            "capabilities": {"tools": True, "input": ["text"], "output": ["text"]},
            "compatibility": {"reasoningField": reasoning_field},
            "limit": {"context": 16384, "output": 4096},
        }},
    }
print(json.dumps({
    "$schema": "https://opencode.ai/config.json",
    "model": f"{mode}/coder",
    "providers": providers,
}, indent=2))
PY
}

cmd=${1:-help}
if [[ $# -gt 0 ]]; then shift; fi
[[ "$root" =~ ^/[-A-Za-z0-9_./]+$ ]] || error "MAC_AI_ROOT must be an absolute path without spaces."
case "$cmd" in
    help|-h|--help) usage ;;
    install) [[ $# == 0 ]] || error "Usage: install"; install_runtime ;;
    install-llama) [[ $# -le 1 ]] || error "Usage: install-llama [ARCHIVE]"; need_runtime; install_llama "$@" ;;
    install-agent) [[ $# == 0 ]] || error "Usage: install-agent"; mac_only; need_brew; brew install opencode ;;
    doctor) [[ $# == 0 ]] || error "Usage: doctor"; doctor ;;
    fetch)
        [[ $# == 1 ]] || error "Usage: fetch solo|pair|both|moe|qwen4"
        need_runtime
        if [[ "$1" == both ]]; then fetch_model solo; fetch_model pair; else fetch_model "$1"; fi ;;
    pair-config)
        [[ $# == 2 ]] || error "Usage: pair-config PRIMARY_SSH WORKER_SSH"
        pair_config "$@" ;;
    pair-check) [[ $# == 0 ]] || error "Usage: pair-check"; need_runtime; pair_check ;;
    worker-install)
        [[ $# == 0 || ( $# == 1 && ( "$1" == --with-solo || "$1" == --with-moe || "$1" == --runtime-only ) ) ]] ||
            error "Usage: worker-install [--with-solo|--with-moe|--runtime-only]"
        worker_install "${1:-}" ;;
    worker-config) [[ $# == 0 ]] || error "Usage: worker-config"; worker_config ;;
    rdma-probe)
        [[ $# == 0 ]] || error "Usage: rdma-probe"
        need_runtime
        launch_pair "$python" -c "$(cat "$script_dir/mac-ai-bench.py")" rdma-rank ;;
    benchmark)
        [[ $# -ge 1 && $# -le 2 ]] || error "Usage: benchmark MODE [REPORT]"
        need_runtime
        set_mode "$1"
        shift
        "$python" "$script_dir/mac-ai-bench.py" benchmark "http://127.0.0.1:$port" "$model_id" "$@" ;;
    test-pair|test-solo|test-moe)
        [[ $# -le 1 ]] || error "Usage: $cmd [RESULT_DIR]"
        need_runtime
        mode=solo
        if [[ "$cmd" == test-pair ]]; then
            check_worker
            mode=pair
        elif [[ "$cmd" == test-moe ]]; then
            mode=moe-all
        fi
        results=${1:-"$PWD/$cmd-$(date +%Y%m%d-%H%M%S)"}
        "$python" "$script_dir/mac-ai-bench.py" suite "$mode" "$script_dir/mac-local-ai.sh" "$results" ;;
    serve)
        [[ $# -ge 1 && $# -le 2 ]] || error "Usage: serve solo|pair|moe|qwen4|splash [MODE_OPTION]"
        case "$1" in
            pair) parallelism=${2:-pipeline}; [[ "$parallelism" == pipeline || "$parallelism" == tensor ]] || error "Expected pipeline or tensor." ;;
            qwen4) parallelism=${2:-mtp-on}; [[ "$parallelism" == mtp-off || "$parallelism" == mtp-on ]] || error "Expected mtp-off or mtp-on." ;;
            *) [[ $# == 1 ]] || error "An option is available for pair or qwen4."; parallelism='' ;;
        esac
        need_runtime
        serve "$1" "$parallelism" ;;
    smoke|agent-config)
        [[ $# == 1 ]] || error "Usage: $cmd MODE"
        need_runtime
        if [[ "$cmd" == smoke ]]; then smoke "$1"; else agent_config "$1"; fi ;;
    hermes-setup)
        [[ $# -ge 1 && $# -le 2 ]] || error "Usage: hermes-setup MODE [PROFILE]"
        hermes_setup "$@" ;;
    hermes-primary|hermes-smoke)
        [[ $# -ge 1 ]] || error "Usage: $cmd MODE [--profile PROFILE] [--via USER@INFERENCE_MAC]"
        hermes_launch "$cmd" "$@" ;;
    *) usage >&2; error "Unknown command: $cmd" ;;
esac
