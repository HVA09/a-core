import test from "node:test";
import assert from "node:assert/strict";
import { GatewayRequest, ProviderAdapter } from "../src/contracts";
import { ModelGateway } from "../src/gateway";
import { StaticModelCatalog } from "../src/model-catalog";

test("usage and telemetry count Unicode code points, not UTF-16 code units", async () => {
  const prompt = "A😀B";
  const output = "😀ok";
  const provider: ProviderAdapter = {
    providerId: "unicode-provider",
    async generate() {
      return { text: output };
    }
  };
  const events: Array<{ inputCharacters: number; outputCharacters: number }> = [];
  const gateway = new ModelGateway({
    provider,
    catalog: new StaticModelCatalog([{
      modelId: "unicode-model",
      providerId: provider.providerId,
      enabled: true
    }]),
    telemetry: {
      record(event) {
        events.push({
          inputCharacters: event.inputCharacters,
          outputCharacters: event.outputCharacters
        });
      }
    }
  });
  const request: GatewayRequest = {
    version: "2026-12-01",
    requestId: "unicode-count-1",
    caller: { serviceId: "a-core-test", productId: "a-core" },
    capability: "model.invoke",
    grant: {
      subject: "a-core-test",
      capabilities: ["model.invoke"],
      allowedModels: ["unicode-model"],
      expiresAt: Date.now() + 60_000
    },
    model: "unicode-model",
    input: { prompt },
    constraints: { timeoutMs: 500, maxRetries: 0 }
  };

  const response = await gateway.invoke(request);
  assert.equal(response.usage.inputCharacters, 3);
  assert.equal(response.usage.outputCharacters, 3);
  assert.deepEqual(events, [{ inputCharacters: 3, outputCharacters: 3 }]);
});
