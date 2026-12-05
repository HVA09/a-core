import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { GatewayError, GatewayRequest } from "../src/contracts";
import { requestFromWire } from "../src/wire";
import { ModelGateway } from "../src/gateway";
import { MockProvider } from "../src/mock-provider";
import { StaticModelCatalog } from "../src/model-catalog";

type FixtureCase = {
  id: string;
  mutate: "version" | "remove" | "add" | "nested-add" | "nested-set" | "nested-remove";
  field?: string;
  path?: string[];
  value?: unknown;
  expected_error: string;
};

type FixtureSet = {
  valid_request: GatewayRequest;
  valid_response: unknown;
  invalid_requests: FixtureCase[];
};

const fixtures = JSON.parse(
  readFileSync(resolve(__dirname, "../../../contracts/fixtures/gateway-wire-v1.json"), "utf8")
) as FixtureSet;

function mutateRequest(source: GatewayRequest, item: FixtureCase): unknown {
  const value = JSON.parse(JSON.stringify(source)) as Record<string, unknown>;
  if (item.mutate === "version") value.version = item.value;
  if (item.mutate === "remove") delete value[item.field!];
  if (item.mutate === "add") value[item.field!] = item.value;
  if (item.mutate === "nested-add" || item.mutate === "nested-set" || item.mutate === "nested-remove") {
    let target = value;
    for (const key of item.path!.slice(0, -1)) {
      target = target[key] as Record<string, unknown>;
    }
    const key = item.path!.at(-1)!;
    if (item.mutate === "nested-remove") delete target[key];
    else target[key] = item.value;
  }
  return value;
}

function makeGateway(): ModelGateway {
  const provider = new MockProvider(0, "mock");
  return new ModelGateway({
    provider,
    catalog: new StaticModelCatalog([{ modelId: "mock-small", providerId: provider.providerId, enabled: true }])
  });
}

test("shared valid request fixture produces the shared response fixture", async () => {
  const response = await makeGateway().invoke(fixtures.valid_request);
  assert.deepEqual(response, fixtures.valid_response);
});

for (const item of fixtures.invalid_requests) {
  test(`shared invalid request fixture is rejected by the wire decoder: ${item.id}`, () => {
    const candidate = mutateRequest(fixtures.valid_request, item);
    assert.throws(() => requestFromWire(candidate), (error: unknown) =>
      error instanceof GatewayError && error.code === item.expected_error
    );
  });
}
