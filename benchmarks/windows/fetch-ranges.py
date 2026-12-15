#!/usr/bin/env python3
"""Download pinned Hugging Face blobs through bounded parallel byte ranges."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

CHUNK_SIZE = 128 * 1024 * 1024
WORKERS = 6


def fetch(url, partial, total, digest):
    if urlsplit(url).netloc != "huggingface.co":
        raise ValueError("Ranged fetch requires a pinned Hugging Face blob link.")
    chunks = [(offset, min(CHUNK_SIZE, total - offset)) for offset in range(0, total, CHUNK_SIZE)]
    directory = partial.with_suffix(".ranges")
    directory.mkdir(exist_ok=True)

    def path_for(offset):
        return directory / f"{offset:013d}.range"

    def pull(offset, size):
        path = path_for(offset)
        if path.exists() and path.stat().st_size == size:
            return
        target = path.with_suffix(".part")
        result = subprocess.run([
            "curl.exe", "--fail", "--silent", "--show-error", "--location", "--retry", "2", "--retry-delay", "2",
            "--connect-timeout", "20", "--max-time", "180", "--range", f"{offset}-{offset + size - 1}",
            "--max-filesize", str(size), "--output", str(target), "--write-out", "%{http_code}", url,
        ], capture_output=True, text=True, timeout=600)
        if result.returncode or result.stdout != "206" or target.stat().st_size != size:
            raise RuntimeError(f"Bytes {offset}-{offset + size - 1}: curl {result.returncode}, HTTP {result.stdout.strip()}")
        target.replace(path)

    with ThreadPoolExecutor(max_workers=WORKERS) as executor:
        active = [executor.submit(pull, offset, size) for offset, size in chunks]
        for completed, future in enumerate(as_completed(active), 1):
            future.result()
            if completed % 16 == 0 or completed == len(chunks):
                print(f"{partial.name}: {completed}/{len(chunks)} ranges fetched", flush=True)

    with partial.open("wb") as output:
        for offset, _ in chunks:
            with path_for(offset).open("rb") as source:
                shutil.copyfileobj(source, output, 8 * 1024 * 1024)
    with partial.open("rb") as reader:
        if hashlib.file_digest(reader, "sha256").hexdigest() != digest.lower():
            raise RuntimeError(f"Assembled digest mismatch for {partial.name}")
    for offset, _ in chunks:
        path_for(offset).unlink()
    directory.rmdir()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--sha256":
        with Path(sys.argv[2]).open("rb") as source:
            print(hashlib.file_digest(source, "sha256").hexdigest())
    else:
        fetch(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
