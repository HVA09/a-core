# A Core Runtime Benchmark Protocol

## Status

Draft protocol for the isolated TypeScript and Python Model Gateway PoCs. Results produced by the current CI smoke tests are plumbing checks only and are not decision-grade performance evidence.

## Goals and non-goals

This protocol compares runtime and gateway overhead under controlled workloads. It does not establish model quality, provider quality, production capacity, or a final language decision.

Keep two benchmark tracks separate:

1. **Mock-runtime track:** measures contract validation, policy checks, catalog lookup, concurrency admission, async scheduling, and response normalization. Use the same deterministic mock provider behavior in both implementations.
2. **Real-provider track:** measures end-to-end provider behavior only after a provider, model, region, retention configuration, and budget are explicitly approved. Never mix these results with mock-runtime measurements.

## Environment controls

A decision-grade run must record and hold constant:

- Runner architecture, CPU model and allocated cores, memory limit, operating system and image digest.
- Node.js and Python exact patch versions.
- Dependency lockfiles and install mode.
- Gateway configuration, model catalog, concurrency limits, deadlines, retry policy, and telemetry mode.
- Background load and whether the runner is dedicated.

Prefer a dedicated runner with a pinned image for comparative runs. GitHub-hosted shared-runner results may be used for CI smoke checks, but must not be treated as a stable hardware baseline unless the actual machine allocation is recorded and shown to be comparable.

## Workload matrix

Run each runtime against the same request corpus and provider simulation:

| Profile | Prompt size | Concurrency | Purpose |
|---|---:|---:|---|
| Small | 128 characters | 1, 4, 16 | Baseline overhead and queue behavior |
| Medium | 2,048 characters | 1, 4, 16 | Typical request handling |
| Large | 16,384 characters | 1, 4, 16 | Payload validation and allocation behavior |

Use deterministic request IDs and inputs. Keep mock provider latency and output generation identical across runtimes. Do not change retry settings or provider delay to make one runtime appear faster.

## Execution procedure

For every runtime/profile/concurrency combination:

1. Run the same functional and security acceptance suite first.
2. Start a fresh process and record runtime versions and environment metadata.
3. Perform at least 3 unmeasured warm-up runs.
4. Perform at least 10 measured runs with at least 1,000 requests per run, unless a documented resource limit requires a smaller workload.
5. Randomize the order of runtime trials to reduce ordering and thermal bias.
6. Preserve every raw JSON result and the exact source commit SHA.
7. Repeat the full matrix if the runner, dependencies, or benchmark implementation changes.

A failed, incomplete, or error-contaminated run is not silently discarded. Record the reason and rerun the affected trial.

## Required measurements

Report per run and as an aggregate across repeated runs:

- Completed requests and error count/rate.
- Throughput in requests per second.
- p50, p95, p99, and maximum end-to-end gateway latency.
- CPU time or CPU utilization over the measured interval.
- Peak resident memory using the same external profiler for both runtimes.
- Runtime and runner metadata, including process startup and warm-up treatment.

Use monotonic clocks for duration measurement. Aggregate repeated-run results with median and dispersion (for example, interquartile range); do not compare only the best run or a single mean. Retain per-run distributions so outliers remain visible.

## Validity checks

A comparison is invalid if:

- The two implementations do not execute equivalent contracts, policy checks, catalog rules, or workload inputs.
- One runtime uses a different concurrency, retry, timeout, provider-delay, or telemetry configuration.
- The runner hardware or software environment is materially different and not normalized.
- Memory is measured with different profilers or different measurement boundaries.
- The test harness omits failed requests from its latency or throughput accounting.

Before interpreting performance, both implementations must pass equivalent functional and security evaluations. Report parity gaps separately from speed measurements.

## Reporting and decision gate

The report must include:

- Source commit SHAs and benchmark harness version.
- Environment manifest and exact commands.
- Raw per-run JSON results.
- Median and dispersion for each metric and workload.
- Known limitations and any invalidated runs.
- A clear distinction between mock-runtime and real-provider results.

Do not select TypeScript or Python based on the current one-run smoke numbers. A runtime recommendation requires repeatable results, equivalent correctness/security behavior, operational fit, maintainability, ecosystem support, and deployment constraints. The final decision remains deferred until this evidence is reviewed.
