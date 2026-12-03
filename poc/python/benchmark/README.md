# Python synthetic benchmark

Run from `poc/python`:

```bash
PYTHONPATH=src BENCH_CONCURRENCY=4 BENCH_REQUESTS=40 BENCH_PROVIDER_LATENCY_MS=1 BENCH_PROMPT_CHARS=128 python benchmark/run.py
```

Supported workload controls:

- `BENCH_CONCURRENCY`: maximum concurrent gateway invocations.
- `BENCH_REQUESTS`: total requests in the run.
- `BENCH_PROVIDER_LATENCY_MS`: deterministic synthetic provider delay.
- `BENCH_PROMPT_CHARS`: exact prompt length (the protocol uses 128, 2,048, and 16,384).

The JSON report records runtime version, exact workload configuration, attempted/completed/error counts, throughput, and p50/p95/p99/max end-to-end latency. Failed requests remain included in the attempted count and are reported by normalized error code.

The benchmark process does not claim to measure comparable memory usage. Use the same external process profiler (for example, GNU `/usr/bin/time -v`) for both runtimes and record CPU time and peak RSS in the comparison runner.

This script executes one workload trial. The full comparison protocol must orchestrate 3 warmups and at least 10 measured runs for each prompt-size/concurrency combination, randomize runtime order, preserve each raw JSON result and source SHA, and aggregate repeated runs using median and IQR. Do not treat CI smoke measurements as decision-grade evidence.

Synthetic delays are not model inference, network, provider rate-limit, or production capacity data.
