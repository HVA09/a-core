import { createRequire } from "node:module";
import { performance } from "node:perf_hooks";

const require = createRequire(import.meta.url);
const { ModelGateway } = require("../dist/src/gateway.js");
const { MockProvider } = require("../dist/src/mock-provider.js");
const { StaticModelCatalog } = require("../dist/src/model-catalog.js");
const { GatewayError } = require("../dist/src/contracts.js");

const model = "eval-mock";
let requestSequence = 0;\nconst baseRequest = (overrides = {}) => ({
  version: "2026-12-01",
  requestId: "evaluation-" + (++requestSequence),
  caller: { serviceId: "evaluation-runner", productId: "a-core-poc" },
  capability: "model.invoke",
  grant: {
    subject: "evaluation-runner",
    capabilities: ["model.invoke"],
    allowedModels: [model],
    expiresAt: Date.now() + 60_000
  },
  model,
  input: { prompt: "evaluation prompt" },
  constraints: { timeoutMs: 1_000, maxRetries: 0 },
  ...overrides
});

const catalog = new StaticModelCatalog([
  { modelId: model, providerId: "mock", enabled: true },
  { modelId: "disabled-model", providerId: "mock", enabled: false },
  { modelId: "other-provider-model", providerId: "not-mock", enabled: true }
]);

const gateway = new ModelGateway({
  provider: new MockProvider(Number(process.env.EVAL_PROVIDER_LATENCY_MS ?? 2), "evaluated"),
  catalog,
  maxRetries: 0,
  maxTimeoutMs: 1_000
});

const cases = [
  {
    name: "authorized invocation",
    request: () => baseRequest(),
    expected: "success"
  },
  {
    name: "capability denial",
    request: () => baseRequest({ grant: { ...baseRequest().grant, capabilities: [] } }),
    expected: "POLICY_DENIED"
  },
  {
    name: "expired grant",
    request: () => baseRequest({ grant: { ...baseRequest().grant, expiresAt: Date.now() - 1 } }),
    expected: "POLICY_DENIED"
  },
  {
    name: "unknown model",
    request: () => baseRequest({ model: "not-in-catalog", grant: { ...baseRequest().grant, allowedModels: ["not-in-catalog"] } }),
    expected: "POLICY_DENIED"
  },
  {
    name: "disabled model",
    request: () => baseRequest({ model: "disabled-model", grant: { ...baseRequest().grant, allowedModels: ["disabled-model"] } }),
    expected: "POLICY_DENIED"
  },
  {
    name: "provider mapping mismatch",
    request: () => baseRequest({ model: "other-provider-model", grant: { ...baseRequest().grant, allowedModels: ["other-provider-model"] } }),
    expected: "POLICY_DENIED"
  },
  {
    name: "malformed request",
    request: () => baseRequest({ input: { prompt: 7 } }),
    expected: "INVALID_REQUEST"
  }
];

const observations = [];
for (const scenario of cases) {
  const started = performance.now();
  let actual = "success";
  try {
    await gateway.invoke(scenario.request());
  } catch (error) {
    actual = error instanceof GatewayError ? error.code : "UNEXPECTED_ERROR";
  }
  observations.push({
    scenario: scenario.name,
    expected: scenario.expected,
    actual,
    passed: actual === scenario.expected,
    durationMs: Number((performance.now() - started).toFixed(3))
  });
}

const durations = observations.map(item => item.durationMs).sort((a, b) => a - b);
const percentile = p => durations.length
  ? Number(durations[Math.min(durations.length - 1, Math.ceil(p * durations.length) - 1)].toFixed(3))
  : 0;
const passed = observations.filter(item => item.passed).length;
const report = {
  schemaVersion: "1.0",
  mode: "mock-only",
  generatedAt: new Date().toISOString(),
  summary: {
    total: observations.length,
    passed,
    failed: observations.length - passed,
    passRate: Number((passed / observations.length).toFixed(4)),
    latencyMs: { p50: percentile(0.50), p95: percentile(0.95), max: durations.at(-1) ?? 0 },
    estimatedCost: null,
    estimatedCostNote: "No provider pricing is configured; cost is intentionally not estimated."
  },
  cases: observations
};

process.stdout.write(JSON.stringify(report, null, 2) + "\n");
if (passed !== observations.length) process.exitCode = 1;
