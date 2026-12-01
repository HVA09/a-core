import test from "node:test";
import assert from "node:assert/strict";
import { GatewayError, GatewayRequest, ProviderAdapter } from "../src/contracts";
import { ModelGateway } from "../src/gateway";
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

test("normalizes a successful mock invocation", async () => {
  const gateway = new ModelGateway({ provider: new MockProvider(0, "ok") });
  const response = await gateway.invoke(request());
  assert.equal(response.requestId, "req-test-1");
  assert.equal(response.output, "ok:5");
  assert.equal(response.usage.inputCharacters, 5);
});

test("fails closed when capability is not granted", async () => {
  const gateway = new ModelGateway({ provider: new MockProvider() });
  const req = request({ grant: {
    subject: "a-chat-api",
    capabilities: [],
    allowedModels: ["mock-small"],
    expiresAt: Date.now() + 60_000
  }});
  await assert.rejects(gateway.invoke(req), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("fails closed when model is outside the grant allowlist", async () => {
  const gateway = new ModelGateway({ provider: new MockProvider() });
  await assert.rejects(gateway.invoke(request({ model: "unapproved-model" })), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("rejects an expired grant", async () => {
  const gateway = new ModelGateway({ provider: new MockProvider() });
  const req = request({ grant: {
    subject: "a-chat-api",
    capabilities: ["model.invoke"],
    allowedModels: ["mock-small"],
    expiresAt: Date.now() - 1
  }});
  await assert.rejects(gateway.invoke(req), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("propagates gateway deadline and aborts provider work", async () => {
  const gateway = new ModelGateway({ provider: new MockProvider(100) });
  await assert.rejects(
    gateway.invoke(request({ constraints: { timeoutMs: 10, maxRetries: 0 } })),
    (error: unknown) => error instanceof GatewayError && error.code === "TIMEOUT"
  );
});

test("propagates caller cancellation", async () => {
  const gateway = new ModelGateway({ provider: new MockProvider(100) });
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
  const gateway = new ModelGateway({ provider: flaky, maxRetries: 1, retryDelayMs: 1 });
  const response = await gateway.invoke(request({ constraints: { maxRetries: 1 } }));
  assert.equal(response.output, "recovered");
  assert.equal(calls, 2);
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
  const gateway = new ModelGateway({ provider: failing, maxRetries: 2, retryDelayMs: 1 });
  await assert.rejects(gateway.invoke(request({ constraints: { maxRetries: 2 } })));
  assert.equal(calls, 1);
});
