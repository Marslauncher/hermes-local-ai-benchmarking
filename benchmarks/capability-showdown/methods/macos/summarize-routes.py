#!/usr/bin/env python3
"""Build a standalone Mac runtime comparison from audited primary receipts."""
import argparse
import json
from pathlib import Path
import statistics


def number(value, digits=2):
    return f"{value:.{digits}f}" if type(value) in (int, float) else "—"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.data.read_text())
    categories = data["categories"]
    mac_models = [model for model in data["models"] if model.get("platform") == "macOS Apple Silicon"]
    primary = {(run["model_id"], run["category"]): run for run in data["runs"] if run.get("phase", "first_pass") == "first_pass"}
    lines = ["# Standalone Apple Silicon · matched capability and runtime comparisons", "",
             "[Live master comparison and model cards](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/)", "",
             "All cases use the fixed native Hermes seven-category suite. Mac A and Mac B use 48 GiB M5 Pro and Mac C uses 32 GiB M2 Pro. Each route runs separately on one host. The two same-model alternate routes provide the clearest runtime comparison because both members of each pair were measured on the same host. All primary artifact grades and incomplete or timed-out workflow boundaries remain intact. The linked [uniform coding contract audit](coding-diagnostic/README.md) records separate guarded-demo checks with their original primary grades preserved.", "",
             "## Route summary", "",
             "| Model route | System | Grades | Mean artifact points (/100) | Complete workflows | Median comparable decode (tok/s) | Median completed E2E (tok/s) | Total matched wall (s) |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for model in mac_models:
        runs = [primary.get((model["id"], c["id"]), {}) for c in categories]
        scores = [run["score"] for run in runs if type(run.get("score")) in (int, float)]
        decode = [run["decode_tok_s"] for run in runs if type(run.get("decode_tok_s")) in (int, float)]
        wall = [run["wall_s"] for run in runs if type(run.get("wall_s")) in (int, float)]
        e2e = [run["e2e_tok_s"] for run in runs if run.get("status") == "complete" and type(run.get("e2e_tok_s")) in (int, float)]
        completed = sum(run.get("status") == "complete" for run in runs)
        avg = statistics.mean(scores) if len(scores) == len(categories) else None
        total_wall = sum(wall) if len(wall) == len(categories) else None
        row = [f"[{model['name']}](https://marslauncher.github.io/hermes-local-ai-benchmarking/capability-showdown/#{model['id']})", model["host"],
               f"{len(scores)}/{len(categories)}", number(avg), f"{completed}/{len(categories)}",
               number(statistics.median(decode) if decode else None, 3) + (f" (n={len(decode)})" if decode else ""),
               number(statistics.median(e2e) if e2e else None, 3), number(total_wall, 1)]
        lines.append("| " + " | ".join(row) + " |")
    lines.extend(["", "Wall time and work-product acceptance directly reflect the bounded native task. Decode-rate estimates count generated tokens under runtime-specific accounting. Some official Muse and Ornith client windows are buffered; unreliable estimates are excluded, with raw boundaries and diagnostic subsets linked per run. Total wall includes all measured matched cases, including timeouts; the completed workflow column is essential when interpreting the mean score and total.", ""])
    pairs = [("Mac C · MiniCPM5 MLX-VLM vs llama.cpp Metal GGUF", "mac-minicpm5-15b", "mac-minicpm5-15b-gguf"),
             ("Mac B · Muse Glimmer llama.cpp Metal GGUF vs official Muse Inference Metal ExecuTorch", "mac-muse-glimmer-15", "mac-muse-glimmer-15-executorch")]
    for title, baseline, alternative in pairs:
        if not any(model["id"] == alternative for model in mac_models):
            continue
        lines.extend([f"## {title}", "", "| Matched category | Baseline score (/100) | Alternate score (/100) | Baseline wall (s) | Alternate wall (s) | Wall reduction (%) | Workflow status (baseline → alternate) | Subjective visual (baseline → alternate) |", "|---|---:|---:|---:|---:|---:|---|---|"])
        for category in categories:
            a = primary.get((baseline, category["id"]), {})
            b = primary.get((alternative, category["id"]), {})
            w1, w2 = a.get("wall_s"), b.get("wall_s")
            improvement = (1 - w2 / w1) * 100 if type(w1) in (int, float) and w1 > 0 and type(w2) in (int, float) and b.get("status") == "complete" else None
            va = (a.get("visual_review") or {}).get("subjective_score")
            vb = (b.get("visual_review") or {}).get("subjective_score")
            label = f"[{category['label']}]({b['evidence']})" if b.get("evidence") else category["label"]
            row = [label, number(a.get("score")), number(b.get("score")), number(w1), number(w2), number(improvement),
                   f"{a.get('status','queued')} → {b.get('status','queued')}", f"{number(va,0)} → {number(vb,0)}"]
            lines.append("| " + " | ".join(row) + " |")
        lines.extend(["", "Wall reduction uses `(1 - alternate wall / baseline wall) × 100` only when the alternate workflow completed. A baseline timeout still represents its observed bounded wall, so the corresponding reduction describes the actual completion-versus-timeout experience. Visual scores remain separate from deterministic artifact scores. A dash means unmeasured or unavailable.", ""])
    if all((m["id"], c["id"]) in primary for m in mac_models for c in categories):
        def route_stats(mid):
            rr = [primary[(mid, c["id"])] for c in categories]
            scores = [r["score"] for r in rr]
            return statistics.mean(scores), sum(r["wall_s"] for r in rr), sum(r["status"] == "complete" for r in rr)
        g_score, g_wall, _ = route_stats("mac-muse-glimmer-15")
        e_score, e_wall, e_complete = route_stats("mac-muse-glimmer-15-executorch")
        l_score, l_wall, l_complete = route_stats("mac-luceloop-26b")
        m_score, m_wall, m_complete = route_stats("mac-minicpm5-15b")
        gg_score, gg_wall, gg_complete = route_stats("mac-minicpm5-15b-gguf")
        lines.extend(["## Practical interpretation", "",
                      f"- For maximum verified objective capability on the 48 GiB Apple Silicon hosts, official Muse Inference/ExecuTorch achieved {e_score:.2f}/100 with {e_complete}/7 completed workflows in {e_wall:.1f}s. Its same-model llama.cpp baseline scored {g_score:.2f}/100 in {g_wall:.1f}s. The optimized route reduced total matched wall by {(1-e_wall/g_wall)*100:.2f}%, and improved the objectively graded CAD outcome while all other objective category scores matched. The only two client-window rates passing the burst check are image generation and object design; the remaining active decode cells are intentionally unavailable. Cross-route wall and completed end-to-end rates provide measured practical comparison.",
                      f"- For minimum measured full-suite completion time on the M5 Pro, LuceLoop completed {l_complete}/7 in {l_wall:.1f}s at {l_score:.2f}/100. This is the strongest speed-oriented local candidate on these specific native workflows. Swift generated tokens at the highest measured Mac median but one workflow timed out. The stock Qwen4 route retains its established production evidence and 512K configuration, whereas this matched suite used 64K admissions.",
                      f"- On the 32 GiB Mac C, the alternate MiniCPM GGUF/Metal route achieved {gg_score:.2f}/100 in {gg_wall:.1f}s with {gg_complete}/7 complete, compared with {m_score:.2f}/100 in {m_wall:.1f}s and {m_complete}/7 complete for MLX-VLM. The GGUF route substantially improves native tool deliverables and completion on this test. Dashboard output remains a partial shell, and its coding artifact missed four hidden contract cases. The supplemental pure-function check clarifies the MLX guarded demonstration’s earlier acceptance loss separately.",
                      "", "These are single-run, shared-fixture observations, with actual reasoning requests, renderer checks, time budgets and provider measurement scope recorded. The pair comparisons include quant/export differences, tool parser/runtime behavior and model output length; they are end-to-end route comparisons. The original Hermes production configuration and native desktop state have been verified restored on all tested hosts, with [restoration evidence](../../benchmarks/capability-showdown/methods/macos/host-restoration.json) and [update provenance](../../benchmarks/capability-showdown/methods/macos/hermes-update-provenance.json).", ""])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines))


if __name__ == "__main__":
    main()
