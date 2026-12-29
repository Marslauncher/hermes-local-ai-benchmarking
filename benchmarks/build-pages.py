#!/usr/bin/env python3
"""Regenerate the GitHub Pages tables and evidence index from published results."""

import argparse
import csv
import html
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median
from urllib.parse import quote, unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
GITHUB = "https://github.com/Marslauncher/hermes-local-ai-benchmarking"
OUTPUT = ROOT / "docs/assets/benchmark-data.json"

# Method, reproduction scripts, and raw evidence remain in their original files.
SUITES = (
    {
        "id": "overview",
        "title": "Benchmark overview",
        "description": "The repository's headline results across both 48 GiB M5 Pro Macs.",
        "documents": ("README.md",),
        "methodology": "docs/local-ai-testing-and-deployment.md#shared-methodology",
        "scripts": (("Benchmark commands", "benchmarks/README.md"),
                    ("Deployment scripts", "scripts")),
        "results": (("Raw results", "results"),),
    },
    {
        "id": "fleet",
        "title": "Fleet benchmarks",
        "description": "Matched coding, diagnostics, fleet operations, storage, Hermes, and dashboard tasks.",
        "documents": ("docs/fleet-benchmarks.md",),
        "methodology": "docs/fleet-benchmarks.md#workloads-and-acceptance",
        "scripts": (("Fleet fixture runner", "benchmarks/fleet/run-fleet.py"),
                    ("Dashboard task and tests", "benchmarks/fleet-dashboard"),
                    ("Source version checker", "benchmarks/source-watch/check-sources.py")),
        "results": (("Fleet receipts", "results/fleet"),),
    },
    {
        "id": "architecture-sweep",
        "title": "Architecture and runtime sweep",
        "description": "Ranked Apple and RTX 3090 model candidates, runtime compatibility, pinned queue and current independent measurements.",
        "documents": ("docs/dec29-muse.md", "docs/dec28-m5.md", "docs/dec28-oxil.md", "docs/dec27-omlx-pair.md", "docs/dec26-runtime-followup.md", "docs/dec26-permalloy-context.md",
                      "docs/dec26-permalloy.md", "docs/architecture-sweep.md"),
        "methodology": "docs/architecture-sweep.md#matched-benchmark-protocol",
        "scripts": (("Apple runner", "benchmarks/architecture-sweep/run-apple-arms.py"),
                    ("December 18 Apple follow-up runner", "benchmarks/architecture-sweep/run-apple-followup.py"),
                    ("December 18 MLX A/B plan", "benchmarks/architecture-sweep/dec18-minicpm-mlx-ab.json"),
                    ("December 18 oMLX plans", "benchmarks/architecture-sweep/dec18-omlx086-plans.json"),
                    ("Checksum model staging", "benchmarks/architecture-sweep/stage-hf-model.py"),
                    ("OXiL plans", "benchmarks/architecture-sweep/oxil-plans.json"),
                    ("LFM plans", "benchmarks/architecture-sweep/lfm-plans.json"),
                    ("Retry and oMLX plans", "benchmarks/architecture-sweep/next-plans.json"),
                    ("LFM recovery plans", "benchmarks/architecture-sweep/lfm-recovery-plans.json"),
                    ("MiniCPM and Rapid initial plans", "benchmarks/architecture-sweep/minicpm-rapid-plans.json"),
                    ("Corrected admission plans", "benchmarks/architecture-sweep/minicpm-rapid-retry-plans.json"),
                    ("Qwen4 native VLM and MLX-LM source controls", "benchmarks/architecture-sweep/qwen-mlx-recovery-plans.json"),
                    ("Windows reproduction and pins", "benchmarks/architecture-sweep/windows-reproduction.md"),
                    ("qwen4_fast reproduction", "benchmarks/architecture-sweep/qwen4-fast-reproduction.md"),
                    ("qwen4_fast native 65,536 runner", "benchmarks/architecture-sweep/native-qwen4-fast-v041.py"),
                    ("Windows runner checksum inventory", "benchmarks/architecture-sweep/windows-runner-checksums.json"),
                    ("Mac runtime reproduction", "benchmarks/top-runtime-sweep/README.md"),
                    ("Reviewed MLX-LM PR source", "benchmarks/architecture-sweep/mlx-lm-pr2141-review.json"),
                    ("Apple ranking and artifact pins", "benchmarks/architecture-sweep/apple-model-ranking.json"),
                    ("Windows ranking and artifact pins", "benchmarks/architecture-sweep/windows-ranked-research.json"),
                    ("Candidate queue", "benchmarks/architecture-sweep/candidate-queue.json")),
        "results": (("Mac runtime follow-up", "results/architecture-sweep/dec26-runtime-followup.json"),
                    ("Permalloy context", "results/architecture-sweep/dec26-permalloy-context.json"),
                    ("Architecture sweep measurements", "results/architecture-sweep")),
    },
    {
        "id": "standalone",
        "title": "Standalone inference",
        "description": "Single-Mac throughput, MTP draft depth, runtime validation, and model comparisons.",
        "documents": ("docs/solo-model-testing.md", "docs/single-mac-optimization-research.md",
                      "docs/standalone-optimization-handoff.md", "docs/inference-watch.md",
                      "docs/optimization-paths.md", "docs/windows-placement-and-mac-optimization.md"),
        "methodology": "docs/solo-model-testing.md#methodology-and-acceptance-criteria",
        "scripts": (("Qwen4 runtime benchmark", "benchmarks/bench-qwen.py"),
                    ("MTP4 validation", "benchmarks/validate-mtp4.sh"),
                    ("Inkling benchmark", "benchmarks/inkling-ab.py"),
                    ("Matched Ora coding and throughput", "benchmarks/inference-watch/bench-ora.py"),
                    ("Matched mometal coding and throughput", "benchmarks/inference-watch/bench-mometal.py"),
                    ("gmlx DFlash 2 qualification", "benchmarks/inference-watch/bench-gmlx.py"),
                    ("DSpine depth fixture", "benchmarks/inference-watch/bench-dspine-depth.py"),
                    ("Standalone benchmark commands", "benchmarks/README.md")),
        "results": (("Qwen4 runtime samples", "results/qwen-stack"),
                    ("MTP depth samples", "results/mtp-depth"),
                    ("Inkling samples", "results/inkling"),
                    ("Historical standalone results", "results/standalone-moe-benchmarks.json"),
                    ("Inference upgrade test artifacts", "results/inference-watch")),
    },
    {
        "id": "long-context",
        "title": "Long context and SSD offload",
        "description": "Growing and warm prefixes, expert memory budgets, retrieval, and 512K Hermes configuration.",
        "documents": ("docs/large-context-testing-and-hermes.md", "docs/large-context-offload-rdma.md"),
        "methodology": "docs/large-context-testing-and-hermes.md#standalone-context-sweep",
        "scripts": (("Splash context benchmark", "benchmarks/long-context/splash-context-bench.py"),
                    ("llama.cpp context benchmark", "benchmarks/long-context/llama-context-bench.py"),
                    ("Qwen4 long-context RDMA test", "benchmarks/long-context/test-qwen4-rdma-context.sh"),
                    ("Hermes context installer", "scripts/install-hermes-context.sh")),
        "results": (("Context sweeps, SSD budgets, and RDMA checks", "results/long-context"),),
    },
    {
        "id": "quantization",
        "title": "NVFP4 and Swift",
        "description": "GGUF and MLX cache formats through 1M tokens, plus matched Hermes coding tasks.",
        "documents": ("docs/qwen4-nvfp4-and-swift.md",),
        "methodology": "docs/qwen4-nvfp4-and-swift.md#context-benchmark-method",
        "scripts": (("Splash context benchmark", "benchmarks/long-context/splash-context-bench.py"),
                    ("Swift Hermes coding runner", "benchmarks/swift/bench-swift-hermes.py"),
                    ("Swift coding fixtures", "benchmarks/swift/swift_coding_fixtures.py")),
        "results": (("INT8 and NVFP4 samples", "results/long-context"),
                    ("Stock and Swift coding trials", "results/swift/worker-coding.json")),
    },
    {
        "id": "dual-mac",
        "title": "Dual-Mac inference",
        "description": "Ornith JACCL sharding, Thunderbolt RDMA and TCP controls, and shared prefixes.",
        "documents": ("docs/dual-model-testing.md", "docs/paired-ornith-prefix-cache.md",
                      "docs/dual-mac-optimization-research.md"),
        "methodology": "docs/dual-model-testing.md#methodology-and-metrics",
        "scripts": (("Split RPC microbenchmarks", "benchmarks/rpc/run-split.py"),
                    ("Paired MTP benchmark", "benchmarks/rpc/run-mtp.py"),
                    ("Ornith v2 runner", "benchmarks/long-context/run-ornith-v2.py"),
                    ("Ornith warm-cache benchmark", "benchmarks/long-context/ornith-warm-cache.py")),
        "results": (("Ornith samples and warm-cache runs", "results/paired-ornith"),
                    ("RPC, RDMA, and TCP samples", "results/rpc"),
                    ("Extended paired Qwen4 result", "results/long-context/paired-qwen4-rdma.json")),
    },
    {
        "id": "hermes",
        "title": "Hermes capability and deployment",
        "description": "Baseline and expanded reasoning trials, rubric results, and standalone and paired deployment checks.",
        "documents": ("docs/hermes-capability-suite.md", "docs/local-ai-testing-and-deployment.md"),
        "methodology": "docs/hermes-capability-suite.md#scoring-and-timing",
        "scripts": (("Hermes capability reproduction", "benchmarks/hermes-capability/README.md"),
                    ("Hermes trial runner", "benchmarks/hermes-capability/runner.py"),
                    ("Objective grading", "benchmarks/hermes-capability/grade.py"),
                    ("Deployment verification", "scripts/mac-ai-verify.py")),
        "results": (("Per-trial CSV", "results/hermes-capability/trials.csv"),
                    ("Questions and answer keys", "docs/hermes-capability-questions.md"),
                    ("Visible model answers", "results/hermes-capability/answers"),
                    ("Grading and trial evidence", "results/hermes-capability"),
                    ("Deployment results", "results/deployment")),
    },
    {
        "id": "exl3",
        "title": "MLX-EXL3",
        "description": "Qwen4 EXL3 native MTP, streamed API smoke tests, and loader parity checks.",
        "documents": ("docs/mlx-exl3-testing.md",),
        "methodology": "docs/mlx-exl3-testing.md#qwen4-25-bpw-on-mac-a",
        "scripts": (("EXL3 Qwen4 runner", "benchmarks/bench-exl3-qwen4.py"),
                    ("EXL3 API smoke runner", "benchmarks/exl3-api-smoke.py"),
                    ("EXL3 reproduction", "benchmarks/README.md#mlx-exl3")),
        "results": (("EXL3 measurements and upstream checks", "results/exl3"),),
    },
    {
        "id": "runtime-checks",
        "title": "Runtime and routing checks",
        "description": "Laya routing fixtures, endpoint rechecks, and Rapid-MLX and Merc environment preflights.",
        "documents": (),
        "methodology": "docs/solo-model-testing.md#laya-and-runtime-preflight",
        "scripts": (("Laya benchmark", "benchmarks/bench-laya.py"),
                    ("Serving benchmark", "benchmarks/bench-qwen.py")),
        "results": (("Laya fixture outcomes", "results/laya/routing.json"),
                    ("Rapid-MLX and Merc preflights", "results/runtime-preflights.md"),
                    ("Fresh-server Qwen4 recheck", "results/worker-api-recheck.json")),
    },
)
GROUPS = {
    "architecture-sweep": "Architecture sweep",
    "deployment": "Deployment verification", "exl3": "EXL3",
    "hermes-capability": "Hermes capability", "inkling": "Inkling", "laya": "Laya",
    "long-context": "Long context", "mtp-depth": "MTP depth",
    "repo-context": "Repository coding",
    "paired-ornith": "Paired Ornith", "qwen-stack": "Qwen4 runtimes", "rpc": "RPC", "swift": "Swift",
}
FEATURED = ("matched-qwen4-runtimes", "qwen4-reasoning-modes-in-hermes",
            "standalone-context-scaling", "paired-inference-over-thunderbolt-5")
FEATURED_RESULTS = {
    "matched-qwen4-runtimes": (
        ("Upstream MTP4", "results/qwen-stack/upstream-mtp4.json"),
        ("Unsloth MTP4", "results/qwen-stack/unsloth-mtp4.json"),
        ("Unsloth DFlash 2", "results/qwen-stack/unsloth-dflash2.json"),
        ("Splash DFlash 2", "results/qwen-stack/splash-dflash2-retry.json"),
    ),
    "qwen4-reasoning-modes-in-hermes": (
        ("Per-trial CSV", "results/hermes-capability/trials.csv"),
        ("Raw trial records", "results/hermes-capability/trials.jsonl"),
        ("All visible model answers", "results/hermes-capability/answers"),
    ),
    "standalone-context-scaling": (
        ("Mac A INT8 context samples", "results/long-context/primary-int8.json"),
        ("Mac B INT8 context samples", "results/long-context/worker-int8.json"),
    ),
    "paired-inference-over-thunderbolt-5": (
        ("Pipeline throughput", "results/paired-ornith/pipeline-throughput.json"),
        ("Tensor throughput", "results/paired-ornith/tensor-throughput.json"),
    ),
}

# The source reports also contain setup, prospective, and publisher material.
REFERENCE_HEADINGS = {
    "Follow-up candidates for 48 GiB Apple silicon", "Additional claims from X",
    "Current fleet model selection",
    "Apple Silicon ranked model choices", "Apple Silicon runtime compatibility", "Apple Silicon optimization priorities",
    "RTX 3090 ranked model choices", "RTX 3090 placement compatibility", "RTX 3090 optimization priorities",
    "Model and runtime inventory", "Test equipment and checkpoints",
    "Operating choice and unmeasured candidates", "Dual-Mac candidates in test order",
    "What the supplied posts tested", "Findings from the supplied posts",
    "What changed between arms", "Reports and evidence", "What can move off the GPU",
    "Context benchmark method", "Local Hermes setup", "Installed systems",
    "Ranked optimization paths", "macOS optimization leads", "Windows and CUDA optimization leads",
    "Windows RTX 3090 placement methodology",
}
TABLE_TITLES = {
    ("docs/dec26-runtime-followup.md", "Native Hermes · Muse Glimmer 1.5 30B", 1): "Muse Glimmer · Hermes repair and delegation totals",
    ("docs/dec26-runtime-followup.md", "Native Hermes · Muse Glimmer 1.5 30B", 2): "Muse Glimmer · Hermes repairs by Mac",
    ("docs/dec26-runtime-followup.md", "Shared prompts · Llama 3.2 3B", 1): "Llama 3.2 · Shared prompts and concurrent streams",
    ("docs/dec26-runtime-followup.md", "Refract · Muse Glimmer 1.5 30B HINT8 on Mac B", 1): "Refract on Mac B · Short requests and visible replies",
    ("docs/dec26-runtime-followup.md", "Same first request with 3,072 tokens available", 1): "Refract on Mac B · 3,072-token writing budget",
    ("docs/dec26-runtime-followup.md", "Eight-slot server diagnostics", 1): "Refract on Mac B · Memory limits with eight server slots",
    ("docs/dec26-permalloy-context.md", "Throughput and answer quality", 1): "Permalloy IQ3 · Speed and accuracy from 128K to 512K",
    ("docs/dec26-permalloy-context.md", "Memory and speed tradeoffs", 1): "Permalloy IQ3 · Memory saved and speed change",
    ("docs/dec26-permalloy-context.md", "Memory and speed tradeoffs", 2): "Permalloy IQ3 · Optimized builds and recall",
    ("docs/dec26-permalloy-context.md", "Splitting a large ledger", 1): "Permalloy IQ3 · Splitting a large ledger",
    ("docs/dec26-permalloy-context.md", "Reproduction and limits", 1): "Permalloy IQ3 · Fresh and follow-up requests",
    ("docs/dec26-permalloy-context.md", "Reproduction and limits", 2): "Permalloy IQ3 · Memory, compression and swap",
    ("docs/dec26-permalloy-context.md", "Reproduction and limits", 3): "Permalloy IQ3 · Hermes delegation and code repair",
    ("docs/dec26-permalloy.md", "Delegating everyday work", 1): "Permalloy vs Splash · Everyday work",
    ("docs/dec26-permalloy.md", "Output checks and memory", 1): "Permalloy vs Splash · Output checks and memory",
    ("docs/dec26-permalloy.md", "Fixed intelligence pilot", 1): "Permalloy vs Splash · Fixed 54-case intelligence pilot",
    ("docs/dec26-permalloy.md", "Upstream speed workloads", 1): "Permalloy · Upstream speed workloads",
    ("README.md", "Ornith shared-prefix follow-ups", 2): "Qwen4 MTP4 over Thunderbolt RDMA",
    ("docs/solo-model-testing.md", "Matched Qwen serving-stack comparison on Mac A", 2):
        "Extended Qwen4 recall and Hermes workflow validation",
    ("docs/local-ai-testing-and-deployment.md", "Production standalone verification", 2):
        "Standalone throughput after deployment",
    ("docs/qwen4-nvfp4-and-swift.md", "GGUF results", 2): "1M prefill cache and KV memory",
    ("docs/qwen4-nvfp4-and-swift.md", "Swift Hermes coding results", 2):
        "Swift and stock wall time by coding fixture",
    ("docs/hermes-capability-suite.md", "Comparison", 1): "Reasoning scores and latency",
    ("docs/hermes-capability-suite.md", "Comparison", 2): "Generated tokens and recovery",
}

LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
TRAILING_LINKS = re.compile(rf"(?:\s*·?\s*{LINK.pattern})+\s*$")
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
SEPARATOR = re.compile(r"^\s*\|(?:\s*:?-{3,}:?\s*\|)+\s*$")
NUMBER = re.compile(
    r"^[~≈<>≤≥]?\s*([+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?)"
    r"\s*(?:(KiB|MiB|GiB|KB|MB|GB|µs|ms|s|[kKmMgG])(?=\W|$))?(?=$|[\s/%×±→·†])"
)
SCALES = {
    "KiB": 1024, "MiB": 1024 ** 2, "GiB": 1024 ** 3,
    "KB": 1000, "MB": 1000 ** 2, "GB": 1000 ** 3,
    "µs": 0.000001, "ms": 0.001, "k": 1000, "m": 1000 ** 2, "g": 1000 ** 3,
}


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")


def repo_url(target, source="README.md"):
    parsed = urlsplit(target)
    if parsed.scheme in {"https", "http"}:
        return target
    if parsed.scheme or parsed.netloc:
        return None
    base = ROOT / source
    path = (base.parent / unquote(parsed.path)).resolve() if parsed.path else base
    relative = path.relative_to(ROOT)
    if not path.exists():
        raise ValueError(f"{source} links to a missing file: {target}")
    route = "tree" if path.is_dir() else "blob"
    anchor = f"#{parsed.fragment}" if parsed.fragment else ""
    return f"{GITHUB}/{route}/main/{quote(relative.as_posix())}{anchor}"


def plain_text(markdown):
    text = LINK.sub(r"\1", markdown)
    text = re.sub(r"<br\s*/?>", " · ", text, flags=re.IGNORECASE)
    text = re.sub(r"</?[a-z][^>]*>", "", text, flags=re.IGNORECASE)
    text = text.replace("**", "").replace("__", "").replace("`", "").replace(r"\|", "|")
    return " ".join(html.unescape(text).split())


def sort_value(text):
    match = NUMBER.match(text)
    if not match:
        return None
    number, unit = match.groups()
    value = float(number.replace(",", "").replace("−", "-"))
    if unit:
        value *= SCALES.get(unit, SCALES.get(unit.lower(), 1))
    return value


def cell(raw, source=None):
    text = plain_text(raw)
    result = {"text": text}
    value = sort_value(text)
    if value is not None:
        result["sort"] = value
    link = LINK.match(raw.lstrip("*` ")) if source else None
    if link and (url := repo_url(link[2], source)):
        result["href"] = url
    return result


def split_table_row(line):
    body = line.strip().removeprefix("|")
    if not body.endswith(r"\|"):
        body = body.removesuffix("|")
    return re.split(r"(?<!\\)\|", body)


def table_context(lines, start, end):
    """Keep adjacent prose and evidence links."""
    paragraphs = []
    for index, direction in ((start - 1, -1), (end, 1)):
        while 0 <= index < len(lines) and not lines[index].strip():
            index += direction
        words = []
        while 0 <= index < len(lines):
            line = lines[index].strip()
            if not line or line.startswith(("#", "|", "-", "```", "~~~", ">")):
                break
            words.append(line)
            index += direction
        if direction < 0:
            words.reverse()
        paragraph = " ".join(words)
        if paragraph and paragraph not in paragraphs:
            paragraphs.append(paragraph)
    return paragraphs


def raw_links(paragraphs, source):
    links = {}
    for paragraph in paragraphs:
        for label, target in LINK.findall(paragraph):
            if (url := repo_url(target, source)) and url.startswith(f"{GITHUB}/"):
                if "/main/results/" in url:
                    links[url] = {"label": plain_text(label), "url": url}
    return list(links.values())


def markdown_tables(source):
    lines = (ROOT / source).read_text(encoding="utf-8").splitlines()
    index = 0
    heading = "Results"
    number = Counter()
    fenced = None
    while index < len(lines):
        line = lines[index]
        if fence := FENCE.match(line):
            marker = fence[1]
            if not fenced:
                fenced = marker
            elif marker[0] == fenced[0] and len(marker) >= len(fenced):
                fenced = None
            index += 1
            continue
        if fenced:
            index += 1
            continue
        if match := HEADING.match(line):
            heading = plain_text(match[1])
        if not (line.lstrip().startswith("|") and index + 1 < len(lines)
                and SEPARATOR.match(lines[index + 1])):
            index += 1
            continue
        start = index
        columns = [plain_text(part) for part in split_table_row(line)]
        index += 2
        rows = []
        while index < len(lines) and lines[index].lstrip().startswith("|"):
            parts = split_table_row(lines[index])
            if len(parts) != len(columns):
                raise ValueError(f"Bad table shape at {source}:{index + 1}")
            rows.append([cell(part, source) for part in parts])
            index += 1
        if not rows:
            continue
        number[heading] += 1
        ordinal = number[heading]
        title = TABLE_TITLES.get((source, heading, ordinal))
        if not title:
            title = heading if ordinal == 1 else f"{heading} ({ordinal})"
        result = {
            "id": slug(title),
            "title": title,
            "columns": columns,
            "rows": rows,
            "source": repo_url(f"#L{start + 1}", source),
            "kind": "reference" if heading in REFERENCE_HEADINGS else "measurement",
        }
        context = table_context(lines, start, index)
        if notes := " ".join(filter(None, (plain_text(TRAILING_LINKS.sub("", p)) for p in context))):
            result["notes"] = notes
        if links := raw_links(context, source):
            result["results"] = links
        yield result


def build_table(title, headers, rows, source, notes=None):
    result = {
        "id": slug(title), "title": title, "columns": list(headers),
        "rows": [[cell(str(value)) for value in row] for row in rows],
        "source": repo_url(source), "kind": "measurement",
    }
    if notes:
        result["notes"] = notes
    return result


def hermes_trials():
    source = "results/hermes-capability/trials.csv"
    fields = {
        "study": "Run", "mac": "Mac", "prompt": "Prompt", "mode": "Reasoning mode",
        "repeat": "Repeat", "status": "Status", "score": "Rubric score (/10)",
        "wall_s": "Wall time (s)", "first_model_token_s": "First model token (s)",
        "first_visible_token_s": "First visible token (s)", "input_tokens": "Input (tokens)",
        "output_tokens": "Output (tokens)", "reasoning_tokens": "Reasoning (tokens)",
        "local_inference_cost_usd": "Local inference cost (USD)",
        "reasoning_only_requests": "Reasoning-only requests",
        "off_recovery_used": "Off-mode recovery",
        "thinking_cap_reached_requests": "Thinking-cap requests",
        "visible_answer_returned": "Visible answer returned", "provider_requests": "Provider requests",
    }
    with (ROOT / source).open(newline="", encoding="utf-8") as stream:
        trials = list(csv.DictReader(stream))
    labels = {"True": "Yes", "False": "No"}
    table = build_table("Individual Hermes trials", fields.values(), (
        [labels.get(trial[field], trial[field]) for field in fields] for trial in trials
    ), source, "Each row is one recorded trial. Select a prompt number to open its visible model answers.")
    for row in table["rows"]:
        prompt = int(row[2]["text"])
        row[2]["href"] = repo_url(f"results/hermes-capability/answers/prompt-{prompt:02d}.md")
    yield table


FLEET_REASONING_LEVELS = ("off", "low", "medium", "high", "xhigh", "default", "auto")
FLEET_SYSTEMS = ("Mac A", "Mac B", "Windows 3090 A", "Windows 3090 B", "Mac C")
FLEET_MATCH_FIELDS = (
    "host", "model", "model_revision", "runtime", "runtime_revision", "mode", "hermes_revision",
    "hermes_version", "context_tokens", "context_source", "fixture_sha256", "max_output_tokens",
    "thinking_budget_tokens", "thinking_token_budget", "strict_thinking",
    "temperature", "top_p", "seed", "max_turns", "timeout_s",
    "cache_policy", "comparison_id",
)


def fleet_number(number, decimals=2):
    return "—" if number is None else f"{number:.{decimals}f}"


def fleet_requested(receipt):
    return receipt.get("reasoning_requested") or receipt.get("reasoning") or "—"


def fleet_reasoning_label(setting):
    if setting == "none":
        return "Off (none)"
    if setting == "xhigh":
        return "XHigh"
    return setting.capitalize() if setting in FLEET_REASONING_LEVELS else setting


def fleet_effective(receipt, item):
    return fleet_reasoning_label(item.get("reasoning_effective") or receipt.get("reasoning_effective")
                                 or receipt.get("effective_reasoning") or "—")


def fleet_metric(items, name, statistic, decimals=2):
    values = [item[name] for item in items if item.get(name) is not None]
    return fleet_number(statistic(values) if values else None, decimals)


def fleet_reasoning_cohorts(records):
    cohorts = defaultdict(lambda: defaultdict(list))
    for receipt, item, source in records:
        setting = fleet_requested(receipt)
        if not receipt.get("fixture_sha256") or setting not in FLEET_REASONING_LEVELS:
            continue
        configuration = tuple(receipt.get(field) for field in FLEET_MATCH_FIELDS)
        key = (configuration, item["case"])
        cohorts[key][setting].append((receipt, item, source))

    return [settings for settings in cohorts.values() if len(settings) > 1]


def fleet_reasoning_coverage(records, cohorts, native_baselines):
    all_trials = Counter(receipt["host"] for receipt, _, _ in records)
    counts = defaultdict(Counter)
    for settings in cohorts:
        for setting, runs in settings.items():
            for receipt, _, _ in runs:
                counts[receipt["host"]][setting] += 1

    levels = FLEET_REASONING_LEVELS[:5]
    baselines_by_host = {report["host"]: (report, source) for report, source in native_baselines if not report.get("workflow_category")}
    workflow_counts = Counter()
    workflow_passes = Counter()
    for report, _ in native_baselines:
        if report.get("workflow_category"):
            workflow_counts[report["host"]] += len(report["trials"])
            workflow_passes[report["host"]] += sum(bool(trial["passed"]) for trial in report["trials"])
    rows = []
    links = []
    for system in dict.fromkeys((*FLEET_SYSTEMS, *all_trials, *baselines_by_host, *workflow_counts)):
        report, source = baselines_by_host.get(system, ({}, None))
        baseline = "—"
        if trials := report.get("trials"):
            passed = sum(trial["passed"] for trial in trials)
            baseline = f"{passed}/{len(trials)} passed"
            if (throughput := report.get("end_to_end_output_tokens_per_second")) is not None:
                baseline += f" · {throughput:.2f} end-to-end tok/s"
        rows.append((system, all_trials[system], *(counts[system][level] for level in levels),
                     sum(counts[system][level] for level in FLEET_REASONING_LEVELS[5:]),
                     f"{workflow_passes[system]}/{workflow_counts[system]} passed" if workflow_counts[system] else "—", baseline))
        links.append(source)

    table = build_table(
        "Fleet reasoning coverage",
        ("System", "Fleet fixture trials", *(fleet_reasoning_label(level) for level in levels),
         "Other settings", "Native dependency-stages workflow", "Earlier native coding"),
        rows, "results/fleet",
        "Fleet fixture trials counts recorded direct and native fleet-case executions. Effort columns count attempted trials in matched cohorts, "
        "including capped attempts and aliases. "
        "The dependency-stages workflow and earlier native coding suite use distinct fixtures and do not enter the matched fleet effort counts. The end-to-end rate includes full trial wall time.",
    )
    for row, source in zip(table["rows"], links, strict=True):
        if source:
            row[-1]["href"] = source
    return table


def fleet_reasoning_tables(cohorts):
    rows = []
    links = []
    for settings in cohorts:
        for setting in FLEET_REASONING_LEVELS:
            if setting not in settings:
                continue
            runs = settings[setting]
            receipt, example, source = runs[0]
            attempted = [item for _, item, _ in runs]
            completed = [item for item in attempted if item["status"] in ("passed", "failed")]
            observed = [item["reasoning_channel_observed"] for item in attempted
                        if item.get("reasoning_channel_observed") is not None]
            effective = sorted({fleet_effective(report, item) for report, item, _ in runs} - {"—"})
            rows.append((
                receipt["host"], receipt["model"], receipt["runtime"], receipt["mode"].replace("_", " "),
                receipt.get("context_tokens") or "—", receipt["fixture_sha256"][:12], example["case"],
                fleet_reasoning_label(setting),
                " / ".join(effective) or "—", receipt.get("max_output_tokens") or "—",
                fleet_number(receipt.get("thinking_budget_tokens"), 0),
                fleet_number(receipt.get("thinking_token_budget"), 0), len(runs), len(completed),
                sum(item["status"] == "passed" for item in completed),
                f"{sum(observed)}/{len(observed)}" if observed else "—",
                fleet_metric(attempted, "reasoning_tokens", median, 1),
                fleet_metric(attempted, "first_token_s", median, 3),
                fleet_metric(attempted, "first_visible_token_s", median, 3),
                fleet_metric(attempted, "wall_s", median, 3),
                fleet_metric(attempted, "decode_tok_s", median),
                fleet_metric(attempted, "end_to_end_tok_s", median),
                fleet_metric(completed, "accuracy_score", mean),
                fleet_metric(completed, "function_score", mean),
            ))
            links.append(source)
    if rows:
        table = build_table(
            "Matched fleet reasoning",
            ("System", "Checkpoint", "Runtime", "Mode", "Context (tokens)", "Fixture digest", "Case",
             "Requested reasoning", "Resolved reasoning", "Output cap (tokens/request)",
             "Requested thinking cap (tokens/request)", "Server thinking cap (tokens/request)",
             "Trials", "Completed", "Passed", "Reasoning observed (trials)", "Median reasoning (tokens)",
             "Median first token (s)", "Median first visible (s)", "Median wall (s)", "Median decode (tok/s)",
             "Median end-to-end (tok/s)", "Mean accuracy (/1)", "Mean functionality (/1)"),
            rows, "results/fleet",
            "A match requires the same case, fixture, hardware, builds, harness, context and recorded controls. "
            "Timing and token medians include attempted trials with measurements. Accuracy and functionality means use scored trials. "
            "Reasoning token totals cover the whole trial when each model request reports them. "
            "First visible measures the first text delta, which can precede the final answer.",
        )
        for row, source in zip(table["rows"], links, strict=True):
            row[0]["href"] = source
        yield table


def fleet_tables():
    files = sorted((ROOT / "results/fleet").glob("*.json"))
    if not files:
        return

    rows = []
    records = []
    for path in files:
        receipt = json.loads(path.read_text(encoding="utf-8"))
        source = repo_url(path.relative_to(ROOT).as_posix())
        for item in receipt["results"]:
            observed = item.get("reasoning_channel_observed")
            reasoning_tokens = item.get("reasoning_tokens")
            rows.append((
                receipt["host"], receipt["model"], receipt["runtime"], receipt["mode"].replace("_", " "),
                receipt.get("context_tokens") or "—", fleet_reasoning_label(fleet_requested(receipt)),
                fleet_reasoning_label(item.get("reasoning_effort_sent") or "—"), fleet_effective(receipt, item),
                reasoning_tokens if reasoning_tokens is not None else "—",
                {True: "Yes", False: "No", None: "—"}[observed],
                (receipt.get("fixture_sha256") or "Initial")[:12], item["category"], item["case"],
                item["status"], item["repeat"], fleet_number(item["decode_tok_s"]),
                fleet_number(item.get("first_token_s"), 3), fleet_number(item.get("first_visible_token_s"), 3),
                fleet_number(item.get("wall_s"), 3), fleet_number(item.get("end_to_end_tok_s")),
                item.get("input_tokens") if item.get("input_tokens") is not None else "—",
                item.get("output_tokens") if item.get("output_tokens") is not None else "—",
                fleet_number(item.get("accuracy_score")), fleet_number(item.get("function_score")),
            ))
            records.append((receipt, item, source))
    native_baselines = []
    for path in sorted((ROOT / "results/fleet/baselines").glob("*.json")):
        receipt = json.loads(path.read_text(encoding="utf-8"))
        source = repo_url(path.relative_to(ROOT).as_posix())
        native_baselines.append((receipt, source))

    cohorts = fleet_reasoning_cohorts(records)
    yield fleet_reasoning_coverage(records, cohorts, native_baselines)
    yield from fleet_reasoning_tables(cohorts)

    baseline_urls = []
    for receipt, source in native_baselines:
        for item in receipt["trials"]:
            baseline_urls.append(source)
            rows.append((
                receipt["host"], receipt["model"], receipt["runtime"], "native hermes",
                receipt["context_tokens"], fleet_reasoning_label(receipt.get("reasoning_effort", "—")),
                fleet_reasoning_label(item.get("reasoning_effort_sent") or "—"), item.get("effective_reasoning") or "—",
                item.get("reasoning_tokens") if item.get("reasoning_tokens") is not None else "—",
                {True: "Yes", False: "No", None: "—"}[item.get("reasoning_channel_observed")],
                (receipt.get("fixture_sha256") or "")[:12] or "Earlier coding", receipt.get("workflow_category", "Earlier native Hermes coding"), item["fixture"],
                item.get("status") or ("passed" if item["passed"] else "failed"), item["repeat"],
                fleet_number(item.get("provider_decode_tok_s")), "—", "—", fleet_number(item.get("wall_s"), 3),
                fleet_number(item.get("end_to_end_tok_s")), item.get("input_tokens") if item.get("input_tokens") is not None else "—",
                item.get("output_tokens") if item.get("output_tokens") is not None else "—", "—", "—",
            ))
    table = build_table(
        "Measured fleet trials",
        ("System", "Checkpoint", "Runtime", "Mode", "Context (tokens)", "Requested reasoning",
         "Sent reasoning", "Resolved reasoning", "Reasoning (tokens)", "Reasoning channel observed", "Fixture digest",
         "Workload", "Case", "Status", "Repeat", "Decode (tok/s)", "First token (s)", "First visible (s)",
         "Wall time (s)", "End-to-end (tok/s)", "Input (tokens)", "Output (tokens)",
         "Accuracy (/1)", "Functionality (/1)"),
        rows, "results/fleet",
        "Requested, sent and resolved settings are recorded separately. A reasoning channel can appear even "
        "when token counts are unavailable. Native dependency-stages and earlier native coding rows preserve distinct fixture scopes, acceptance and whole-task timings. The system link opens the receipt.",
    )
    for row, (receipt, item, url) in zip(table["rows"][:len(records)], records, strict=True):
        row[0]["href"] = url
        if resolution := item.get("reasoning_resolution") or receipt.get("reasoning_resolution"):
            row[7]["tooltip"] = resolution
    for row, source in zip(table["rows"][len(records):], baseline_urls, strict=True):
        row[0]["href"] = source
    yield table


def laya_tables():
    source = "results/laya/routing.json"
    report = json.loads((ROOT / source).read_text(encoding="utf-8"))
    latency = report["warm_latency_ms"]
    accuracy = report["fixture_accuracy"]
    yield build_table("Laya GPU routing benchmark", (
        "Runtime version", "Warm-up predictions", "Timed predictions", "Warm p50 (ms)",
        "Warm p95 (ms)", "Correct fixtures", "Total fixtures"
    ), [(
        report["laya_mlx_version"], report["warmup_predictions"], report["timed_predictions"],
        latency["p50"], latency["p95_nearest_rank"], accuracy["correct"], accuracy["total"]
    )], source)
    yield build_table("Laya routing fixture outcomes", ("Synthetic request", "Expected route", "Predicted route"), (
        [row["request"], row["expected"], row["predicted"]] for row in report["outcomes"]
    ), source)


def preflight_tables():
    source = "results/runtime-preflights.md"
    report = (ROOT / source).read_text(encoding="utf-8")
    names = re.split(r"^## (.+)$", report, flags=re.MULTILINE)
    yield build_table("Runtime compatibility preflights", ("Runtime", "Observed checks"), (
        (names[index], plain_text(names[index + 1])) for index in range(1, len(names), 2)
    ), source, "The preflights check runtime configuration and hardware detection.")
    source = "results/worker-api-recheck.json"
    checks = json.loads((ROOT / source).read_text(encoding="utf-8"))
    yield build_table("Fresh-server Qwen4 API checks", ("Configuration", "Status", "Verification"), (
        (name, check["status"], check["verification"]) for name, check in checks.items()
    ), source)


def exl3_tables():
    source = "results/exl3/worker-llama-api.json"
    report = json.loads((ROOT / source).read_text(encoding="utf-8"))
    yield build_table("EXL3 Llama streaming API smoke", (
        "Streaming runs", "Median time to first token (ms)", "Median decode (tok/s)"
    ), [(
        len(report["streaming_runs"]), f'{report["median_stream_ttft_s"] * 1000:.2f}',
        f'{report["median_stream_tokens_per_s_after_first"]:.2f}'
    )], source, "Mac B, Llama 3.2 1B EXL3 4.0 bpw. Decode starts at the first content event.")
    source = "results/exl3/worker-pytest.txt"
    output = (ROOT / source).read_text(encoding="utf-8")
    totals = {status: int(count) for count, status in re.findall(r"(\d+) (passed|failed|skipped)", output)}
    yield build_table("EXL3 upstream test suite", ("Passed", "Failed", "Skipped"), [
        (totals["passed"], totals["failed"], totals["skipped"])
    ], source, "The failure is the synthetic GLM bit-exact logit check. The skipped case needs a cached GLM checkpoint.")
    source = "results/exl3/worker-glm-forward.json"
    glm = json.loads((ROOT / source).read_text(encoding="utf-8"))
    comparisons = {
        "Repeated standard loader": "repeat_same_standard_loader_instance",
        "Repeated streaming loader": "repeat_same_streaming_loader_instance",
        "Standard vs. streaming loader": "standard_vs_streaming",
    }
    yield build_table("EXL3 repeated GLM forward checks", (
        "Comparison", "Run", "Logit values compared", "Logit values differing", "Max absolute logit difference"
    ), (
        (label, index, row["total_logit_values"], row["mismatched_logit_values"],
         row["max_abs_logit_difference"])
        for label, key in comparisons.items() for index, row in enumerate(glm[key], 1)
    ), source, f'All {glm["parameter_arrays"]} parameter arrays were bit-exact between loaders.')


def resources(items):
    return [{"label": label, "url": repo_url(path)} for label, path in items]


def artifacts():
    for path in sorted((ROOT / "results").rglob("*")):
        if path.is_file() and not path.name.startswith("."):
            relative = path.relative_to(ROOT)
            # Three historical filenames contain host names. Keep the original evidence
            # in the repository without copying those names into the public results index.
            if relative.match("results/architecture-sweep/dec20-morning-mac-c-*-final-admission.json") or (
                relative.match("results/architecture-sweep/dec21-*-local-retest.*")
            ):
                continue
            yield {
                "path": relative.as_posix(), "label": path.name,
                "group": GROUPS.get(relative.parts[1], "Other evidence"),
                "url": repo_url(relative.as_posix()),
            }


def architecture_queue_table():
    source = "benchmarks/architecture-sweep/candidate-queue.json"
    queue = json.loads((ROOT / source).read_text(encoding="utf-8"))
    rows = []
    for item in queue["items"]:
        runtime = item.get("runtime") or "Unpinned"
        target = item.get("model_revision") or "Unpinned"
        revision = item.get("runtime_revision") or "Unpinned"
        receipt = next(iter(item.get("receipts", [])), None)
        rows.append([
            cell(str(item["priority"])), cell(item["id"]), cell(item["platform"]), cell(item["model"]),
            cell(runtime), cell(item.get("placement", item.get("artifact_key")) or "Unpinned"),
            {**cell(target), **({"href": item["model_source"]} if item.get("model_source") else {})},
            {**cell(revision), **({"href": item["runtime_source"]} if item.get("runtime_source") else {})},
            cell(item["status"].replace("_", " ")), cell(item["evidence"]),
            {**cell(receipt["receipt"]), "href": repo_url("results/architecture-sweep/" + receipt["receipt"])} if receipt else cell("Pending"),
        ])
    return {"id": "pinned-candidate-queue", "title": "Pinned candidate queue", "kind": "reference",
            "columns": ["Priority", "Trial ID", "Platform", "Model", "Runtime", "Placement or pack",
                        "Model revision", "Runtime revision", "State", "Admission evidence", "Receipt"],
            "rows": rows, "source": repo_url(source),
            "notes": "Current and historical evidence, blocked modes and conditional admissions. Open the queue JSON for next tests and exact pins. A screening receipt does not mean full native acceptance."}


def build_data():
    additional = {
        "hermes": hermes_trials,
        "exl3": exl3_tables,
        "runtime-checks": lambda: (*laya_tables(), *preflight_tables()),
    }
    suites = []
    for spec in SUITES:
        suite = {key: spec[key] for key in ("id", "title", "description")}
        suite["methodology"] = repo_url(spec["methodology"])
        suite["scripts"] = resources(spec["scripts"])
        suite["results"] = resources(spec["results"])
        tables = [table for source in spec["documents"] for table in markdown_tables(source)]
        if suite["id"] == "fleet":
            tables[:0] = fleet_tables()
        elif suite["id"] == "architecture-sweep":
            tables.append(architecture_queue_table())
        elif suite["id"] in additional:
            tables.extend(additional[suite["id"]]())
        if suite["id"] == "overview":
            order = {table_id: index for index, table_id in enumerate(FEATURED)}
            tables.sort(key=lambda table: order.get(table["id"], len(order)))
            for table in tables:
                if evidence := FEATURED_RESULTS.get(table["id"]):
                    table["results"] = resources(evidence)
        ids = [table["id"] for table in tables]
        if len(ids) != len(set(ids)):
            raise ValueError(f"Duplicate table IDs in {suite['id']}: {ids}")
        suite["tables"] = tables
        suites.append(suite)
    return {
        "suites": suites,
        "featured": [{"suite": "overview", "table": key} for key in FEATURED],
        "artifacts": list(artifacts()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check that the committed JSON is up to date")
    args = parser.parse_args()
    data = build_data()
    content = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":")) + "\n"
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != content:
            parser.exit(1, "Benchmark data is stale. Run python3 benchmarks/build-pages.py.\n")
    else:
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT.write_text(content, encoding="utf-8")
    count = sum(len(suite["tables"]) for suite in data["suites"])
    print(f"{len(data['suites'])} suites, {count} tables, {len(data['artifacts'])} artifacts")


if __name__ == "__main__":
    main()
