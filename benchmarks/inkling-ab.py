#!/usr/bin/env python3
"""Compare short-context Inkling decode on one Mac using staged model files."""

import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "model-manifest.json"


def staged_model(assets, entry):
    name = entry["repo"].rsplit("/", 1)[1]
    model = assets / "models" / name
    sizes = {item["path"]: item["size"] for item in entry["files"]}
    missing = [path for path, size in sizes.items() if not (model / path).is_file()
               or (model / path).stat().st_size != size]
    if missing:
        raise ValueError(f"{name} is still incomplete: {', '.join(missing)}")
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="mlx-dspark", help="mlx-dspark executable or PATH entry")
    parser.add_argument("--assets", type=Path, default=ROOT.parent / ".bench-assets")
    parser.add_argument("--results", type=Path, default=ROOT.parent / "benchmark-runs",
                        help="parent for a fresh result directory")
    parser.add_argument("--check", action="store_true", help="verify inputs and CLI flags without inference")
    parser.add_argument("--trials", type=int, choices=range(1, 6), default=3)
    parser.add_argument("--tokens", type=int, choices=range(32, 257), default=128, metavar="32..256")
    parser.add_argument("--timeout", type=int, default=300, help="per-draft timeout in seconds")
    args = parser.parse_args()
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        parser.error("Run this on an Apple Silicon Mac using native arm64 Python.")
    if not 1 <= args.timeout <= 900:
        parser.error("--timeout must be between 1 and 900 seconds.")
    try:
        entries = json.loads(MANIFEST.read_text())["inkling"]
        target, dflash = (staged_model(args.assets.resolve(), entry) for entry in entries)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    executable = shutil.which(args.cli)
    if executable is None:
        parser.error("Pass --cli /path/to/venv/bin/mlx-dspark with Inkling support.")
    env = os.environ.copy()
    env.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONUNBUFFERED="1")
    env.pop("MLX_DSPARK_TRUST_REMOTE_CODE", None)
    base = [executable, "benchmark"]
    try:
        help_output = subprocess.run(base + ["--help"], capture_output=True, text=True,
                                     check=True, timeout=20, env=env).stdout
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
        parser.error(f"mlx-dspark benchmark help failed: {error}")
    required_flags = ("--model", "--drafter", "--modes", "--caps", "--max-new-tokens",
                      "--trials", "--no-lookup-drafts", "--json")
    if not all(flag in help_output for flag in required_flags):
        parser.error("This mlx-dspark version lacks required benchmark flags.")
    if args.check:
        print("Staged weights and mlx-dspark benchmark flags verified.")
        return 0

    args.results.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="inkling-ab-", dir=args.results.resolve()))
    print(f"Results directory: {output}", flush=True)
    base += ["--model", str(target), "--caps", "auto", "--max-new-tokens", str(args.tokens),
             "--trials", str(args.trials), "--no-lookup-drafts"]
    failed = False
    for mode, drafter in (("dspark", target), ("dflash", dflash)):
        result_file = output / f"{mode}.json"
        log_file = output / f"{mode}.log"
        command = base + ["--modes", mode, "--drafter", str(drafter), "--json", str(result_file)]
        print(f"Running greedy baseline and {mode}. Log: {log_file}", flush=True)
        try:
            with log_file.open("w") as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT,
                               check=True, timeout=args.timeout, env=env)
            runs = json.loads(result_file.read_text())["runs"]
            if len(runs) != 2 or runs[0]["run"] != "baseline" or not runs[1]["run"].startswith(mode):
                raise ValueError("Expected one greedy and one speculative result.")
            for row in runs:
                print(f"  {row['run']}: {row['decode_tok_s']} decode tok/s, "
                      f"{row['tok_s']} end-to-end tok/s", flush=True)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired,
                OSError, ValueError, KeyError) as error:
            print(f"  {mode} did not complete: {error}. See {log_file}", flush=True)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
