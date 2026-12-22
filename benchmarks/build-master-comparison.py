#!/usr/bin/env python3
"""Build the decode-throughput comparison from recorded benchmark samples."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs/assets/master-comparison.json"
GITHUB = "https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main"
INTRO = (
    "Compare decode throughput by measured input size. Filter to one workload for "
    "like-for-like comparisons. Column labels are approximate input tiers. Each cell "
    "shows actual tokens and the contributing sample count."
)
TIERS = (
    ("zero", "0"), ("1k", "≤1K"), ("3k", "~3K"), ("4k", "4K"), ("8k", "~8K"), ("10k", "~10K"),
    ("16k", "16K"), ("32k", "32K"), ("64k", "64K"), ("128k", "128K"),
    ("256k", "256K"), ("512k", "512K"), ("1m", "1M"), ("variable", "Varied input"),
)
SPLASH_WINDOWS = dict(zip((65536, 131072, 262144, 524288, 1048576), ("64k", "128k", "256k", "512k", "1m")))
REPOSITORY_WINDOWS = {1024: "1k", 3072: "3k", 4096: "4k", 8192: "8k", 10240: "10k",
                      16384: "16k", 32768: "32k", **SPLASH_WINDOWS}
CODE_TIERS = {"short": "1k", "medium": "3k", "long": "10k"}
MACS = {"primary": "Mac A", "worker": "Mac B"}

COHORTS = (
    ("splash-sweep", "Splash context sweep", "Same growing project ledger and edited follow-up on both Macs. Context limit 1,048,576 tokens, thinking off, up to 192 output tokens. The short control is cold. Longer cells are medians over a growing request and warm follow-up. Recall counts matter at 1M."),
    ("standard-api", "Shared code fixture", "The 8, 65, and 230 Python function fixtures used unique prefixes and up to 128 output tokens. Input counts vary with the tokenizer and request label. Rows include standalone and paired hardware, with independent deployment repeats labeled."),
    ("serving-stacks", "Matched Qwen4 serving stacks", "Four Mac A serving configurations on identical 649, 2,791, and 9,722 input prompts, with 128 output tokens and thinking off. Each cell is the median of two runs."),
    ("stack-validation", "Serving stack validation", "Independent repeat of the matched 649, 2,791, and 9,722 input workload, with one throughput sample per tier. The raw report also records a separate extended recall probe and the coding and tool-use checks."),
    ("mtp-depth-cold", "Qwen4 MTP depth, cold", "Matched Mac B inputs across three draft depths. The ~10K request asked for a six-token recall response. Sustained throughput was measured on the other two sizes."),
    ("mtp-depth-warm", "Qwen4 MTP depth, warm", "Follow-ups to the matched Mac B draft-depth prompts. The ~10K request asked for a six-token recall response. Sustained throughput was measured on the other two sizes."),
    ("ssd-offload", "Splash expert offload", "Same project ledgers and INT8 KV on each Mac, with a 131,072-token server limit. The routed-expert cap varies. The short control is cold and the ~8K and 64K cells combine growing and warm requests."),
    ("rpc-extended", "Qwen4 RDMA context", "Independent cold requests on the paired llama.cpp RPC layer split with MTP4 and Q8_0 KV. Each request had 128 output tokens and three recall markers. Rates use the client-stream decode metric."),
    ("exl3-ledger", "EXL3, MTP off or on", "Matched Mac A ledgers with greedy settings, thinking off, and 192 output tokens. One observation per input size. The ~59K maximum input is shown in the 64K column."),
    ("ornith-prefix-cold", "Paired Ornith cold, sequential", "Same 16K and 32K shared-prefix fixtures as the edited follow-ups. Rates use the first request of each trial in the sequential series. V2 uses a different KV format from the deployed route."),
    ("ornith-prefix-edited", "Paired Ornith edited, sequential", "Identical edited questions for each arm in the sequential series. The 16K and 32K titles are shared-prefix sizes. The input includes the template and suffix. Each cell records actual cache reuse."),
    ("ornith-fresh-cold", "Paired Ornith cold, fresh 32K", "One 32K run per V2 arm, each on a newly started server. Rates use the first request."),
    ("ornith-fresh-edited", "Paired Ornith edited, fresh 32K", "One 32K run per V2 arm, each on a newly started server. Rates use the edited follow-up and show the observed cache reuse."),
    ("rpc-mtp", "Qwen4 solo and RDMA chat", "Same 642-token input and 128-token output with MTP4 on the standalone and layer-split llama.cpp API routes. Each cell is a median of three runs."),
    ("llama-bench", "llama-bench generation", "Mean of the pure generation microbenchmark, 128 generated tokens without a prompt. Prefill has a separate timing metric."),
    ("inkling", "Inkling native workloads", "Aggregate native decode across short chat, code, and math fixtures. Each speculation arm has its own greedy control. The archived aggregate has no actual input-token counts."),
    ("swift-hermes", "Stock and Swift Hermes coding", "Aggregate Splash engine decode across four Hermes coding tasks, two repeats each, with reasoning Low. Each task involved multiple model requests. The server limit was 524,288 tokens."),
    ("llama-exl3-smoke", "Llama 1B API smoke test", "Median visible streaming rate for three short, 96-output-token completion checks."),
    ("laya-routing", "Laya classification", "Closed-label routing records accuracy and latency. Decode columns apply to the generative models."),
)
REPOSITORY_COHORT = (
    "repo-context", "Repository coding task",
    "Same synthetic repository task with fresh prompt prefixes and thinking disabled. Runs size the prompt using each target's tokenizer. "
    "Reported decode is the median over sustained completions. The recorded code and recall checks are static.",
)
ORA_COHORT = (
    "ora-quant", "Ora and stock Qwen4 on Mac B",
    "Matched 8-, 65-, and 230-function code fixtures on Mac B using Splash 1.8.0, Inco DFlash 2, INT8 KV, and a "
    "524,288-token serving limit. The checkpoint changes between arms. Each tier uses three cold requests, capped "
    "at 128 output tokens. The linked report includes separate Hermes coding checks.",
)
FLINT_COHORT = (
    "flint-qualification", "Flint v1.1 qualification on Mac B",
    "Three fresh requests per shared-code prompt, with a 128-output-token budget. The separate exact identifier recall gate did not pass. The matched stock control, native Hermes trials, and longer sweeps did not run.",
)
GMLX_COHORT = (
    "gmlx-qualification", "gmlx DFlash 2 qualification on Mac A",
    "Shared-code fixtures at 16K and 64K configured limits. Both runs stopped at the macOS memory guard. "
    "Completed tiers report three requests. Interrupted tiers link to individual observations.",
)
SPLASH_RELEASE_COHORT = (
    "splash-181-runtime", "Splash 1.8.1 and 1.8.0 on Mac A",
    "Matched 8-, 65-, and 230-function code fixtures with three fresh requests per tier and a 128-token response cap. "
    "Only the Splash release changes. Both arms use stock Qwen4 UD-Q4_K_XL, the same Inco DFlash 2 draft, "
    "INT8 KV, and a 524,288-token serving limit.",
)
SPLASH_RELEASE_WORKER_COHORT = (
    "splash-181-runtime-mac-b", "Splash 1.8.1 and 1.8.0 on Mac B", SPLASH_RELEASE_COHORT[2],
)
SPLASH_RELEASE_CONTEXT_COHORTS = (
    ("splash-181-ledger-cold", "Splash release ledger, cold", "One fresh project-ledger request per tier and release on Mac A."),
    ("splash-181-ledger-warm", "Splash release ledger, warm", "One edited follow-up per tier and release on Mac A. Cells show actual cache reuse."),
)
SPLASH_RELEASE_LONG_CONTEXT_COHORTS = (
    ("splash-181-ledger-1m-cold", "Splash release ledger at 1M cap, cold",
     "One fresh project-ledger request per tier and release on Mac A, with a 1,048,576-token window and 24 GiB disk cache limit."),
    ("splash-181-ledger-1m-warm", "Splash release ledger at 1M cap, warm",
     "One edited follow-up per tier and release on Mac A, with a 1,048,576-token window and 24 GiB disk cache limit."),
)
QWEGN_COHORT = (
    "qwegn-64k-cap", "Qwegn and Splash on Mac A at 64K",
    "Fresh shared-code prompts, three runs per tier. Qwegn versions share QWP_4, Q4 KV and a DFlash 2 draft. "
    "Splash uses stock GGUF, INT8 KV and the Inco draft. All three arms use a 65,536-token configured budget.",
)
QWEGN_LEDGER_COHORTS = (
    ("qwegn-ledger-32k-cold", "Qwegn 32K ledger, cold", "One fresh ledger request per release on Mac A."),
    ("qwegn-ledger-32k-warm", "Qwegn 32K ledger, warm", "One edited follow-up per release on Mac A with matched cache reuse."),
)
QWEGN_0542_LEDGER_COHORTS = (
    ("qwegn-0542-ledger-32k-cold", "Qwegn 0.54.2 and 0.54.1 at 32K, cold",
     "One completed fresh request per release on Mac A. Memory pressure stopped the planned repeats."),
    ("qwegn-0542-ledger-32k-warm", "Qwegn 0.54.2 and 0.54.1 at 32K, warm",
     "One completed follow-up per release with the same reused token count. The candidate read the prefix from SSD and the control used RAM."),
)
SPLASH_EXPERT16_COHORT = (
    "splash-182-expert16-64k", "Splash 1.8.2 versus 1.8.0 on Mac B at 64K",
    "Both arms use the same stock Qwen4 GGUF, Inco DFlash 2 draft, INT8 KV, one slot and 16 GiB expert budget. "
    "The shared-code fixture uses three fresh requests per input tier.",
)
SPLASH_EXPERT16_LEDGER_128K = (
    ("splash-expert16-128k-cold", "Splash release ledger on Mac B at 128K, cold",
     "One request per tier per release at a 131,072-token cap, with streamed experts and zero cache reuse."),
    ("splash-expert16-128k-warm", "Splash release ledger on Mac B at 128K, warm",
     "One edited follow-up per tier per release with the same cached input counts from memory."),
)
SPLASH_EXPERT16_LEDGER_256K = (
    ("splash-expert16-256k-cold", "Splash release ledger on Mac B at 256K, cold",
     "One planned fresh 256K-tier request per release at a 262,144-token cap with 16 GiB experts."),
    ("splash-expert16-256k-warm", "Splash release ledger on Mac B at 256K, warm",
     "One planned edited follow-up per release after the 256K-tier cold request."),
)
QWEGN_DRAFT_COHORT = (
    "qwegn-draft-coding-32k", "DSpine versus DFlash 2 on Mac A at 32K",
    "Three shared-code requests at each input tier on Qwegn 0.54.2 with the same target, Q4 KV and five proposals.",
)
QWEGN_DRAFT_LEDGER_COHORTS = (
    ("qwegn-draft-ledger-32k-cold", "DSpine versus DFlash 2 at 32K, cold",
     "One fresh project-ledger request per draft on Mac A."),
    ("qwegn-draft-ledger-32k-warm", "DSpine versus DFlash 2 at 32K, warm",
     "One edited follow-up per draft. DSpine reused the prefix from SSD and DFlash 2 from RAM."),
)
QWEGN_DRAFT_CONFIGURATIONS = {
    "dflash2": "Qwegn 0.54.2 · DFlash 2 · Q4 KV",
    "dspine": "Qwegn 0.54.2 · DSpine · Q4 KV",
}
LUCELOOP_COHORT = (
    "luceloop-qualification", "LuceLoop Fast and stock Qwen4 on Mac B",
    "LuceLoop completed three cold shared-code runs per tier. The stock arm stopped before measurement at the memory check. "
    "Both arms use Splash 1.8.0, INT8 KV, a 524,288-token cap, and their own model and Inco draft.",
)
WINDOWS_EXL3_COHORT = (
    "windows-exl3-v2-mtp", "Qwen4 EXL3 v2 on RTX 3090 at 16K",
    "Two native ExLlamaV3 arms share the checkpoint and Q8 KV. Three cold code samples per tier, "
    "with MTP disabled or two proposed tokens.",
)
WINDOWS_EXL3_PLACEMENT_COHORT = (
    "windows-exl3-ple-16k", "Qwen4 EXL3 RAM versus SSD PLE on RTX 3090",
    "Three uncached code samples per tier on Windows 3090 B. Both arms use the same EXL3 target, MTP2, "
    "Q8 KV and a 16,384-token cap. The PLE table is resident in RAM or read directly from an SSD.",
)
WINDOWS_SEPPIA_PLACEMENT_COHORT = (
    "windows-seppia-ple-16k", "Qwen4 Seppia RAM versus NVMe PLE on RTX 3090",
    "Three uncached synthetic ledger requests on Windows 3090 A, with identical output hashes across placement arms. "
    "Seppia v0.7.0 uses FP8 KV, a 16,384-token cap, and no draft.",
)
WINDOWS_XYLOLABS_COHORTS = (
    ("windows-a-xylolabs-4k", "Qwen4 fit preset placement on Windows 3090 A",
     "Three shared-code samples per tier, 4,096-token cap, reasoning Off, and Q8 KV on the same target."),
    ("windows-b-xylolabs-4k", "Qwen4 fit preset and MTP3 on Windows 3090 B",
     "Three shared-code samples per tier, same 4K slot, checkpoint, output cap, reasoning Off and Q8 KV. "
     "The MTP3 row keeps the target and draft on CUDA."),
    ("windows-a-xylolabs-64k-ledger", "Qwen4 fit preset at 64K on Windows 3090 A",
     "One long ledger at a 65,536-token slot with the model and Q8 KV on CUDA."),
)
WINDOWS_NATIVE_MTP_COHORTS = tuple(
    (f"windows-{host.lower()}-xylolabs-native-64k", f"Qwen4 full-CUDA native Hermes on Windows 3090 {host}",
     "Three fresh-process dependency-stages trials per arm at a 64,000-token cap using Q4_0 KV and Low reasoning. "
     "Rates are median provider decode over each complete multi-request native trial. Generated lengths vary.")
    for host in ("A", "B")
)
WINDOWS_GGUF_COHORT = (
    "windows-gguf-16k", "Qwen4 and SelfForge GGUF on RTX 3090 at 16K",
    "Three code samples per tier on Windows 3090 A. Both use llama.cpp CUDA, Q8 KV, "
    "and 26 CPU-expert layers with the remaining layers on CUDA.",
)
WINDOWS_CUDA_GRAPHS_COHORT = (
    "windows-gguf-cuda-graphs-16k", "Qwen4 and SelfForge CUDA graph recovery on RTX 3090",
    "Three uncached code requests per complete tier on Windows 3090 B, with llama.cpp b13417, Q8 KV, "
    "26 CPU-expert layers and a 16,384-token cap. Stock Qwen4 with default graphs failed on its third long request.",
)
WINDOWS_REPOSITORY_COHORT = (
    "windows-gguf-repo-64k", "Qwen4 and SelfForge repository prompts on RTX 3090 at 64K",
    "Three fresh repository inputs per tier on Windows 3090 A with an unchanged CUDA placement and Q8 KV. "
    "Cells include exact identifier recall, Python signature checks and first-token latency.",
)
WINDOWS_REPOSITORY_128K_COHORT = (
    "windows-gguf-repo-128k", "Qwen4 and SelfForge repository prompts on RTX 3090 at 128K",
    "Three fresh repository inputs per tier with the same CUDA placement and Q8 KV on Windows 3090 A. "
    "The configured ceiling is 131,072 tokens.",
)
WINDOWS_STRATA_COHORT = (
    "windows-strata-16k", "Strata checkpoint stacks on RTX 3090 at 16K",
    "Three fresh code samples per tier on Windows 3090 B with the official SM86 build. "
    "The two stacks use different checkpoint layouts and native engine paths.",
)
MAC_STRATA_Q4_LITE_COHORT = (
    "mac-b-strata-q4-lite-64k", "Strata Q4 Lite suffix qualification on Mac B",
    "Unsloth UD-Q4_K_XL converted trunk, Strata 0.1.83 Metal Q4 Lite geometry, 65,536-token slot, "
    "bounded expert cache and suffix speculation 2. The guard stopped the medium tier before recall or native trials.",
)

QWEN = ("Qwen4-35B-A3B · Unsloth GGUF", "qwen4-unsloth-gguf")
QWEN_ORA = ("Qwen4-35B-A3B · Ora GGUF", "qwen4-ora-gguf")
QWEN_MLX = ("Qwen4-35B-A3B · oQ4e MLX", "qwen4-oq4e-mlx")
QWEN_EXL3 = ("Qwen4-35B-A3B · EXL3", "qwen4-exl3")
QWEN_WINDOWS_EXL3 = ("Qwen4-35B-A3B · EXL3 v2", "qwen4-exl3-v2-rtx3090")
QWEN_XYLOLABS = ("Qwen4-35B-A3B · Xylolabs 24GB-VRAM-FULL", "qwen4-xylolabs-24gb-vram")
QWEN_GGML_GGUF = ("Qwen4-35B-A3B · GGML GGUF", "qwen4-ggml-gguf")
SELFFORGE = ("SelfForge 35B Gen 3.2 · GGUF", "selfforge-35b-gen32-gguf")
STRATA_QWEN = ("Qwen4-35B-A3B · Liqdmetal Strata", "qwen4-liqdmetal-strata")
STRATA_COMPACT = ("Qwen4-35B-A3B · Strata Compact v3", "qwen4-strata-compact-v3")
QWEN_QWP = ("Qwen4-35B-A3B QAT · QWP_4", "qwen4-qwegn-qwp4")
LUCELOOP = ("LuceLoop 26B Fast · GGUF", "luceloop-fast-gguf")
SWIFT = ("Swift Qwen4-35B-A3B · GGUF", "qwen4-swift-gguf")
NANBEIGE = ("Nanbeige4.3-33B · MLX", "nanbeige-33b-mlx")
ORNITH_35 = ("Ornith 1.5 35B-A3B · MLX", "ornith-35b-mlx")
ORNITH_122 = ("Ornith 1.5 122B · MLX", "ornith-122b-mlx")
INKLING = ("Inkling 2 Mini", "inkling-2-mini")
LLAMA = ("Llama 3.2 1B Instruct · EXL3", "llama-3-2-1b-exl3")
SOLO_METHOD = "docs/solo-model-testing.md#methodology-and-acceptance-criteria"
SPLASH_METHOD = "docs/qwen4-nvfp4-and-swift.md#context-benchmark-method"
SWIFT_SWEEP_METHOD = "docs/master-comparison-methodology.md#swift-context-sweep"
REPOSITORY_METHOD = "docs/master-comparison-methodology.md#repository-coding-workload"
PAIRED_REPOSITORY_METHOD = "docs/master-comparison-methodology.md#paired-repository-coding-runs"
OFFLOAD_METHOD = "docs/large-context-testing-and-hermes.md#local-ssd-expert-offload"
PAIR_METHOD = "docs/dual-model-testing.md#methodology-and-metrics"
PREFIX_METHOD = "docs/paired-ornith-prefix-cache.md#workload-and-measurement"
MTP_DEPTH_METHOD = "docs/solo-model-testing.md#mac-b-draft-depth-tuning"
DEPLOYMENT_METHOD = "docs/local-ai-testing-and-deployment.md#shared-methodology"


def result_file(path):
    return json.loads((ROOT / "results" / path).read_text())


def github_link(label, path):
    return {"label": label, "url": f"{GITHUB}/{path}"}


def comparison_row(id_, model, run, host, cohort, results, source, method, *, note=None, source_label="Raw results"):
    name, model_id = model
    row = {
        "id": id_, "model": name, "modelId": model_id, "run": run, "host": host, "cohort": cohort,
        "results": results, "source": github_link(source_label, f"results/{source}"),
        "method": github_link("Methodology", method),
    }
    if note:
        row["note"] = note
    return row


def token_range(values):
    first, last = min(values), max(values)
    return f"{first:,}".removesuffix(".0") if first == last else f"{first:,}–{last:,}"


def cell(rate, inputs, samples, *, cache=None, note=None):
    measurement = {
        "decode": None if rate is None else round(rate, 6),
        "input": inputs if isinstance(inputs, str) else token_range(inputs),
        "samples": samples,
    }
    if cache is not None:
        measurement["cache"] = cache if isinstance(cache, str) else f"{token_range(cache)} cached"
    if note:
        measurement["note"] = note
    return measurement


def from_samples(samples, *, input_key, rate_key, engine_cache_key=None, note=None):
    rates = [sample[rate_key] for sample in samples]
    cache = [sample[engine_cache_key] for sample in samples] if engine_cache_key else None
    return cell(median(rates), [sample[input_key] for sample in samples], len(samples), cache=cache, note=note)


def api_cell(samples, *, note=None):
    return from_samples(samples, input_key="prompt_tokens", rate_key="decode_tokens_per_second",
                        engine_cache_key="cached_prompt_tokens", note=note)


def splash_results(data, window_tiers):
    results = {}
    short = [request for request in data.get("short_control", []) if request.get("decode_tok_s") is not None]
    if short:
        results["1k"] = from_samples(short, input_key="input_tokens", rate_key="decode_tok_s",
                                     engine_cache_key="cached_input_tokens", note="20-record cold ledger.")
    for window, tier in window_tiers.items():
        level = data.get("levels", {}).get(str(window))
        if level is None:
            continue
        requests = [(label, level[key]) for label, key in (("growing", "extension"), ("warm", "warm")) if key in level]
        rates = [request["decode_tok_s"] for _, request in requests
                 if request.get("decode_tok_s") is not None and request["output_tokens"] >= 64]
        notes = []
        cache = None
        if requests:
            inputs = [request["input_tokens"] for _, request in requests]
            outputs = [request["output_tokens"] for _, request in requests]
            recalled = sum(request["retrieved"] for _, request in requests)
            expected = sum(request["expected"] for _, request in requests)
            cache = " / ".join(f"{request['cached_input_tokens']:,} {phase}" for phase, request in requests) + " cached"
            notes.append(f"Exact recall {recalled}/{expected}, {token_range(outputs)} output tokens per request.")
        else:
            inputs = "Unrecorded"
        if level.get("error"):
            notes.append(f"Request failed: {level['error']}")
        elif len(requests) < 2:
            notes.append("Growing and warm requests did not both finish.")
        if requests and not rates:
            notes.append("No sustained decode sample.")
        results[tier] = cell(median(rates) if rates else None, inputs, len(rates), cache=cache, note=" ".join(notes))
    return results


def splash_rows():
    for host_key, host in MACS.items():
        for config, model, kv in (
            ("int8", QWEN, "INT8"), ("gguf-nvfp4", QWEN, "NVFP4"), ("mlx-nvfp4", QWEN_MLX, "NVFP4"),
        ):
            filename = f"long-context/{host_key}-{config}.json"
            yield comparison_row(f"splash-{host_key}-{config}", model, f"Splash 1.8.0 · DFlash 2 · {kv} KV",
                                 host, "splash-sweep", splash_results(result_file(filename), SPLASH_WINDOWS),
                                 filename, SPLASH_METHOD)
        for mode, budget in (("off", "resident experts"), ("16g", "16 GiB experts"), ("12g", "12 GiB experts")):
            filename = f"long-context/{host_key}-experts-{mode}.json"
            yield comparison_row(f"ssd-{host_key}-{mode}", QWEN, f"Splash DFlash 2 · INT8 KV · {budget}",
                                 host, "ssd-offload", splash_results(result_file(filename), {8192: "8k", 65536: "64k"}),
                                 filename, OFFLOAD_METHOD)
    filename = "long-context/primary-swift-int8.json"
    if (ROOT / "results" / filename).is_file():
        report = result_file(filename)
        results = splash_results(report, {8192: "8k", **SPLASH_WINDOWS})
        yield comparison_row("splash-primary-swift-int8", SWIFT, "Splash 1.8.0 · DFlash 2 · INT8 KV",
                             "Mac A", "splash-sweep", results, filename, SWIFT_SWEEP_METHOD,
                             note="This sweep also ran an 8K ledger before the 64K growing request.")
    filename = "inference-watch/mac-b-ora-int8-context.json"
    if (ROOT / "results" / filename).is_file():
        results = splash_results(result_file(filename), SPLASH_WINDOWS)
        yield comparison_row("splash-worker-ora-int8", QWEN_ORA, "Splash 1.8.0 · DFlash 2 · INT8 KV",
                             "Mac B", "splash-sweep", results, filename,
                             "docs/inference-watch.md#ora-ledger-context-sweep")


def standard_api_results(report):
    results = {}
    for name, tier in CODE_TIERS.items():
        workload = report["workloads"][name]
        eligible = [sample for sample in workload["samples"]
                    if sample.get("reliable_decode_sample", sample["completion_tokens"] >= 32)
                    and sample.get("decode_tokens_per_second") is not None]
        results[tier] = (api_cell(eligible) if eligible else
                         cell(None, "", 0, note="No sustained decode sample."))
    return results


def gmlx_rows():
    filename = "inference-watch/mac-a-gmlx-0513-qualification.json"
    if not (ROOT / "results" / filename).is_file():
        return
    for name, run in result_file(filename)["runs"].items():
        results = {CODE_TIERS[key]: api_cell(workload["samples"])
                   for key, workload in run["workloads"].items()}
        interrupted = run["interrupted_tier"]
        missed = CODE_TIERS[interrupted["workload"]]
        results[missed] = cell(
            None, [sample["prompt_tokens"] for sample in interrupted["samples"]], len(interrupted["samples"]),
            note="Incomplete tier. See raw results for the individual requests completed before the memory stop.",
        )
        cap = run["context_tokens"] // 1024
        cache = "compact cache" if run["compact_cache"] else "automatic cache"
        yield comparison_row(
            f"gmlx-0513-{name}", QWEN, f"gmlx 0.5.13 · DFlash 2 · {cap}K cap · {cache}", "Mac A",
            GMLX_COHORT[0], results, filename, "docs/inference-watch.md#gmlx-0513-on-mac-a",
            note="DFlash 2 accepted draft tokens. The runtime dropped the requested 8-bit KV. Memory pressure ended the run.",
        )


def ora_quant_rows():
    arms = (
        ("ora", QWEN_ORA, "3.5 bpw"),
        ("stock", QWEN, "UD-Q4_K_XL"),
    )
    paths = {arm: f"inference-watch/mac-b-{arm}-ora-ab-shared-code.json" for arm, _, _ in arms}
    if not all((ROOT / "results" / filename).is_file() for filename in paths.values()):
        return
    reports = {arm: result_file(filename) for arm, filename in paths.items()}
    if any("long_context_recall" not in report or not set(CODE_TIERS) <= report["workloads"].keys()
           for report in reports.values()):
        return

    for arm, model, quant in arms:
        report = reports[arm]
        recall = "passed" if report["long_context_recall"]["passed"] else "failed"
        yield comparison_row(f"watch-mac-b-{arm}-ora-ab", model, f"Splash 1.8.0 · Inco DFlash 2 · INT8 KV · {quant}",
                             "Mac B", ORA_COHORT[0], standard_api_results(report), paths[arm],
                             "docs/inference-watch.md#ora-35-bpw-on-mac-b", note=f"Separate fixture recall check {recall}.")


def flint_qualification_rows():
    filename = "inference-watch/mac-b-flint-ab-shared-code.json"
    if not (ROOT / "results" / filename).is_file():
        return
    report = result_file(filename)
    yield comparison_row(
        "watch-mac-b-flint-v11", ("Flint v1.1 · Unsloth GGUF", "flint-v11-gguf"),
        "Splash 1.8.0 · Flint DFlash 2 · INT8 KV", "Mac B", FLINT_COHORT[0], standard_api_results(report),
        filename, "docs/inference-watch.md#flint-v11-standalone-qualification", note="Exact identifier recall failed.",
    )


def splash_release_rows(host, cohort, method):
    versions = ("1.8.0", "1.8.1")
    slug = host.lower().replace(" ", "-")
    files = {version: f"inference-watch/{slug}-splash-{version}-shared-code.json" for version in versions}
    if not all((ROOT / "results" / filename).is_file() for filename in files.values()):
        return
    for version in versions:
        report = result_file(files[version])
        recall = "passed" if report["long_context_recall"]["passed"] else "failed"
        yield comparison_row(
            f"watch-{slug}-splash-{version.replace('.', '-')}", QWEN,
            f"Splash {version} · Inco DFlash 2 · INT8 KV", host, cohort,
            standard_api_results(report), files[version], method, note=f"Separate fixture recall check {recall}.",
        )


def splash_release_context_rows(filename, method, cohorts, windows=SPLASH_WINDOWS):
    if not (ROOT / "results" / filename).is_file():
        return
    report = result_file(filename)
    requested_windows = report.get("requested_windows", report.get("ledger_windows", ()))
    host = report.get("host", "Mac A")
    slug = host.lower().replace(" ", "-")
    expert_budget = report.get("expert_memory_gib")
    for version, arm in report["arms"].items():
        for phase, (cohort, _, _) in zip(("cold", "warm"), cohorts):
            results = {}
            for window, tier in windows.items():
                entry = arm["ledger"].get(str(window), {})
                sample = entry.get(phase)
                if sample is None:
                    if window in requested_windows:
                        count = entry.get("counted_input_tokens")
                        status = entry.get(f"{phase}_status", entry.get("status"))
                        note = {
                            "stopped_for_memory_pressure": "Cold prefill stopped after sustained memory warnings. No warm request followed.",
                            "deferred_after_candidate_stop": "Deferred after the candidate stopped for memory pressure.",
                        }.get(status, "No completed sample at this tier. See the benchmark notes.")
                        results[tier] = cell(None, [count] if count else "Unrecorded", 0,
                                             note=note)
                    continue
                cached = sample["cached_input_tokens"]
                matched_cache = cached == 0 if phase == "cold" else cached > 0
                matched_cache = sample.get("cached_input_reported", True) and matched_cache
                rate = sample["decode_tok_s"] if matched_cache and sample["output_tokens"] >= 64 else None
                recall = f"Exact recall {sample['retrieved']}/{sample['expected']}."
                if not matched_cache:
                    recall += " Observed cache reuse differs from this comparison's cache state."
                results[tier] = cell(rate, [sample["input_tokens"]], int(rate is not None),
                                     cache=[cached], note=recall)
            suffix = cohort.removeprefix("splash-181-")
            config = f"Splash {version} · Inco DFlash 2 · INT8 KV"
            if expert_budget:
                config += f" · {expert_budget} GiB experts"
            yield comparison_row(
                f"watch-{slug}-splash-{version.replace('.', '-')}-{suffix}", QWEN, config, host, cohort, results,
                filename, method, note=f"Tested context cap {report['context_tokens']:,} tokens.",
            )


def watch_stack_rows(filename, host, cohort, anchor, configurations):
    if not (ROOT / "results" / filename).is_file():
        return
    report = result_file(filename)
    for name, model, configuration in configurations:
        if name not in report["arms"]:
            continue
        shared = report["arms"][name]["shared_code"]
        recall = shared["long_context_recall"]["passed"]
        note = {True: "passed", False: "failed", None: "unmeasured"}[recall]
        yield comparison_row(
            f"{cohort}-{name.replace('.', '-')}", model, configuration, host, cohort,
            standard_api_results(shared), filename, f"docs/inference-watch.md#{anchor}",
            note=f"Separate fixture recall {note}.",
        )


def qwegn_ledger_rows(filename, cohorts, anchor, id_prefix, configurations=None):
    if not (ROOT / "results" / filename).is_file():
        return
    report = result_file(filename)
    for version, arm in report["arms"].items():
        for phase, (cohort, _, _) in zip(("cold", "warm"), cohorts, strict=True):
            sample = arm["ledger"][phase]
            recall = f"Exact recall {sample['retrieved']}/{sample['expected']}."
            if sample.get("cache_source"):
                recall += f" Prefix from {sample['cache_source']}."
            measurement = from_samples([sample], input_key="input_tokens", rate_key="decode_tok_s",
                                       engine_cache_key="cached_input_tokens", note=recall)
            config = configurations[version] if configurations else f"Qwegn {version} · DFlash 2 · Q4 KV"
            yield comparison_row(
                f"{id_prefix}-{version.replace('.', '-')}-32k-{phase}", QWEN_QWP,
                config, report["host"], cohort, {"32k": measurement},
                filename, f"docs/inference-watch.md#{anchor}",
            )


def windows_exl3_rows(filename, cohort, method, configurations, id_prefix):
    if not (ROOT / "results" / filename).is_file():
        return
    arms = result_file(filename)["arms"]
    for mode, configuration in configurations:
        results = {}
        for workload, tier in CODE_TIERS.items():
            requests = [sample for sample in arms[mode]["shared_code"] if sample["tier"] == workload]
            results[tier] = from_samples(
                requests, input_key="prompt_tokens", rate_key="decode_tok_s", engine_cache_key="cached_input_tokens",
            )
        yield comparison_row(
            f"{id_prefix}-{mode}", QWEN_WINDOWS_EXL3, configuration, "Windows 3090 B",
            cohort, results, filename, method,
            note="Native CUDA generation. Exact recall and Python signature checks passed.",
        )


def windows_seppia_placement_rows():
    filename = "inference-watch/2026-12-17-windows-a-seppia-ple-ram-vs-nvme.json"
    if not (ROOT / "results" / filename).is_file():
        return
    method = "docs/windows-placement-and-mac-optimization.md#windows-3090-a-seppia-ram-versus-physical-nvme-embeddings"
    labels = {"ram": "Pinned RAM PLE", "direct": "Unbuffered NVMe PLE"}
    for arm in result_file(filename)["arms"]:
        mode = arm["requested_ple_io"]
        samples = arm["samples"]
        results = {"3k": cell(
            median(sample["engine_timing"]["decode_tok_s"] for sample in samples),
            [sample["usage"]["prompt_tokens"] for sample in samples], len(samples),
            cache=[sample["engine_timing"]["reused"] for sample in samples],
            note=f"First visible token {median(sample['ttft_s'] for sample in samples):.3f} s.",
        )}
        yield comparison_row(f"windows-seppia-ple-16k-{mode}", QWEN, f"Seppia v0.7.0 · FP8 KV · {labels[mode]}",
                             "Windows 3090 A", WINDOWS_SEPPIA_PLACEMENT_COHORT[0], results, filename, method)


def windows_cuda_graphs_rows():
    filename = "inference-watch/2026-12-17-windows-b-b13417-cuda-graphs.json"
    if not (ROOT / "results" / filename).is_file():
        return
    report = result_file(filename)
    method = "docs/windows-placement-and-mac-optimization.md#windows-3090-b-cuda-graph-recovery"
    for mode, label, arms in (
        ("default", "Default CUDA graphs", report["b13417_default_graphs"]),
        ("off", "CUDA graphs Off", report["b13417_graphs_disabled"]["models"]),
    ):
        for key, model in (("qwen", QWEN_GGML_GGUF), ("selfforge", SELFFORGE)):
            results = {}
            for workload, tier in CODE_TIERS.items():
                data = arms[key]["workloads"][workload]
                samples = data["samples"]
                if data["completed_samples"] == data["expected_samples"]:
                    results[tier] = api_cell(samples)
                else:
                    inputs = [sample["prompt_tokens"] for sample in samples] or "Unrecorded"
                    results[tier] = cell(None, inputs, len(samples), note="Incomplete after a CUDA memory error.")
            yield comparison_row(f"windows-b-b13417-{key}-{mode}", model, f"b13417 · Q8 KV · {label}",
                                 "Windows 3090 B", WINDOWS_CUDA_GRAPHS_COHORT[0], results, filename, method)


def windows_xylolabs_rows():
    method = "docs/windows-placement-and-mac-optimization.md#24-gib-qwen4-placement-on-both-rtx-3090s"
    a_file = "inference-watch/2026-12-17-windows-a-xylolabs-4k.json"
    if (ROOT / "results" / a_file).is_file():
        arms = result_file(a_file)["arms"]
        for mode, label in (("gpu", "Full CUDA"), ("gpu-ram", "CUDA + RAM · 24 CPU expert layers"),
                            ("cpu", "CPU + RAM")):
            results = {CODE_TIERS[tier]: api_cell(samples) for tier, samples in arms[mode]["samples"].items()}
            yield comparison_row(f"windows-a-xylolabs-4k-{mode}", QWEN_XYLOLABS, f"b13373 · {label}",
                                 "Windows 3090 A", WINDOWS_XYLOLABS_COHORTS[0][0], results, a_file, method)

    b_file = "inference-watch/2026-12-17-windows-b-xylolabs-4k.json"
    if (ROOT / "results" / b_file).is_file():
        arms = result_file(b_file)["arms"]
        for mode, label in (("full", "Full CUDA · draft Off"), ("mixed", "CUDA + RAM · 12 CPU expert layers")):
            results = {CODE_TIERS[tier]: api_cell(samples) for tier, samples in arms[mode]["workloads"].items()}
            yield comparison_row(f"windows-b-xylolabs-4k-{mode}", QWEN_XYLOLABS, f"b13373 · {label}",
                                 "Windows 3090 B", WINDOWS_XYLOLABS_COHORTS[1][0], results, b_file, method)

    mtp_file = "inference-watch/2026-12-17-windows-b-xylolabs-4k-mtp3.json"
    if (ROOT / "results" / mtp_file).is_file():
        arm = result_file(mtp_file)["mtp3"]
        results = {CODE_TIERS[tier]: api_cell(samples) for tier, samples in arm["workloads"].items()}
        yield comparison_row("windows-b-xylolabs-4k-mtp3", QWEN_XYLOLABS, "b13373 · Full CUDA · MTP3",
                             "Windows 3090 B", WINDOWS_XYLOLABS_COHORTS[1][0], results, mtp_file,
                             "docs/windows-placement-and-mac-optimization.md#windows-3090-b-full-vram-mtp3")

    ledger_file = "inference-watch/2026-12-17-windows-a-xylolabs-full-64k.json"
    if (ROOT / "results" / ledger_file).is_file():
        ledger = result_file(ledger_file)["benchmark"]["arms"]["gpu"]["cold_ledger"]
        results = {"64k": from_samples([ledger], input_key="input_tokens", rate_key="decode_tok_s",
                                       engine_cache_key="cached_input_tokens", note="Exact recall 3/3.")}
        yield comparison_row("windows-a-xylolabs-64k-ledger", QWEN_XYLOLABS, "b13373 · Full CUDA · Q8 KV",
                             "Windows 3090 A", WINDOWS_XYLOLABS_COHORTS[2][0], results, ledger_file,
                             "docs/windows-placement-and-mac-optimization.md#windows-3090-a-full-vram-64k-retrieval")


def windows_native_mtp_rows():
    method = "docs/windows-placement-and-mac-optimization.md#matched-native-mtp3-on-both-rtx-3090s"
    for host, cohort in zip(("A", "B"), WINDOWS_NATIVE_MTP_COHORTS):
        filename = f"inference-watch/2026-12-18-windows-{host.lower()}-xylolabs-native-64k-mtp3-ab.json"
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        for arm, label in (("baseline", "Draft Off"), ("mtp3", "MTP3")):
            summary = report["summary"][arm]
            completed = [trial for trial in report["trials"] if trial["mode"] == arm and trial["status"] == "complete"]
            passed = sum(bool(trial["native"]["passed"]) for trial in completed)
            notes = [f"Native acceptance {passed}/{summary['attempted']}."]
            if summary["completed"]:
                notes.append(f"Median wall {summary['wall_s']['median']:.2f} s.")
                notes.append(f"End-to-end {summary['end_to_end_tok_s']['median']:.2f} tok/s.")
            rate = summary.get("provider_decode_tok_s", {}).get("median") if summary["completed"] == summary["attempted"] else None
            results = {"variable": cell(rate, "Varied multi-turn input", len(completed), note=" ".join(notes))}
            yield comparison_row(f"windows-{host.lower()}-native-64k-{arm}", QWEN_XYLOLABS,
                                 f"b13373 · Full CUDA · Q4 KV · {label} · Hermes Low", f"Windows 3090 {host}",
                                 cohort[0], results, filename, method)


def mac_strata_q4_lite_rows():
    filename = "inference-watch/2026-12-18-mac-b-strata-q4-lite-admission.json"
    if not (ROOT / "results" / filename).is_file():
        return
    work = result_file(filename)["measurement"]["workloads"]
    results = {}
    for workload, tier in CODE_TIERS.items():
        samples = work[workload]["samples"]
        if samples:
            results[tier] = api_cell(samples, note=work[workload].get("status"))
        else:
            results[tier] = cell(None, "Unrecorded", 0, note="Memory guard stopped the preceding tier.")
    yield comparison_row("mac-b-strata-q4-lite-64k", QWEN, "Strata 0.1.83 Metal · suffix 2 · bounded experts",
                         "Mac B", MAC_STRATA_Q4_LITE_COHORT[0], results, filename,
                         "docs/windows-placement-and-mac-optimization.md#strata-q4-lite-admission-on-mac-b")


def windows_strata_rows():
    configurations = (
        (
            "liqdmetal", STRATA_QWEN, "Strata 0.1.79 CUDA · Lookup depth 2 · Q4 KV",
            "inference-watch/windows-b-liqdmetal-strata-16k.json", "liqdmetal-strata-pack-on-rtx-3090",
        ),
        (
            "compact-v3", STRATA_COMPACT, "Strata 0.1.79 CUDA · Compact v3 · Q4 KV",
            "inference-watch/windows-b-strata-compact-v3-16k.json", "strata-compact-v3-on-rtx-3090",
        ),
    )
    for key, model, configuration, filename, anchor in configurations:
        if not (ROOT / "results" / filename).is_file():
            continue
        results = standard_api_results(result_file(filename)["shared_code"])
        yield comparison_row(
            f"windows-b-strata-{key}", model, configuration, "Windows 3090 B",
            WINDOWS_STRATA_COHORT[0], results, filename, f"docs/inference-watch.md#{anchor}",
            note="Exact cold identifier recall and the typed tool round trip passed.",
        )


def standard_api_rows():
    for host_key, host in MACS.items():
        filename = f"{host_key}-baseline.json"
        data = result_file(filename)
        yield comparison_row(f"historical-{host_key}-nanbeige", NANBEIGE, "MLX-LM · initial dense baseline",
                             host, "standard-api", standard_api_results(data["benchmark"]), filename, SOLO_METHOD,
                             note="An Ornith download overlapped this run." if host_key == "primary" else None)

    filename = "standalone-moe-benchmarks.json"
    runs = result_file(filename)["runs"]
    stack_names = {
        "dense-baseline": (NANBEIGE, "MLX-LM · dense repeat"),
        "ornith35": (ORNITH_35, "MLX-LM · INT8 KV"),
        "qwen4-mtp-off": (QWEN, "llama.cpp b13104 · MTP off"),
        "qwen4-mtp-on": (QWEN, "llama.cpp b13104 · MTP2"),
    }
    for host, arms in runs.items():
        for arm, report in arms.items():
            model, run = stack_names[arm]
            yield comparison_row(f"historical-{host[-1].lower()}-{arm}", model, run, host, "standard-api",
                                 standard_api_results(report["benchmark"]), filename, SOLO_METHOD)

    filename = "mtp-depth/mtp4-validation-outcome.json"
    medians = result_file(filename)["throughput_medians"]
    cells = {tier: cell(medians[name]["decode_tokens_per_second"], [medians[name]["prompt_tokens"]], 2,
                        note="Median input tokens from the archived summary.")
             for name, tier in CODE_TIERS.items()}
    yield comparison_row("mtp4-mac-b-cold-validation", QWEN, "llama.cpp b13104 · MTP4 cold validation",
                         "Mac B", "standard-api", cells, filename, SOLO_METHOD, source_label="Results summary")

    for host_key, host in MACS.items():
        for directory, window in (("deployment", "64K"), ("long-context", "512K")):
            filename = (f"deployment/{host_key}/throughput.json" if directory == "deployment" else
                        f"long-context/{host_key}-throughput.json")
            yield comparison_row(f"verified-{host_key}-{window.lower()}", QWEN,
                                 f"Splash DFlash 2 · deployed {window} limit", host, "standard-api",
                                 standard_api_results(result_file(filename)), filename, DEPLOYMENT_METHOD)

    paired_runs = (
        ("ornith-pipeline", "JACCL pipeline", "paired-ornith/pipeline-throughput.json"),
        ("ornith-tensor", "JACCL tensor", "paired-ornith/tensor-throughput.json"),
        ("ornith-deployment", "JACCL pipeline · deployed retest", "deployment/pair/throughput.json"),
    )
    for id_, run, filename in paired_runs:
        yield comparison_row(id_, ORNITH_122, run, "Both Macs", "standard-api",
                             standard_api_results(result_file(filename)), filename, PAIR_METHOD)


def stack_rows():
    arms = (
        ("upstream-mtp4", "llama.cpp b13104 · MTP4"),
        ("unsloth-mtp4", "Unsloth b13121 mix · MTP4"),
        ("unsloth-dflash2", "Unsloth b13121 mix · DFlash 2"),
        ("splash-dflash2-retry", "Splash 1.8.0 · DFlash 2"),
    )
    method = "docs/solo-model-testing.md#matched-qwen-serving-stack-comparison-on-mac-a"
    for arm, run in arms:
        filename = f"qwen-stack/{arm}.json"
        data = result_file(filename)
        results = {tier: api_cell(data["workloads"][name]) for name, tier in CODE_TIERS.items()}
        yield comparison_row(arm, QWEN, run, "Mac A", "serving-stacks", results, filename, method)

    for arm, run in (("unsloth-dflash2", "Unsloth b13121 mix · DFlash 2"),
                     ("splash-dflash2", "Splash 1.8.0 · DFlash 2")):
        filename = f"qwen-stack/{arm}-validation.json"
        data = result_file(filename)
        results = {tier: api_cell(data["workloads"][name]) for name, tier in CODE_TIERS.items()}
        yield comparison_row(f"{arm}-validation", QWEN, run, "Mac A", "stack-validation", results, filename, method)


def mtp_depth_rows():
    for depth in (2, 3, 4):
        filename = f"mtp-depth/arm-n{depth}.json"
        prompts = result_file(filename)["prompts"]
        for phase in ("cold", "warm"):
            results = {}
            for prompt in prompts:
                request = prompt[phase]
                output_tokens = request["completion_tokens"]
                if output_tokens >= 32:
                    measurement = api_cell([request])
                else:
                    measurement = cell(None, [request["prompt_tokens"]], 0,
                                       note=f"Recall-only response, {output_tokens} generated tokens.")
                results[CODE_TIERS[prompt["name"]]] = measurement
            yield comparison_row(f"mtp{depth}-{phase}", QWEN, f"llama.cpp b13104 · MTP{depth}",
                                 "Mac B", f"mtp-depth-{phase}", results, filename, MTP_DEPTH_METHOD)


def rpc_rows():
    for transport, execution, host in (
        ("solo", "Metal", "Mac A"), ("rdma", "RPC over RDMA", "Both Macs"), ("tcp", "RPC over TCP", "Both Macs"),
    ):
        filename = f"rpc/{transport}.json"
        generation = next(sample for sample in result_file(filename) if sample["n_prompt"] == 0 and sample["n_gen"])
        results = {"zero": cell(generation["avg_ts"], [0], len(generation["samples_ts"]),
                                note=f"{generation['n_gen']} generated tokens per run.")}
        yield comparison_row(f"llama-bench-{transport}", QWEN, f"llama-bench · {execution}", host, "llama-bench",
                             results, filename, "docs/dual-model-testing.md#no-speculation-matched-microbenchmarks")

    for arm, execution, host in (("solo-mtp4", "Metal", "Mac A"), ("split-rdma-mtp4", "RPC over RDMA", "Both Macs")):
        filename = f"rpc/{arm}.json"
        results = {"1k": api_cell(result_file(filename)["samples"])}
        yield comparison_row(f"rpc-{arm}", QWEN, f"llama.cpp MTP4 · {execution}", host, "rpc-mtp", results,
                             filename, "docs/dual-model-testing.md#mtp4-through-the-chat-api")

    filename = "long-context/paired-qwen4-rdma.json"
    results = {}
    for tier, sample in zip(("1k", "64k", "128k"), result_file(filename)["samples"], strict=True):
        markers = sample["sentinels"].values()
        results[tier] = cell(sample["client_decode_tokens_per_second"], [sample["input_tokens"]], 1,
                             cache=[sample["cached_input_tokens"]],
                             note=f"Exact recall {sum(markers)}/{len(markers)}, {sample['output_tokens']} output tokens.")
    yield comparison_row("rpc-rdma-extended", QWEN, "llama.cpp MTP4 · RPC over RDMA", "Both Macs", "rpc-extended",
                         results, filename, "docs/large-context-testing-and-hermes.md#combining-the-macs-over-thunderbolt-5")


def ornith_prefix_rows():
    arms = (
        ("legacy", "Deployed pipeline · INT8 KV"), ("v2-parent", "V2 parent · unquantized KV"),
        ("v2-pr", "V2 with PR #2154 · unquantized KV"), ("v2-parent-fresh-32k", "V2 parent · fresh server"),
        ("v2-pr-fresh-32k", "V2 with PR #2154 · fresh server"),
    )
    for arm, run in arms:
        filename = f"paired-ornith/warm-cache/{arm}.json"
        data = result_file(filename)
        freshness = "fresh" if "fresh" in arm else "prefix"
        for phase in ("cold", "edited"):
            results = {}
            for prefix, tier in ((16384, "16k"), (32768, "32k")):
                trials = [trial for trial in data["samples"] if trial["shared_prefix_tokens"] == prefix]
                if not trials:
                    continue
                requests = [trial["requests"][phase] for trial in trials if phase in trial["requests"]]
                if requests:
                    found = sum(request["recall_found"] for request in requests)
                    total = sum(request["recall_total"] for request in requests)
                    memory_note = " A second trial ran out of Metal memory." if len(requests) < len(trials) else ""
                    measurement = from_samples(requests, input_key="input_tokens", rate_key="decode_tokens_per_second",
                                               engine_cache_key="cached_input_tokens",
                                               note=f"Exact recall {found}/{total}.{memory_note}")
                else:
                    measurement = cell(None, "32,836 planned", 0, note="Metal out of memory.")
                results[tier] = measurement
            yield comparison_row(f"ornith-{arm}-{phase}", ORNITH_122, run, "Both Macs",
                                 f"ornith-{freshness}-{phase}", results, filename, PREFIX_METHOD)


def special_runtime_rows():
    filename = "exl3/primary-qwen4.json"
    for mode, arm in result_file(filename)["arms"].items():
        run = "mlx-exl3 0.1.0 · MTP2" if mode == "mtp" else "mlx-exl3 0.1.0 · MTP off"
        results = {}
        for name, tier in (("short", "1k"), ("medium", "8k"), ("long", "64k")):
            case = arm["cases"][name]
            results[tier] = cell(case["decode_tok_s"], [case["input_tokens"]], 1,
                                 note=f"Exact recall {case['retrieved']}/{case['expected']}, {case['output_tokens']} output tokens.")
        yield comparison_row(f"qwen4-exl3-{mode}", QWEN_EXL3, run, "Mac A", "exl3-ledger", results, filename,
                             "docs/mlx-exl3-testing.md#qwen4-25-bpw-on-mac-a")

    filename = "exl3/worker-llama-api.json"
    streams = result_file(filename)["streaming_runs"]
    results = {"1k": cell(median(stream["sse_tokens_per_s_after_first"] for stream in streams),
                          [stream["usage"]["prompt_tokens"] for stream in streams], len(streams))}
    yield comparison_row("llama-exl3-stream", LLAMA, "mlx-exl3 0.1.0 · API stream", "Mac B", "llama-exl3-smoke",
                         results, filename, "docs/mlx-exl3-testing.md#runtime-and-api-checks-on-mac-b")

    for arm, speculative in (("dspark", "Bundled DSpark"), ("dflash", "Inco DFlash 2")):
        filename = f"inkling/{arm}.json"
        for run in result_file(filename)["runs"]:
            baseline = run["run"] == "baseline"
            label = f"Greedy control for {speculative}" if baseline else speculative
            results = {"variable": cell(run["decode_tok_s"], "Unrecorded", 9,
                                        note="Three repeats each of short chat, code, and math.")}
            yield comparison_row(f"inkling-{arm}-{'greedy' if baseline else 'draft'}", INKLING, label,
                                 "Mac A", "inkling", results, filename, "docs/solo-model-testing.md#inkling-2-mini")

    filename = "swift/worker-coding.json"
    for name, record in result_file(filename)["models"].items():
        trials = record["trials"]
        metrics = [trial["splash_metrics_delta"] for trial in trials]
        outputs = sum(trial["decode_output_tokens"] for trial in metrics)
        decode_s = sum(trial["decode_wall_ms"] for trial in metrics) / 1000
        results = {"variable": cell(outputs / decode_s, "Varies", len(trials),
                                    note="Engine decode rate aggregated over all requests in the coding fixtures.")}
        yield comparison_row(f"swift-coding-{name}", SWIFT if name == "swift" else QWEN,
                             "Splash DFlash 2 · INT8 KV · Hermes Low", "Mac B", "swift-hermes", results, filename,
                             "docs/qwen4-nvfp4-and-swift.md#swift-hermes-coding-results")


    filename = "laya/routing.json"
    routing = result_file(filename)
    accuracy = routing["fixture_accuracy"]
    latency = routing["warm_latency_ms"]
    yield comparison_row(
        "laya-gpu-routing", ("Laya multilingual · MLX", "laya-mlx"), "laya-mlx 0.12.0 · GPU",
        "Mac A", "laya-routing", {"variable": cell(None, "", 0)}, filename,
        "docs/solo-model-testing.md#laya-and-runtime-preflight",
        note=(f"{accuracy['correct']}/{accuracy['total']} correctly routed. "
              f"{latency['p50']:.3f} ms p50 and {latency['p95_nearest_rank']:.3f} ms p95 "
              f"over {routing['timed_predictions']} timed classifications."),
    )


def repository_cell(attempts, settings):
    measured = [sample for sample in attempts
                if sample["status"] == "measured" and sample.get("decode_tok_s") is not None]
    completed = [sample for sample in attempts if sample.get("input_tokens") is not None]
    measured_inputs = [sample["input_tokens"] for sample in measured or completed]
    if not measured_inputs:
        measured_inputs = [sample["server_input_tokens"] for sample in attempts if sample.get("server_input_tokens") is not None]
    markers = [sample["checks"] for sample in completed if sample.get("checks")]
    latencies = [sample["ttft_s"] for sample in measured or completed if sample.get("ttft_s") is not None]
    cached = [sample["cached_input_tokens"] for sample in measured if sample.get("cached_input_tokens") is not None]
    notes = []
    if latencies:
        notes.append(f"TTFT {median(latencies):.2f} s")
    if markers:
        found = sum(check["record_ids_found"] for check in markers)
        expected = sum(check["record_ids_expected"] for check in markers)
        signatures = sum(check["required_function_signature"] for check in markers)
        notes.extend((f"IDs {found}/{expected}", f"Signature {signatures}/{len(markers)}"))
    if completed:
        notes.append(f"{token_range([sample['output_tokens'] for sample in completed])} output tokens")
    if any(sample["status"] == "above_serving_context" for sample in attempts):
        limit = settings.get("serving_context_limit_tokens")
        notes.append(f"Above {limit:,} tested cap" if limit else "Above context cap")
    if any(sample["status"] == "fixture_exceeds_tier" for sample in attempts):
        notes.append("The minimum fixture and reserved output exceed this tier.")
    if short := sum(sample["status"] == "short_or_unmeasurable_output" for sample in attempts):
        notes.append(f"{short} replies without a sustained decode measurement.")
    failed = [sample for sample in attempts if sample["status"] == "request_failed"]
    if any("out of memory" in sample.get("error", "").lower() for sample in failed):
        notes.append("Metal out of memory")
    elif failed:
        notes.append(f"{len(failed)} requests failed. See raw results for errors.")
    rate = median(sample["decode_tok_s"] for sample in measured) if measured else None
    return cell(rate, measured_inputs or "Unrecorded", len(measured), cache=cached or None, note=" · ".join(notes))


def windows_repository_rows(context, cohort):
    filename = f"inference-watch/windows-a-gguf-{context}-repository.json"
    if not (ROOT / "results" / filename).is_file():
        return
    arms = result_file(filename)["arms"]
    for name, model in (("qwen", QWEN_GGML_GGUF), ("selfforge", SELFFORGE)):
        report = arms[name]["report"]
        groups = defaultdict(list)
        for sample in report["samples"]:
            groups[REPOSITORY_WINDOWS[sample["level_tokens"]]].append(sample)
        results = {tier: repository_cell(samples, report["client_settings"]) for tier, samples in groups.items()}
        row_prefix = "windows-a-gguf-repo" if context == "64k" else f"windows-a-gguf-repo-{context}"
        yield comparison_row(
            f"{row_prefix}-{name}", model, "llama.cpp b13265 CUDA · Q4_K_M · 26 CPU-expert layers",
            "Windows 3090 A", cohort[0], results, filename,
            f"docs/inference-watch.md#rtx-3090-repository-prompts-at-{context}",
        )


def repository_rows():
    paths = sorted((ROOT / "results/repo-context").glob("*.json"))
    if not paths:
        return
    catalog = json.loads((ROOT / "docs/assets/model-catalog.json").read_text())["models"]
    model_names = {model["id"]: model["name"] for model in catalog}
    reports = defaultdict(list)
    for path in paths:
        filename = path.relative_to(ROOT / "results").as_posix()
        report = result_file(filename)
        series = report.get("run_metadata", {}).get("comparison_series", path.stem)
        reports[series].append((filename, report))
    for series, members in reports.items():
        members.sort(key=lambda item: Path(item[0]).stem != series)
        filename, report = members[0]
        settings = report.get("client_settings", {})
        metadata = report.get("run_metadata", {})
        catalog_id = metadata.get("model_id")
        model = (model_names.get(catalog_id, report["model"]), catalog_id if catalog_id in model_names else None)
        host = metadata.get("host", "Unrecorded")
        configuration = metadata.get("configuration", series.replace("-", " "))
        grouped = defaultdict(list)
        interruptions = defaultdict(list)
        for _, trial in members:
            tags = trial.get("run_metadata", {})
            trial_settings = trial.get("client_settings", {})
            comparison_settings = ("serving_context_limit_tokens", "max_output_tokens", "temperature", "reasoning", "prompt_cache")
            if (tags.get("model_id") != catalog_id or tags.get("host", "Unrecorded") != host
                    or trial["fixture"] != report["fixture"]
                    or any(trial_settings.get(key) != settings.get(key) for key in comparison_settings)):
                raise ValueError(f"Unmatched settings in benchmark series {series}.")
            for sample in trial["samples"]:
                grouped[REPOSITORY_WINDOWS[sample["level_tokens"]]].append(sample)
            if interrupted := trial.get("interrupted_tier_tokens"):
                interruptions[REPOSITORY_WINDOWS[interrupted]].append(trial.get("interruption", "Trial interrupted."))
        results = {tier: repository_cell(attempts, settings) for tier, attempts in grouped.items()}
        for tier, reasons in interruptions.items():
            if tier not in results:
                results[tier] = cell(None, "", 0, note=reasons[0])
            else:
                results[tier]["note"] += f" · {len(reasons)} interrupted attempts linked"
        notes = []
        if output_cap := settings.get("max_output_tokens"):
            notes.append(f"Output cap {output_cap:,} tokens.")
        if limit := settings.get("serving_context_limit_tokens"):
            notes.append(f"Tested context cap {limit:,} tokens.")
        if report.get("calibration_error"):
            notes.append("Input calibration failed. See raw results for the error.")
        elif report.get("runner_error"):
            notes.append("The benchmark runner reported an error. See raw results.")
        method = PAIRED_REPOSITORY_METHOD if host == "Mac A + Mac B" else REPOSITORY_METHOD
        row = comparison_row(f"repo-context-{series}", model, configuration, host, "repo-context",
                             results, filename, method, note=" ".join(notes),
                             source_label=metadata.get("evidence_label", "Raw results"))
        if len(members) > 1:
            row["additionalSources"] = [
                github_link(trial["run_metadata"].get("evidence_label", "Additional raw results"), f"results/{extra}")
                for extra, trial in members[1:]
            ]
        yield row


def current_recommendation(repository):
    row_id = "repo-context-mac-b-splash-stock-int8"
    evidence = "repo-context/mac-b-splash-stock-int8-512k-final.json"
    if not any(row["id"] == row_id for row in repository) or not (ROOT / "results" / evidence).is_file():
        return None
    sample = result_file(evidence)["samples"][0]
    return {
        "modelId": QWEN[1],
        "rowId": row_id,
        "name": "Qwen4-35B-A3B with Splash + DFlash 2",
        "configuration": "Unsloth UD-Q4_K_XL GGUF · sparse MoE · INT8 KV · 524,288-token window",
        "summary": "Best overall for everyday Hermes use on the tested 48 GiB M5 Pro Macs. The sparse MoE activates about 3B parameters from its 35B backbone per token, and the DFlash 2 draft accelerates generation on a single Mac.",
        "reasons": [
            {
                "title": "Verified agent work",
                "text": "Both Macs passed structured tool calls, native delegation, and code edits with independent acceptance tests. Swift finished a smaller coding suite 8.4% sooner on one Mac. The stock checkpoint has broader verification across both Macs.",
                "source": github_link("Hermes agent checks", "docs/local-ai-testing-and-deployment.md#production-standalone-verification"),
            },
            {
                "title": "Headroom for long sessions",
                "text": "Both Macs recalled all 6 records at 512K and missed records at 1M. Hermes starts local compaction at 393,216 tokens, leaving room for tool output and replies as the conversation grows.",
                "source": github_link("Context and compaction results", "docs/large-context-testing-and-hermes.md"),
            },
            {
                "title": "Decode and first-token latency",
                "text": (
                    f"At {sample['input_tokens']:,} fresh repository tokens, decode was {sample['decode_tok_s']:.2f} tok/s "
                    f"after a {sample['ttft_s']:.2f}-second first-token wait. Keep routine prompts focused and reuse "
                    "a stable prefix when possible."
                ),
                "source": github_link("512K repository run", f"results/{evidence}"),
            },
        ],
        "profile": "hermes -p mac-ai-splash",
        "links": [
            {"label": "Model and checkpoint files", "url": f"#models/{QWEN[1]}"},
            {"label": "Matched coding results", "url": "#master-comparison/repo-context"},
            github_link("Swift coding comparison", "docs/qwen4-nvfp4-and-swift.md#swift-hermes-coding-results"),
        ],
    }


def architecture_sweep_rows():
    """Keep differing hosts, context caps, and graph execution modes in separate cohorts."""
    method = "docs/architecture-sweep.md#current-measured-runtime-trials"
    model = ("Qwen4-35B-A3B · 4-bit MLX", "qwen4-mometal-mlx")
    lfm = ("LFM2.5-24B-A2B · 4-bit MLX", "lfm25-24b-mlx")
    rows, cohorts = [], []

    def work_cells(work, blocked=False, tier_map=CODE_TIERS):
        cells = {}
        for workload, tier in tier_map.items():
            samples = [sample for sample in work.get(workload, {}).get("samples", [])
                       if sample.get("reliable_decode_sample", True) and sample.get("decode_tokens_per_second") is not None]
            if len(samples) == 3:
                cells[tier] = api_cell(samples, note="Arm later blocked; completed tier only." if blocked else None)
            else:
                cells[tier] = cell(None, [sample["prompt_tokens"] for sample in samples] or "Unrecorded",
                                   len(samples), note="Incomplete or blocked tier.")
        return cells

    oxil_cohort = ("architecture-mac-a-oxil", "OXiL 0.1.8 on Mac A",
                   "Identical affine 4-bit checkpoint, TQ4 KV and mapped PLE. Three shared-code samples per tier. DFlash2 configured, but engine draft acceptance telemetry absent. Native checks only one per case.")
    for arm, label in (("plain", "Draft Off"), ("dflash2", "DFlash2 configured")):
        filename = f"architecture-sweep/mac-a-oxil-018-{arm}.json"
        if not (ROOT / "results" / filename).exists():
            continue
        report = result_file(filename)
        rows.append(comparison_row(f"architecture-oxil-{arm}", model, f"OXiL 0.1.8 · TQ4 KV · {label}", "Mac A",
                                   oxil_cohort[0], work_cells(report["shared_code"]["workloads"]), filename, method))
    if any(row["cohort"] == oxil_cohort[0] for row in rows):
        cohorts.append(oxil_cohort)

    omlx_cohort = ("architecture-mac-a-omlx-native-vlm", "oMLX native VLM Qwen4 on Mac A",
                   "Exact same stock affine 4-bit target, TurboQuant 4-bit KV requested and logged, physical cache layout unverified, and PLE mmap. Three shared-code repeats per tier. DFlash2 attached with adaptive mode; no numerical draft acceptance telemetry. Short decode variability is retained in the raw samples.")
    for arm, label in (("plain", "Draft Off"), ("dflash2", "Adaptive DFlash2")):
        filename = f"architecture-sweep/mac-a-qwen4-omlx-vlm-{arm}.json"
        if not (ROOT / "results" / filename).exists():
            continue
        if not any(cohort[0] == omlx_cohort[0] for cohort in cohorts):
            cohorts.append(omlx_cohort)
        report = result_file(filename)
        rows.append(comparison_row(f"architecture-omlx-vlm-{arm}", model, f"oMLX 0.8.6rc2 · VLM · TQ4 requested · {label}", "Mac A", omlx_cohort[0],
                                   work_cells(report.get("shared_code", {}).get("workloads", {}), report.get("status") == "blocked"), filename,
                                   "docs/architecture-sweep.md#omlx-qwen4-automatic-native-vlm-recovery", note=report.get("status")))

    mac_b_cohorts_added = False
    for filename in ("architecture-sweep/mac-b-stock-qwen4-runtime-matrix.json", "architecture-sweep/mac-b-unsloth-stock-runtime-matrix.json"):
        if not (ROOT / "results" / filename).exists():
            continue
        report = result_file(filename)
        cohort = ("architecture-mac-b-runtime", "Mac B current Qwen4 runtimes at 64K",
                  "Three shared-code requests per tier; stock UD-Q4_K_XL target, one slot. Different draft/KV and cache treatment, and two blocked repository arms.")
        repository_cohort = ("architecture-mac-b-repository", "Mac B Qwen4 repository at 64K",
                             "One fresh near-59K repository request per completed runtime. Memory guard stopped two arms.")
        if not mac_b_cohorts_added:
            cohorts.extend((cohort, repository_cohort))
            mac_b_cohorts_added = True
        for key, arm in report["arms"].items():
            configuration = arm.get("runtime_configuration") or arm["effective_configuration"]
            draft = configuration.get("draft") or configuration.get("requested_draft")
            placement = configuration.get("requested_placement", "manual fit")
            label = f"{configuration['runtime']} · {draft} · {placement}"
            repo_status = arm.get("repository_context_status") or arm.get("64k_repository_status") or ("Measured" if arm.get("repo_context") else "Blocked")
            rows.append(comparison_row(f"architecture-mac-b-{key}", QWEN, label, "Mac B", cohort[0],
                                       work_cells(arm["workloads"]), filename, method,
                                       note=repo_status))
            samples = arm.get("repo_context", {}).get("samples", [])
            result = from_samples(samples, input_key="input_tokens", rate_key="decode_tok_s", engine_cache_key="cached_input_tokens") if samples else cell(None, "Unrecorded", 0, note=repo_status)
            rows.append(comparison_row(f"architecture-mac-b-repo-{key}", QWEN, label, "Mac B", repository_cohort[0],
                                       {"64k": result}, filename, "docs/architecture-sweep.md#current-repository-context-checks"))

    for host in ("a", "b"):
        filename = f"architecture-sweep/windows-{host}-b13435-moe-fit.json"
        if not (ROOT / "results" / filename).exists():
            continue
        for run in result_file(filename)["runs"]:
            mode = run.get("execution", "default")
            cohort = (f"architecture-windows-{host}-{mode}", f"Windows 3090 {host.upper()} b13435 · {mode} CUDA graphs",
                      "Three shared-code requests for each complete tier, same stock GGML Q4_K_M target, 16K Q8 KV, draft Off. Both fit paths are hybrid due to host-resident/mapped PLE. Blocked arms are partial and not qualified.")
            cohorts.append(cohort)
            for arm in run["arms"]:
                blocked = arm["status"] != "complete"
                label = f"llama.cpp b13435 · {arm['mode']} fit · {mode} graphs"
                rows.append(comparison_row(f"{cohort[0]}-{arm['mode']}", QWEN_GGML_GGUF, label, f"Windows 3090 {host.upper()}", cohort[0],
                                           work_cells(arm.get("shared_code", {}).get("workloads", {}), blocked), filename, method,
                                           note="Blocked after partial direct observations." if blocked else "Typed API and recall passed; native Hermes pending."))

    lfm_cohort = ("architecture-mac-a-lfm25", "LFM2.5 24B stack comparison on Mac A",
                  "Always-on reasoning, 256 generated-token cap and separate LFM tokenizer. MLX runs share the official 4-bit checkpoint; llama.cpp uses GGUF Q4_K_M. Cache strategies and configured context differ. Native quality and blocked attempts appear in the architecture report.")
    lfm_gguf = ("LFM2.5-24B-A2B · Q4_K_M GGUF", "lfm25-24b-gguf")
    lfm_names = (("mac-a-lfm25-molten-010.json", "molten", lfm),
                 ("mac-a-lfm25-mlx-lm-0322.json", "mlx-lm", lfm),
                 ("mac-a-lfm25-rapid-121.json", "rapid", lfm),
                 ("mac-a-lfm25-rapid-lfm-parser.json", "rapid-parser", lfm),
                 ("mac-a-lfm25-llama-b13435.json", "llama", lfm_gguf),
                 ("mac-a-lfm25-omlx-plain.json", "omlx", lfm))
    for name, arm, target in lfm_names:
        filename = f"architecture-sweep/{name}"
        if not (ROOT / "results" / filename).exists():
            continue
        if not any(cohort[0] == lfm_cohort[0] for cohort in cohorts):
            cohorts.append(lfm_cohort)
        report = result_file(filename)
        results = work_cells(report.get("shared_code", {}).get("workloads", {}), report["status"] == "blocked",
                             tier_map={"short":"1k", "medium":"3k", "long":"8k"})
        native = report.get("native_fleet", {}).get("results", [])
        status = "; ".join(f"{trial['case']}: {trial['status']}" for trial in native) if native else report.get("error", report.get("status", "Native trials pending."))
        rows.append(comparison_row(f"architecture-lfm25-{arm}", target, report["runtime"] + " · always-on reasoning", "Mac A", lfm_cohort[0],
                                   results, filename, "docs/architecture-sweep.md#lfm25-standalone-runtime-comparisons", note=report["status"] + ": " + status))
    ora_filename = "architecture-sweep/mac-b-ora-runtime-matrix.json" if (ROOT / "results/architecture-sweep/mac-b-ora-runtime-matrix.json").exists() else "architecture-sweep/mac-b-ora-splash182-64k.json"
    stock_filename = "architecture-sweep/mac-b-stock-qwen4-runtime-matrix.json"
    if (ROOT / "results" / ora_filename).exists() and (ROOT / "results" / stock_filename).exists():
        direct_cohort = ("architecture-ora-stock-mac-b", "Ora versus stock Qwen4 · Mac B 64K",
                         "Same Splash 1.8.2, Inco DFlash2, INT8 KV, requested 16 GiB expert budget and 64K slot. Ora loaded all 12,449 MiB routed experts with SSD-streamed PLE; the target quant and resulting effective placement differ. Three matched code requests per tier.")
        repo_cohort = ("architecture-ora-stock-mac-b-repo", "Ora versus stock Qwen4 · Mac B 64K repository",
                       "One completed fresh ~59K input per target; both passed exact identifier and signature checks. 512K capacity unverified for this configuration.")
        cohorts.extend((direct_cohort, repo_cohort))
        for arm, target, filename in (("stock", QWEN, stock_filename), ("ora", QWEN_ORA, ora_filename)):
            report = result_file(filename)["arms"]["splash-dflash2"]
            label = "Splash 1.8.2 · DFlash2 · 16 GiB experts"
            rows.append(comparison_row(f"architecture-ora-stock-{arm}", target, label, "Mac B", direct_cohort[0],
                                       work_cells(report["workloads"]), filename, "docs/architecture-sweep.md#ora-versus-stock-qwen4-at-matched-64k-runtime-cap"))
            samples = report["repo_context"]["samples"]
            result = from_samples(samples, input_key="input_tokens", rate_key="decode_tok_s", engine_cache_key="cached_input_tokens")
            rows.append(comparison_row(f"architecture-ora-stock-repo-{arm}", target, label, "Mac B", repo_cohort[0],
                                       {"64k": result}, filename, "docs/architecture-sweep.md#ora-versus-stock-qwen4-at-matched-64k-runtime-cap"))

    if ora_filename.endswith("mac-b-ora-runtime-matrix.json"):
        stack_cohort = ("architecture-mac-b-ora-runtime-stack", "Ora runtime stack at matched 64K Mac B",
                        "Same Ora 3.5bpw target and 65,536-token slot; distinct serving engine, draft and KV. Three direct requests per tier. All five native and repository checks completed once.")
        stack_repo = ("architecture-mac-b-ora-runtime-repo", "Ora runtime stack near-59K repository prompts",
                      "One fresh ~59K actual repository input in each of the five Ora runtime arms.")
        cohorts.extend((stack_cohort, stack_repo))
        report = result_file(ora_filename)
        for arm, data in report["arms"].items():
            config = data.get("effective_configuration") or data.get("runtime_configuration")
            label = config["runtime"] + " · " + (config.get("requested_draft") or config.get("draft"))
            rows.append(comparison_row(f"architecture-ora-stack-{arm}", QWEN_ORA, label, "Mac B", stack_cohort[0],
                                       work_cells(data["workloads"]), ora_filename, "docs/architecture-sweep.md#current-measured-runtime-trials"))
            samples = data["repo_context"]["samples"]
            result = from_samples(samples, input_key="input_tokens", rate_key="decode_tok_s", engine_cache_key="cached_input_tokens")
            rows.append(comparison_row(f"architecture-ora-stack-repo-{arm}", QWEN_ORA, label, "Mac B", stack_repo[0],
                                       {"64k": result}, ora_filename, "docs/architecture-sweep.md#current-repository-context-checks"))

    qad = ("LFM2.5-24B-A2B · QAD Q4_0 GGUF", "lfm25-qad-q4-gguf")
    qad_cohort = ("architecture-windows-b-lfm25-qad", "LFM2.5 QAD reasoning budget on RTX 3090 B",
                  "Full CUDA target and KV, 64K slot. A 512-token arm never emitted visible answers and failed recall; it has no eligible throughput rate. The 4096-token arm passed direct recall and normalized numeric tool final; native qualification pending.")
    for budget in (512, 4096):
        filename = f"architecture-sweep/windows-b-lfm25-qad-{budget}.json"
        if not (ROOT / "results" / filename).exists():
            continue
        report = result_file(filename)
        if not any(cohort[0] == qad_cohort[0] for cohort in cohorts):
            cohorts.append(qad_cohort)
        results = {}
        for workload, tier in {"short":"1k", "medium":"3k", "long":"8k"}.items():
            samples = report["workloads"].get(workload, [])
            if len(samples) == 3 and all(sample.get("visible_output") for sample in samples):
                results[tier] = api_cell(samples, note=report["classification"])
            else:
                results[tier] = cell(None, [sample["prompt_tokens"] for sample in samples] or "Unrecorded", len(samples), note="No visible final answers; reasoning budget hit.")
        rows.append(comparison_row(f"architecture-windows-b-lfm25-qad-{budget}", qad, f"llama.cpp b13435 · full CUDA · {budget} output budget", "Windows 3090 B", qad_cohort[0], results, filename, "docs/architecture-sweep.md#rtx-3090-lfm25-qad-reasoning-budget-screen", note=report["classification"]))

    mini = ("MiniCPM5-15B-A2.5B · Q8_0 GGUF", "minicpm5-15b-q8-gguf")
    mini_cohort = ("architecture-windows-a-minicpm5", "MiniCPM5 Q8 on RTX 3090 A",
                   "Full CUDA target and KV and 64K configured slot. Off output screen has visible answers and exact recall; initial typed tool failed; native pending.")
    filename = "architecture-sweep/windows-a-minicpm5-q8-128.json"
    if (ROOT / "results" / filename).exists():
        report = result_file(filename)
        cohorts.append(mini_cohort)
        results = {tier: api_cell(report["workloads"][workload], note="Direct rates only; typed tool failed.")
                   for workload, tier in {"short":"1k", "medium":"3k", "long":"8k"}.items()}
        rows.append(comparison_row("architecture-windows-a-minicpm5-q8", mini, "llama.cpp b13435 · full CUDA · Off · 128 output cap", "Windows 3090 A", mini_cohort[0], results, filename, "docs/architecture-sweep.md#rtx-3090-minicpm5-q8-standalone-screening", note=report["classification"]))
    mini_mlx = ("MiniCPM5-15B-A2.5B · official 4-bit MLX", "minicpm5-15b-mlx")
    recovery = (("mac-a-minicpm5-rapid-admission-fix.json", "minicpm-rapid", mini_mlx, "architecture-mac-a-minicpm5-mlx", "MiniCPM5 official MLX on Mac A"),
                ("mac-a-minicpm5-mlx-vlm-admission-fix.json", "minicpm-mlx-vlm", mini_mlx, "architecture-mac-a-minicpm5-mlx", "MiniCPM5 official MLX on Mac A"),
                ("mac-a-qwen4-rapid-plain-admission-fix.json", "qwen4-rapid-plain", model, "architecture-mac-a-qwen4-rapid-recovery", "Qwen4 Rapid-MLX semantic Off recovery on Mac A"))
    for name, arm, target, cohort_id, title in recovery:
        filename=f"architecture-sweep/{name}"
        if not (ROOT / "results" / filename).exists():continue
        report=result_file(filename)
        if not any(c[0]==cohort_id for c in cohorts):cohorts.append((cohort_id,title,"Three 128-output code requests per tier with semantically Off reasoning after corrected API readiness; same model within cohort. Actual context/cache differ by runtime. Native case evidence separate."))
        cells=work_cells(report.get("shared_code",{}).get("workloads",{}),report.get("status")=="blocked")
        notes=report.get("status")+"; "+"; ".join(f"{case['case']}: {case['status']}" for case in report.get("native_fleet",{}).get("results",[]))
        rows.append(comparison_row(f"architecture-recovery-{arm}",target,report["runtime"],"Mac A",cohort_id,cells,filename,"docs/architecture-sweep.md#corrected-rapid-and-mlx-vlm-standalone-trials",note=notes))

    for host in ("a","b"):
        for cap in ("64k","32k"):
            filename=f"architecture-sweep/windows-{host}-llamampere-v091-q8-{cap}.json"
            if not (ROOT / "results" / filename).exists():continue
            report=result_file(filename)
            cohort_id=f"architecture-windows-{host}-llamampere-q8-{cap}"
            cohorts.append((cohort_id,f"Windows 3090 {host.upper()} llamAmpere Q8 KV · {cap}","Strict full-CUDA native baseline and MTP3 attempted on same 24GB preset, Q8 KV and configured cap. Native rates are weighted provider decode per full trial; skipped attempts after guard remain explicit. No-draft and draft arms have different memory use."))
            for mode in ("baseline","mtp3"):
                summary=report.get("summary",{}).get(mode,{})
                completed=summary.get("completed",0)
                passed=summary.get("native_acceptance_passed",0)
                skipped=sum(x["mode"]==mode for x in report.get("unexecuted_after_admission_failure",[]))
                rate=summary.get("provider_decode_tok_s",{}).get("median") if completed else None
                note=("Native provider inference unavailable below 64,000-token custom-provider minimum; direct results separate." if cap=="32k" else f"Native acceptance {passed}/{completed}; attempted {summary.get('attempted',0)}; skipped after guard {skipped}.")
                if completed:note+=f" Median wall {summary['wall_s']['median']:.2f}s; E2E {summary['end_to_end_tok_s']['median']:.2f} tok/s."
                rows.append(comparison_row(f"{cohort_id}-{mode}",QWEN_XYLOLABS,"llamAmpere v0.9.1 · Q8 KV · "+("draft Off" if mode=="baseline" else "MTP3"),f"Windows 3090 {host.upper()}",cohort_id,{"variable":cell(rate,"Varied multi-turn input",completed,note=note)},filename,"docs/architecture-sweep.md#rtx-3090-llamampere-091-native-qsa-admission"))
                if cap=="32k":
                    direct_id=cohort_id+"-direct"
                    if not any(c[0]==direct_id for c in cohorts):
                        cohorts.append((direct_id,f"Windows 3090 {host.upper()} llamAmpere Q8 KV · 32K direct", "Same target, full CUDA target and draft (if enabled), Q8 KV, reasoning Off, nine code samples per tier from three processes. Native unavailable below Hermes minimum 64,000 tokens; direct typed and recall qualification separate."))
                    trials=[t for t in report["trials"] if t["mode"]==mode and t.get("shared_code")]
                    direct_results={}
                    for workload,tier in CODE_TIERS.items():
                        samples=[s for t in trials for s in t["shared_code"]["workloads"].get(workload,{}).get("samples",[]) if s.get("decode_tokens_per_second") is not None]
                        if samples:direct_results[tier]=api_cell(samples, note="Direct only; no native Hermes inference at 32K.")
                    if direct_results:
                        rows.append(comparison_row(f"{direct_id}-{mode}",QWEN_XYLOLABS,"llamAmpere v0.9.1 · Q8 KV · "+("draft Off" if mode=="baseline" else "MTP3"),f"Windows 3090 {host.upper()}",direct_id,direct_results,filename,"docs/architecture-sweep.md#rtx-3090-llamampere-q8-32k-direct-mtp3-recovery"))

    ora512="architecture-sweep/mac-b-ora-splash512k-matrix.json" if (ROOT / "results/architecture-sweep/mac-b-ora-splash512k-matrix.json").exists() else "architecture-sweep/mac-b-ora-splash180-512k-control.json"
    if (ROOT / "results" / ora512).exists():
        report=result_file(ora512)
        cap_cohort=("architecture-mac-b-ora-splash-512k", "Ora Splash versions on Mac B at 512K cap", "Same Ora 3.5bpw target, DFlash2, INT8 KV and requested expert budget. Three shared-code samples per direct tier; configured cap 524,288, distinct from earlier 64K-cap matrix.")
        cap_repo=("architecture-mac-b-ora-splash-512k-repo", "Ora Splash 512K-cap actual repository contexts", "Fresh actual ~59K and ~472K repository prompts per runtime. Native trials separately reported in architecture source.")
        cohorts.extend((cap_cohort,cap_repo))
        for key,arm in report["arms"].items():
            rows.append(comparison_row(f"architecture-ora-512k-{key}",QWEN_ORA,key+" · 512K cap","Mac B",cap_cohort[0],work_cells(arm["workloads"]),ora512,"docs/architecture-sweep.md#ora-splash-version-comparison-at-512k-cap"))
            cells={}
            for sample in arm.get("repo_context",{}).get("samples",[]):
                level=sample.get("level_tokens");tier=REPOSITORY_WINDOWS.get(level)
                if tier and sample.get("decode_tok_s") is not None:cells[tier]=from_samples([sample],input_key="input_tokens",rate_key="decode_tok_s",engine_cache_key="cached_input_tokens")
            rows.append(comparison_row(f"architecture-ora-512k-repo-{key}",QWEN_ORA,key+" · 512K cap","Mac B",cap_repo[0],cells,ora512,"docs/architecture-sweep.md#ora-512k-configured-repository-and-native-acceptance"))
    # December 18 follow-up cohorts preserve matched host and workload scopes.
    for path in sorted((ROOT / "results/architecture-sweep").glob("mac-a-dec18-*.json")):
        report = result_file(path.relative_to(ROOT / "results").as_posix())
        filename = path.relative_to(ROOT / "results").as_posix()
        key = path.stem.removeprefix("mac-a-dec18-")
        is_mini = "minicpm5" in key
        target = mini_mlx if is_mini else model
        label = report["runtime"] + " · 65,536-token slot"
        if "omlx" in report["runtime"].lower():
            settings = report.get("settings", {})
            label += " · " + str(settings.get("draft", "Off")) + " · " + str(report.get("effective_loader", {}).get("effective_kv") or settings.get("kv", "KV unknown"))
        if "recovery" in key:
            label += " · fresh native recovery"
        elif "mlxlm-03" in key:
            label += " · long-prefill cohort"
        stem = "architecture-dec18-minicpm-mlx" if is_mini else "architecture-dec18-qwen4-omlx086"
        method = "docs/architecture-sweep.md#december-18-morning-apple-follow-up"
        work = report.get("shared_code", {}).get("workloads", {})
        if work:
            cohort = (stem + "-direct", "December 18 Mac A framework and runtime follow-up · " + ("MiniCPM5" if is_mini else "Qwen4"),
                      "Same checkpoint, shared-code prompts, three requests per tier and fixed 128 output cap. Runtime/dependency arms are separately pinned. Completed direct observations survive a subsequent native or pressure block.")
            if not any(c[0] == cohort[0] for c in cohorts):
                cohorts.append(cohort)
            rows.append(comparison_row(stem + "-" + key, target, label, "Mac A", cohort[0],
                                       work_cells(work, report.get("status") == "blocked"), filename, method))
        samples = report.get("repository_context", {}).get("samples", [])
        cells = {}
        for sample in samples:
            tier = REPOSITORY_WINDOWS.get(sample.get("level_tokens"))
            if tier and sample.get("decode_tok_s") is not None and sample.get("input_tokens") is not None:
                cells[tier] = from_samples([sample], input_key="input_tokens", rate_key="decode_tok_s", engine_cache_key="cached_input_tokens")
        if cells:
            cohort = (stem + "-repo", "December 18 fresh repository · " + ("MiniCPM5" if is_mini else "Qwen4") + " Mac A",
                      "One fresh request per nominal context tier with 384 output cap; exact recall and code signature gates are in the raw result. Context cap and actual input are separate.")
            if not any(c[0] == cohort[0] for c in cohorts):
                cohorts.append(cohort)
            rows.append(comparison_row(stem + "-repo-" + key, target, label, "Mac A", cohort[0], cells, filename, method))

    swift_sources = ("mac-b-swift-unsloth-repo-first-recovery.json", "mac-b-swift-safe-runtime-matrix.json", "mac-b-swift-runtime-matrix.json", "mac-b-swift-unsloth-safe-mtp-pair.json", "mac-b-swift-unsloth-safe-dflash-pair.json", "mac-b-swift-unsloth-new-safe-dflash-partial.json", "mac-b-swift-unsloth-new-explicit-partial.json", "mac-b-swift-splash182-64k.json")
    swift_seen = set()
    for swift_name in swift_sources:
        swift_filename = "architecture-sweep/" + swift_name
        if not (ROOT / "results" / swift_filename).is_file():
            continue
        report = result_file(swift_filename)
        cohort = ("architecture-dec18-swift-code", "December 18 Swift Qwen4 runtime follow-up on Mac B", "Same verified Swift Q4_K_M weights and 65,536-token slot. Direct shared-code three repeats per tier. Native and repository admission remain separate; partial runs preserved.")
        repo_cohort = ("architecture-dec18-swift-repo", "December 18 Swift repository on Mac B", "One fresh near-59K repository sample per admitted runtime.")
        if not any(c[0] == cohort[0] for c in cohorts):
            cohorts.extend((cohort, repo_cohort))
        for key, arm in report.get("arms", {}).items():
            if "repo-first-recovery" in swift_name:
                key += "-12gib-repo-first"
            if key in swift_seen:
                continue
            swift_seen.add(key)
            config = arm.get("effective_configuration") or arm.get("runtime_configuration") or {}
            label = str(config.get("runtime", key)) + " · " + str(config.get("requested_draft", config.get("draft", "draft setting")))
            if "12gib-repo-first" in key:
                label += " · 12 GiB reserve, repo-first"
            elif "safe-auto" in key:
                label += " · auto fit, 8 GiB reserve"
            elif "fit" in key:
                label += " · explicit fit"
            rows.append(comparison_row("architecture-dec18-swift-" + key, SWIFT, label, "Mac B", cohort[0],
                                       work_cells(arm.get("workloads", {}), arm.get("status") != "complete"), swift_filename,
                                       "docs/architecture-sweep.md#december-18-morning-apple-follow-up", note=arm.get("status")))
            cells = {}
            for sample in arm.get("repo_context", {}).get("samples", []):
                tier = REPOSITORY_WINDOWS.get(sample.get("level_tokens"))
                if tier and sample.get("decode_tok_s") is not None and sample.get("input_tokens") is not None:
                    cells[tier] = from_samples([sample], input_key="input_tokens", rate_key="decode_tok_s", engine_cache_key="cached_input_tokens")
            if not cells and arm.get("status") != "complete":
                cells["64k"] = cell(None, "Unrecorded", 0, note=arm.get("64k_repository_status") or "Blocked or not reached under memory guard.")
            if cells:
                rows.append(comparison_row("architecture-dec18-swift-repo-" + key, SWIFT, label, "Mac B", repo_cohort[0], cells,
                                           swift_filename, "docs/architecture-sweep.md#december-18-morning-apple-follow-up"))

    packed_qwen = ("Qwen4-35B-A3B · qwen4_fast packed UD-IQ4_XS", "qwen4-fast-ud-iq4xs")
    qwen_method = "docs/architecture-sweep.md#rtx-3090-qwen4_fast-native-workflow-and-prefix-cache-results"
    for host in ("a", "b"):
        filename = f"architecture-sweep/windows-{host}-qwen4-fast-v041-64k-ud-iq4.json"
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        system = report["host"]
        prefix = "architecture-dec18-qwen4-fast-" + host
        direct_cohort = (prefix + "-direct", f"qwen4_fast shared-code direct A/B · {system}", "65,536-token INT8 KV, same packed weights, host PLE and loaded draft. Three fresh 128-output-token Off samples per tier; hybrid versus no-spec directly matched on this host.")
        native_cohort = (prefix + "-native", f"qwen4_fast native Hermes A/B · {system}", "Three native dependency-stages repeats per arm, requested Low, same pinned harness and runtime, same 65,536-token context with host mapped PLE. Median weighted provider decode; actual tool loops vary.")
        ledger_cohort = (prefix + "-ledger", f"qwen4_fast 60K prefix reuse · {system}", "One cold and one edited warm ledger per arm, 192 output tokens. Exact recall and engine cache counts reported. Separate cache state rows.")
        cohorts.extend((direct_cohort, native_cohort, ledger_cohort))
        for mode, summary in report["summary"].items():
            label = "qwen4_fast v0.4.1 · INT8 KV · " + mode
            attempts = [trial for trial in report["trials"] if trial["mode"] == mode]
            cells = {}
            for workload, tier in CODE_TIERS.items():
                samples = [trial["direct"][workload] for trial in attempts if workload in trial.get("direct", {}) and trial["direct"][workload].get("decode_tokens_per_second") is not None]
                if len(samples) == 3:
                    cells[tier] = from_samples(samples, input_key="prompt_tokens", rate_key="decode_tokens_per_second")
            rows.append(comparison_row(prefix + "-direct-" + mode, packed_qwen, label, system, direct_cohort[0], cells, filename, qwen_method))
            info = summary.get("native_weighted_decode_tok_s", {})
            if info.get("median") is not None:
                notes = f"{summary['native_quality_passed']}/{summary['attempted']} native accepted; weighted provider decode."
                cells = {"variable": cell(info["median"], "Varied multi-turn input", info.get("sample_count", 0), note=notes)}
                rows.append(comparison_row(prefix + "-native-" + mode, packed_qwen, label + " · Hermes Low", system, native_cohort[0], cells, filename, qwen_method))
            for trial in attempts:
                for phase, sample in (trial.get("ledger_60k") or {}).items():
                    if sample.get("decode_tokens_per_second") is None:
                        continue
                    cache = (sample.get("engine_cache_evidence") or {}).get("cached_tokens")
                    cells = {"64k": cell(sample["decode_tokens_per_second"], [sample["prompt_tokens"]], 1,
                                        cache=[cache] if cache is not None else None,
                                        note=f"Exact recall {sample['recall_correct']}/{sample['recall_total']}.")}
                    rows.append(comparison_row(prefix + "-ledger-" + mode + "-" + phase, packed_qwen, label + " · " + phase, system,
                                               ledger_cohort[0], cells, filename, qwen_method))
    for host in ("a", "b"):
        candidate = f"architecture-sweep/windows-{host}-qwen4-fast-v041-exact64000.json"
        control = f"architecture-sweep/windows-{host}-xylolabs-mtp3-exact64000-minp0.json"
        cohort = ("architecture-dec18-exact-native-" + host, f"Exact 64,000 native common sampler · Windows 3090 {host.upper()}",
                  "Fresh three-repeat native dependency-stages comparison at actual 64,000 context, same within-host Hermes/harness/fixture and supported common sampler, requested Low. Checkpoint, KV format, draft and placement are configuration differences. Provider weighted decode and independent workflow acceptance.")
        for filename, target, label, suffix in ((control, QWEN_XYLOLABS, "llama.cpp b13373 · MTP3 · Q4 KV · strict CUDA · min-p 0", "control"),
                                               (candidate, packed_qwen, "qwen4_fast v0.4.1 · hybrid · INT8 KV · host PLE", "candidate")):
            if not (ROOT / "results" / filename).is_file():
                continue
            report = result_file(filename)
            summary = report["summary"]
            info = summary.get("native_weighted_decode_tok_s", {})
            if info.get("median") is None:
                continue
            if not any(c[0] == cohort[0] for c in cohorts):
                cohorts.append(cohort)
            cells = {"variable": cell(info["median"], "Varied multi-turn input", info.get("sample_count", 0),
                                      note=f"{summary['quality_passed']}/{summary['attempted']} native accepted.")}
            rows.append(comparison_row(cohort[0] + "-" + suffix, target, label, report["host"], cohort[0], cells, filename,
                                       "docs/architecture-sweep.md#exact-64000-token-native-follow-up-against-fresh-same-host-control"))
    return rows, cohorts


def dec19_release_and_alias_rows():
    rows, cohorts = [], []
    splash = "inference-watch/mac-a-splash-182-vs-190-64k-expert16.json"
    splash_anchor = "splash-190-versus-182-on-mac-a"
    if (ROOT / "results" / splash).is_file():
        configs = tuple((v, QWEN, f"Splash {v} · Inco DFlash 2 · INT8 KV · 16 GiB experts")
                        for v in ("1.8.2", "1.9.0"))
        direct = ("splash-190-expert16-direct", "Splash 1.9.0 versus 1.8.2 on Mac A at 64K",
                  "Same Qwen4 weights and draft, INT8 KV, one 65,536-token slot and 16 GiB experts. Three fresh shared-code requests per tier, 128 output tokens, reasoning Off. Separate recall check; native acceptance measured separately.")
        ledger = (
            ("splash-190-expert16-ledger-cold", "Splash 1.9.0 versus 1.8.2 ledger, cold",
             "One fresh 16K and 64K ledger request per runtime at a 65,536-token cap, zero cache reuse and 192 output tokens. Exact recall is recorded in the result."),
            ("splash-190-expert16-ledger-warm", "Splash 1.9.0 versus 1.8.2 ledger, warm",
             "One edited follow-up per runtime and tier, same cached input counts and 192 output tokens. Exact recall is recorded in the result."),
        )
        cohorts.extend((direct, *ledger))
        rows.extend(watch_stack_rows(splash, "Mac A", direct[0], splash_anchor, configs))
        rows.extend(splash_release_context_rows(splash, f"docs/inference-watch.md#{splash_anchor}",
                                               ledger, windows={16384: "16k", 65536: "64k"}))
        native = ("splash-190-expert16-native-fresh", "Splash 1.9.0 versus 1.8.2 fresh native Hermes",
                  "One fresh native dependency-stages run per runtime, on separate reloads at the same 65,536-token cap and 16 GiB expert budget. Requested Low. Independent coding tests and delegation passed. Engine decode is weighted by generated tokens; native execution time and reasoning token counts also differ.")
        report = result_file(splash)
        for version, model, config in configs:
            result = report["arms"][version].get("native_fresh")
            if not result:
                continue
            if native not in cohorts:
                cohorts.append(native)
            trial = result["trial"]
            measurement = cell(result["engine_decode_tok_s"], "Varied multi-turn input", 1,
                               note=f"Independent acceptance {trial['independent_acceptance']}; delegation {trial['delegation_verified']}; singleton fresh native run.")
            rows.append(comparison_row(native[0] + "-" + version.replace(".", "-"), model,
                                       config + " · Hermes Low", "Mac A", native[0], {"variable": measurement},
                                       splash, f"docs/inference-watch.md#{splash_anchor}"))
    alias_cohort = ("qwen4-fast-64000-medium-high-alias", "qwen4_fast Medium → High native alias",
                    "Single 64,000-token native dependency-stages observation per admitted Windows 3090 host. Requested Medium maps to High in the bridge. Acceptances and weighted engine decode are recorded. Historical Low used an earlier Hermes revision and remains in its original cohort.")
    for host in ("a", "b"):
        filename = f"fleet/baselines/windows-{host}-qwen4-fast-v041-exact64000-medium.json"
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        trials = report["trials"]
        valid = [trial for trial in trials if trial.get("provider_decode_tok_s") is not None]
        count = sum(trial.get("passed", False) for trial in trials)
        results = {"variable": cell(median(t["provider_decode_tok_s"] for t in valid) if valid else None,
                                    "Varied multi-turn input", len(valid),
                                    note=f"{count}/{len(trials)} native accepted. Requested Medium, resolved High alias; singleton observation.")}
        model = ("Qwen4-35B-A3B · qwen4_fast packed UD-IQ4_XS", "qwen4-fast-ud-iq4xs")
        rows.append(comparison_row(alias_cohort[0] + "-" + host, model,
                                   "qwen4_fast v0.4.1 · hybrid · INT8 KV · Medium → High", report["host"],
                                   alias_cohort[0], results, filename,
                                   "docs/architecture-sweep.md#qwen4_fast-native-medium-alias-at-64000-context"))
    blocked = "architecture-sweep/windows-b-qwen4-fast-medium-task-blocked.json"
    if (ROOT / "results" / blocked).is_file() and not any(row["id"] == alias_cohort[0] + "-b" for row in rows):
        report = result_file(blocked)
        trial = report["trials"][0]
        if trial.get("status") == "infrastructure_blocked" and not trial.get("native_provider_requests"):
            model = ("Qwen4-35B-A3B · qwen4_fast packed UD-IQ4_XS", "qwen4-fast-ud-iq4xs")
            results = {"variable": cell(None, "Unmeasured", 0, note="Three native launch attempts were infrastructure-blocked before any provider request. No decode or quality measurement.")}
            rows.append(comparison_row(alias_cohort[0] + "-b-blocked", model,
                                       "qwen4_fast v0.4.1 · hybrid · Medium requested", report["host"],
                                       alias_cohort[0], results, blocked,
                                       "docs/architecture-sweep.md#qwen4_fast-native-medium-alias-at-64000-context"))
    if any(row["cohort"] == alias_cohort[0] for row in rows):
        cohorts.append(alias_cohort)
    return rows, cohorts


def dec20_pi_peft_rows():
    filename = "architecture-sweep/dec20-mac-a-pi-splash-matched.json"
    if not (ROOT / "results" / filename).is_file():
        return [], []
    report = result_file(filename)
    direct = ("dec20-pi-peft-direct", "Mac A matched PI PEFT and bare Qwen4 at 64K",
              "Same verified stock target, DFlash2 draft, Splash 1.9.0, INT8 KV, 65,536-token cap and 12 GiB expert budget. Three fresh shared-code requests per input tier; different adapter application only.")
    native = ("dec20-pi-peft-native", "Mac A matched PI PEFT and bare Qwen4 native acceptance",
              "One native inventory and dependency-stages trial per arm, requested Low, both passing typed tool and independent coding. Engine decode is weighted by generated token count over both tasks, not task wall throughput.")
    rows = []
    for name, arm in report["arms"].items():
        label = "PI PEFT" if name == "pi" else "Bare control"
        config = f"Splash 1.9.0 · DFlash 2 · INT8 KV · 12 GiB experts · {label}"
        method = "docs/model-48h-dec20.md#mac-a-pi-peft-versus-bare-qwen4-at-64k"
        rows.append(comparison_row(f"{direct[0]}-{name}", QWEN, config, report["host"], direct[0],
                                   standard_api_results(arm["shared_code"]), filename, method,
                                   note="Three repeats per input tier; separate recall check."))
        trials = arm["native"]["trials"]
        valid = [trial for trial in trials if trial["splash_metrics_delta"].get("decode_wall_ms", 0) > 0]
        output = sum(trial["splash_metrics_delta"]["decode_output_tokens"] for trial in valid)
        elapsed = sum(trial["splash_metrics_delta"]["decode_wall_ms"] for trial in valid) / 1000
        if elapsed:
            accepted = sum(trial.get("passed", False) for trial in trials)
            measurement = cell(output / elapsed, "Varied multi-turn input", len(valid),
                               note=f"{accepted}/{len(trials)} native accepted, token-weighted engine decode.")
            rows.append(comparison_row(f"{native[0]}-{name}", QWEN, config + " · Hermes Low", report["host"], native[0],
                                       {"variable": measurement}, filename, method))
    return rows, [direct, native]


def dec20_windows_pi_rows():
    rows, cohorts = [], []
    mixed = ("dec20-windows-pi-mixed-64k", "PI GGUF adapter on both RTX 3090s, requested mixed placement",
             "Same GGML target Q4_K_M and exact PI F16 adapter, llama.cpp b13526 CUDA12.4, 65,536-token slot, Q8 KV, requested CPU PLE and 26 CPU-expert layers. Actual dynamic GPU/RAM allocation may differ. A completed all three tiers; B stopped on CUDA prefill infrastructure failure before long measurements.")
    alternate = ("dec20-windows-b-pi-xylolabs-64000", "Windows B PI adapter on Xylolabs full-GPU-requested target",
                 "Different 24GB-VRAM-FULL target quant with exact PI F16 adapter, 64,000 slot, Q4 KV and explicit CUDA placement request. Three direct repeats per tier. Per-buffer placement proof was not recorded. No matched bare target result in this receipt.")
    method = "docs/model-48h-dec20.md#windows-pi-gguf-adapter-recovery-and-direct-pilot"
    for filename, cohort, model, run, id_prefix in (
        ("architecture-sweep/dec20-windows-a-pi-harness-shared.json", mixed, QWEN_GGML_GGUF, "llama.cpp b13526 · PI F16 · Q8 KV · mixed", "windows-a-pi-mixed"),
        ("architecture-sweep/dec20-windows-b-pi-harness-partial.json", mixed, QWEN_GGML_GGUF, "llama.cpp b13526 · PI F16 · Q8 KV · mixed (partial)", "windows-b-pi-mixed"),
        ("architecture-sweep/dec20-windows-b-pi-harness-full-gpu-shared.json", alternate, QWEN_XYLOLABS, "llama.cpp b13526 · PI F16 · Q4 KV · full GPU requested", "windows-b-pi-xylolabs"),
    ):
        if not (ROOT / "results" / filename).is_file():
            continue
        data = result_file(filename)
        results = {}
        for name, tier in CODE_TIERS.items():
            if name in data["workloads"]:
                samples = data["workloads"][name]["samples"]
                results[tier] = api_cell(samples)
            else:
                results[tier] = cell(None, "", 0, note=data.get("failure", "Unmeasured tier."))
        rows.append(comparison_row(id_prefix, model, run, data["host"], cohort[0], results, filename, method))
        if cohort not in cohorts:
            cohorts.append(cohort)
    return rows, cohorts


def dec20_atomic_muse_rows():
    direct = ("dec20-atomic-muse-64k", "Mac A Atomic Muse shared-code at 64K",
              "Exact Atomic Q4_K_M targets, Splash 1.9.0, official BF16 assistant DFlash2, INT8 KV, Medium strength32, 65,536-token cap. Three measured requests per input tier. Separate recall results are retained in each receipt.")
    native = ("dec20-atomic-muse-native", "Mac A Atomic Muse native acceptance",
              "One native inventory and dependency-stages trial per measured arm, requested Medium. Typed tool smoke separately uses Low. Engine decode is token-weighted across both native tasks.")
    method = "docs/model-48h-dec20.md#mac-a-atomic-uncensored-muse-at-64k"
    rows = []
    for arm in ("uncensored", "standard"):
        filename = f"architecture-sweep/dec20-mac-a-atomic-muse-{arm}.json"
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        if report["runtime"] != "Splash 1.9.0 + official BF16 assistant DFlash2":
            continue
        model = (report["model"], f"muse-atomic-{arm}-q4-k-m")
        run = "Splash 1.9.0 · BF16 assistant DFlash2 · INT8 KV · Medium 32"
        recall = report["shared_code"].get("long_context_recall", {})
        recall_note = f"Separate recall: {'passed' if recall['passed'] else 'failed'} at {recall.get('prompt_tokens', 'unknown')} input tokens." if isinstance(recall.get("passed"), bool) else "Separate recall pending."
        rows.append(comparison_row(f"{direct[0]}-{arm}", model, run, report["host"], direct[0],
                                   standard_api_results(report["shared_code"]), filename, method, note=recall_note))
        trials = report["native"]["trials"]
        valid = [trial for trial in trials if trial.get("splash_metrics_delta", {}).get("decode_wall_ms", 0) > 0]
        if valid:
            output = sum(trial["splash_metrics_delta"]["decode_output_tokens"] for trial in valid)
            elapsed = sum(trial["splash_metrics_delta"]["decode_wall_ms"] for trial in valid) / 1000
            accepted = sum(trial["passed"] for trial in trials)
            measurement = cell(output / elapsed, "Varied multi-turn input", len(valid),
                               note=f"{accepted}/{len(trials)} native cases accepted; token-weighted engine decode.")
            rows.append(comparison_row(f"{native[0]}-{arm}", model, run, report["host"], native[0],
                                       {"variable": measurement}, filename, method))
    cold = ("dec20-atomic-muse-ledger-cold", "Mac A Atomic Muse filled context · cold",
            "Dedicated ledger, zero cached tokens, Medium strength32 and 1,024 output cap. Provider decode includes generated reasoning tokens; first visible token is measured separately. Each filled window includes independent three-record recall.")
    warm = ("dec20-atomic-muse-ledger-warm", "Mac A Atomic Muse filled context · warm",
            "Same dedicated ledger and short edited follow-up, measured prefix reuse. Medium strength32, 1,024 output cap and independent three-record recall. Provider decode includes generated reasoning tokens.")
    for arm in ("uncensored", "standard"):
        filename = f"architecture-sweep/dec20-mac-a-atomic-muse-{arm}-ledger.json"
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        model = (report["model"], f"muse-atomic-{arm}-q4-k-m")
        run = "Splash 1.9.0 · BF16 assistant DFlash2 · INT8 KV · Medium 32"
        for cohort, label in ((cold, "cold"), (warm, "warm")):
            results = {}
            for window, data in report["ledger"]["windows"].items():
                sample = data[label]
                tier = REPOSITORY_WINDOWS[int(window)]
                results[tier] = cell(sample["decode_tok_s"], [sample["input_tokens"]], 1,
                                     cache=[sample["cached_input_tokens"]],
                                     note=f"Recall {sample['retrieved']}/{sample['expected']}; first visible token {sample['first_visible_s']:.3f} s.")
            if results:
                rows.append(comparison_row(f"{cohort[0]}-{arm}", model, run, report["host"], cohort[0],
                                           results, filename, method))
    return rows, [cohort for cohort in (direct, native, cold, warm) if any(row["cohort"] == cohort[0] for row in rows)]


def dec20_windows_atomic_muse_rows():
    cohort = ("dec20-windows-atomic-muse-64000", "RTX 3090 Atomic Muse direct shared-code",
              "Pinned Q4_K_M, llama.cpp b13526 CUDA12.4, Q4 KV, 64,000 context, no speculative draft. Shared-code requests Off and disable_thinking, but Muse emitted reasoning; independent apply-template proof maps Off to XHigh strength512. Decode counts generated tokens. Visible-code success is not established by these samples. Actual placement recorded per host.")
    rows = []
    for host in ("a", "b"):
        for arm in ("standard", "uncensored"):
            filename = f"architecture-sweep/dec20-windows-{host}-atomic-muse-{arm}-shared.json"
            if not (ROOT / "results" / filename).is_file():
                continue
            report = result_file(filename)
            model = (report["model_name"], f"muse-atomic-{arm}-q4-k-m")
            run = f"llama.cpp b13526 CUDA12.4 · Q4 KV · no draft · {report['placement_class']}"
            rows.append(comparison_row(f"{cohort[0]}-{host}-{arm}", model, run, report["host"], cohort[0],
                                       standard_api_results(report), filename, "docs/model-48h-dec20.md#windows-a-atomic-standard-muse-direct",
                                       note="Off requested; effective XHigh strength512 observed in same-route template and reasoning streams; separate recall result in receipt."))
    return rows, [cohort] if rows else []


def dec20_gen6_rows():
    filename = "architecture-sweep/dec20-mac-a-selfforge-gen6-shared.json"
    if not (ROOT / "results" / filename).is_file():
        return [], []
    report = result_file(filename)
    cohort = ("dec20-mac-a-gen6-dflash2", "Mac A SelfForge Gen6 shared-code at 64K",
              "Exact changed Gen6 Q4_K_M target, Splash1.9.0 with Inco DFlash2, INT8 KV, 12GiB expert cap and disk prefix cache off. Standalone three repeats per input tier, direct Off. Separate recall and actual draft acceptance retained. Full native/quality tests are independent.")
    row = comparison_row("dec20-mac-a-gen6-dflash2-direct", (report["model"], "selfforge-35b-gen6-gguf"),
                         "Splash 1.9.0 · DFlash 2 · INT8 KV · 12 GiB experts · cache disk off", report["host"], cohort[0],
                         standard_api_results(report["shared_code"]), filename, "docs/model-48h-dec20.md#mac-a-selfforge-gen6-actual-direct",
                         note="Three repeats per tier; independent recall passed; current direct shared fixture only.")
    return [row], [cohort]


def dec20_gen6_native_rows():
    filename = "architecture-sweep/dec20-mac-a-selfforge-gen6-native-acceptance.json"
    if not (ROOT / "results" / filename).is_file():
        return [], []
    report = result_file(filename)
    inventory = ("dec20-gen6-native-inventory", "Mac A SelfForge Gen6 native inventory case",
                 "Native Hermes independent inventory acceptance, Low. Decode is engine-generated tokens over engine decode wall time, including all generated reasoning.")
    dependency = ("dec20-gen6-native-dependency", "Mac A SelfForge Gen6 native dependency case · Low / High",
                  "Same fixture in fresh independent native runs. Low failed independent acceptance; High with 20 turns passed code/delegation but final event exited1. Fresh High recovery with 36-turn cap fully passed. Measured decode is not a pass criterion.")
    method = "docs/model-48h-dec20.md#mac-a-selfforge-gen6-native-acceptance-and-fleet"
    rows = []
    for trial, effort, variant, cohort in ((report["low"]["trials"][0], "Low", "low", inventory),
                                           (report["low"]["trials"][1], "Low", "low", dependency),
                                           (report["high_dependency_stages_recovery"], "High · 20-turn cap", "high20", dependency),
                                           (report["high_dependency_stages_36_turn_recovery"], "High · 36-turn cap", "high36", dependency)):
        metrics = trial["splash_metrics_delta"]
        rate = metrics["decode_output_tokens"] / (metrics["decode_wall_ms"] / 1000)
        measurement = cell(rate, "Varied multi-turn input", 1,
                           note=f"Native full outcome {'passed' if trial['passed'] else 'failed'}; independent acceptance {trial['independent_acceptance']}; delegation {trial['delegation_verified']}.")
        rows.append(comparison_row(f"{cohort[0]}-{variant}", (report["model"], "selfforge-35b-gen6-gguf"),
                                   f"Splash 1.9.0 · DFlash2 · Hermes {effort}", report["host"], cohort[0],
                                   {"variable": measurement}, filename, method))
    return rows, [inventory, dependency]


def dec20_windows_muse_medium_rows():
    cohort = ("dec20-windows-muse-medium-graph-default", "Both RTX 3090s · Atomic standard Muse Medium32, graph defaults",
              "Exact standard Q4_K_M, b13526 CUDA12.4, verified Medium32, Q4 KV 64,000 slot, no draft, runtime-default graph/cache environment. Both have CUDA model weight plus host model buffer. Three repeats per input tier. The 128-token short samples are generated reasoning without visible code; separate 1,024-output recall passed.")
    rows = []
    for host in ("a", "b"):
        filename = f"architecture-sweep/dec20-windows-{host}-atomic-muse-standard-medium-graph-default.json"
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        rows.append(comparison_row(f"{cohort[0]}-{host}", ("Muse Glimmer 1.5 30B · Atomic standard Q4_K_M", "muse-atomic-standard-q4-k-m"),
                                   "llama.cpp b13526 · Medium32 · graphs default · Q4 KV · GPU + host RAM", report["route"]["host"], cohort[0],
                                   standard_api_results(report["shared"]), filename, "docs/model-48h-dec20.md#matched-windows-atomic-standard-medium32",
                                   note="128-token responses were reasoning only; separate 1,024-output recall passed."))
    return rows, [cohort] if rows else []


def dec20_nano_context_rows():
    filename = "architecture-sweep/dec20-mac-b-nano-128k-ledger-final.json"
    if not (ROOT / "results" / filename).is_file():
        return [], []
    report = result_file(filename)["ledger_results"]
    model = ("NemoChonk Nano 95B-A7B Preview · Magnitude IQ2_XXS", "nemo-chonk-nano-magnitude-iq2xxs")
    rows, cohorts = [], []
    for label in ("cold", "warm"):
        sample = report[label]
        cohort = (f"dec20-nano-magnitude-128k-ledger-{label}", f"Mac B Nano SSD context ledger · {label} 128K",
                  "Exact Magnitude IQ2_XXS, dynamic SSD cold experts, Low, temperature0, 1,024-output limit. Both cold and warm generated all 1,024 tokens in reasoning without a visible answer. Recall0/3; measured generated decode does not qualify useful Hermes recall. Conditional 256K stopped after failed recall, higher tiers metadata-only.")
        result = cell(sample["decode_tok_s"], [sample["actual_input_tokens"]], 1,
                      cache=[sample["cached_input_tokens"]], note=f"Recall0/3; no visible answer; first generated token {sample['first_token_s']:.3f} s.")
        rows.append(comparison_row(f"dec20-nano-magnitude-128k-{label}", model, "Magnitude 0.3.43 ICN · Metal + SSD expert streaming · Low", "Mac B", cohort[0],
                                   {"128k": result}, filename, "docs/model-48h-dec20.md#mac-b-nano-actual-standardized-intelligence-and-native-progress"))
        cohorts.append(cohort)
    return rows, cohorts


def dec20_windows_b_graph_rows():
    cohort = ("dec20-windows-b-graph-default-control", "Windows B matched bare Xylolabs graph environment controls",
              "Exact same Xylolabs target and llama.cpp CUDA binary, 64,000 slot, Q4 KV, no draft, fully CUDA target/KV, three shared-code repeats each tier. Both original environment disabling CUDA graphs and MoE cache-in-graph and the native defaults are measured. This is a recovery diagnostic; the graph-default quality/native suite is separate.")
    rows = []
    for label, filename in (("Graphs disabled", "architecture-sweep/dec20-windows-b-xylolabs-bare-graphs-disabled-shared.json"),
                            ("Graph environment defaults", "architecture-sweep/dec20-windows-b-xylolabs-bare-graph-default-shared.json")):
        if not (ROOT / "results" / filename).is_file():
            continue
        report = result_file(filename)
        shared = report.get("shared", report)
        rows.append(comparison_row(f"{cohort[0]}-{'disabled' if label == 'Graphs disabled' else 'default'}", QWEN_XYLOLABS,
                                   f"llama.cpp b13526 · bare · Q4 KV · verified CUDA · {label}", "Windows 3090 B", cohort[0],
                                   standard_api_results(shared), filename, "docs/model-48h-dec20.md#windows-b-matched-cuda-graph-diagnostic"))
    return rows, [cohort] if rows else []



def dec20_supplement_shared_rows():
    """Add only completed matched runtime repeats and the terminal standalone Swift trial."""
    filename = "architecture-sweep/dec20-windows-unsloth-b13535-matched-shared-final.json"
    method = "docs/dec20-matched-runtime-repeat.md"
    cohort = (
        "dec20-windows-runtime-fixed-shared", "Both RTX 3090s · b13535 vs repaired Unsloth · fixed shared-code",
        "Exact same Xylolabs 24GB-FULL target checksum, fully resident CUDA, 64,000 Q4_0 K/V, no draft, Off renderer, graph defaults. Three requests per tier with identical fixed nonce sequence and actual token counts, 13 cached and 128 generated each. All recall tests passed. Direct speed improvement is scoped; native object rubric on Windows B lost 15% and prevents an unrestricted runtime promotion."
    )
    swift_cohort = (
        "dec20-mac-b-swift-terminal-shared", "Mac B · Swift Q4_K_M with Splash 1.9.0 · standalone shared-code",
        "Three repeats per tier on exact Swift target and DFlash2 pins, 64K INT8, 12GiB expert budget, 22GiB cap, disk prefix cache disabled. Recall passed. Both native acceptance cases and all requested pilot levels are recorded separately; Medium aliases High."
    )
    rows, cohorts = [], []
    if (ROOT / "results" / filename).is_file():
        report = result_file(filename)
        for host, arms in report["arms"].items():
            key = host.rsplit(" ", 1)[-1].lower()
            for arm, item in arms.items():
                label = "llama.cpp b13535" if arm == "baseline" else "Unsloth b13171 · repaired CUDA12.4 dependencies"
                rows.append(comparison_row(f"{cohort[0]}-{key}-{arm}", QWEN_XYLOLABS,
                                           label + " · Off · Q4 KV · verified full CUDA",
                                           host, cohort[0], standard_api_results(item["shared"]), filename,
                                           method, note="All three samples at each tier and exact recall passed; native quality gate separately applied."))
        cohorts.append(cohort)
    swift_file = "architecture-sweep/dec20-supplement-mac-b-swift-shared-code.json"
    if (ROOT / "results" / swift_file).is_file():
        report = result_file(swift_file)
        rows.append(comparison_row(swift_cohort[0], ("Swift Qwen4-35B-A3B · Q4_K_M", "qwen4-swift-gguf"),
                                   "Splash 1.9.0 · DFlash2 · INT8 KV · 12GiB experts",
                                   "Mac B", swift_cohort[0], standard_api_results(report), swift_file, method + "#swift-on-mac-b",
                                   note="Three repeats per tier, recall passed; four requested intelligence panels and native 2/2 measured."))
        cohorts.append(swift_cohort)
    return rows, cohorts


def dec21_evening_rows():
    """Group the repeatable version and placement controls by compatible checkpoint."""
    filename = "architecture-sweep/dec21-evening-testing.json"
    method = "results/architecture-sweep/dec21-evening-testing.md"
    if not (ROOT / "results" / filename).is_file():
        return [], []
    data = result_file(filename)
    rows, cohorts = [], []
    for key, model, label, detail in (
        ("mac_hosts", QWEN, "Qwen4 · Splash version comparison · 20 GiB cap",
         "12 GiB routed experts, INT8 KV, DFlash2, no disk prefix cache. Compare the same host across releases."),
        ("glimmer_throughput", ("Muse Glimmer 1.5 30B · Official GGUF INT4 Q4_K", "muse-official-gguf-int4-q4-k"),
         "Glimmer 1.5 · Splash 1.9.1 · 24 GiB cap", "Official GGUF and BF16 assistant. The same coding tasks tokenize differently on Glimmer and Qwen4."),
        ("windows_throughput", QWEN_XYLOLABS, "RTX 3090 · Qwen4 · QSA fallback",
         "llamAmpere 0.9.2 with the QSA pool update disabled, Q4 cache, no draft and default CUDA graphs. Host-mapped model buffers were present."),
    ):
        group = "dec21-evening-" + key.replace("_", "-")
        for record in data[key]:
            if key == "windows_throughput" and record["trial"] != "amp-recovery-control":
                continue
            shared = record["shared_code"]
            cells = standard_api_results(shared)
            if any(value["samples"] != 3 for value in cells.values()):
                raise ValueError("Evening control needs three sustained measurements per tier")
            if not any(item[0] == group for item in cohorts):
                cohorts.append((group, label, detail))
            identifier = record.get("route_id") or record["trial"] + "-" + record["host"][-1].lower()
            recall = shared.get("long_context_recall", {}).get("passed")
            result = "passed" if recall is True else "failed" if recall is False else "pending"
            rows.append(comparison_row("dec21-" + identifier, model, record["runtime"], record["host"],
                                       group, cells, filename, method, note=f"Recall {result}. Three measured repeats per tier."))
    return rows, cohorts


def build():
    architecture_rows, architecture_cohorts = architecture_sweep_rows()
    repository = list(repository_rows())
    ora_quant = list(ora_quant_rows())
    flint_qualification = list(flint_qualification_rows())
    gmlx = list(gmlx_rows())
    splash_release = list(splash_release_rows(
        "Mac A", SPLASH_RELEASE_COHORT[0], "docs/inference-watch.md#splash-181-versus-180-on-mac-a",
    ))
    splash_release_worker = list(splash_release_rows(
        "Mac B", SPLASH_RELEASE_WORKER_COHORT[0], "docs/inference-watch.md#splash-181-versus-180-on-mac-b",
    ))
    splash_release_context = list(splash_release_context_rows(
        "inference-watch/mac-a-splash-181-vs-180-ledger.json",
        "docs/inference-watch.md#cold-and-warm-ledger-recall", SPLASH_RELEASE_CONTEXT_COHORTS,
    ))
    splash_release_long_context = list(splash_release_context_rows(
        "inference-watch/mac-a-splash-181-vs-180-ledger-1m.json",
        "docs/inference-watch.md#splash-release-ledger-at-512k-and-1m", SPLASH_RELEASE_LONG_CONTEXT_COHORTS,
    ))
    qwegn = list(watch_stack_rows(
        "inference-watch/mac-a-qwegn-qwp-ab.json", "Mac A", QWEGN_COHORT[0], "qwegn-qwp4-on-mac-a", (
            ("0.52.1", QWEN_QWP, "Qwegn 0.52.1 · DFlash 2 · Q4 KV"),
            ("0.53.0", QWEN_QWP, "Qwegn 0.53.0 · DFlash 2 · Q4 KV"),
            ("stock", QWEN, "Splash 1.8.0 · Inco DFlash 2 · INT8 KV"),
        ),
    ))
    qwegn_ledger = list(qwegn_ledger_rows(
        "inference-watch/mac-a-qwegn-0541-32k-ledger.json", QWEGN_LEDGER_COHORTS,
        "qwegn-32k-ledger-admission-and-results", "qwegn",
    ))
    qwegn_0542_ledger = list(qwegn_ledger_rows(
        "inference-watch/mac-a-qwegn-0542-32k-ledger.json", QWEGN_0542_LEDGER_COHORTS,
        "qwegn-0542-runtime-comparison-at-32k", "qwegn-0542-ab",
    ))
    splash_expert16 = list(watch_stack_rows(
        "inference-watch/mac-b-splash-182-vs-180-64k-expert16.json", "Mac B", SPLASH_EXPERT16_COHORT[0],
        "splash-182-versus-180-with-16-gib-experts-on-mac-b", (
            ("1.8.0", QWEN, "Splash 1.8.0 · DFlash 2 · 16 GiB experts"),
            ("1.8.2", QWEN, "Splash 1.8.2 · DFlash 2 · 16 GiB experts"),
        ),
    ))
    splash_expert16_128k = list(splash_release_context_rows(
        "inference-watch/mac-b-splash-182-vs-180-128k-ledger-expert16.json",
        "docs/inference-watch.md#splash-128k-ledger-with-16-gib-experts", SPLASH_EXPERT16_LEDGER_128K,
    ))
    splash_expert16_256k = list(splash_release_context_rows(
        "inference-watch/mac-b-splash-182-vs-180-256k-ledger-expert16.json",
        "docs/inference-watch.md#splash-256k-ledger-with-16-gib-experts", SPLASH_EXPERT16_LEDGER_256K,
    ))
    qwegn_draft_file = "inference-watch/mac-a-qwegn-dspine-vs-dflash2-32k.json"
    qwegn_draft_coding = list(watch_stack_rows(
        qwegn_draft_file, "Mac A", QWEGN_DRAFT_COHORT[0], "qwegn-dspine-versus-dflash-2-at-32k",
        [(arm, QWEN_QWP, config) for arm, config in QWEGN_DRAFT_CONFIGURATIONS.items()],
    ))
    qwegn_draft_ledger = list(qwegn_ledger_rows(
        qwegn_draft_file, QWEGN_DRAFT_LEDGER_COHORTS, "qwegn-dspine-versus-dflash-2-at-32k",
        "qwegn-draft", QWEGN_DRAFT_CONFIGURATIONS,
    ))
    luceloop = list(watch_stack_rows(
        "inference-watch/mac-b-luceloop-fast-ab.json", "Mac B", LUCELOOP_COHORT[0], "luceloop-26b-fast-on-mac-b", (
            ("luceloop", LUCELOOP, "Splash 1.8.0 · Inkling DFlash 2 · INT8 KV"),
            ("stock", QWEN, "Splash 1.8.0 · Inco DFlash 2 · INT8 KV"),
        ),
    ))
    windows_exl3 = list(windows_exl3_rows(
        "inference-watch/windows-b-exl3-v2-16384-ab.json", WINDOWS_EXL3_COHORT[0],
        "docs/inference-watch.md#qwen4-exl3-v2-native-16k-comparison",
        (("plain", "ExLlamaV3 1.7.1 · Plain"), ("mtp2", "ExLlamaV3 1.7.1 · MTP2")), "windows-exl3-v2",
    ))
    windows_exl3_placement = list(windows_exl3_rows(
        "inference-watch/2026-12-17-windows-b-exl3-ram-vs-ssd.json", WINDOWS_EXL3_PLACEMENT_COHORT[0],
        "docs/windows-placement-and-mac-optimization.md#windows-3090-b-exl3-ram-versus-ssd-embeddings",
        (("ram", "ExLlamaV3 1.7.1 · MTP2 · RAM PLE"), ("ssd", "ExLlamaV3 1.7.1 · MTP2 · SSD PLE")),
        "windows-exl3-ple-16k",
    ))
    windows_seppia_placement = list(windows_seppia_placement_rows())
    windows_xylolabs = list(windows_xylolabs_rows())
    xylolabs_cohorts = {row["cohort"] for row in windows_xylolabs}
    windows_native_mtp = list(windows_native_mtp_rows())
    native_mtp_cohorts = {row["cohort"] for row in windows_native_mtp}
    mac_strata_q4_lite = list(mac_strata_q4_lite_rows())
    windows_repository = list(windows_repository_rows("64k", WINDOWS_REPOSITORY_COHORT))
    windows_repository_128k = list(windows_repository_rows("128k", WINDOWS_REPOSITORY_128K_COHORT))
    windows_strata = list(windows_strata_rows())
    windows_cuda_graphs = list(windows_cuda_graphs_rows())
    windows_gguf = list(watch_stack_rows(
        "inference-watch/windows-a-gguf-16k-resident-experts.json", "Windows 3090 A", WINDOWS_GGUF_COHORT[0],
        "qwen4-and-selfforge-gguf-at-16k",
        (
            ("qwen", QWEN_GGML_GGUF, "llama.cpp b13265 CUDA · Q4_K_M · 26 CPU-expert layers"),
            ("selfforge", SELFFORGE, "llama.cpp b13265 CUDA · Q4_K_M · 26 CPU-expert layers"),
        ),
    ))
    rows = [
        *repository, *ora_quant, *flint_qualification, *gmlx, *splash_release, *splash_release_worker, *splash_release_context,
        *splash_release_long_context, *splash_expert16, *splash_expert16_128k, *splash_expert16_256k,
        *qwegn, *qwegn_ledger, *qwegn_0542_ledger, *qwegn_draft_coding, *qwegn_draft_ledger, *luceloop,
        *windows_exl3, *windows_exl3_placement, *windows_seppia_placement, *windows_xylolabs, *windows_native_mtp, *windows_gguf, *windows_repository,
        *windows_repository_128k, *windows_strata, *windows_cuda_graphs, *mac_strata_q4_lite,
        *architecture_rows, *splash_rows(), *standard_api_rows(),
        *stack_rows(), *mtp_depth_rows(), *rpc_rows(),
        *ornith_prefix_rows(), *special_runtime_rows(),
    ]
    cohorts = (
        *((REPOSITORY_COHORT,) if repository else ()),
        *((ORA_COHORT,) if ora_quant else ()),
        *((FLINT_COHORT,) if flint_qualification else ()),
        *((GMLX_COHORT,) if gmlx else ()),
        *((SPLASH_RELEASE_COHORT,) if splash_release else ()),
        *((SPLASH_RELEASE_WORKER_COHORT,) if splash_release_worker else ()),
        *(SPLASH_RELEASE_CONTEXT_COHORTS if splash_release_context else ()),
        *(SPLASH_RELEASE_LONG_CONTEXT_COHORTS if splash_release_long_context else ()),
        *((SPLASH_EXPERT16_COHORT,) if splash_expert16 else ()),
        *(SPLASH_EXPERT16_LEDGER_128K if splash_expert16_128k else ()),
        *(SPLASH_EXPERT16_LEDGER_256K if splash_expert16_256k else ()),
        *((QWEGN_COHORT,) if qwegn else ()),
        *(QWEGN_LEDGER_COHORTS if qwegn_ledger else ()),
        *(QWEGN_0542_LEDGER_COHORTS if qwegn_0542_ledger else ()),
        *((QWEGN_DRAFT_COHORT,) if qwegn_draft_coding else ()),
        *(QWEGN_DRAFT_LEDGER_COHORTS if qwegn_draft_ledger else ()),
        *((LUCELOOP_COHORT,) if luceloop else ()),
        *((WINDOWS_EXL3_COHORT,) if windows_exl3 else ()),
        *((WINDOWS_EXL3_PLACEMENT_COHORT,) if windows_exl3_placement else ()),
        *((WINDOWS_SEPPIA_PLACEMENT_COHORT,) if windows_seppia_placement else ()),
        *(cohort for cohort in WINDOWS_XYLOLABS_COHORTS if cohort[0] in xylolabs_cohorts),
        *(cohort for cohort in WINDOWS_NATIVE_MTP_COHORTS if cohort[0] in native_mtp_cohorts),
        *((WINDOWS_GGUF_COHORT,) if windows_gguf else ()),
        *((WINDOWS_CUDA_GRAPHS_COHORT,) if windows_cuda_graphs else ()),
        *((WINDOWS_REPOSITORY_COHORT,) if windows_repository else ()),
        *((WINDOWS_REPOSITORY_128K_COHORT,) if windows_repository_128k else ()),
        *((WINDOWS_STRATA_COHORT,) if windows_strata else ()),
        *((MAC_STRATA_Q4_LITE_COHORT,) if mac_strata_q4_lite else ()),
        *architecture_cohorts, *COHORTS,
    )
    evening_rows, evening_cohorts = dec19_release_and_alias_rows()
    rows.extend(evening_rows)
    pi_rows, pi_cohorts = dec20_pi_peft_rows()
    rows.extend(pi_rows)
    windows_pi_rows, windows_pi_cohorts = dec20_windows_pi_rows()
    rows.extend(windows_pi_rows)
    atomic_muse_rows, atomic_muse_cohorts = dec20_atomic_muse_rows()
    rows.extend(atomic_muse_rows)
    windows_atomic_rows, windows_atomic_cohorts = dec20_windows_atomic_muse_rows()
    rows.extend(windows_atomic_rows)
    gen6_rows, gen6_cohorts = dec20_gen6_rows()
    rows.extend(gen6_rows)
    graph_rows, graph_cohorts = dec20_windows_b_graph_rows()
    rows.extend(graph_rows)
    gen6_native_rows, gen6_native_cohorts = dec20_gen6_native_rows()
    rows.extend(gen6_native_rows)
    windows_muse_medium_rows, windows_muse_medium_cohorts = dec20_windows_muse_medium_rows()
    rows.extend(windows_muse_medium_rows)
    nano_rows, nano_cohorts = dec20_nano_context_rows()
    rows.extend(nano_rows)
    cohorts = (*cohorts, *evening_cohorts, *pi_cohorts, *windows_pi_cohorts, *atomic_muse_cohorts, *windows_atomic_cohorts, *gen6_cohorts, *graph_cohorts, *gen6_native_cohorts, *windows_muse_medium_cohorts, *nano_cohorts)
    supplemental_rows, supplemental_cohorts = dec20_supplement_shared_rows()
    rows.extend(supplemental_rows)
    cohorts = (*cohorts, *supplemental_cohorts)
    new_rows, new_cohorts = dec21_evening_rows()
    rows.extend(new_rows)
    cohorts = (*cohorts, *new_cohorts)
    used_tiers = {tier for row in rows for tier in row["results"]}
    return {
        "intro": INTRO,
        "recommendation": current_recommendation(repository),
        "tiers": [{"id": id_, "label": label} for id_, label in TIERS if id_ in used_tiers],
        "cohorts": [{"id": id_, "label": label, "description": description} for id_, label, description in cohorts],
        "rows": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the published JSON is missing or stale.")
    args = parser.parse_args()
    data = build()
    rendered = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text() != rendered:
            parser.exit(1, f"{OUTPUT.relative_to(ROOT)} is stale. Run python3 benchmarks/build-master-comparison.py.\n")
    else:
        OUTPUT.write_text(rendered)
    print(f"{len(data['rows'])} rows across {len(data['cohorts'])} workloads and {len(data['tiers'])} input tiers")


if __name__ == "__main__":
    main()
