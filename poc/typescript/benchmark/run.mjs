import { performance } from "node:perf_hooks";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { ModelGateway } = require("../dist/src/gateway.js");
const { StaticModelCatalog } = require("../dist/src/model-catalog.js");

const concurrency = Number(process.env.BENCH_CONCURRENCY ?? 8);
const requests = Number(process.env.BENCH_REQUESTS ?? 250);
const simulatedLatencyMs = Number(process.env.BENCH_PROVIDER_LATENCY_MS ?? 2);
const promptCharacters = Number(process.env.BENCH_PROMPT_CHARS ?? 26);

if (!Number.isSafeInteger(concurrency) || concurrency < 1 ||
    !Number.isSafeInteger(requests) || requests < 1 ||
    !Number.isFinite(simulatedLatencyMs) || simulatedLatencyMs < 0 ||
    !Number.isSafeInteger(promptCharacters) || promptCharacters < 0) {
  throw new Error("Invalid benchmark configuration");
}

const prompt = "x".repeat(promptCharacters);
const provider = {
  providerId: "synthetic-delay",
  async generate(_input, signal) {
    await new Promise((resolve, reject) => {
      if (signal.aborted) return reject(signal.reason);
      const timer = setTimeout(() => {
        signal.removeEventListener("abort", onAbort);
        resolve();
      }, simulatedLatencyMs);
      const onAbort = () => {
        clearTimeout(timer);
        reject(signal.reason);
      };
      signal.addEventListener("abort", onAbort, { once: true });
      if (signal.aborted) onAbort();
    });
    return { text: `synthetic-output:${_input.prompt.length}` };
  }
};

function makeRequest(index) {
  return {
    version: "2026-12-01",
    requestId: `bench-${index}`,
    caller: { serviceId: "benchmark-runner", productId: "a-core-poc-benchmark" },
    capability: "model.invoke",
    grant: {
      subject: "benchmark-runner",
      capabilities: ["model.invoke"],
      allowedModels: ["synthetic-model"],
      expiresAt: Date.now() + 60_000
    },
    model: "synthetic-model",
    input: { prompt },
    constraints: { timeoutMs: 30_000, maxRetries: 0 }
  };
}

function percentile(values, p) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.min(sorted.length - 1, Math.ceil(p * sorted.length) - 1)];
}

const catalog = new StaticModelCatalog([{
  modelId: "synthetic-model",
  providerId: provider.providerId,
  enabled: true
}]);
const gateway = new ModelGateway({ provider, catalog, maxConcurrency: concurrency, maxTimeoutMs: 30_000, maxRetries: 0 });
const latencies = [];
const failures = [];
let completed = 0;
const started = performance.now();

await Promise.all(Array.from({ length: requests }, async (_, index) => {
  const request = makeRequest(index);
  const requestStarted = performance.now();
  try {
    await gateway.invoke(request);
    completed++;
  } catch (error) {
    failures.push({
      requestId: request.requestId,
      errorCode: error instanceof Error && "code" in error ? String(error.code) : "UNEXPECTED_ERROR"
    });
  } finally {
    latencies.push(performance.now() - requestStarted);
  }
}));

const durationMs = performance.now() - started;
const report = {
  schemaVersion: "1.0",
  benchmark: "A Core TypeScript mock gateway synthetic-delay benchmark",
  warning: "Synthetic provider only. Not a real-provider, production-capacity, or deployment benchmark.",
  runtime: { name: "node", version: process.version, platform: process.platform, architecture: process.arch },
  configuration: {
    concurrency,
    requests,
    simulatedLatencyMs,
    promptCharacters
  },
  results: {
    attempted: requests,
    completed,
    errorCount: failures.length,
    durationMs: Number(durationMs.toFixed(2)),
    throughputRequestsPerSecond: Number((completed / (durationMs / 1000)).toFixed(2)),
    latencyMs: {
      p50: Number(percentile(latencies, 0.50).toFixed(2)),
      p95: Number(percentile(latencies, 0.95).toFixed(2)),
      p99: Number(percentile(latencies, 0.99).toFixed(2)),
      max: Number(Math.max(...latencies).toFixed(2))
    },
    failures
  }
};

process.stdout.write(JSON.stringify(report, null, 2) + "\n");
if (completed !== requests) process.exitCode = 1;
