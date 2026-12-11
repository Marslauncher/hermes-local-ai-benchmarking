#!/bin/bash
# Promote a measured context setting on one Mac and restore the old profile if promotion fails.
set -euo pipefail
umask 077
export PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.local/bin:$PATH"
unset HERMES_HOME HERMES_PROFILE

usage() { printf '%s\n' 'Usage: install-hermes-context.sh TOKENS KV_FORMAT DISK_QUOTA COMPACTION_CAP'; }
case "${1:-}" in -h|--help) usage; exit 0 ;; esac
[[ $# == 4 ]] || { usage >&2; exit 2; }
root=${MAC_AI_ROOT:-/Users/Shared/mac-local-ai}
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
profile=mac-ai-splash
settings="$root/splash-state/context-settings"
config=$(hermes -p "$profile" config path)
profile_env="$(dirname -- "$config")/.env"
previous=default
if [[ -s "$HOME/.hermes/active_profile" ]]; then previous=$(cat "$HOME/.hermes/active_profile"); fi
[[ -f "$config" && -O "$root" && ! -L "$root" ]] || {
    echo 'Expected the existing standalone Splash installation.' >&2; exit 1;
}
files=(mac-ai-splash.sh mac-local-ai.sh mac-ai-verify.py)
for name in "${files[@]}"; do [[ -f "$source_dir/$name" && -f "$root/$name" ]]; done
"$root/mac-ai-splash.sh" status

backup=$(mktemp -d "$root/.hermes-context-backup.XXXXXX")
cp -p "$config" "$backup/config.yaml"
if [[ -f "$profile_env" ]]; then cp -p "$profile_env" "$backup/profile.env"; fi
for name in "${files[@]}"; do cp -p "$root/$name" "$backup/$name"; done
if [[ -f "$settings" ]]; then cp -p "$settings" "$backup/context-settings"; fi
printf 'Backup saved on %s at %s\n' "$(hostname -s)" "$backup"

restore() {
    local status=$? restored=1
    if (( status == 0 )); then return; fi
    trap - EXIT INT TERM
    set +e
    "$root/mac-ai-splash.sh" suspend
    for name in "${files[@]}"; do cp -p "$backup/$name" "$root/$name" || restored=0; done
    cp -p "$backup/config.yaml" "$config" || restored=0
    if [[ -f "$backup/profile.env" ]]; then
        cp -p "$backup/profile.env" "$profile_env" || restored=0
    else
        rm -f "$profile_env" || restored=0
    fi
    if [[ -f "$backup/context-settings" ]]; then
        cp -p "$backup/context-settings" "$settings" || restored=0
    else
        rm -f "$settings" || restored=0
    fi
    if [[ "$previous" != "$profile" ]]; then hermes -p "$profile" profile use "$previous" || restored=0; fi
    "$root/mac-ai-splash.sh" start || restored=0
    if (( restored )); then
        printf 'Context promotion failed. Restored the previous deployment from %s.\n' "$backup" >&2
    else
        printf 'Context promotion failed. Verify restoration using the backup at %s.\n' "$backup" >&2
    fi
    exit "$status"
}
trap restore EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

"$root/mac-ai-splash.sh" suspend
for name in "${files[@]}"; do
    staged=$(mktemp "$root/.context-install.XXXXXX")
    install -m 700 "$source_dir/$name" "$staged"
    mv -f "$staged" "$root/$name"
done
"$root/mac-ai-splash.sh" configure-context "$@"
"$root/mac-ai-splash.sh" start
"$root/mac-ai-splash.sh" activate
[[ "$(hermes -p "$profile" config get model.context_length)" == "$1" ]]
[[ "$(hermes -p "$profile" config get compression.threshold_tokens)" == "$4" ]]
"$root/mac-ai-splash.sh" context-settings
