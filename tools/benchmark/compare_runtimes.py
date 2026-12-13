from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import random
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any


PROMPT_SIZES = (128, 2048, 16384)
CONCURRENCY_LEVELS = (1, 4, 16)
RUNTIME_NAMES = ("typescript", "python")


def git_sha(directory: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(directory), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def command_version(command: list[str]) -> str:
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    return (result.stdout or result.stderr).strip()


def read_cpu_model() -> str | None:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith(("model name", "hardware")):
                return line.split(":", 1)[-1].strip()
    except OSError:
        return None
    return None


def read_memory_limit_bytes() -> int | None:
    for candidate in (Path("/sys/fs/cgroup/memory.max"), Path("/sys/fs/cgroup/memory/memory.limit_in_bytes")):
        try:
            raw = candidate.read_text().strip()
            if raw != "max":
                value = int(raw)
                if value < (1 << 60):
                    return value
        except (OSError, ValueError):
            continue
    return None


def read_cpu_quota_cores() -> float | None:
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()[:2]
        if quota == "max":
            return None
        return round(int(quota) / int(period), 3)
    except (OSError, ValueError, ZeroDivisionError):
        return None


def read_memory_total_bytes() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def read_os_release() -> str | None:
    try:
        return Path("/etc/os-release").read_text()
    except OSError:
        return platform.platform()


def sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_gnu_time(stderr: str) -> dict[str, float | int | None]:
    def number(pattern: str, cast: Any) -> Any:
        match = re.search(pattern, stderr, re.MULTILINE)
        return cast(match.group(1)) if match else None

    user = number(r"^\s*User time \(seconds\):\s*([0-9.]+)", float)
    system = number(r"^\s*System time \(seconds\):\s*([0-9.]+)", float)
    peak_rss = number(r"^\s*Maximum resident set size \(kbytes\):\s*(\d+)", int)
    return {
        "userCpuSeconds": user,
        "systemCpuSeconds": system,
        "totalCpuSeconds": (user + system) if user is not None and system is not None else None,
        "peakRssKiB": peak_rss,
    }


def quartile_summary(values: list[float]) -> dict[str, float]:
    if not values:
        raise ValueError("Cannot summarize an empty metric sample; measurement is unavailable")
    if len(values) == 1:
        median = q1 = q3 = values[0]
    else:
        q1, _, q3 = statistics.quantiles(values, n=4, method="inclusive")
        median = statistics.median(values)
    return {
        "median": round(median, 4),
        "q1": round(q1, 4),
        "q3": round(q3, 4),
        "iqr": round(q3 - q1, 4),
    }


def environment_manifest(root: Path, python_repo: Path) -> dict[str, Any]:
    ts_root = root / "poc" / "typescript"
    return {
        "runner": {
            "class": "github-hosted-shared-runner",
            "dedicated": os.getenv("BENCH_DEDICATED_RUNNER", "false").lower() == "true",
            "name": os.getenv("RUNNER_NAME"),
            "os": os.getenv("RUNNER_OS"),
            "architecture": os.getenv("RUNNER_ARCH") or platform.machine(),
            "imageOS": os.getenv("ImageOS"),
            "imageVersion": os.getenv("ImageVersion"),
            "cpuModel": read_cpu_model(),
            "logicalCores": os.cpu_count(),
            "memoryTotalBytes": read_memory_total_bytes(),
            "memoryLimitBytes": read_memory_limit_bytes(),
            "cpuQuotaCores": read_cpu_quota_cores(),
            "backgroundLoad": "Shared-hosted runner; external background load is not directly measurable.",
            "osRelease": read_os_release(),
        },
        "runtimeVersions": {
            "node": command_version(["node", "--version"]),
            "python": command_version(["python", "--version"]),
        },
        "dependencyControls": {
            "typescriptInstallMode": "npm ci",
            "typescriptLockfileSha256": sha256_file(ts_root / "package-lock.json"),
            "pythonDependencies": "standard library only",
            "benchmarkProfiler": "/usr/bin/time -v",
        },
        "runtimeCommands": {
            "typescript": "node poc/typescript/benchmark/run.mjs",
            "python": "python poc/python/benchmark/run.py",
        },
        "sourceShas": {
            "typescript": git_sha(root),
            "python": git_sha(python_repo),
        },
    }


def run_trial(
    runtime: str,
    phase: str,
    trial: int,
    prompt_chars: int,
    concurrency: int,
    requests: int,
    provider_latency_ms: int,
    root: Path,
    python_root: Path,
    output_root: Path,
) -> dict[str, Any]:
    ts_root = root / "poc" / "typescript"
    if runtime == "typescript":
        cwd = ts_root
        command = ["node", "benchmark/run.mjs"]
    else:
        cwd = python_root
        command = ["python", "benchmark/run.py"]

    env = os.environ.copy()
    env.update({
        "BENCH_CONCURRENCY": str(concurrency),
        "BENCH_REQUESTS": str(requests),
        "BENCH_PROVIDER_LATENCY_MS": str(provider_latency_ms),
        "BENCH_PROMPT_CHARS": str(prompt_chars),
    })
    profile = f"prompt-{prompt_chars}-concurrency-{concurrency}"
    raw_dir = output_root / "raw" / profile
    raw_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{phase}-{trial:02d}-{runtime}"
    stdout_path = raw_dir / f"{stem}.json"
    stderr_path = raw_dir / f"{stem}.time.txt"

    profiler = Path("/usr/bin/time")
    if not profiler.is_file():
        raise RuntimeError("GNU /usr/bin/time is required for comparable CPU/RSS measurements")

    completed = subprocess.run(
        [str(profiler), "-v", *command],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        timeout=900,
        check=False,
    )
    stdout_path.write_text(completed.stdout)
    stderr_path.write_text(completed.stderr)

    if completed.returncode != 0:
        raise RuntimeError(
            f"{runtime} {phase} trial {trial} failed with exit {completed.returncode}; "
            f"see {stdout_path} and {stderr_path}"
        )
    try:
        report = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"{runtime} emitted invalid JSON; see {stdout_path}") from error

    if not isinstance(report, dict) or not isinstance(report.get("results"), dict):
        raise RuntimeError(f"{runtime} emitted a JSON object without a results object; see {stdout_path}")
    result = report["results"]
    if (
        type(result.get("attempted")) is not int
        or type(result.get("completed")) is not int
        or type(result.get("errorCount")) is not int
        or result.get("attempted") != requests
        or result.get("completed") != requests
        or result.get("errorCount") != 0
        or result.get("failures") not in ([], None)
    ):
        raise RuntimeError(
            f"{runtime} did not complete the full workload; see {stdout_path}"
        )

    profiler_metrics = parse_gnu_time(completed.stderr)
    required_profiler_fields = ("userCpuSeconds", "systemCpuSeconds", "totalCpuSeconds", "peakRssKiB")
    missing_profiler_fields = [
        field for field in required_profiler_fields
        if profiler_metrics.get(field) is None
    ]
    if missing_profiler_fields:
        raise RuntimeError(
            "GNU time output is missing required profiler fields: "
            + ", ".join(missing_profiler_fields)
            + f"; see {stderr_path}"
        )
    if any(
        not isinstance(profiler_metrics[field], (int, float))
        or profiler_metrics[field] < 0
        for field in required_profiler_fields
    ):
        raise RuntimeError(f"GNU time output contains invalid profiler values; see {stderr_path}")

    result["errorRate"] = result["errorCount"] / result["attempted"]
    return {
        "runtime": runtime,
        "phase": phase,
        "trial": trial,
        "configuration": report.get("configuration"),
        "runtimeInfo": report.get("runtime"),
        "results": result,
        "process": profiler_metrics,
        "rawJson": str(stdout_path.relative_to(output_root)),
        "profilerOutput": str(stderr_path.relative_to(output_root)),
    }


def summarize(runs: list[dict[str, Any]]) -> dict[str, Any]:
    metric_map = {
        "throughputRequestsPerSecond": lambda run: float(run["results"]["throughputRequestsPerSecond"]),
        "latencyP50Ms": lambda run: float(run["results"]["latencyMs"]["p50"]),
        "latencyP95Ms": lambda run: float(run["results"]["latencyMs"]["p95"]),
        "latencyP99Ms": lambda run: float(run["results"]["latencyMs"]["p99"]),
        "latencyMaxMs": lambda run: float(run["results"]["latencyMs"]["max"]),
        "processCpuSeconds": lambda run: float(run["process"]["totalCpuSeconds"]),
        "peakRssKiB": lambda run: float(run["process"]["peakRssKiB"]),
    }
    summary: dict[str, Any] = {"measuredRuns": len(runs)}
    for name, getter in metric_map.items():
        values = [getter(run) for run in runs]
        if any(value is None for value in values):
            raise ValueError(f"Required benchmark metric {name} is missing from one or more trials")
        summary[name] = quartile_summary(values)
    return summary


def write_report(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Randomized A Core TypeScript/Python mock-runtime comparison")
    parser.add_argument("--python-root", type=Path, required=True, help="Path to the Python PoC directory")
    parser.add_argument("--output", type=Path, default=Path("benchmark-results"))
    parser.add_argument("--warmups", type=int, default=3)
    parser.add_argument("--runs", type=int, default=10)
    parser.add_argument("--requests", type=int, default=1000)
    parser.add_argument("--provider-latency-ms", type=int, default=2)
    parser.add_argument("--seed", type=int, default=20261203)
    parser.add_argument("--smoke", action="store_true", help="Small plumbing test; never decision-grade")
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[2]
    python_root = args.python_root.resolve()
    python_repo = python_root.parents[1]
    output_root = args.output.resolve()

    if not (python_root / "benchmark" / "run.py").is_file():
        parser.error("--python-root must contain benchmark/run.py")
    if not (root / "poc" / "typescript" / "benchmark" / "run.mjs").is_file():
        parser.error("TypeScript benchmark script is missing")
    if args.warmups < 1 or args.runs < 1 or args.requests < 1 or args.provider_latency_ms < 0:
        parser.error("Benchmark counts and latency are invalid")

    if args.smoke:
        warmups, measured_runs, requests = 1, 2, min(args.requests, 40)
        profiles = ((128, 1), (2048, 4))
    else:
        warmups, measured_runs, requests = args.warmups, args.runs, args.requests
        if warmups < 3 or measured_runs < 10 or requests < 1000:
            parser.error("Full protocol requires at least 3 warmups, 10 measured runs, and 1,000 requests per run")
        profiles = tuple((size, concurrency) for size in PROMPT_SIZES for concurrency in CONCURRENCY_LEVELS)

    report: dict[str, Any] = {
        "schemaVersion": "1.0",
        "protocol": "A Core Runtime Benchmark Protocol",
        "mode": "smoke" if args.smoke else "full",
        "decisionGrade": False,
        "decisionGradeNote": "This run uses a GitHub-hosted shared runner; treat measurements as provisional until repeated on a dedicated, pinned runner.",
        "measurementBoundary": "Each trial starts a fresh process. In-process gateway latency/throughput excludes process startup; GNU time CPU and peak RSS include process startup and the full process lifetime.",
        "configuration": {
            "warmupsPerRuntimePerProfile": warmups,
            "measuredRunsPerRuntimePerProfile": measured_runs,
            "requestsPerRun": requests,
            "providerLatencyMs": args.provider_latency_ms,
            "promptSizes": sorted({size for size, _ in profiles}),
            "concurrencyLevels": sorted({concurrency for _, concurrency in profiles}),
            "randomSeed": args.seed,
            "runtimeOrderRandomizedPerTrial": True,
        },
        "environment": environment_manifest(root, python_repo),
        "profiles": [],
        "failures": [],
    }
    write_report(output_root / "comparison-report.json", report)
    rng = random.Random(args.seed)

    try:
        for prompt_chars, concurrency in profiles:
            profile_result: dict[str, Any] = {
                "promptCharacters": prompt_chars,
                "concurrency": concurrency,
                "warmups": [],
                "runs": [],
                "summary": {},
            }

            for phase, count in (("warmup", warmups), ("measured", measured_runs)):
                for trial in range(1, count + 1):
                    order = list(RUNTIME_NAMES)
                    rng.shuffle(order)
                    for runtime in order:
                        result = run_trial(
                            runtime, phase, trial, prompt_chars, concurrency, requests,
                            args.provider_latency_ms, root, python_root, output_root,
                        )
                        if phase == "warmup":
                            profile_result["warmups"].append(result)
                        else:
                            profile_result["runs"].append(result)
                        report["profiles"] = [
                            item for item in report["profiles"]
                            if not (
                                item["promptCharacters"] == prompt_chars
                                and item["concurrency"] == concurrency
                            )
                        ]
                        report["profiles"].append(profile_result)
                        write_report(output_root / "comparison-report.json", report)

            profile_result["summary"] = {
                runtime: summarize([run for run in profile_result["runs"] if run["runtime"] == runtime])
                for runtime in RUNTIME_NAMES
            }
            write_report(output_root / "comparison-report.json", report)

    except Exception as error:
        report["failures"].append(str(error))
        report["valid"] = False
        write_report(output_root / "comparison-report.json", report)
        print(f"Benchmark invalid: {error}", file=sys.stderr)
        return 1

    report["valid"] = True
    report["validityNote"] = "All requested synthetic workload trials completed without errors; shared-runner results remain provisional."
    write_report(output_root / "comparison-report.json", report)
    print(json.dumps({
        "mode": report["mode"],
        "valid": report["valid"],
        "profiles": len(report["profiles"]),
        "output": str(output_root / "comparison-report.json"),
        "decisionGrade": report["decisionGrade"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
