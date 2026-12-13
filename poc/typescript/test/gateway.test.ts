import test from "node:test";
import assert from "node:assert/strict";
import { GatewayError, GatewayRequest, ProviderAdapter } from "../src/contracts";
import { ModelGateway } from "../src/gateway";
import type { GatewayOptions } from "../src/gateway";
import { StaticModelCatalog } from "../src/model-catalog";
import { MockProvider } from "../src/mock-provider";

function request(overrides: Partial<GatewayRequest> = {}): GatewayRequest {
  return {
    version: "2026-12-01",
    requestId: "req-test-1",
    caller: { serviceId: "a-chat-api", productId: "a-chat" },
    capability: "model.invoke",
    grant: {
      subject: "a-chat-api",
      capabilities: ["model.invoke"],
      allowedModels: ["mock-small"],
      expiresAt: Date.now() + 60_000
    },
    model: "mock-small",
    input: { prompt: "hello" },
    constraints: { timeoutMs: 500, maxRetries: 0 },
    ...overrides
  };
}

const wait = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

function createGateway(
  options: Omit<GatewayOptions, "catalog"> & { catalog?: GatewayOptions["catalog"] }
): ModelGateway {
  const catalog = options.catalog ?? new StaticModelCatalog([{
    modelId: "mock-small",
    providerId: options.provider.providerId,
    enabled: true
  }]);
  return new ModelGateway({ ...options, catalog });
}

test("requires an authoritative catalog and fails closed for disabled or mismatched entries", async () => {
  const provider = new MockProvider();
  const disabled = createGateway({
    provider,
    catalog: new StaticModelCatalog([{
      modelId: "mock-small",
      providerId: provider.providerId,
      enabled: false
    }])
  });
  await assert.rejects(disabled.invoke(request()), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );

  const mismatched = createGateway({
    provider,
    catalog: new StaticModelCatalog([{
      modelId: "mock-small",
      providerId: "another-provider",
      enabled: true
    }])
  });
  await assert.rejects(mismatched.invoke(request()), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("rejects an unsupported request contract version at runtime", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const invalid = request({ version: "2099-01-01" as GatewayRequest["version"] });
  await assert.rejects(gateway.invoke(invalid), (error: unknown) =>
    error instanceof GatewayError && error.code === "INVALID_REQUEST"
  );
});

test("normalizes a successful mock invocation", async () => {
  const gateway = createGateway({ provider: new MockProvider(0, "ok") });
  const response = await gateway.invoke(request());
  assert.equal(response.version, "2026-12-01");
  assert.equal(response.requestId, "req-test-1");
  assert.equal(response.output, "ok:5");
  assert.equal(response.usage.inputCharacters, 5);
});

test("fails closed when capability is not granted", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const req = request({ grant: {
    subject: "a-chat-api", capabilities: [], allowedModels: ["mock-small"],
    expiresAt: Date.now() + 60_000
  }});
  await assert.rejects(gateway.invoke(req), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("fails closed when model is outside the grant allowlist", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  await assert.rejects(gateway.invoke(request({ model: "unapproved-model" })), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("rejects an expired grant", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const req = request({ grant: {
    subject: "a-chat-api", capabilities: ["model.invoke"], allowedModels: ["mock-small"],
    expiresAt: Date.now() - 1
  }});
  await assert.rejects(gateway.invoke(req), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("propagates gateway deadline and aborts provider work", async () => {
  const gateway = createGateway({ provider: new MockProvider(100) });
  await assert.rejects(
    gateway.invoke(request({ constraints: { timeoutMs: 10, maxRetries: 0 } })),
    (error: unknown) => error instanceof GatewayError && error.code === "TIMEOUT"
  );
});

test("enforces deadlines when an adapter ignores abort and retains its concurrency slot", async () => {
  let calls = 0;
  let finishFirst!: () => void;
  const firstOperation = new Promise<void>(resolve => { finishFirst = resolve; });
  const provider: ProviderAdapter = {
    providerId: "non-cooperative-timeout",
    async generate() {
      calls++;
      if (calls === 1) await firstOperation;
      return { text: "ok" };
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 1 });
  await assert.rejects(
    gateway.invoke(request({ constraints: { timeoutMs: 10, maxRetries: 0 } })),
    (error: unknown) => error instanceof GatewayError && error.code === "TIMEOUT"
  );

  const queued = gateway.invoke(request({
    requestId: "after-non-cooperative-timeout",
    constraints: { timeoutMs: 500, maxRetries: 0 }
  }));
  await wait(5);
  assert.equal(calls, 1, "queued work must not bypass the still-running provider operation");
  finishFirst();
  const response = await queued;
  assert.equal(response.output, "ok");
  assert.equal(calls, 2);
});

test("rechecks grant expiry after waiting for a concurrency slot", async () => {
  let calls = 0;
  let signalFirstStarted!: () => void;
  let releaseFirst!: () => void;
  const firstStarted = new Promise<void>(resolve => { signalFirstStarted = resolve; });
  const firstOperation = new Promise<void>(resolve => { releaseFirst = resolve; });
  const provider: ProviderAdapter = {
    providerId: "queued-grant-expiry",
    async generate() {
      calls++;
      if (calls === 1) {
        signalFirstStarted();
        await firstOperation;
      }
      return { text: "ok" };
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 1 });
  const first = gateway.invoke(request({
    requestId: "holds-slot",
    constraints: { timeoutMs: 1_000, maxRetries: 0 }
  }));
  await firstStarted;

  const expiredWhileQueued = gateway.invoke(request({
    requestId: "grant-expires-in-queue",
    grant: {
      subject: "a-chat-api",
      capabilities: ["model.invoke"],
      allowedModels: ["mock-small"],
      expiresAt: Date.now() + 25
    },
    constraints: { timeoutMs: 500, maxRetries: 0 }
  }));
  await wait(40);
  releaseFirst();
  await first;
  await assert.rejects(expiredWhileQueued, (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
  assert.equal(calls, 1, "expired queued grants must never reach the provider");
});

test("propagates caller cancellation", async () => {
  const gateway = createGateway({ provider: new MockProvider(100) });
  const controller = new AbortController();
  const pending = gateway.invoke(request(), controller.signal);
  setTimeout(() => controller.abort(), 5);
  await assert.rejects(pending, (error: unknown) =>
    error instanceof GatewayError && error.code === "CANCELLED"
  );
});

test("retries only classified transient provider errors and respects retry ceiling", async () => {
  let calls = 0;
  const flaky: ProviderAdapter = {
    providerId: "flaky-mock",
    async generate() {
      calls++;
      if (calls === 1) throw new GatewayError("PROVIDER_UNAVAILABLE", "temporary", true);
      return { text: "recovered" };
    }
  };
  const gateway = createGateway({ provider: flaky, maxRetries: 1, retryDelayMs: 1 });
  const response = await gateway.invoke(request({ constraints: { maxRetries: 1 } }));
  assert.equal(response.output, "recovered");
  assert.equal(calls, 2);
});

test("caps retry backoff to the gateway deadline instead of overflowing Node timers", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "large-retry-delay",
    async generate() {
      calls++;
      if (calls === 1) throw new GatewayError("PROVIDER_UNAVAILABLE", "temporary", true);
      return { text: "unexpected retry" };
    }
  };
  const gateway = createGateway({
    provider,
    maxRetries: 1,
    retryDelayMs: Number.MAX_SAFE_INTEGER
  });
  await assert.rejects(
    gateway.invoke(request({ constraints: { timeoutMs: 25, maxRetries: 1 } })),
    (error: unknown) => error instanceof GatewayError && error.code === "TIMEOUT"
  );
  assert.equal(calls, 1, "an oversized backoff must not be clamped by Node into an immediate retry");
});

test("defaults to zero retries when request constraints are omitted", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "default-retry-count",
    async generate() {
      calls++;
      throw new GatewayError("PROVIDER_UNAVAILABLE", "transient", true);
    }
  };
  const gateway = createGateway({ provider, maxRetries: 2, retryDelayMs: 0 });
  await assert.rejects(gateway.invoke(request({ constraints: undefined })));
  assert.equal(calls, 1);
});

test("does not retry non-retryable provider errors", async () => {
  let calls = 0;
  const failing: ProviderAdapter = {
    providerId: "failing-mock",
    async generate() {
      calls++;
      throw new GatewayError("PROVIDER_UNAVAILABLE", "permanent", false);
    }
  };
  const gateway = createGateway({ provider: failing, maxRetries: 2, retryDelayMs: 1 });
  await assert.rejects(gateway.invoke(request({ constraints: { maxRetries: 2 } })));
  assert.equal(calls, 1);
});

test("enforces the concurrency ceiling", async () => {
  let active = 0;
  let peak = 0;
  const provider: ProviderAdapter = {
    providerId: "concurrency-test",
    async generate() {
      active++;
      peak = Math.max(peak, active);
      await wait(20);
      active--;
      return { text: "ok" };
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 2 });
  await Promise.all([1, 2, 3, 4, 5].map(i => gateway.invoke(request({ requestId: "parallel-" + i }))));
  assert.equal(peak, 2);
});

test("cancels a queued request without consuming a concurrency slot", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "queue-test",
    async generate() {
      calls++;
      await wait(35);
      return { text: "ok" };
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 1 });
  const first = gateway.invoke(request({ requestId: "first" }));
  const controller = new AbortController();
  const queued = gateway.invoke(request({ requestId: "queued" }), controller.signal);
  controller.abort();
  await assert.rejects(queued, (error: unknown) =>
    error instanceof GatewayError && error.code === "CANCELLED"
  );
  await first;
  assert.equal(calls, 1);
});

test("cancels multiple queued requests under concurrent load without blocking a survivor", async () => {
  let active = 0;
  let calls = 0;
  let markBothStarted!: () => void;
  let releaseActive!: () => void;
  const bothStarted = new Promise<void>(resolve => { markBothStarted = resolve; });
  const activeGate = new Promise<void>(resolve => { releaseActive = resolve; });
  const provider: ProviderAdapter = {
    providerId: "cancellation-load",
    async generate() {
      calls++;
      active++;
      if (active === 2) markBothStarted();
      try {
        await activeGate;
        return { text: "ok" };
      } finally {
        active--;
      }
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 2 });
  const first = gateway.invoke(request({ requestId: "load-first" }));
  const second = gateway.invoke(request({ requestId: "load-second" }));
  await bothStarted;

  const controllers = [new AbortController(), new AbortController(), new AbortController()];
  const cancelled = controllers.map((controller, index) =>
    gateway.invoke(request({ requestId: `load-cancel-${index}` }), controller.signal)
  );
  const survivor = gateway.invoke(request({ requestId: "load-survivor" }));
  await wait(5);
  for (const controller of controllers) controller.abort();

  const results = await Promise.allSettled(cancelled);
  assert.ok(results.every(result =>
    result.status === "rejected" &&
    result.reason instanceof GatewayError &&
    result.reason.code === "CANCELLED"
  ));
  assert.equal(calls, 2, "cancelled queued requests must never reach the provider");

  releaseActive();
  await Promise.all([first, second, survivor]);
  assert.equal(calls, 3, "the surviving queued request must proceed after active work settles");
  assert.equal(active, 0);
});

test("rejects non-finite and invalid request constraint values", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "invalid-constraints",
    async generate() { calls++; return { text: "unexpected" }; }
  };
  const gateway = createGateway({ provider });
  const malformed = [
    { timeoutMs: Number.NaN, maxRetries: 0 },
    { timeoutMs: 500, maxRetries: Number.POSITIVE_INFINITY },
    { timeoutMs: 0, maxRetries: 0 },
    { timeoutMs: 500, maxRetries: -1 },
    null,
    []
  ];
  for (const constraints of malformed) {
    await assert.rejects(
      gateway.invoke(request({ constraints: constraints as unknown as GatewayRequest["constraints"] })),
      (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
    );
  }
  assert.equal(calls, 0);
});

test("rejects invalid gateway retry and timeout configuration", async () => {
  const provider = new MockProvider();
  const invalidOptions = [
    { maxRetries: Number.NaN },
    { maxRetries: -1 },
    { maxTimeoutMs: Number.POSITIVE_INFINITY },
    { maxTimeoutMs: 2_147_483_648 },
    { maxTimeoutMs: 0 },
    { retryDelayMs: Number.NaN },
    { retryDelayMs: -1 }
  ];
  for (const options of invalidOptions) {
    assert.throws(
      () => createGateway({ provider, ...options }),
      (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
    );
  }
});

test("rejects malformed request contracts before provider invocation", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "validation-test",
    async generate() { calls++; return { text: "unexpected" }; }
  };
  const gateway = createGateway({ provider });
  await assert.rejects(
    gateway.invoke(request({ input: { prompt: 42 as unknown as string } })),
    (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
  );
  assert.equal(calls, 0);
});

test("rejects a grant whose subject does not match the caller", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const req = request({ grant: {
    subject: "another-service", capabilities: ["model.invoke"],
    allowedModels: ["mock-small"], expiresAt: Date.now() + 60_000
  }});
  await assert.rejects(gateway.invoke(req), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("keeps concurrent request inputs isolated", async () => {
  const seen: string[] = [];
  const provider: ProviderAdapter = {
    providerId: "isolation-test",
    async generate(input) {
      await wait(input.prompt === "slow-tenant" ? 15 : 1);
      seen.push(input.prompt);
      return { text: input.prompt };
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 2 });
  const [a, b] = await Promise.all([
    gateway.invoke(request({ requestId: "tenant-a", input: { prompt: "slow-tenant" } })),
    gateway.invoke(request({ requestId: "tenant-b", input: { prompt: "fast-tenant" } }))
  ]);
  assert.equal(a.output, "slow-tenant");
  assert.equal(b.output, "fast-tenant");
  assert.deepEqual(seen.sort(), ["fast-tenant", "slow-tenant"]);
});

test("does not retry a timed-out provider attempt", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "timeout-no-retry",
    async generate(_input, signal) {
      calls++;
      await new Promise<void>((resolve, reject) => {
        const timer = setTimeout(resolve, 100);
        signal.addEventListener("abort", () => {
          clearTimeout(timer);
          reject(signal.reason);
        }, { once: true });
      });
      throw new GatewayError("PROVIDER_UNAVAILABLE", "late transient", true);
    }
  };
  const gateway = createGateway({ provider, maxRetries: 3 });
  await assert.rejects(
    gateway.invoke(request({ constraints: { timeoutMs: 8, maxRetries: 3 } })),
    (error: unknown) => error instanceof GatewayError && error.code === "TIMEOUT"
  );
  assert.equal(calls, 1);
});

test("rejects a grant with a non-finite expiry", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const req = request({ grant: {
    subject: "a-chat-api", capabilities: ["model.invoke"], allowedModels: ["mock-small"],
    expiresAt: Number.NaN
  }});
  await assert.rejects(gateway.invoke(req), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("emits redacted metadata telemetry on successful invocation", async () => {
  const events: Array<Record<string, unknown>> = [];
  const gateway = createGateway({
    provider: new MockProvider(0, "safe-output"),
    telemetry: { record: event => events.push(event as unknown as Record<string, unknown>) }
  });
  await gateway.invoke(request({ input: { prompt: "private prompt marker" } }));
  assert.equal(events.length, 1);
  assert.equal(events[0].outcome, "success");
  assert.equal(events[0].inputCharacters, 21);
  assert.equal(events[0].outputCharacters, "safe-output:21".length);
  assert.equal("prompt" in events[0], false);
  assert.equal("grant" in events[0], false);
  assert.equal(JSON.stringify(events[0]).includes("private prompt marker"), false);
});

test("telemetry sink failure does not fail a successful invocation", async () => {
  const gateway = createGateway({
    provider: new MockProvider(0, "ok"),
    telemetry: { record: () => { throw new Error("telemetry backend down"); } }
  });
  const response = await gateway.invoke(request());
  assert.equal(response.output, "ok:5");
});

test("records normalized failure telemetry without raw provider error text", async () => {
  const events: Array<Record<string, unknown>> = [];
  const provider: ProviderAdapter = {
    providerId: "failure-telemetry",
    async generate() { throw new GatewayError("PROVIDER_UNAVAILABLE", "secret-bearing provider detail"); }
  };
  const gateway = createGateway({
    provider,
    telemetry: { record: event => events.push(event as unknown as Record<string, unknown>) }
  });
  await assert.rejects(gateway.invoke(request()));
  assert.equal(events.length, 1);
  assert.equal(events[0].outcome, "failure");
  assert.equal(events[0].errorCode, "PROVIDER_UNAVAILABLE");
  assert.equal(JSON.stringify(events[0]).includes("secret-bearing"), false);
});


test("fails closed for malformed grant collections and expiry types", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const valid = request().grant;
  const malformedGrants = [
    { ...valid, capabilities: "model.invoke" },
    { ...valid, allowedModels: "mock-small" },
    { ...valid, capabilities: [null] },
    { ...valid, allowedModels: [42] },
    { ...valid, subject: 42 },
    { ...valid, expiresAt: "later" },
    { ...valid, expiresAt: Number.POSITIVE_INFINITY },
    { ...valid, expiresAt: Number.NEGATIVE_INFINITY },
    { ...valid, expiresAt: 1.5 },
    { ...valid, expiresAt: Number.MAX_SAFE_INTEGER + 1 },
    { ...valid, expiresAt: -1 }
  ];
  for (const grant of malformedGrants) {
    await assert.rejects(
      gateway.invoke(request({ grant: grant as unknown as GatewayRequest["grant"] })),
      (error: unknown) => error instanceof GatewayError && error.code === "POLICY_DENIED"
    );
  }
});

test("fails closed for malformed caller identity fields", async () => {
  const gateway = createGateway({ provider: new MockProvider() });
  const malformedCallers = [
    { serviceId: 42, productId: "a-chat" },
    { serviceId: "a-chat-api", productId: null },
    { serviceId: "", productId: "a-chat" }
  ];
  for (const caller of malformedCallers) {
    await assert.rejects(
      gateway.invoke(request({ caller: caller as unknown as GatewayRequest["caller"] })),
      (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
    );
  }
});

test("cancels multiple queued requests safely under concurrent load", async () => {
  let active = 0;
  let calls = 0;
  let signalStarted!: () => void;
  let releaseActive!: () => void;
  const bothStarted = new Promise<void>(resolve => { signalStarted = resolve; });
  const release = new Promise<void>(resolve => { releaseActive = resolve; });
  const provider: ProviderAdapter = {
    providerId: "cancellation-load-test",
    async generate() {
      calls++;
      active++;
      if (active === 2) signalStarted();
      await release;
      active--;
      return { text: "ok" };
    }
  };
  const gateway = createGateway({ provider, maxConcurrency: 2 });
  const first = gateway.invoke(request({ requestId: "load-first" }));
  const second = gateway.invoke(request({ requestId: "load-second" }));
  await bothStarted;

  const cancelledControllers = [new AbortController(), new AbortController(), new AbortController()];
  const cancelled = cancelledControllers.map((controller, index) =>
    gateway.invoke(request({ requestId: "load-cancel-" + index }), controller.signal)
  );
  const survivor = gateway.invoke(request({ requestId: "load-survivor" }));
  for (const controller of cancelledControllers) controller.abort();

  const cancelledResults = Promise.all(cancelled.map(pending =>
    assert.rejects(pending, (error: unknown) =>
      error instanceof GatewayError && error.code === "CANCELLED"
    )
  ));
  releaseActive();
  await Promise.all([first, second, survivor, cancelledResults]);
  assert.equal(calls, 3);
  assert.equal(active, 0);
});


test("rejects unknown fields at every request contract boundary", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "strict-shape-validation",
    async generate() { calls++; return { text: "unexpected" }; }
  };
  const gateway = createGateway({ provider });
  const malformed: unknown[] = [
    { ...request(), unexpected: true },
    { ...request(), caller: { ...request().caller, tenant: "extra" } },
    { ...request(), grant: { ...request().grant, issuer: "extra" } },
    { ...request(), input: { ...request().input, context: "extra" } },
    { ...request(), constraints: { timeoutMs: 100, maxRetries: 0, priority: 1 } }
  ];
  for (const candidate of malformed) {
    await assert.rejects(
      gateway.invoke(candidate as GatewayRequest),
      (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
    );
  }
  assert.equal(calls, 0);
});
