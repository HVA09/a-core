from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path
import sys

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
    if concurrency < 1 or requests < 1 or simulated_latency_ms < 0:
        raise ValueError("Invalid benchmark configuration")

    model = "synthetic-model"
    provider = MockProvider(latency_ms=simulated_latency_ms, prefix="synthetic-output")
    gateway = ModelGateway(
        provider,
        StaticModelCatalog([ModelEntry(model, provider.provider_id)]),
        max_concurrency=concurrency,
        max_timeout_ms=30_000,
        max_retries=0,
    )

    latencies: list[float] = []
    async def invoke(index: int) -> None:
        request = Request(
            version="2026-12-01",
            request_id=f"bench-{index}",
            caller=Caller("benchmark-runner", "a-core-poc-benchmark"),
            capability="model.invoke",
            grant=Grant("benchmark-runner", ("model.invoke",), (model,), (time.time() + 60) * 1000),
            model=model,
            input=RequestInput("synthetic benchmark input"),
            constraints=RequestConstraints(timeout_ms=30_000, max_retries=0),
        )
        started = time.perf_counter()
        await gateway.invoke(request)
        latencies.append((time.perf_counter() - started) * 1000)

    started = time.perf_counter()
    await asyncio.gather(*(invoke(index) for index in range(requests)))
    duration_ms = (time.perf_counter() - started) * 1000
    report = {
        "benchmark": "A Core Python mock gateway synthetic-delay benchmark",
        "warning": "Synthetic provider only. Not a real-provider, production-capacity, or deployment benchmark.",
        "configuration": {
            "concurrency": concurrency,
            "requests": requests,
            "simulatedLatencyMs": simulated_latency_ms,
        },
        "results": {
            "completed": len(latencies),
            "durationMs": round(duration_ms, 2),
            "throughputRequestsPerSecond": round(len(latencies) / (duration_ms / 1000), 2),
            "latencyMs": {
                "p50": round(percentile(latencies, 0.50), 2),
                "p95": round(percentile(latencies, 0.95), 2),
                "p99": round(percentile(latencies, 0.99), 2),
                "max": round(max(latencies), 2),
            },
            "memoryMeasurement": None,
            "memoryMeasurementNote": "Not measured; use a shared external profiler for cross-runtime memory comparisons.",
        },
    }
    print(json.dumps(report, indent=2))
    return 0 if len(latencies) == requests else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
