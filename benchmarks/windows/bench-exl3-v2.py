"""Native ExLlamaV3 EXL3 smoke and shared-code workload for one RTX 3090."""

import argparse
import ast
import hashlib
import importlib.metadata
import json
import re
import statistics
import time
from pathlib import Path

import torch
from exllamav3 import Generator, Job, model_init
from exllamav3.generator.sampler import GreedySampler


WORKLOADS = {"short": 8, "medium": 65, "long": 230}
CHECKPOINT = "6866645ee44b889c9a417d84dd586057f53d7ca3"


def source_lines(count):
    return "\n".join(
        f"def compute_case_{index:04d}(values):\n"
        "    total = sum(value for value in values if value >= 0)\n"
        "    return {'count': len(values), 'positive_total': total}\n"
        for index in range(count)
    )


def run_prompt(generator, tokenizer, prompt, output):
    # Single-turn reasoning-off ChatML as implemented by upstream PromptFormat_qwen4.
    formatted = (
        "<|im_start|>system\nReasoning effort is set to off.<|im_end|>\n"
        f"<|im_start|>user\n{prompt}<|im_end|>\n"
        "<|im_start|>assistant\n<think></think>"
    )
    input_ids = tokenizer.encode(formatted, encode_special_tokens=True)
    job = Job(
        input_ids=input_ids,
        max_new_tokens=output,
        stop_conditions=[tokenizer.eos_token_id, tokenizer.single_id("<|im_end|>")],
        sampler=GreedySampler(),
        seed=321,
    )
    start = time.perf_counter()
    first_token = None
    final = None
    generator.enqueue(job)
    while generator.num_remaining_jobs():
        for item in generator.iterate():
            if item["stage"] != "streaming":
                continue
            if first_token is None and ("token_ids" in item or item.get("text")):
                first_token = time.perf_counter()
            if item["eos"]:
                final = item
    if final is None:
        raise AssertionError("The model produced no terminal result")
    completion = final["full_completion"]
    length = final["new_tokens"]
    generation_s = final["time_generate"]
    metrics = {
        "prompt_tokens": final["prompt_tokens"],
        "cached_input_tokens": final["cached_tokens"],
        "generated_tokens": length,
        "first_streamed_token_s": None if first_token is None else first_token - start,
        "prefill_s": final["time_prefill"],
        "wall_s": time.perf_counter() - start,
        "decode_tok_s": (length - 1) / generation_s if length > 1 and generation_s > 0 else None,
        "accepted_draft_tokens": final.get("accepted_draft_tokens"),
        "rejected_draft_tokens": final.get("rejected_draft_tokens"),
        "response_sha256": hashlib.sha256(completion.encode()).hexdigest(),
        "finish_reason": final.get("eos_reason"),
    }
    return metrics, completion


def emit(data, kind, row):
    print(json.dumps({"kind": kind, **row}), flush=True)
    data.setdefault(kind, []).append(row)


def has_expected_function(completion):
    block = re.search(r"```(?:python)?\s*\n(.*?)```", completion, re.S)
    try:
        tree = ast.parse(block.group(1) if block else completion)
    except SyntaxError:
        return False
    return any(
        isinstance(node, ast.FunctionDef)
        and node.name == "count_nonempty"
        and [arg.arg for arg in node.args.args] == ["lines"]
        and any(isinstance(value, ast.Return) for value in ast.walk(node))
        for node in tree.body
    )


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    model_init.add_args(parser, add_draft_model_args=True, default_cache_size=16384)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke-only", action="store_true")
    args = parser.parse_args()
    manifest = json.loads((Path(args.model_dir) / "verified.json").read_text(encoding="utf-8"))
    if manifest["revision"] != CHECKPOINT:
        raise ValueError("Incorrect checkpoint revision")
    if torch.cuda.device_count() != 1:
        raise ValueError("This workload requires one visible GPU")
    free, total = torch.cuda.mem_get_info()
    if free < 16 * 2**30:
        raise RuntimeError(f"Insufficient free CUDA VRAM: {free / 2**30:.2f} GiB")
    start = time.perf_counter()
    model, _, cache, tokenizer, draft_model, _, draft_cache = model_init.init(args)
    mode = "MTP2" if args.mtp else "plain"
    if bool(draft_model) != args.mtp or (args.mtp and args.num_draft_tokens != 2):
        raise ValueError("The requested drafting mode was not applied")
    generator = Generator(
        model=model,
        cache=cache,
        tokenizer=tokenizer,
        max_batch_size=1,
        max_chunk_size=args.chunk_size,
        draft_model=draft_model,
        draft_cache=draft_cache,
        num_draft_tokens=args.num_draft_tokens,
        recurrent_cache_size=int(args.recurrent_cache_size * 2**30),
        record_draft_stats=True,
    )
    data = {
        "model_revision": CHECKPOINT,
        "exllamav3": importlib.metadata.version("exllamav3"),
        "torch": torch.__version__,
        "gpu": torch.cuda.get_device_name(),
        "gpu_total_bytes": total,
        "gpu_free_before_load_bytes": free,
        "context_tokens": args.cache_size,
        "cache_bits": args.cache_quant,
        "engram_in_host_ram": args.ngram_ram,
        "load_s": time.perf_counter() - start,
        "mode": mode,
    }
    try:
        run_prompt(generator, tokenizer, "Reply with just OK.", 8)
        needle = "FERN-" + hashlib.sha256(b"shared-native-recall").hexdigest()[:12].upper()
        metrics, answer = run_prompt(
            generator, tokenizer,
            f"The deployment identifier is {needle}.\n{source_lines(18 if args.smoke_only else 230)}\n"
            "Return the deployment identifier as the only text in your answer.", 48,
        )
        emit(data, "recall", {"passed": needle in answer, **metrics})
        metrics, answer = run_prompt(
            generator, tokenizer,
            "Return a Python function count_nonempty(lines) that counts entries containing "
            "at least one non-whitespace character. Return Python source with no explanation.", 128,
        )
        emit(data, "coding_signature", {"passed": has_expected_function(answer), **metrics})
        if not args.smoke_only:
            for name, count in WORKLOADS.items():
                for repeat in range(1, 4):
                    salt = hashlib.sha256(f"{name}-{repeat}".encode()).hexdigest()[:24]
                    prompt = (
                        f"Benchmark input {salt}. Here is a synthetic Python repository.\n"
                        f"```python\n{source_lines(count)}\n```\n"
                        "For each of the first 30 functions, write one numbered sentence describing what it does. "
                        "Keep writing one sentence per function until you have all 30."
                    )
                    metrics, _ = run_prompt(generator, tokenizer, prompt, 128)
                    emit(data, "shared_code", {"tier": name, "repeat": repeat, **metrics})
            data["decode_medians"] = {}
            for name in WORKLOADS:
                usable = [
                    r["decode_tok_s"] for r in data["shared_code"]
                    if r["tier"] == name and r["generated_tokens"] >= 32 and r["decode_tok_s"] is not None
                ]
                data["decode_medians"][name] = statistics.median(usable) if usable else None
        data["gpu_peak_torch_allocated_bytes"] = torch.cuda.max_memory_allocated()
    finally:
        args.out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        generator.close()


if __name__ == "__main__":
    main()
