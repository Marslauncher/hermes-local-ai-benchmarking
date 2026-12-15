"""Stage a pinned, data-only EXL3 model on Windows."""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import Request, urlopen


REPO = "Mia-AiLab/Qwen4-35B-A3B-EXL3-v2-16GB"
REVISION = "6866645ee44b889c9a417d84dd586057f53d7ca3"
FILES = (
    "config.json",
    "generation_config.json",
    "tokenizer_config.json",
    "tokenizer.json",
    "tiktoken.model",
    "model.safetensors.index.json",
    "quantization_config.json",
    "model-00001-of-00002.safetensors",
    "model-00002-of-00002.safetensors",
    "ngram_embedding.safetensors",
)
WEIGHT_HASHES = {
    "model-00001-of-00002.safetensors": "fc905b4b9fa552e844afdf670859df00068c1de74ed56b6f460fa26cf41a1b6d",
    "model-00002-of-00002.safetensors": "a159b427445ea7ac97945b6b4a24e5277a2920cd34c7af02d892979f95f4aac5",
    "ngram_embedding.safetensors": "af10c94748985f4458b7cf656f3aba6416d189ec3e8c4cb0534db2a479b5627d",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch_ranges(helper_path, url, temporary, size, expected):
    spec = importlib.util.spec_from_file_location("hermes_pinned_ranges", helper_path)
    if spec is None or spec.loader is None:
        raise ValueError("The supplied range helper has no Python loader")
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    helper.WORKERS = 4

    # Reuse the full chunks already written by the original sequential transfer.
    directory = temporary.with_suffix(".ranges")
    directory.mkdir(exist_ok=True)
    if temporary.exists():
        with temporary.open("rb") as current:
            complete_bytes = min(temporary.stat().st_size, size)
            for offset in range(0, complete_bytes, helper.CHUNK_SIZE):
                length = min(helper.CHUNK_SIZE, size - offset)
                if offset + length > complete_bytes:
                    break
                chunk = directory / f"{offset:013d}.range"
                if chunk.exists() and chunk.stat().st_size == length:
                    current.seek(offset + length)
                    continue
                scratch = chunk.with_suffix(".seed")
                scratch.write_bytes(current.read(length))
                scratch.replace(chunk)
    helper.fetch(url, temporary, size, expected)


def fetch(filename, data, directory):
    target = directory / filename
    temporary = target.with_suffix(target.suffix + ".partial")
    expected = data.get("lfs", {}).get("sha256")
    size = data["size"]
    verified_by_helper = False
    if not target.exists():
        print(f"Downloading {filename} ({size} bytes)", flush=True)
        link = f"https://huggingface.co/{REPO}/resolve/{REVISION}/{filename}?download=true"
        if not temporary.exists() or temporary.stat().st_size != size:
            helper = os.environ.get("HERMES_EXL3_RANGE_HELPER")
            if helper and expected and size >= 2**30:
                fetch_ranges(helper, link, temporary, size, expected)
                verified_by_helper = True
            else:
                subprocess.run(
                    ["curl.exe", "--fail", "--location", "--retry", "3", "--retry-delay", "2",
                     "--connect-timeout", "20", "--silent", "--show-error", "--limit-rate", "64M",
                     "--continue-at", "-", "--output", str(temporary), link],
                    check=True,
                )
    check = target if target.exists() else temporary
    if check.stat().st_size != size:
        raise ValueError(f"Size mismatch for {filename}")
    observed = expected if verified_by_helper else digest(check)
    if expected and observed != expected:
        raise ValueError(f"SHA-256 mismatch for {filename}")
    if not expected:
        content = check.read_bytes()
        git_digest = hashlib.sha1(
            f"blob {len(content)}\0".encode() + content, usedforsecurity=False
        ).hexdigest()
        if git_digest != data["blobId"]:
            raise ValueError(f"Pinned Git object mismatch for {filename}")
    if check != target:
        temporary.replace(target)
    print(f"Verified {filename}: {observed}", flush=True)
    return {"file": filename, "bytes": size, "sha256": observed}


def main():
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    url = f"https://huggingface.co/api/models/{REPO}/revision/{REVISION}?blobs=true"
    request = Request(url, headers={"User-Agent": "Hermes-local-model-benchmark/1.0"})
    with urlopen(request, timeout=40) as response:
        info = json.load(response)
    if info["sha"] != REVISION:
        raise ValueError("Unexpected Hugging Face revision")
    manifest = {data["rfilename"]: data for data in info["siblings"]}
    for filename, expected in WEIGHT_HASHES.items():
        if manifest[filename]["lfs"]["sha256"] != expected:
            raise ValueError(f"Unexpected pinned shard checksum for {filename}")
    remaining = sum(manifest[name]["size"] for name in FILES if not (directory / name).exists())
    if shutil.disk_usage(directory).free < remaining + 5 * 2**30:
        raise OSError("Need enough local disk for remaining files plus 5 GiB of working space")
    receipts = [fetch(name, manifest[name], directory) for name in FILES]
    receipt = {"repository": REPO, "revision": REVISION, "verified_files": receipts}
    (directory / "verified.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("Pinned files verified.", flush=True)


if __name__ == "__main__":
    main()
