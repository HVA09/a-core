import test from "node:test";
import assert from "node:assert/strict";
import {
  GatewayRequest,
  ProviderAdapter,
  ProviderRequest
} from "../src/contracts";
import { ModelGateway } from "../src/gateway";
import { StaticModelCatalog } from "../src/model-catalog";

function request(overrides: Partial<GatewayRequest> = {}): GatewayRequest {
  return {
    version: "2026-12-01",
    requestId: "provider-contract-1",
    caller: { serviceId: "a-chat-api", productId: "a-chat" },
    capability: "model.invoke",
    grant: {
      subject: "a-chat-api",
      capabilities: ["model.invoke"],
      allowedModels: ["contract-model"],
      expiresAt: Date.now() + 60_000
    },
    model: "contract-model",
    input: { prompt: "portable prompt" },
    constraints: { timeoutMs: 500, maxRetries: 0 },
    ...overrides
  };
}

class FixedResponseProvider implements ProviderAdapter {
  readonly providerId = "fixed-response";

  async generate(_request: ProviderRequest, signal: AbortSignal): Promise<{ text: string }> {
    if (signal.aborted) throw signal.reason;
    return { text: "fixed-response" };
  }
}

class EchoProvider implements ProviderAdapter {
  readonly providerId = "echo";

  async generate(input: ProviderRequest, signal: AbortSignal): Promise<{ text: string }> {
    if (signal.aborted) throw signal.reason;
    return { text: input.prompt };
  }
}

function gatewayFor(provider: ProviderAdapter): ModelGateway {
  return new ModelGateway({
    provider,
    catalog: new StaticModelCatalog([{
      modelId: "contract-model",
      providerId: provider.providerId,
      enabled: true
    }])
  });
}

/**
 * Shared adapter contract: every implementation must expose a stable ID,
 * accept the normalized request and cancellation signal, and return text.
 */
function verifyProviderContract(name: string, create: () => ProviderAdapter, expected: string): void {
  test(`ProviderAdapter contract: ${name}`, async () => {
    const provider = create();
    assert.equal(typeof provider.providerId, "string");
    assert.ok(provider.providerId.length > 0);

    const gateway = gatewayFor(provider);
    const response = await gateway.invoke(request());

    assert.equal(response.version, "2026-12-01");
    assert.equal(response.requestId, "provider-contract-1");
    assert.equal(response.model, "contract-model");
    assert.equal(response.output, expected);
    assert.equal(response.usage.inputCharacters, "portable prompt".length);
    assert.equal(response.usage.outputCharacters, expected.length);
  });
}

verifyProviderContract("fixed response implementation", () => new FixedResponseProvider(), "fixed-response");
verifyProviderContract("echo implementation", () => new EchoProvider(), "portable prompt");

test("gateway provider substitution does not change the public response contract", async () => {
  const providers: ProviderAdapter[] = [new FixedResponseProvider(), new EchoProvider()];
  const responses = await Promise.all(
    providers.map(provider => gatewayFor(provider).invoke(request()))
  );

  for (const response of responses) {
    assert.deepEqual(Object.keys(response).sort(), ["model", "output", "requestId", "usage", "version"]);
    assert.deepEqual(Object.keys(response.usage).sort(), ["inputCharacters", "outputCharacters"]);
  }
});
