# Python synthetic benchmark

Run from `poc/python`:

```bash
PYTHONPATH=src BENCH_CONCURRENCY=4 BENCH_REQUESTS=40 BENCH_PROVIDER_LATENCY_MS=1 python benchmark/run.py
```

The harness mirrors the TypeScript synthetic workload controls and reports throughput plus p50/p95/p99/max latency. It deliberately does not measure memory; use one shared external profiler and identical environment when comparing memory across runtimes.

Results are smoke/measurement-plumbing evidence only. Do not treat synthetic delays as model inference, network, provider rate-limit, or production capacity data.
