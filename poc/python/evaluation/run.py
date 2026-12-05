from __future__ import annotations

import asyncio
import json
import os
import statistics
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from a_core_gateway import (  # noqa: E402
    Caller,
    GatewayError,
    Grant,
    ModelEntry,
    ModelGateway,
    MockProvider,
    Request,
    RequestConstraints,
    RequestInput,
    StaticModelCatalog,
)


MODEL = "eval-mock"
sequence = 0


def make_request(**overrides) -> Request:
    global sequence
    sequence += 1
    values = {
        "version": "2026-12-01",
        "request_id": f"evaluation-{sequence}",
        "caller": Caller("evaluation-runner", "a-core-poc"),
        "capability": "model.invoke",
        "grant": Grant("evaluation-runner", ("model.invoke",), (MODEL,), int((time.time() + 60) * 1000)),
        "model": MODEL,
        "input": RequestInput("evaluation prompt"),
        "constraints": RequestConstraints(timeout_ms=1000, max_retries=0),
    }
    values.update(overrides)
    return Request(**values)


async def main() -> int:
    catalog = StaticModelCatalog([
        ModelEntry(MODEL, "mock", True),
        ModelEntry("disabled-model", "mock", False),
        ModelEntry("other-provider-model", "not-mock", True),
    ])
    gateway = ModelGateway(
        MockProvider(latency_ms=int(os.getenv("EVAL_PROVIDER_LATENCY_MS", "2")), prefix="evaluated"),
        catalog,
        max_retries=0,
        max_timeout_ms=1000,
    )

    def with_model(model: str) -> Request:
        grant = Grant("evaluation-runner", ("model.invoke",), (model,), int((time.time() + 60) * 1000))
        return make_request(model=model, grant=grant)

    scenarios = [
        ("authorized invocation", lambda: make_request(), "success"),
        ("capability denial", lambda: make_request(grant=Grant("evaluation-runner", (), (MODEL,), int((time.time() + 60) * 1000))), "POLICY_DENIED"),
        ("expired grant", lambda: make_request(grant=Grant("evaluation-runner", ("model.invoke",), (MODEL,), int((time.time() - 1) * 1000))), "POLICY_DENIED"),
        ("unknown model", lambda: with_model("not-in-catalog"), "POLICY_DENIED"),
        ("disabled model", lambda: with_model("disabled-model"), "POLICY_DENIED"),
        ("provider mapping mismatch", lambda: with_model("other-provider-model"), "POLICY_DENIED"),
        ("malformed request", lambda: make_request(input=RequestInput(7)), "INVALID_REQUEST"),
    ]

    observations = []
    for name, request_factory, expected in scenarios:
        started = time.perf_counter()
        actual = "success"
        try:
            await gateway.invoke(request_factory())
        except GatewayError as error:
            actual = error.code
        except Exception:
            actual = "UNEXPECTED_ERROR"
        duration_ms = (time.perf_counter() - started) * 1000
        observations.append({
            "scenario": name,
            "expected": expected,
            "actual": actual,
            "passed": actual == expected,
            "durationMs": round(duration_ms, 3),
        })

    durations = sorted(item["durationMs"] for item in observations)
    def percentile(fraction: float) -> float:
        index = min(len(durations) - 1, max(0, int((len(durations) * fraction + 0.999999)) - 1))
        return durations[index]

    passed = sum(1 for item in observations if item["passed"])
    total = len(observations)
    report = {
        "schemaVersion": "1.0",
        "mode": "mock-only",
        "runtime": "python",
        "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "summary": {
            "total": total,
            "passed": passed,
            "failed": total - passed,
            "passRate": round(passed / total, 4),
            "latencyMs": {
                "p50": percentile(0.50),
                "p95": percentile(0.95),
                "max": durations[-1],
            },
            "estimatedCost": None,
            "estimatedCostNote": "No provider pricing is configured; cost is intentionally not estimated.",
        },
        "cases": observations,
    }
    print(json.dumps(report, indent=2))
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
