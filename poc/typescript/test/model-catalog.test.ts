import test from "node:test";
import assert from "node:assert/strict";
import { GatewayError, GatewayRequest, ProviderAdapter } from "../src/contracts";
import { ModelGateway } from "../src/gateway";
import { StaticModelCatalog } from "../src/model-catalog";
import { MockProvider } from "../src/mock-provider";

function request(model = "mock-small"): GatewayRequest {
  return {
    version: "2026-12-01",
    requestId: "catalog-test-1",
    caller: { serviceId: "a-chat-api", productId: "a-chat" },
    capability: "model.invoke",
    grant: {
      subject: "a-chat-api",
      capabilities: ["model.invoke"],
      allowedModels: [model],
      expiresAt: Date.now() + 60_000
    },
    model,
    input: { prompt: "hello" },
    constraints: { timeoutMs: 500, maxRetries: 0 }
  };
}

test("routes an enabled catalog model to its declared provider", async () => {
  const gateway = new ModelGateway({
    provider: new MockProvider(0, "catalog"),
    catalog: new StaticModelCatalog([
      { modelId: "mock-small", providerId: "mock", enabled: true }
    ])
  });
  const response = await gateway.invoke(request());
  assert.equal(response.output, "catalog:5");
});

test("rejects an unknown model when a catalog is configured", async () => {
  let calls = 0;
  const provider: ProviderAdapter = {
    providerId: "mock",
    async generate() { calls++; return { text: "unexpected" }; }
  };
  const gateway = new ModelGateway({
    provider,
    catalog: new StaticModelCatalog([])
  });
  await assert.rejects(gateway.invoke(request()), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
  assert.equal(calls, 0);
});

test("rejects a catalog model that is disabled", async () => {
  const gateway = new ModelGateway({
    provider: new MockProvider(),
    catalog: new StaticModelCatalog([
      { modelId: "mock-small", providerId: "mock", enabled: false }
    ])
  });
  await assert.rejects(gateway.invoke(request()), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("rejects a model mapped to a different provider adapter", async () => {
  const gateway = new ModelGateway({
    provider: new MockProvider(),
    catalog: new StaticModelCatalog([
      { modelId: "mock-small", providerId: "other-provider", enabled: true }
    ])
  });
  await assert.rejects(gateway.invoke(request()), (error: unknown) =>
    error instanceof GatewayError && error.code === "POLICY_DENIED"
  );
});

test("rejects duplicate model IDs while constructing the catalog", () => {
  assert.throws(
    () => new StaticModelCatalog([
      { modelId: "duplicate", providerId: "mock", enabled: true },
      { modelId: "duplicate", providerId: "mock", enabled: false }
    ]),
    (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
  );
});

test("rejects malformed catalog entries", () => {
  assert.throws(
    () => new StaticModelCatalog([
      { modelId: " ", providerId: "mock", enabled: true }
    ]),
    (error: unknown) => error instanceof GatewayError && error.code === "INVALID_REQUEST"
  );
});
