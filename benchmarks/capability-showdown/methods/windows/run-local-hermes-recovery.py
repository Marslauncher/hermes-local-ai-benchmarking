#!/usr/bin/env python3
"""Run the same synthetic capability suite through actual isolated Windows Hermes agents."""
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import argparse
import hashlib
import json
import msvcrt
import os
from pathlib import Path
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import threading
import time
from urllib.request import Request, ProxyHandler, build_opener
import zipfile

BASE = Path(os.environ.get("CAPABILITY_WINDOWS_BASE", str(Path(os.environ["LOCALAPPDATA"]) / "HermesBench")))
BROOT = Path(os.environ.get("CAPABILITY_WINDOWS_SECONDARY", str(BASE)))
ROOT = Path(__file__).resolve().parent
SUITE = ROOT / "suite"
CONTEXT = 65536
DEADLINE = 7200
OUTER = DEADLINE + 120
MAX_TURNS = 64
CONTINUE_FROM = None
ALIAS = "local-capability-showdown"
WEB = build_opener(ProxyHandler({}))
ARCH = {
    "minicpm5-15b": ("MiniCPM5-15B-A2.5B-Q8_0.gguf", 15971711008, "ae49af3be3980a40dd8761b9674e73b1324ff1e51afe25044ae3480eb2180f03", "b88a7997e986940c7c55bb6f584ff73d2322ae66"),
    "lfm25-24b": ("LFM2.5-24B-A2B-QAD-Q4_0.gguf", 13578190880, "d1c03f73ecaf61017d70419eec9e5dc0b05d50ae26c23d522829b934fbabf8a5", "d790f111166905bfb36a81e12a403701ac23a1ca"),
    "self-forge-35b": ("SelfForge-35B-gen3.2-Q4_K_M.gguf", 36078191840, "cf5c27a9c58bbeb81757fb7b149936f2bd8103412392b88953aca8391a171f7e", "7bad7ad6fdcc9b4e78c652d69016644efc3ee17d"),
}
RESULT_FILES = {
    "coding": ("reconcile.py", "test_reconcile.py"),
    "agentic": ("report.json", "actions.jsonl", "state.json"),
    "websearch": ("report.json", "search-events.jsonl"),
    "troubleshooting": ("report.json",),
    "image_generation": ("artwork.svg", "native-image.png", "image-backend.json"),
    "dashboards": ("dashboard.html",),
    "object_design": ("design.json",)
}


def now():
    return datetime.now(timezone.utc).isoformat()


def write(path, obj):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    temp.replace(path)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(path, length, sha):
    if path.stat().st_size != length or digest(path) != sha:
        raise RuntimeError("Artifact does not match pinned bytes: " + path.name)


def verify_sha(path, sha):
    if digest(path) != sha:
        raise RuntimeError("Artifact does not match pinned hash: " + path.name)


def get_json(endpoint, suffix):
    with WEB.open(Request(endpoint + suffix), timeout=3) as f:
        return json.load(f)


def snapshot():
    fields = ("memory.free", "utilization.gpu", "temperature.gpu")
    raw = subprocess.check_output(["nvidia-smi.exe", "--query-gpu=" + ",".join(fields), "--format=csv,noheader,nounits"], text=True, timeout=10)
    return dict(zip(fields, (float(v.strip()) for v in raw.strip().split(",")), strict=True))


def ram():
    return int(float(subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1024"], text=True, timeout=15).strip()))


def terminate(proc):
    if proc and proc.poll() is None:
        subprocess.run(["taskkill.exe", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=20)
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=10)


def free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def qwen_route(host, port, model_dir):
    if host == "A":
        base = BASE / "qwen4-fast-dec17"
        weights = base / "models"
        runtime = base / "qwen4-v041"
        py = base / "bench-venv/Scripts/python.exe"
    else:
        base = BROOT / "dec17-qwen4-fast"
        weights = base
        runtime = base / "runtime-v0.4.1"
        py = next((p for p in (base / "bench-venv/Scripts/python.exe", base / "venv/Scripts/python.exe", BASE / "qwen4-fast-dec17/bench-venv/Scripts/python.exe") if p.is_file()), Path(sys.executable))
    target = weights / "ud_iq4_xs/qwen4_ud_iq4xs.q4iq"
    ple = weights / ("iq3_xxs/Qwen4-35B-A3B-ngram-IQ4_NL.gguf" if host == "A" else "control-stock-gguf/Qwen4-35B-A3B-UD-IQ4_XS-00002-of-00002.gguf")
    draft = weights / "iq3_xxs/dflash2_q4.q4iq"
    tok = weights / "tokenizer-compat"
    engine = runtime / "qwen4_fast_iq.exe"
    bridge = base / "dec18-native/serve-v041.py"
    verify(target, 20583333184, "a2d33a36cbafb7a7fc976e791622df6212c0ec713a7e38b07f48347726998633")
    verify(ple, 11520258240, "419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4")
    verify(draft, 421546496, "315ed661c82d1be9ca05885bb631689ac075f2e732137939a26d355168d4d208")
    verify_sha(engine, "f36181f77a782c1fddacaa177723b43a243e850269f8c0105814cf14f3b63d98")
    verify_sha(bridge, "de92cf9c2ef988b1737b78c0f0f2849824665932bf694d901c73e2ab0ae7a3fc")
    verify(tok / "tokenizer.json", 13305274, "acfb8b5f1aefe5b6705cb33f4bd82e0525efcd6c26658f26a15397696983262e")
    jinja = tok / "chat_template.jinja"
    if hashlib.sha1(f"blob {jinja.stat().st_size}\0".encode() + jinja.read_bytes()).hexdigest() != "b197b4ac286fe3d94b5958305738eb4467f7fd0c":
        raise RuntimeError("Tokenizer template differs")
    engine_args = [str(engine), "--model", str(target), "--ple-gguf", str(ple), "--dflash", str(draft),
                   "--max-seq", str(CONTEXT), "--kv", "int8", "--prefix-cache-slots", "4",
                   "--ple-io", "ram", "--vram-reserve-mb", "768", "--serve-stdin"]
    command = [str(py), "-B", "-u", str(bridge), "--host", "127.0.0.1", "--port", str(port),
               "--models-dir", str(weights), "--tokenizer", str(tok), "--track", "ud_iq4_xs",
               "--max-seq", str(CONTEXT), "--kv", "int8", "--mode", "hybrid", "--model-id", ALIAS,
               "--reasoning-effort", "high", "--thinking-budget", "0", "--max-tokens", str(CONTEXT),
               "--allow-sampling", "--engine-cmd", subprocess.list2cmdline(engine_args)]
    env = {"PATH": str(engine.parent) + os.pathsep + os.environ["PATH"]}
    if host == "B":
        env["PYTHONPATH"] = str(base / "dec9-vendor")
    meta = {"runtime": "qwen4_fast v0.4.1 hybrid DFlash2", "model_revision": "19470ce0e2f23c891123b288879d9396980a437e", "runtime_revision": "647a9a616fe119fe7f925e8bbd88ac7c405d5cf4", "reasoning_effective": "High alias of requested Medium (bridge)", "quant": "packed UD-IQ4_XS", "placement": "CUDA experts + host PLE/embedding/codebooks", "kv": "INT8", "context_tokens": CONTEXT}
    return command, bridge.parent, env, meta


def llama_route(model, host, port, model_dir):
    root = (BASE if host == "A" else BROOT) / "architecture-sweep-b13435"
    name, length, sha, revision = ARCH[model]
    weights = root / "models" / name
    if model == "self-forge-35b":
        weights = BASE / "cuda-dec14/weights" / name
        exe = BASE / "cuda-dec14/runtime-b13265-cuda124/llama-server.exe"
        runtime = "llama.cpp b13265 CUDA 12.4"
        runtime_rev = "d6d4bb970bfc78caa05259f73641d686e9ab1afc"
        flags = ["-ngl", "all", "--fit", "on", "--fit-target", "2048", "-ot", "per_layer_token_embd=CPU", "--n-cpu-moe", "26", "--load-mode", "none", "--lazy-mode", "off"]
        placement = "CUDA + host PLE, 26 CPU expert layers"
        quant = "Q4_K_M"
    else:
        exe = root / "runtime/llama-server.exe"
        verify_sha(exe, "5112dd775d8689f0fb4383c5353db9ac1e652ef98639b82b508fc306df721c4e")
        runtime = "llama.cpp b13435 CUDA 12.4"
        runtime_rev = "0c93da0d76cbbb62489684e048407cfeff73bd31"
        flags = ["-ngl", "all", "--fit", "off", "--load-mode", "none", "--lazy-mode", "off", "-ot", r"^token_embd\.weight$=CUDA0", "-t", "16", "--spec-type", "none", "--log-verbosity", "5"]
        if model == "minicpm5-15b":
            flags.extend(["--min-p", "0", "--temp", "1", "--top-p", "0.95"])
        placement = "full CUDA requested"
        quant = "Q8_0" if model == "minicpm5-15b" else "QAD Q4_0"
    verify(weights, length, sha)
    command = [str(exe), "-m", str(weights), "--host", "127.0.0.1", "--port", str(port),
               "--alias", ALIAS, "--ctx-size", str(CONTEXT), "--parallel", "1", "--jinja",
               "--flash-attn", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--device", "CUDA0",
               "-b", "512", "-ub", "256", "--no-webui", *flags]
    meta = {"runtime": runtime, "runtime_revision": runtime_rev, "runtime_exe_sha256": digest(exe),
            "model_revision": revision, "quant": quant, "placement": placement, "kv": "Q8_0", "context_tokens": CONTEXT,
            "reasoning_effective": "Always-thinking, effort unsupported" if model == "lfm25-24b" else "Medium requested, provider effective effort unverified"}
    return command, exe.parent, {"LLAMA_MOE_CACHE_IN_GRAPH": "0"}, meta


def deepseek_route(port, model_dir):
    base = BROOT / "deepseek-1214"
    side = base / "admission-20261215-evening/sidecar"
    candidate = side / "http/candidate-dsml-v41-native-bounded-20261216-evening"
    source = candidate / "source"
    engine = base / "engine/abyss.exe"
    pack = base / "model/abyss-1.3.266-sidecar"
    verify_sha(engine, "f56a558d84e7c1dffa5fc7ddbdefbbf21ed28c396139e52e24c6bf4a0785cc08")
    verify_sha(source / "serve/frontend.py", "78fedb94764c165898e46d1f5cff1aecf40a8b42401b0a54df92a6bb22674ee6")
    verify_sha(source / "serve/server.py", "402fd74aacefc3cb41503b0695df19ac6116ce35736e2e40adfcc7866b82a003")
    receipt = json.loads((side / "pack-receipt.json").read_text(encoding="utf-8-sig"))
    for name, sha in receipt["sidecar_sha256"].items():
        verify_sha(pack / name, sha)
    shards = list((base / "model").glob("*.gguf"))
    if len(shards) != 7 or sum(p.stat().st_size for p in shards) != 222878765884:
        raise RuntimeError("DeepSeek preflight: all seven verified staged shards required")
    cfg = {"exe": str(engine), "cwd": str(model_dir), "log": str(model_dir / "engine.private.log"),
           "tokenizer": str(pack / "tokenizer"), "model_name": ALIAS, "gpu": [0],
           "args": ["--glm-pack", str(pack), "--max-context", str(CONTEXT), "--prefill", "auto", "--vram-reserve-mib", "2560"],
           "sampling": {"seed": 42}, "thinking_budget": 256,
           "env": {"STRATA_GLM_RAM_GB": "48", "STRATA_GLM_USAGE": "0"}}
    config = model_dir / "engine.private.json"
    write(config, cfg)
    command = [sys.executable, "-B", "-s", str(source / "serve/server.py"), "--engine", "strata",
               "--config", str(config), "--host", "127.0.0.1", "--port", str(port)]
    env = {"PYTHONPATH": os.pathsep.join(map(str, (candidate / "deps", side / "deps"))),
           "PYTHONNOUSERSITE": "1", "MAYA_UPDATE_CHECK": "0", "STRATA_GLM_RAM_GB": "48", "STRATA_GLM_USAGE": "0"}
    meta = {"runtime": "Abyss v1.3.266 isolated DSML fix", "runtime_revision": "b69a647e8642e1c2ffadac2d34029c190a7698a6", "model_revision": "fa6c9f4c3e5963f9242eb331b457d9f6e44e0baa",
            "quant": "GSQ-RCO-IQ2_XXS + Q3_K Engram", "placement": "GPU + RAM + staged SSD experts", "context_tokens": CONTEXT,
            "reasoning_effective": "Medium requested; server thinking budget 256 tokens (prior qualified bounded configuration)"}
    return command, model_dir, env, meta


def hermes_entry(host):
    hermes = shutil.which("hermes.exe")
    if not hermes:
        raise RuntimeError("Windows Hermes CLI unavailable")
    source = Path(hermes).resolve().parent.parent / "hermes-agent"
    ptr = BASE / "cuda-dec14/hermes-python.ready" if host == "A" else BROOT / "architecture-sweep-b13435/native-runner/hermes-python.ready"
    py = Path(ptr.read_text(encoding="ascii").strip())
    if not py.is_file() or not (source / "hermes_cli/main.py").is_file():
        raise RuntimeError("Previously validated isolated Hermes dependency environment unavailable")
    smoke = ROOT / "overlay-smoke.json"
    overlay = ROOT / "hermes-source-overlay"
    if smoke.is_file() and json.loads(smoke.read_text()).get("pass") is True:
        archive = ROOT / "hermes-source-519585b.tar.gz"
        verify_sha(archive, "104981fb5bd641db455e4de18bae1262b03659a6b650d96672b5f90a5ebd55c0")
        verify_sha(overlay / "hermes_cli/main.py", "8c90ca0f742ec4062c904d31bc12dd92695fa821f8ecc1e00c5d8b6152ede9f4")
        verify_sha(overlay / "agent/chat_completion_helpers.py", "356ff108ce7bec50cdcf6bffea1534f48155f1424bf11975772bdece10ea3f74")
        source = overlay
        revision = "519585b780c9f94c7b128702f645b0b8ea858447"
    else:
        revision = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True, timeout=12).strip()
    deps = subprocess.check_output([str(py), "-B", "-c", "import sys,openai;print(sys.version.split()[0]+' '+openai.__version__)"], text=True, timeout=15).strip().split()
    return [str(py), "-B", "-m", "hermes_cli.main"], source, revision, {"hermes_python":deps[0],"hermes_openai_sdk":deps[1],"hermes_overlay":source==overlay}


def events(path):
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            yield value


def usage(state, final):
    data = final.get("tokens") or {}
    if not isinstance(data, dict):
        data = {}
    count = {k: data.get(k) or data.get(k.replace("_tokens", "")) for k in ("input_tokens", "output_tokens", "reasoning_tokens", "cache_read_tokens")}
    count["usage_source"] = "Hermes final event" if count.get("output_tokens") is not None else "not reported"
    if state.is_file():
        last_error = None
        # Windows WAL handles can remain locked briefly after a bounded taskkill.
        # The telemetry read must never turn a real model timeout into lane-wide admission failure.
        for i in range(5):
            try:
                with sqlite3.connect(state.resolve().as_uri() + "?mode=ro", uri=True, timeout=2) as db:
                    fields = {c[1] for c in db.execute("PRAGMA table_info(sessions)")}
                    available = [k for k in ("input_tokens","output_tokens","reasoning_tokens","cache_read_tokens","api_call_count") if k in fields]
                    if available:
                        count.update(dict(zip(available, db.execute("SELECT " + ", ".join(f"sum({k})" for k in available) + " FROM sessions").fetchone())))
                        count["usage_source"] = "Hermes session aggregate"
                return count
            except (sqlite3.Error, OSError) as e:
                last_error = str(e).splitlines()[0][:150]
                time.sleep(i+1)
        count["usage_collection_error"] = last_error
    return count


def provider_metrics(text, model):
    if model == "qwen4-35b":
        matches = re.findall(r"\[gen\]\s+(?:stream|sync|anthropic[^ ]*|responses[^ ]*)\s+prompt=(\d+)\s+comp=(\d+)\s+prefill=([\d.]+) tok/s\s+decode=([\d.]+) tok/s\s+accept=([\d.]+)x", text)
        rates = [(int(n), float(t)) for _, n, _, t, _ in matches if float(t) > 0]
    elif model != "deepseek-1214":
        decode_lines = "\n".join(line for line in text.splitlines() if "prompt eval time" not in line)
        matches = re.findall(r"eval time\s*=\s*[\d.]+\s*ms\s*/\s*(\d+)\s*tokens\s*\([^\n]+?([\d.]+)\s*tokens per second\)", decode_lines)
        rates = [(int(n), float(t)) for n, t in matches if float(t) > 0]
    else:
        rates = []
    return {"provider_decode_requests": len(rates), "provider_completed_output_tokens":sum(n for n,_ in rates) if rates else None, "decode_tok_s": round(sum(n for n, _ in rates) / sum(n/t for n,t in rates), 3) if rates else None}


def export_case(model_dir, case_id, result):
    out = model_dir / case_id
    rec_path = out / "receipt.json"
    write(rec_path, result)
    # Only checked synthetic artifacts are exported. No Hermes homes, logs or credentials.
    zip_path = model_dir / (case_id + ".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(rec_path, "receipt.json")
        final_answer = out / "final-answer.txt"
        if final_answer.is_file():
            z.write(final_answer, "final-answer.txt")
        for name in RESULT_FILES[case_id]:
            p = out / "case" / name
            if p.is_file() and not p.is_symlink() and p.stat().st_size <= 1024*1024 and p.resolve().is_relative_to((out/"case").resolve()):
                z.write(p, "case/" + name)
    import base64
    b64 = base64.b64encode(zip_path.read_bytes()).decode("ascii")
    (model_dir / (case_id + ".b64")).write_text("\n".join(b64[i:i+2000] for i in range(0,len(b64),2000))+"\n", encoding="ascii")
    print("CASE_READY " + model_dir.name + " " + case_id + " " + str(len(b64)), flush=True)


def run_case(model, host, case_id, model_dir, endpoint, log_path, meta, launcher, source, revision, server):
    output = model_dir / case_id
    if (output / "receipt.json").exists():
        return
    output.mkdir(parents=True, exist_ok=True)
    case = output / "case"
    home = output / "hermes"
    prior = None
    prior_usage = {}
    resume_id = None
    if CONTINUE_FROM:
        previous = ROOT / CONTINUE_FROM / model / case_id
        prior = json.loads((previous / "receipt.json").read_text(encoding="utf-8"))
        # The gateway resumes a frozen launch policy. Retain the original isolated profile,
        # root session, case cwd and local server port instead of overriding them.
        home = previous / "hermes"
        case = previous / "case"
        shutil.copytree(case, output / "first-pass-case-copy", ignore=shutil.ignore_patterns("__pycache__"))
        old_db = home / "state.db"
        with sqlite3.connect(old_db.resolve().as_uri() + "?mode=ro", uri=True, timeout=5) as old_db_conn:
            root_session=old_db_conn.execute("SELECT id FROM sessions WHERE parent_session_id IS NULL ORDER BY started_at ASC LIMIT 1").fetchone()
            if not root_session:
                raise RuntimeError("Original native Hermes root session unavailable for continuation")
            resume_id=root_session[0]
            with sqlite3.connect(output / "first-pass-state.sqlite") as backup:
                old_db_conn.backup(backup)
        prior_usage=usage(home/"state.db", {})
    else:
        home.mkdir()
        shutil.copytree(SUITE / "cases" / case_id, case, ignore=shutil.ignore_patterns("__pycache__"))
    route = {"provider": "custom", "base_url": endpoint + "/v1", "api_mode": "chat_completions", "api_key": "local-bench", "fallback_providers": []}
    completion = {"max_tokens": 32768}
    cfg = {"providers": {"custom": {"base_url": route["base_url"], "extra_body": completion,
                                  "request_timeout_seconds": DEADLINE, "stale_timeout_seconds": DEADLINE}},
           "model": {**route, "default": ALIAS, "context_length": CONTEXT}, "agent": {"reasoning_effort": "medium", "run_budget_seconds": DEADLINE, "max_turns": MAX_TURNS},
           "delegation": {**route, "model": ALIAS, "backend": "default", "max_concurrent_children": 1, "max_iterations": MAX_TURNS,
                          "child_timeout_seconds": DEADLINE, "request_overrides": {"extra_body": completion}},
           "terminal": {"backend": "local"}, "platform_toolsets": {"cli": ["terminal", "file"]}, "fallback_providers": [], "mcp_servers": {}, "plugins": {"enabled": []}, "gateway": {"unmanaged_idle_exit_seconds": 30}}
    if not prior:
        write(home / "config.yaml", cfg)
    else:
        existing=json.loads((home/"config.yaml").read_text(encoding="utf-8"))
        if existing.get("model",{}).get("base_url") != endpoint + "/v1":
            raise RuntimeError("Continuation must retain original isolated provider endpoint")
    keys = ("PATH", "PATHEXT", "SYSTEMROOT", "SYSTEMDRIVE", "COMSPEC", "WINDIR", "USERPROFILE", "TEMP", "TMP",
            "APPDATA", "LOCALAPPDATA", "HOMEDRIVE", "HOMEPATH", "USERNAME", "NUMBER_OF_PROCESSORS")
    env = {k: os.environ[k] for k in keys if k in os.environ}
    env.update(HERMES_HOME=str(home), HERMES_INSTALL_STATE_DIR=str(home / "install-state"), HERMES_DISABLE_LAZY_INSTALLS="1",
               PYTHONPATH=str(source), NO_PROXY="127.0.0.1,localhost", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
               PATH=str(Path(sys.executable).parent)+os.pathsep+env["PATH"])
    tools = "file,terminal,delegation" if case_id == "agentic" else "file,terminal"
    query = case / "prompt.txt"
    if resume_id:
        query = output / "continuation.txt"
        query.write_text("Continue the original synthetic capability benchmark in the SAME isolated case directory. Inspect existing output files and action/search audit only as needed, and complete the missing original deliverable or final summary. Preserve supplied input fixtures. Do not repeat already completed modifying actions or alter any audit file manually. Original task requirements remain in prompt.txt. Give the final summary once the requested artifacts are complete.", encoding="utf-8")
        # Resume retains the original gateway policy. Do not pass creation flags.
        cmd = [*launcher,"chat","--cli","--oneshot","--format","stream-json","--resume",str(resume_id),"--query-file",str(query)]
    else:
        cmd = [*launcher, "chat", "--cli", "--oneshot", "--ignore-rules", "--format", "stream-json", "--in", str(case),
               "--reasoning", "medium", "--max-turns", str(MAX_TURNS), "-t", tools, "--query-file", str(query)]
    # A forcibly stopped gateway can mark the last admission unknown. Acknowledge it
    # using its supported control command before resuming; the lost input is not replayed.
    # This operates only on the suite's isolated profile, already backed up above.
    recovery_control_wall_s = None
    if resume_id:
        control_started = time.monotonic()
        with (output / "discard-lost-turn.private.log").open("wb") as control_log:
            ack = subprocess.run([*launcher, "sessions", "discard", str(resume_id), "--yes"],
                                 env=env, cwd=case, stdout=control_log, stderr=subprocess.STDOUT, timeout=90)
        recovery_control_wall_s = round(time.monotonic() - control_started, 3)
        if ack.returncode != 0:
            raise RuntimeError("Hermes native lost-turn acknowledgement failed")
    offset = log_path.stat().st_size
    started_utc = now()
    started = time.monotonic()
    exit_code = None
    timed_out = False
    with (output / "events.private.jsonl").open("wb") as stdout, (output / "hermes.private.log").open("wb") as stderr:
        proc = subprocess.Popen(cmd, env=env, cwd=case, stdout=stdout, stderr=stderr)
        try:
            exit_code = proc.wait(timeout=OUTER)
        except subprocess.TimeoutExpired:
            timed_out = True
            terminate(proc)
    elapsed = round(time.monotonic() - started, 3)
    stream = list(events(output / "events.private.jsonl"))
    final = next((e for e in reversed(stream) if e.get("type") == "result"), {})
    counts = Counter(e.get("name", "unknown") for e in stream if e.get("type") == "tool_use")
    tool_results = [e for e in stream if e.get("type") == "tool_result"]
    totals = usage(home / "state.db", final)
    cumulative_usage = dict(totals)
    if prior:
        current_counts = counts.copy()
        counts.update(prior.get("tool_calls") or {})
        if prior_usage.get("output_tokens") is not None and totals.get("output_tokens") is not None and totals.get("output_tokens") >= prior_usage.get("output_tokens"):
            for key in ("input_tokens","output_tokens","reasoning_tokens","api_call_count","cache_read_tokens"):
                if isinstance(totals.get(key), (int,float)) and isinstance(prior_usage.get(key),(int,float)):
                    totals[key]=max(0,totals[key]-prior_usage[key])
            totals["usage_source"]="Additional usage from cumulative copied Hermes session delta"
    with log_path.open("rb") as handle:
        handle.seek(offset)
        server_text = handle.read().decode("utf-8", errors="replace")
    result = {"model_id": model, "category": case_id, "host": "Windows 3090 "+host, **meta, "hermes_revision": revision,
              "started_utc": started_utc, "status": "timeout" if timed_out else "complete" if exit_code == 0 and bool(final) and final.get("exit_code", 0) == 0 else "incomplete",
              "score": None, "wall_s": elapsed, "cli_exit_code": exit_code, "reasoning_requested": "Medium", "run_budget_s": DEADLINE, "max_turns": MAX_TURNS, "requested_max_tokens": None if prior else 32768,
              "tool_calls": dict(counts), "tool_errors": sum(bool(e.get("is_error")) for e in tool_results),
              "visible_final_answer": bool(str(final.get("text", "")).strip()), "generated_artifacts": [x for x in RESULT_FILES[case_id] if (case/x).is_file()],
              **totals, **provider_metrics(server_text, model)}
    result["e2e_tok_s"] = round(totals["output_tokens"] / elapsed,3) if totals.get("output_tokens") else None
    if totals.get("output_tokens") is None and result.get("provider_completed_output_tokens"):
        result["provider_e2e_lower_bound_tok_s"] = round(result["provider_completed_output_tokens"]/elapsed,3)
    if final.get("exit_code") is not None:
        result["final_event_exit_code"] = final["exit_code"]
    result["server_still_ready"] = server.poll() is None
    if prior:
        # Actual continuation artifacts remain separately exportable. The pre-continuation files and
        # SQLite snapshot are preserved above. First-pass receipts/logs remain untouched.
        shutil.copytree(case, output / "case", ignore=shutil.ignore_patterns("__pycache__"))
        prior_wall=prior.get("wall_s")
        cum_wall=round(prior_wall+elapsed,3) if isinstance(prior_wall,(int,float)) else None
        cum_out=cumulative_usage.get("output_tokens")
        result.update(run_scope="native continuation of first-pass isolated Hermes root session", continuation_from=CONTINUE_FROM,
                      additional_budget_s=DEADLINE, continuation_outer_timeout_s=OUTER, frozen_policy_retained=True, additional_tool_calls=dict(current_counts), cumulative_wall_s=cum_wall,
                      cumulative_input_tokens=cumulative_usage.get("input_tokens"), cumulative_output_tokens=cum_out,
                      cumulative_api_call_count=cumulative_usage.get("api_call_count"), prior_session_usage=prior_usage,
                      cumulative_e2e_tok_s=round(cum_out/cum_wall,3) if cum_out and cum_wall else None,
                      continuation_prompt_sha256=digest(query), recovery_control_wall_s=recovery_control_wall_s,
                      lost_turn_control="Hermes sessions discard only unknown admissions; transcript and filesystem retained")
    answer = str(final.get("text", "")).strip()
    if answer and len(answer.encode("utf-8")) < 1048576:
        # Synthetic final summaries can mention their case root; redact local paths.
        answer = answer.replace(str(case), "<case>").replace(str(home), "<private-profile>")
        if not re.search(r"(?i)(?:[A-Z]:\\Users\\|\bsk-[a-z0-9_-]{12,}|Bearer\s+[a-z0-9_.-]{12,})", answer):
            (output / "final-answer.txt").write_text(answer, encoding="utf-8")
    export_case(model_dir, case_id, result)


def run_model(model, host, cases, run_dir):
    model_dir = run_dir / model
    model_dir.mkdir(exist_ok=True)
    log = model_dir / "server.private.log"
    if CONTINUE_FROM:
        from urllib.parse import urlparse
        ports={urlparse(json.loads((ROOT/CONTINUE_FROM/model/c/"hermes/config.yaml").read_text(encoding="utf-8"))["model"]["base_url"]).port for c in cases}
        if len(ports)!=1:
            raise RuntimeError("Continuation cases have different frozen provider ports")
        port=ports.pop()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1",port))
    else:
        port = free_port()
    endpoint = f"http://127.0.0.1:{port}"
    start = time.monotonic()
    status = {"model_id": model, "host": "Windows 3090 "+host, "started_utc": now()}
    server = None
    monitor = None
    stop = threading.Event()
    guard = []
    try:
        gpu = snapshot()
        free_ram = ram()
        status.update(gpu_before=gpu, ram_before_mib=free_ram)
        if gpu["memory.free"] < 22500 or gpu["utilization.gpu"] > 12 or free_ram < (65536 if model == "deepseek-1214" else 32768 if model in ("qwen4-35b", "self-forge-35b") else 16384):
            raise RuntimeError("Insufficient idle RTX 3090 admission headroom")
        command, cwd, extra_env, meta = qwen_route(host, port, model_dir) if model == "qwen4-35b" else deepseek_route(port, model_dir) if model == "deepseek-1214" else llama_route(model, host, port, model_dir)
        status.update(meta)
        # Whitelist ordinary environment rather than exporting authenticated provider secrets.
        env = {k: os.environ[k] for k in ("PATH","PATHEXT","SYSTEMROOT","SYSTEMDRIVE","COMSPEC","WINDIR","USERPROFILE","TEMP","TMP","APPDATA","LOCALAPPDATA","USERNAME","NUMBER_OF_PROCESSORS") if k in os.environ}
        env.update(CUDA_VISIBLE_DEVICES="0", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1", PYTHONUNBUFFERED="1", **extra_env)
        with log.open("wb") as stream:
            server = subprocess.Popen(command, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT)
            def observe():
                while not stop.wait(5):
                    try:
                        g = snapshot()
                        memory = ram()
                        if g["memory.free"] < 512 or g["temperature.gpu"] > 82 or memory < 14336:
                            guard.append("GPU temperature, VRAM or RAM guard reached")
                            terminate(server)
                            return
                    except (OSError, subprocess.SubprocessError):
                        continue
            monitor = threading.Thread(target=observe, daemon=True)
            monitor.start()
            limit = time.monotonic() + 180
            ready = False
            while time.monotonic() < limit and server.poll() is None:
                try:
                    models = get_json(endpoint, "/v1/models")
                    ready = any(row.get("id") == ALIAS for row in models["data"])
                    if ready and model == "deepseek-1214":
                        ready = get_json(endpoint, "/health").get("status") == "ok"
                    if ready and model == "qwen4-35b":
                        ready = get_json(endpoint, "/v1/telemetry").get("status") == "ok"
                    if ready:
                        break
                except (OSError, ValueError, KeyError):
                    pass
                time.sleep(2)
            if not ready:
                raise RuntimeError("Private server did not become ready")
            status.update({"status":"ready", "startup_and_verification_s": round(time.monotonic()-start,3), "gpu_loaded":snapshot(), "ram_loaded_mib":ram()})
            write(model_dir / "route.json", status)
            launcher, source, revision, deps = hermes_entry(host)
            meta.update(deps)
            for case_id in cases:
                if server.poll() is not None:
                    raise RuntimeError("Private inference engine exited before remaining cases")
                try:
                    run_case(model,host,case_id,model_dir,endpoint,log,meta,launcher,source,revision,server)
                except Exception as e:
                    out = model_dir / case_id
                    out.mkdir(exist_ok=True)
                    (out/"case").mkdir(exist_ok=True)
                    if not (out/"receipt.json").exists():
                        export_case(model_dir,case_id,{"model_id":model,"category":case_id,"host":"Windows 3090 "+host,**meta,
                                    "status":"blocked","score":None,"reasoning_requested":"Medium","error_type":type(e).__name__,
                                    "blocker":str(e).splitlines()[0][:300],"scope":"Per-case infrastructure error; subsequent cases continue if serving process remains live"})
                    status.setdefault("per_case_errors", []).append({"case":case_id,"error_type":type(e).__name__})
            status["status"] = "completed_cases"
    except Exception as e:
        status.update(status="blocked", error_type=type(e).__name__, error=str(e).splitlines()[0][:300])
        for case in cases:
            out = model_dir / case
            if not (out/"receipt.json").exists():
                out.mkdir(parents=True, exist_ok=True)
                (out/"case").mkdir(exist_ok=True)
                export_case(model_dir,case,{"model_id":model,"category":case,"host":"Windows 3090 "+host,"status":"blocked","score":None,
                            "reasoning_requested":"Medium","blocker":status["error"],"error_type":status["error_type"]})
    finally:
        stop.set()
        if monitor:
            monitor.join(timeout=20)
        terminate(server)
        # Release the private port before subsequent model starts.
        status["gpu_after"] = snapshot()
        status["guard"] = guard
        status["ended_utc"] = now()
        with socket.socket() as probe:
            status["listener_closed"] = probe.connect_ex(("127.0.0.1",port)) != 0
        write(model_dir / "route.json", status)
        print("MODEL_DONE "+model+" "+status["status"], flush=True)


def main():
    global DEADLINE, OUTER, MAX_TURNS, CONTINUE_FROM
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", choices=("A","B"), required=True)
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--cases", nargs="+", choices=tuple(RESULT_FILES), default=list(RESULT_FILES))
    parser.add_argument("--run-id", default="initial")
    parser.add_argument("--deadline", type=int, choices=(300,600,900,7200), default=7200)
    parser.add_argument("--max-turns", type=int, choices=(20,40,60,64), default=64)
    parser.add_argument("--continue-from")
    args = parser.parse_args()
    DEADLINE = args.deadline
    OUTER = DEADLINE + 120
    MAX_TURNS = args.max_turns
    CONTINUE_FROM = args.continue_from
    if CONTINUE_FROM and (not CONTINUE_FROM.isascii() or any(not(c.isalnum() or c in "-_") for c in CONTINUE_FROM)):
        raise ValueError("Invalid continuation source identifier")
    run_dir = ROOT / args.run_id
    run_dir.mkdir(exist_ok=True)
    lock_path = BASE / "cuda-dec14/runner.lock"
    with lock_path.open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            for model in args.models:
                run_model(model,args.host,args.cases,run_dir)
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


if __name__ == "__main__":
    main()
