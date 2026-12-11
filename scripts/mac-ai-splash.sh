#!/bin/bash
# Verified Splash runtime and the standalone Hermes profile on this Mac.
set -euo pipefail
umask 077
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.local/bin:$PATH"

root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
port=${MAC_AI_SPLASH_PORT:-8084}
python="$root/venv/bin/python"
runtime="$root/splash-1.8.0-arm64-macos26"
draft="$root/models/qwen4-dflash2-c5a9152"
target_dir="$root/models/qwen4-unsloth-3260a77"
target="$target_dir/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
profile=mac-ai-splash
label=local.mac-ai.hermes-splash
domain="gui/$(id -u)"
service="$domain/$label"
plist="$HOME/Library/LaunchAgents/$label.plist"
state="$root/splash-state"
launcher="$root/mac-local-ai.sh"
root_hermes="$HOME/.hermes"

error() { printf 'Error: %s\n' "$*" >&2; exit 1; }

validate_context() {
    case "$1" in 65536|131072|262144|524288|1048576) ;; *) error "Unsupported Splash context size." ;; esac
    case "$2" in int8|nvfp4) ;; *) error "Use int8 or nvfp4 for the Splash KV cache." ;; esac
    [[ "$3" =~ ^[1-9][0-9]?G$ ]] || error "Set the cache quota in GiB, for example 16G."
    [[ "$4" =~ ^[1-9][0-9]{3,5}$ ]] && (( $4 <= $1 - 8192 )) ||
        error "The compaction cap must leave at least 8192 tokens for output."
}

read_context() {
    context=65536 kv=int8 disk_quota=4G compression_cap=32768
    if [[ -f "$state/context-settings" ]]; then
        local extra
        read -r context kv disk_quota compression_cap extra < "$state/context-settings"
        [[ -z "$extra" ]] || error "Invalid Splash context settings."
        validate_context "$context" "$kv" "$disk_quota" "$compression_cap"
    fi
}

configure_context() {
    [[ $# == 4 ]] || error "Usage: mac-ai-splash.sh configure-context TOKENS KV_FORMAT DISK_QUOTA COMPACTION_CAP"
    validate_context "$@"
    mkdir -p "$state"
    local settings
    settings=$(mktemp "$state/.context-settings.XXXXXX")
    printf '%s %s %s %s\n' "$@" > "$settings"
    mv -f "$settings" "$state/context-settings"
}

verify_file() {
    local filename="$1" expected="$2" actual
    [[ -f "$filename" ]] || error "Missing $filename."
    actual=$(/usr/bin/shasum -a 256 < "$filename" | awk '{print $1}')
    [[ "$actual" == "$expected" ]] || error "SHA-256 verification failed for $filename."
}

check_assets() {
    [[ -x "$runtime/python/bin/python3" && -f "$runtime/install/launcher.py" ]] || error "Install the pinned Splash runtime first."
    [[ -s "$draft/config.json" && -s "$draft/model.safetensors" ]] || error "Install the pinned DFlash 2 draft first."
    [[ -s "$target" && -s "${target/00001-of/00002-of}" ]] || error "Fetch the pinned Qwen4 GGUF first."
    [[ "$(cat "$target_dir/.checkpoint-revision")" == 3260a77d6f04ad2a5b227b1915b6a1d148140fad ]] ||
        error "The installed Qwen4 GGUF revision differs from the validated target."
}

install_runtime() (
    local archive="$1" source_draft="$2" staging
    verify_file "$archive" b7c16546f663a8ba40270951248db0ee7c72ec482f644fa574cac30e80a9255a
    verify_file "$source_draft/config.json" 62812584d0cb5a1824a8141d7996cd546a97df952fe785a8e6e0c07e96a0801f
    verify_file "$source_draft/model.safetensors" 9b707b7f542bedc150929ccaa303f1d9a86214d9ea8dabdb24f09189373881a1
    staging=$(mktemp -d "$root/.splash-install.XXXXXX")
    trap 'rm -rf -- "$staging"' EXIT
    if [[ ! -e "$runtime" ]]; then
        /usr/bin/tar -xzf "$archive" -C "$staging"
        mv "$staging/$(basename "$runtime")" "$runtime"
    fi
    if [[ ! -e "$draft" ]]; then
        mkdir -p "$root/models" "$staging/draft"
        cp "$source_draft/config.json" "$source_draft/model.safetensors" "$staging/draft/"
        mv "$staging/draft" "$draft"
    fi
    verify_file "$draft/config.json" 62812584d0cb5a1824a8141d7996cd546a97df952fe785a8e6e0c07e96a0801f
    verify_file "$draft/model.safetensors" 9b707b7f542bedc150929ccaa303f1d9a86214d9ea8dabdb24f09189373881a1
    check_assets
    mkdir -p "$state" "$(dirname "$plist")"
    "$python" - "$plist" "$root" "$state" "$label" "$port" <<'PY'
import os
from pathlib import Path
import plistlib
import sys
import tempfile

path, root, state, label, port = sys.argv[1:]
destination = Path(path)
job = {
    "Label": label,
    "ProgramArguments": [f"{root}/mac-ai-splash.sh", "serve"],
    "EnvironmentVariables": {"MAC_AI_ROOT": root, "MAC_AI_SPLASH_PORT": port},
    "WorkingDirectory": state,
    "RunAtLoad": True,
    "KeepAlive": True,
    "ThrottleInterval": 15,
    "StandardOutPath": f"{state}/server.log",
    "StandardErrorPath": f"{state}/server-error.log",
}
with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
    plistlib.dump(job, temporary)
    temporary_path = temporary.name
os.replace(temporary_path, path)
PY
    /usr/bin/plutil -lint "$plist"
    printf 'Verified Splash 1.8.0 and the Inco DFlash 2 model on %s.\n' "$(hostname -s)"
)

serve_foreground() {
    check_assets
    read_context
    local concurrency=()
    if (( context > 65536 )); then concurrency=(--max-concurrent-requests 1); fi
    export SPLASH_DATA_DIR="$state" HF_HUB_CACHE="$state/hub"
    export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
    exec "$runtime/python/bin/python3" -s -u "$runtime/install/launcher.py" serve \
        --model unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL --model-dir "$target" --draft-model "$draft" \
        --language-only --host 127.0.0.1 --port "$port" --max-context "$context" --kv-format "$kv" \
        --max-cache-disk "$disk_quota" ${concurrency[@]+"${concurrency[@]}"} --no-webui --offline \
        --served-model-name mac-ai-qwen4 --announce-served-name
}

resume_service() {
    [[ -s "$plist" ]] || error "Run install to create $plist."
    if ! /bin/launchctl print "$service" >/dev/null 2>&1; then
        /bin/launchctl bootstrap "$domain" "$plist"
    fi
}

suspend_service() {
    local job pid attempt
    if ! job=$(/bin/launchctl print "$service" 2>/dev/null); then
        printf 'inactive\n'
        return
    fi
    pid=$(awk '$1 == "pid" && $2 == "=" {print $3; exit}' <<< "$job")
    /bin/launchctl bootout "$service"
    if [[ "$pid" =~ ^[0-9]+$ ]]; then
        for ((attempt=0; attempt<20; attempt++)); do
            if ! kill -0 "$pid" 2>/dev/null; then break; fi
            sleep 0.25
        done
        kill -0 "$pid" 2>/dev/null && error "Splash process $pid has not exited."
    fi
    printf 'suspended\n'
}

wait_ready() {
    read_context
    "$python" - "$port" "${1:-100}" "$context" <<'PY'
import json
import sys
import time
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

port, seconds, context = map(int, sys.argv[1:])
client = build_opener(ProxyHandler({}))
deadline = time.monotonic() + seconds
while True:
    try:
        with client.open(f"http://127.0.0.1:{port}/v1/models", timeout=2) as response:
            models = json.load(response).get("data", [])
        if any(model.get("id") == "mac-ai-qwen4" and model.get("owned_by") == "splash"
               and model.get("context_length") == context for model in models):
            print(f"Splash ready at http://127.0.0.1:{port}/v1 with Qwen4 and a {context:,}-token window.")
            break
    except (URLError, TimeoutError, ValueError):
        pass
    if time.monotonic() >= deadline:
        raise SystemExit("Splash did not advertise the expected model and context before the deadline.")
    time.sleep(1)
PY
}

activate_profile() {
    unset HERMES_HOME HERMES_PROFILE
    wait_ready 10
    [[ -x "$launcher" ]] || error "Install the launcher alongside this script."
    local previous=default
    if [[ -s "$root_hermes/active_profile" ]]; then previous=$(cat "$root_hermes/active_profile"); fi
    if [[ "$previous" != "$profile" ]]; then printf '%s\n' "$previous" > "$state/previous-hermes-profile"; fi
    "$launcher" hermes-setup splash "$profile"
    hermes -p "$profile" profile use "$profile"
    [[ "$(hermes config path)" == "$(hermes -p "$profile" config path)" ]] ||
        error "The default Hermes profile did not switch to $profile."
}

rollback_profile() {
    unset HERMES_HOME HERMES_PROFILE
    if [[ -s "$root_hermes/active_profile" ]] && [[ "$(cat "$root_hermes/active_profile")" == "$profile" ]]; then
        local previous=default
        if [[ -s "$state/previous-hermes-profile" ]]; then previous=$(cat "$state/previous-hermes-profile"); fi
        hermes -p "$profile" profile use "$previous"
    fi
    suspend_service
    if [[ -f "$plist" ]]; then mv -f "$plist" "$state/$label.plist.disabled"; fi
}

[[ -O "$root" && ! -L "$root" && -x "$python" ]] || error "Run mac-local-ai.sh install on this Mac first."
[[ "$port" =~ ^[1-9][0-9]{0,4}$ ]] && (( port <= 65535 )) || error "Invalid Splash port."
command=${1:-help}
if (( $# )); then shift; fi
case "$command" in
    install) [[ $# == 2 ]] || error "Usage: mac-ai-splash.sh install ARCHIVE DRAFT_DIRECTORY"; install_runtime "$@" ;;
    serve) serve_foreground ;;
    start) resume_service; wait_ready ;;
    stop|suspend) suspend_service ;;
    resume) resume_service ;;
    status) wait_ready 2 ;;
    context-settings) read_context; printf '%s %s %s %s\n' "$context" "$kv" "$disk_quota" "$compression_cap" ;;
    configure-context) configure_context "$@" ;;
    activate) activate_profile ;;
    rollback) rollback_profile ;;
    *) printf 'Usage: mac-ai-splash.sh install ARCHIVE DRAFT_DIRECTORY | serve | start | stop | status | activate | rollback\n       mac-ai-splash.sh context-settings | configure-context TOKENS KV_FORMAT DISK_QUOTA COMPACTION_CAP\n' ;;
esac
