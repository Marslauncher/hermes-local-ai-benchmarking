#!/usr/bin/env python3
"""Stage the exact Hugging Face model files used by the optional benchmarks."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote


BENCHMARKS = Path(__file__).resolve().parent
MANIFEST = BENCHMARKS / "model-manifest.json"


def valid_file(path, artifact):
    if not path.is_file() or path.stat().st_size != artifact["size"]:
        return False
    if "sha256" in artifact:
        digest = hashlib.sha256()
        expected = artifact["sha256"]
    else:
        digest = hashlib.sha1(f'blob {artifact["size"]}\0'.encode(), usedforsecurity=False)
        expected = artifact["git_blob_sha1"]
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, lambda: digest).hexdigest() == expected


def download(assets, repository, revision, artifact):
    filename = artifact["path"]
    target = assets / "models" / repository.rsplit("/", 1)[1] / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    if valid_file(target, artifact):
        print(f"Verified existing {repository}/{filename}", flush=True)
        return
    url = f"https://huggingface.co/{repository}/resolve/{revision}/{quote(filename)}"
    print(f'Downloading {repository}/{filename} ({artifact["size"]:,} bytes)', flush=True)
    with tempfile.NamedTemporaryFile(prefix=f".{target.name}.", suffix=".part", dir=target.parent,
                                     delete=False) as temporary:
        partial = Path(temporary.name)
    try:
        subprocess.run(["curl", "-fLsS", "--retry", "2", "--connect-timeout", "15", "--max-time", "780",
                        "-o", str(partial), url], check=True, timeout=850)
        if not valid_file(partial, artifact):
            raise ValueError(f"Size or content digest mismatch for {repository}/{filename}")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    print(f"Verified {repository}/{filename}", flush=True)


def main():
    manifest = json.loads(MANIFEST.read_text())
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("group", choices=manifest)
    parser.add_argument("--assets", type=Path, default=BENCHMARKS.parent / ".bench-assets",
                        help="asset directory for downloaded models (default: repo/.bench-assets)")
    parser.add_argument("--plan", action="store_true", help="print revisions and sizes without downloading")
    args = parser.parse_args()
    entries = manifest[args.group]
    checker = BENCHMARKS / "source-watch" / "check-model-blacklist.py"
    for entry in entries:
        result = subprocess.run([sys.executable, str(checker), entry["repo"]], capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(f"Model admission refused for {entry['repo']}: {result.stdout.strip() or result.stderr.strip()}")
    if args.plan:
        for entry in entries:
            size = sum(artifact["size"] for artifact in entry["files"])
            print(f'{entry["repo"]}@{entry["revision"]}: {len(entry["files"])} files, {size:,} bytes')
        return
    with ThreadPoolExecutor(max_workers=2) as workers:
        jobs = [workers.submit(download, args.assets, entry["repo"], entry["revision"], artifact)
                for entry in entries for artifact in entry["files"]]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
