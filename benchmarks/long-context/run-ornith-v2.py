#!/usr/bin/env python3
"""Launch either pinned MLX-LM v2 arm under a strict, two-rank JACCL job."""

import argparse
import atexit
from functools import wraps
import json
from pathlib import Path


CONTEXT = 65_536
MODEL_ID = "mac-ai-ornith"
MAX_CACHE_BYTES = 4 * 1024**3


def synchronize_pipeline_probe(mx, core):
    """Order the pipeline send before the logits collective during warm-up."""
    from mlx_lm.generate import generation_stream
    from mlx_lm.models import cache

    def probe(model):
        prompt_cache = cache.make_prompt_cache(model)
        if names := core._unbatchable(prompt_cache):
            raise ValueError(f"The cache of this model cannot batch: {names}.")
        logits = model(mx.zeros((1, 1), mx.uint32), cache=prompt_cache)
        mx.eval([entry.state for entry in prompt_cache])
        mx.eval(logits[:, -1, :])
        return logits.shape[-1], core._all_trimmable(prompt_cache)

    def in_generation_stream(method):
        @wraps(method)
        def run(*args, **kwargs):
            with mx.stream(generation_stream):
                return method(*args, **kwargs)

        return run

    core._probe_model = probe
    for name in ("warm_up", "advance", "shut_down"):
        setattr(core._Worker, name, in_generation_stream(getattr(core._Worker, name)))


def schedule_rdma_on_cpu(mx, group):
    """Keep communication waits outside Metal command buffers."""
    mx.eval(mx.distributed.all_sum(mx.ones((2,), mx.int32), group=group, stream=mx.cpu))

    def on_cpu(operation):
        @wraps(operation)
        def run(*args, **kwargs):
            kwargs["stream"] = mx.cpu
            result = operation(*args, **kwargs)
            mx.eval(result)
            return result

        return run

    for name in ("recv_like", "send", "all_gather"):
        setattr(mx.distributed, name, on_cpu(getattr(mx.distributed, name)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True, type=Path, help="Verified local Ornith checkpoint on both Macs")
    parser.add_argument("--port", type=int, default=18081, help="Coordinator loopback HTTP port")
    parser.add_argument("--max-output", type=int, default=128, help="Maximum generated tokens per benchmark request")
    parser.add_argument("--prompt-cache-size", type=int, default=10, help="Number of cached prompt entries (default: 10)")
    parser.add_argument("--prompt-cache-bytes", type=int, default=MAX_CACHE_BYTES, help="Prompt cache cap in bytes")
    parser.add_argument("--pipeline-sync", action="store_true",
                        help="Use the legacy generation stream and a synchronized one-token probe on both ranks")
    parser.add_argument("--cpu-rdma", action="store_true",
                        help="Schedule synchronous JACCL send, receive, and gather on CPU streams")
    args = parser.parse_args()
    if not args.model.is_dir() or not 1 <= args.port <= 65535:
        parser.error("Supply an existing checkpoint directory and a valid port.")
    if not 1 <= args.max_output < CONTEXT:
        parser.error("The output cap must be positive and below the context limit.")
    if args.prompt_cache_size < 0 or args.prompt_cache_bytes < 0:
        parser.error("Cache limits must be nonnegative.")

    import mlx.core as mx
    from mlx_lm.server_v2 import cli
    from mlx_lm.server_v2.engine import core

    group = mx.distributed.init(backend="jaccl", strict=True)
    if group.size() != 2:
        raise SystemExit("Expected two JACCL ranks. Start the launcher with mlx.launch.")
    if args.pipeline_sync:
        synchronize_pipeline_probe(mx, core)
    if args.cpu_rdma:
        schedule_rdma_on_cpu(mx, group)
    rank = group.rank()
    print(f"Strict JACCL rank {rank} of {group.size()} · server_v2 · unquantized KV · "
          f"pipeline sync {args.pipeline_sync} · CPU-stream RDMA {args.cpu_rdma}", flush=True)

    @atexit.register
    def report_peak_memory() -> None:
        print(json.dumps({"rank": rank, "mlx_peak_memory_bytes": mx.get_peak_memory()}), flush=True)

    # Keep the benchmark's public alias and request budget the same as on the
    # original route. This wrapper leaves prefill, cache placement and decode
    # inside the corresponding upstream engine.
    cli._context_length = lambda config, path: CONTEXT
    original_output_limit = core._context_max_tokens

    def output_limit(request, *, default, context_length):
        return min(args.max_output, original_output_limit(request, default=default, context_length=context_length))

    core._context_max_tokens = output_limit
    original_run_server = cli._run_server

    def run_server(options, state):
        state.config = state.config.model_copy(update={"model_id": MODEL_ID})
        original_run_server(options, state)

    cli._run_server = run_server
    cli.main([
        "--model", str(args.model.resolve()),
        "--host", "127.0.0.1",
        "--port", str(args.port),
        "--pipeline",
        "--decode-concurrency", "1",
        "--prefill-step-size", "512",
        "--prompt-cache-size", str(args.prompt_cache_size),
        "--prompt-cache-bytes", str(args.prompt_cache_bytes),
        "--max-tokens", str(args.max_output),
        "--temp", "0",
        "--top-p", "0.95",
        "--chat-template-args", '{"enable_thinking":false}',
    ])


if __name__ == "__main__":
    main()
