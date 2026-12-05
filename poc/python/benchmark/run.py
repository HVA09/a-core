from __future__ import annotations

import asyncio
import json
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from a_core_gateway import (  # noqa: E402
    Caller,
    Grant,
    ModelEntry,
    ModelGateway,
    MockProvider,
    Request,
    RequestConstraints,
    RequestInput,
    StaticModelCatalog,
)


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(len(ordered) * fraction + 0.999999) - 1))
    return ordered[index]


async def main() -> int:
    concurrency = int(os.getenv("BENCH_CONCURRENCY", "8"))
    requests = int(os.getenv("BENCH_REQUESTS", "250"))
    simulated_latency_ms = int(os.getenv("BENCH_PROVIDER_LATENCY_MS", "2"))
    prompt_characters = int(os.getenv("BENCH_PROMPT_CHARS", "26"))
    if concurrency < 1 or requests < 1 or simulated_latency_ms < 0 or prompt_characters < 0:
        raise ValueError("Invalid benchmark configuration")

    model = "synthetic-model"
    prompt = "x" * prompt_characters
    provider = MockProvider(latency_ms=simulated_latency_ms, prefix="synthetic-output")
    gateway = ModelGateway(
        provider,
        StaticModelCatalog([ModelEntry(model, provider.provider_id)]),
        max_concurrency=concurrency,
        max_timeout_ms=30_000,
        max_retries=0,
    )

    latencies: list[float] = []
    failures: list[dict[str, str]] = []

    async def invoke(index: int) -> None:
        request_id = f"bench-{index}"
        request = Request(
            version="2026-12-01",
            request_id=request_id,
            caller=Caller("benchmark-runner", "a-core-poc-benchmark"),
            capability="model.invoke",
            grant=Grant("benchmark-runner", ("model.invoke",), (model,), int((time.time() + 60) * 1000)),
            model=model,
            input=RequestInput(prompt),
            constraints=RequestConstraints(timeout_ms=30_000, max_retries=0),
        )
        started = time.perf_counter()
        try:
            await gateway.invoke(request)
        except Exception as error:
            code = error.code if hasattr(error, "code") else "UNEXPECTED_ERROR"
            failures.append({"requestId": request_id, "errorCode": str(code)})
        finally:
            latencies.append((time.perf_counter() - started) * 1000)

    started = time.perf_counter()
    await asyncio.gather(*(invoke(index) for index in range(requests)))
    duration_ms = (time.perf_counter() - started) * 1000
    completed = requests - len(failures)
    report = {
        "schemaVersion": "1.0",
        "benchmark": "A Core Python mock gateway synthetic-delay benchmark",
        "warning": "Synthetic provider only. Not a real-provider, production-capacity, or deployment benchmark.",
        "runtime": {"name": "python", "version": platform.python_version(), "implementation": platform.python_implementation()},
        "configuration": {
            "concurrency": concurrency,
            "requests": requests,
            "simulatedLatencyMs": simulated_latency_ms,
            "promptCharacters": prompt_characters,
        },
        "results": {
            "attempted": requests,
            "completed": completed,
            "errorCount": len(failures),
            "durationMs": round(duration_ms, 2),
            "throughputRequestsPerSecond": round(completed / (duration_ms / 1000), 2) if duration_ms else 0,
            "latencyMs": {
                "p50": round(percentile(latencies, 0.50), 2),
                "p95": round(percentile(latencies, 0.95), 2),
                "p99": round(percentile(latencies, 0.99), 2),
                "max": round(max(latencies), 2),
            },
            "failures": failures,
            "memoryMeasurement": None,
            "memoryMeasurementNote": "Measure both runtimes with the same external process profiler.",
        },
    }
    print(json.dumps(report, indent=2))
    return 0 if completed == requests else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
