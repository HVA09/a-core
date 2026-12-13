from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from compare_runtimes import (
    main,
    quartile_summary,
    run_trial,
    summarize,
)


class BenchmarkValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ts_root = self.root / "poc" / "typescript"
        (self.ts_root / "benchmark").mkdir(parents=True)
        self.python_root = self.root / "python"
        (self.python_root / "benchmark").mkdir(parents=True)
        (self.python_root / "benchmark" / "run.py").write_text("# test runner\n")
        self.output = self.root / "output"

    def invoke_trial(self, stdout: str, stderr: str) -> dict:
        completed = subprocess.CompletedProcess(
            args=["/usr/bin/time", "-v", "python", "benchmark/run.py"],
            returncode=0,
            stdout=stdout,
            stderr=stderr,
        )
        with patch("compare_runtimes.subprocess.run", return_value=completed):
            return run_trial(
                "python", "measured", 1, 128, 1, 2, 0,
                self.root, self.python_root, self.output,
            )

    @staticmethod
    def runner_json(attempted: int = 2, completed: int = 2, errors: int = 0) -> str:
        return json.dumps({
            "results": {
                "attempted": attempted,
                "completed": completed,
                "errorCount": errors,
                "failures": [],
                "throughputRequestsPerSecond": 10,
                "latencyMs": {"p50": 1, "p95": 2, "p99": 3, "max": 4},
            }
        })

    @staticmethod
    def complete_profiler() -> str:
        return (
            "User time (seconds): 0.01\n"
            "System time (seconds): 0.02\n"
            "Maximum resident set size (kbytes): 1234\n"
        )

    def test_malformed_runner_json_is_rejected(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "invalid JSON"):
            self.invoke_trial("{not-json", self.complete_profiler())

    def test_incomplete_or_error_count_mismatch_is_rejected(self) -> None:
        for attempted, completed, errors in ((2, 1, 0), (2, 2, 1), (3, 2, 0)):
            with self.subTest(attempted=attempted, completed=completed, errors=errors):
                with self.assertRaisesRegex(RuntimeError, "full workload"):
                    self.invoke_trial(
                        self.runner_json(attempted, completed, errors),
                        self.complete_profiler(),
                    )

    def test_missing_profiler_field_is_rejected_not_zero_filled(self) -> None:
        with self.assertRaisesRegex(RuntimeError, "missing required profiler fields"):
            self.invoke_trial(
                self.runner_json(),
                "User time (seconds): 0.01\nMaximum resident set size (kbytes): 1234\n",
            )

    def test_empty_metric_sample_is_not_reported_as_zero(self) -> None:
        with self.assertRaisesRegex(ValueError, "empty metric sample"):
            quartile_summary([])

    def test_summary_rejects_missing_required_metrics(self) -> None:
        run = {
            "results": {
                "throughputRequestsPerSecond": 1,
                "latencyMs": {"p50": 1, "p95": 1, "p99": 1, "max": 1},
            },
            "process": {"totalCpuSeconds": None, "peakRssKiB": 1},
        }
        with self.assertRaisesRegex(ValueError, "processCpuSeconds"):
            summarize([run])

    def test_invalid_cli_counts_and_latency_are_rejected(self) -> None:
        for option, value in (("--warmups", "0"), ("--runs", "0"), ("--requests", "0"),
                              ("--provider-latency-ms", "-1")):
            with self.subTest(option=option):
                argv = [
                    "compare_runtimes.py", "--python-root", str(self.python_root),
                    "--output", str(self.output), option, value,
                ]
                with patch.object(sys, "argv", argv):
                    with self.assertRaises(SystemExit) as raised:
                        main()
                self.assertEqual(raised.exception.code, 2)

    def test_failed_trial_preserves_invalid_report(self) -> None:
        argv = [
            "compare_runtimes.py", "--python-root", str(self.python_root),
            "--output", str(self.output), "--smoke",
        ]
        with patch.object(sys, "argv", argv), \
             patch("compare_runtimes.environment_manifest", return_value={}), \
             patch("compare_runtimes.run_trial", side_effect=RuntimeError("synthetic trial failure")):
            self.assertEqual(main(), 1)
        report = json.loads((self.output / "comparison-report.json").read_text())
        self.assertIs(report["valid"], False)
        self.assertEqual(report["failures"], ["synthetic trial failure"])


if __name__ == "__main__":
    unittest.main()
