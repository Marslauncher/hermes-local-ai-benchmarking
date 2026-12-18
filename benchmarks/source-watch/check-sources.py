#!/usr/bin/env python3
"""Refresh the public GitHub and Hugging Face version inventory without installing software."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import NamedTemporaryFile, gettempdir
from urllib.error import HTTPError, URLError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "docs/assets/source-watch.json"
CURATED = Path(__file__).with_name("extra-sources.json")
HOSTS = {
    "github.com", "www.github.com", "api.github.com", "raw.githubusercontent.com",
    "huggingface.co", "www.huggingface.co", "hf.co",
}
URLS = re.compile(r"""https?://(?:github\.com|www\.github\.com|api\.github\.com|raw\.githubusercontent\.com|huggingface\.co|www\.huggingface\.co|hf\.co)/[^\s<>()\[\]{}"'\\`]+""", re.I)
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\Z")
REVISION = re.compile(r"[A-Fa-f0-9]{7,64}\Z")
REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+@-]*\Z")
SUFFIXES = {".md", ".py", ".sh", ".json", ".jsonl", ".html", ".ps1", ".yaml", ".yml", ".toml"}
INVALID_GROUPS = {"api", "docs", "orgs", "blog", "collections", "models", "tasks", "topics", "marketplace"}
HISTORY_LIMIT = 64


class SameOriginRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, message, headers, new_url):
        before, after = urlsplit(request.full_url), urlsplit(new_url)
        if (before.scheme, before.netloc) != (after.scheme, after.netloc):
            raise HTTPError(request.full_url, code, "Cross-origin redirect rejected", headers, fp)
        return super().redirect_request(request, fp, code, message, headers, new_url)


OPENER = build_opener(SameOriginRedirect())


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def normalize(source):
    uri = urlsplit(source.rstrip(".,;"))
    host = (uri.hostname or "").lower()
    if uri.scheme not in ("http", "https") or host not in HOSTS or uri.username or uri.password:
        return None
    pieces = [unquote(part) for part in uri.path.split("/") if part]
    github = host in {"github.com", "www.github.com", "api.github.com", "raw.githubusercontent.com"}
    if host == "api.github.com":
        if not pieces or pieces.pop(0) != "repos":
            return None
    kind = "github" if github else "model"
    if not github and pieces[:1] in (["datasets"], ["spaces"]):
        kind = pieces.pop(0)[:-1]
    if len(pieces) < 2 or pieces[0].lower() in INVALID_GROUPS:
        return None
    owner, name = pieces[:2]
    if github:
        name = name.removesuffix(".git")
    if not all(NAME.fullmatch(part) and part not in {".", ".."} for part in (owner, name)):
        return None
    suffix = pieces[2:]
    ref = None
    pin = None
    if github and len(suffix) > 1 and suffix[0] in {"pull", "pulls"} and suffix[1].isdigit():
        ref = f"refs/pull/{suffix[1]}/head"
    elif github and suffix[:2] == ["releases", "tag"] and len(suffix) > 2:
        ref = "refs/tags/" + "/".join(suffix[2:])
    elif github and suffix[:1] == ["commit"] and len(suffix) > 1 and REVISION.fullmatch(suffix[1]):
        pin = suffix[1]
    elif host == "raw.githubusercontent.com" and suffix:
        if REVISION.fullmatch(suffix[0]):
            pin = suffix[0]
        else:
            ref = suffix[0]
    elif suffix[:1] in (["blob"], ["tree"], ["resolve"]) and len(suffix) > 1:
        if REVISION.fullmatch(suffix[1]):
            pin = suffix[1]
        elif suffix[1] not in {"main", "master", "HEAD"}:
            ref = suffix[1]
    if ref and not REF.fullmatch(ref):
        ref = None
    ident = f"{owner}/{name}"
    domain = "github.com" if github else "huggingface.co"
    base = f"https://{domain}/" + (f"{kind}s/" if kind in {"space", "dataset"} else "") + ident
    return {
        "key": f"{kind}:{ident.lower() if github else ident}",
        "kind": kind, "name": ident, "url": base,
        "reference": f"https://{host}{uri.path}" + (f"#{uri.fragment}" if uri.fragment else ""),
        "ref": ref, "pin": pin,
    }


def discover(root, extra):
    text_paths = [root / "README.md"]
    for folder in ("benchmarks", "docs", "results", "scripts"):
        text_paths.extend(path for path in (root / folder).rglob("*") if path.suffix in SUFFIXES and path.is_file()
                          and not any(part.startswith("source-watch") for part in path.relative_to(root).parts))
    inventory = {}

    def add(url, found_in):
        parsed = normalize(url)
        if parsed is None:
            return
        reference, ref, pin = (parsed.pop(field) for field in ("reference", "ref", "pin"))
        entry = inventory.setdefault(parsed["key"], {
            **parsed, "references": set(), "referenced_in": set(), "tracking_refs": set(), "pins": set(),
        })
        entry["references"].add(reference)
        entry["referenced_in"].add(found_in)
        if ref:
            entry["tracking_refs"].add(ref)
        if pin:
            entry["pins"].add(pin)

    for path in text_paths:
        if path.is_file():
            content = path.read_text(encoding="utf-8", errors="replace")
            for match in URLS.finditer(content):
                add(match.group(), path.relative_to(root).as_posix())
    for url in extra:
        add(url, "benchmarks/source-watch/extra-sources.json")
    for entry in inventory.values():
        for key in ("references", "referenced_in", "tracking_refs", "pins"):
            entry[key] = sorted(entry[key])
    return [inventory[key] for key in sorted(inventory)]


def fetch_json(url, token):
    headers = {"Accept": "application/json", "User-Agent": "hermes-benchmark-source-watch"}
    if urlsplit(url).hostname == "api.github.com":
        headers["Accept"] = "application/vnd.github+json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
    try:
        with OPENER.open(Request(url, headers=headers), timeout=18) as response:
            payload = response.read(8 * 1024 * 1024 + 1)
            if len(payload) > 8 * 1024 * 1024:
                return None, response.geturl(), "Response exceeded the metadata limit"
            return json.loads(payload), response.geturl(), None
    except HTTPError as error:
        limited = error.code == 429 or error.headers.get("X-RateLimit-Remaining") == "0"
        message = "API rate limit" if limited else f"HTTP {error.code}"
        return None, error.geturl(), message
    except (ValueError, OSError, URLError):
        return None, url, "API request did not complete"


def git_refs(url, tracking, all_tags=True):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    env.pop("GIT_CONFIG_COUNT", None)
    env.pop("GIT_CONFIG_PARAMETERS", None)
    query = ["HEAD", "refs/tags/*"] if all_tags else ["HEAD"]
    for ref in tracking:
        candidates = [ref] if ref.startswith("refs/") else [f"refs/heads/{ref}", f"refs/tags/{ref}"]
        query.extend(candidates + [item + "^{}" for item in candidates if item.startswith("refs/tags/")])
    try:
        result = subprocess.run(
            ["git", "-c", "credential.helper=", "-c", "protocol.allow=never", "-c", "protocol.https.allow=always",
             "ls-remote", "--symref", "--sort=-version:refname", url, *query],
            env=env, cwd=gettempdir(), capture_output=True, text=True, timeout=28)
    except (OSError, subprocess.TimeoutExpired):
        return {}, {}, "Git reference lookup timed out or was unavailable"
    if result.returncode:
        return {}, {}, f"Git reference lookup failed (exit {result.returncode})"
    refs = {}
    aliases = {}
    for line in result.stdout.splitlines():
        value, _, key = line.partition("\t")
        if value.startswith("ref: "):
            aliases[key] = value[5:]
        elif REVISION.fullmatch(value):
            refs[key] = value
    if "HEAD" not in refs:
        return refs, aliases, "Default branch revision unavailable"
    return refs, aliases, None


def git_snapshot(entry, token):
    release_api = f"https://api.github.com/repos/{entry['name']}/releases?per_page=8"
    releases, final_url, issue = fetch_json(release_api, token)
    errors = [f"Releases: {issue}"] if issue else []
    final_parts = urlsplit(final_url).path.split("/")
    canonical = (f"https://github.com/{final_parts[2]}/{final_parts[3]}"
                 if final_parts[:2] == ["", "repos"] and len(final_parts) >= 5 else entry["url"])
    if final_parts[:2] == ["", "repositories"] and len(final_parts) >= 3 and final_parts[2].isdigit():
        metadata, _, problem = fetch_json(f"https://api.github.com/repositories/{final_parts[2]}", token)
        if metadata and metadata.get("full_name"):
            canonical = f"https://github.com/{metadata['full_name']}"
        elif problem:
            errors.append(f"Canonical source: {problem}")
    published = [r for r in releases or [] if r.get("tag_name") and r.get("published_at") and not r.get("draft")]
    published.sort(key=lambda item: item["published_at"], reverse=True)
    stable = next((r for r in published if not r["prerelease"]), None)
    if published and stable is None:
        stable, _, problem = fetch_json(f"https://api.github.com/repos/{entry['name']}/releases/latest", token)
        if problem not in (None, "HTTP 404"):
            errors.append(f"Stable release: {problem}")
    refs, aliases, issue = git_refs(canonical, entry["tracking_refs"])
    tag = next((key.removeprefix("refs/tags/") for key in refs
                if key.startswith("refs/tags/") and not key.endswith("^{}")), None)
    if issue:
        needed = [f"refs/tags/{r['tag_name']}" for r in (published[:1] + ([stable] if stable else []))]
        refs, aliases, retry_issue = git_refs(canonical, entry["tracking_refs"] + needed, all_tags=False)
        errors.append(retry_issue or "Full tag listing unavailable; targeted revision checks passed")

    def tag_sha(name):
        return refs.get(f"refs/tags/{name}^{{}}") or refs.get(f"refs/tags/{name}")

    def release_info(release):
        name = release["tag_name"]
        return {"version": name, "revision": tag_sha(name), "published_at": release["published_at"],
                "prerelease": bool(release.get("prerelease"))}

    picked = {}
    for ref in entry["tracking_refs"]:
        candidates = [ref] if ref.startswith("refs/") else [f"refs/heads/{ref}", f"refs/tags/{ref}"]
        resolved = next((refs.get(key + "^{}") or refs[key] for key in candidates if key in refs), None)
        if resolved:
            picked[ref] = resolved
    data = {
        "canonical_url": canonical,
        "head": refs.get("HEAD"),
        "head_branch": aliases.get("HEAD", "").removeprefix("refs/heads/"),
        "latest_tag": {"version": tag, "revision": tag_sha(tag)} if tag else None,
        "latest_release": release_info(published[0]) if published else None,
        "stable_release": release_info(stable) if stable else None,
        "tracked_refs": picked,
        "unresolved_refs": sorted(set(entry["tracking_refs"]) - picked.keys()) if not issue else [],
    }
    return data, errors


def hub_snapshot(entry):
    plural = f"{entry['kind']}s"
    url = f"https://huggingface.co/api/{plural}/{entry['name']}"
    repository, _, issue = fetch_json(url + "?expand%5B%5D=sha&expand%5B%5D=lastModified", None)
    if issue or not repository or not repository.get("sha"):
        return {}, [f"Hub: {issue or 'default revision unavailable'}"]
    picked = {}
    unresolved = []
    for ref in entry["tracking_refs"]:
        info, _, problem = fetch_json(f"{url}/revision/{quote(ref, safe='')}", None)
        if problem or not info or not info.get("sha"):
            unresolved.append(ref)
        else:
            picked[ref] = info["sha"]
    # Hugging Face returns its canonical repository ID even for case-variant URLs.
    # Preserve the user-referenced spelling as an alias while coalescing its history.
    repository_id = repository.get("id")
    prefix = f"{plural}/" if entry["kind"] in {"dataset", "space"} else ""
    canonical = normalize(f"https://huggingface.co/{prefix}{repository_id}") if repository_id else None
    return {
        "canonical_url": canonical["url"] if canonical else entry["url"],
        "head": repository["sha"], "head_updated_at": repository.get("lastModified"),
        "tracked_refs": picked, "unresolved_refs": unresolved,
    }, []


def equivalent(left, right):
    return left["version"] == right["version"] and (
        not left.get("revision") or not right.get("revision") or left["revision"] == right["revision"]
    )


def differences(previous, current):
    if not previous:
        return []
    changes = []
    if previous.get("head") and current.get("head") and previous["head"] != current["head"]:
        changes.append("Default revision")
    for key, label in (("latest_release", "Published release"), ("stable_release", "Stable release"),
                       ("latest_tag", "Version tag")):
        old, new = previous.get(key), current.get(key)
        known = (previous.get("stable_release"), previous.get("latest_release"), previous.get("latest_tag"))
        already_known = not old and new and any(reference and equivalent(reference, new) for reference in known)
        if new and not already_known and (not old or not equivalent(old, new)):
            changes.append(label)
    for ref, value in current.get("tracked_refs", {}).items():
        if ref in previous.get("tracked_refs", {}) and previous["tracked_refs"][ref] != value:
            changes.append(ref)
    return changes


def checked(entry, previous, token):
    data, errors = git_snapshot(entry, token) if entry["kind"] == "github" else hub_snapshot(entry)
    old_head = previous.get("current") or {}
    observed = bool(data.get("head") or data.get("latest_release") or data.get("latest_tag"))
    if errors:
        for key in ("latest_release", "stable_release", "latest_tag"):
            old_value, new_value = old_head.get(key), data.get(key)
            if old_value and new_value and equivalent(old_value, new_value) and not new_value.get("revision"):
                data[key] = {**new_value, "revision": old_value.get("revision")}
        data = {**old_head, **{key: value for key, value in data.items() if value}}
    stamp = now()
    changes = differences(old_head, data) if observed else []
    status = ("Partial" if observed else "Check failed") if errors else (
        "Updated" if changes else "Current" if old_head else "Baseline")
    history = previous.get("history", [])[1 - HISTORY_LIMIT:]
    history.append({"checked_at": stamp, "status": status,
                    "head": data.get("head"), "release": (data.get("latest_release") or {}).get("version"),
                    "tag": (data.get("latest_tag") or {}).get("version")})
    return {
        **entry, "checked_at": stamp,
        "previous_checked_at": previous.get("verified_at"),
        "verified_at": stamp if observed and not errors else previous.get("verified_at"),
        "previous": old_head or None,
        "current": data if observed else (old_head or None),
        "status": status, "changes": changes,
        "highlight": bool(changes or (errors and previous.get("highlight"))),
        "errors": errors, "history": history,
    }


def coalesce(rows):
    groups = {}
    for row in rows:
        current = row.get("current") or {}
        canonical = current.get("canonical_url") or row["url"]
        canonical_row = normalize(canonical)
        key = canonical_row["key"] if canonical_row else row["key"]
        groups.setdefault(key, []).append(row)
    for key, related in groups.items():
        source = sorted(related, key=lambda row: (bool(row.get("errors")), row["key"] != key))[0].copy()
        canonical = normalize((source.get("current") or {}).get("canonical_url") or source["url"])
        if canonical:
            source.update({field: canonical[field] for field in ("key", "name", "url")})
        for field in ("references", "referenced_in", "tracking_refs", "pins"):
            source[field] = sorted({value for row in related for value in row[field]})
        if source.get("current"):
            snapshot = source["current"].copy()
            tracked = {ref: sha for row in related
                       for ref, sha in (row.get("current") or {}).get("tracked_refs", {}).items()}
            unresolved = {ref for row in related for ref in (row.get("current") or {}).get("unresolved_refs", [])}
            snapshot.update(tracked_refs=tracked, unresolved_refs=sorted(unresolved - tracked.keys()))
            source["current"] = snapshot
        source["aliases"] = sorted({alias for row in related for alias in (row["key"], *row.get("aliases", []))
                                    if alias != key})
        yield source


def gh_token(executable):
    token = os.getenv("GH_TOKEN") or os.getenv("GITHUB_TOKEN")
    if token:
        return token
    gh = executable or shutil.which("gh")
    if not gh:
        return None
    try:
        result = subprocess.run([gh, "auth", "token", "--hostname", "github.com"],
                                capture_output=True, text=True, timeout=8)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def write_atomic(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        json.dump(report, temporary, indent=2, ensure_ascii=False)
        temporary.write("\n")
    Path(temporary.name).replace(path)
    path.chmod(0o644)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--gh", help="Optional GitHub CLI executable for authenticated public API reads.")
    parser.add_argument("--inventory-only", action="store_true", help="Discover links without making network requests.")
    parser.add_argument("--max-workers", type=int, default=8, choices=range(1, 13), metavar="1..12")
    parser.add_argument("--strict", action="store_true", help="Return nonzero when any version check is incomplete.")
    args = parser.parse_args()
    previous = json.loads(args.output.read_text()) if args.output.exists() else {}
    old_entries = {key: row for row in previous.get("entries", []) for key in (row["key"], *row.get("aliases", []))}
    entries = discover(ROOT, json.loads(CURATED.read_text(encoding="utf-8")))
    if args.inventory_only:
        rows = [{**old_entries.get(entry["key"], {"status": "Unchecked"}), **entry} for entry in entries]
    else:
        token = gh_token(args.gh)
        with ThreadPoolExecutor(max_workers=args.max_workers) as executor:
            rows = list(executor.map(lambda item: checked(item, old_entries.get(item["key"], {}), token), entries))
    rows = sorted(coalesce(rows), key=lambda row: row["key"])
    counts = {}
    for row in rows:
        status = row["status"]
        counts[status] = counts.get(status, 0) + 1
    report = {"schema_version": 1, "generated_at": now(), "summary": counts, "entries": rows}
    write_atomic(args.output, report)
    print(f"{len(rows)} repositories and Hub entries, {sum(len(item['references']) for item in rows)} references")
    print(", ".join(f"{key}: {value}" for key, value in sorted(counts.items())))
    return int(args.strict and any(row.get("errors") for row in rows))


if __name__ == "__main__":
    sys.exit(main())
