import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { GatewayError, GatewayRequest, GatewayResponse } from "../src/contracts";
import {
  requestFromJson,
  requestFromWire,
  requestToJson,
  responseFromJson,
  responseFromWire,
  responseToJson
} from "../src/wire";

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
  valid_response: GatewayResponse;
  invalid_requests: FixtureCase[];
  invalid_responses: FixtureCase[];
};

const fixtures = JSON.parse(
  readFileSync(resolve(__dirname, "../../../contracts/fixtures/gateway-wire-v1.json"), "utf8")
) as FixtureSet;

function mutate(source: object, item: FixtureCase): unknown {
  const value = JSON.parse(JSON.stringify(source)) as Record<string, unknown>;
  if (item.mutate === "version") value.version = item.value;
  if (item.mutate === "remove") delete value[item.field!];
  if (item.mutate === "add") value[item.field!] = item.value;
  if (item.mutate === "nested-add" || item.mutate === "nested-set" || item.mutate === "nested-remove") {
    let target = value;
    for (const key of item.path!.slice(0, -1)) {
      target = target[key] as Record<string, unknown>;
    }
    const leaf = item.path!.at(-1)!;
    if (item.mutate === "nested-remove") delete target[leaf];
    else target[leaf] = item.value;
  }
  return value;
}

function assertInvalidRequest(value: unknown): void {
  assert.throws(() => requestFromWire(value), (error: unknown) =>
    error instanceof GatewayError && error.code === "INVALID_REQUEST"
  );
}

function assertInvalidResponse(value: unknown): void {
  assert.throws(() => responseFromWire(value), (error: unknown) =>
    error instanceof GatewayError && error.code === "INVALID_REQUEST"
  );
}

test("shared valid request fixture decodes and round-trips through JSON", () => {
  const decoded = requestFromWire(fixtures.valid_request);
  assert.deepEqual(JSON.parse(requestToJson(decoded)), fixtures.valid_request);
  assert.deepEqual(requestFromJson(requestToJson(decoded)), decoded);
});

test("shared valid response fixture decodes and round-trips through JSON", () => {
  const decoded = responseFromWire(fixtures.valid_response);
  assert.deepEqual(JSON.parse(responseToJson(decoded)), fixtures.valid_response);
  assert.deepEqual(responseFromJson(responseToJson(decoded)), decoded);
});

for (const item of fixtures.invalid_requests) {
  test(`shared invalid request fixture is rejected: ${item.id}`, () => {
    assertInvalidRequest(mutate(fixtures.valid_request, item));
  });
}

for (const item of fixtures.invalid_responses) {
  test(`shared invalid response fixture is rejected: ${item.id}`, () => {
    assertInvalidResponse(mutate(fixtures.valid_response, item));
  });
}

test("request decoder rejects malformed JSON and non-object roots", () => {
  for (const value of ["{", "null", "[]", "true"]) {
    assert.throws(() => requestFromJson(value), GatewayError);
  }
});

test("response decoder rejects malformed JSON and non-object roots", () => {
  for (const value of ["{", "null", "[]", "false"]) {
    assert.throws(() => responseFromJson(value), GatewayError);
  }
});

test("request and response JSON decoders reject non-standard numeric constants", () => {
  for (const constant of ["NaN", "Infinity", "-Infinity"]) {
    const requestJson = JSON.stringify(fixtures.valid_request)
      .replace('"expiresAt":4102444800000', `"expiresAt":${constant}`);
    const responseJson = JSON.stringify(fixtures.valid_response)
      .replace('"outputCharacters":7', `"outputCharacters":${constant}`);
    assert.throws(() => requestFromJson(requestJson), GatewayError);
    assert.throws(() => responseFromJson(responseJson), GatewayError);
  }
});

test("request decoder rejects boolean, fractional, unsafe, and non-finite numeric values", () => {
  for (const value of [true, 1.5, Number.MAX_SAFE_INTEGER + 1, Number.NaN, Number.POSITIVE_INFINITY]) {
    const candidate = structuredClone(fixtures.valid_request) as unknown as Record<string, unknown>;
    const constraints = candidate.constraints as Record<string, unknown>;
    constraints.timeoutMs = value;
    assertInvalidRequest(candidate);
  }
  const expiry = structuredClone(fixtures.valid_request) as unknown as Record<string, unknown>;
  const grant = expiry.grant as Record<string, unknown>;
  grant.expiresAt = Number.POSITIVE_INFINITY;
  assertInvalidRequest(expiry);
});

test("response decoder rejects boolean, fractional, and unsafe usage counts", () => {
  for (const value of [true, 1.5, Number.MAX_SAFE_INTEGER + 1]) {
    const candidate = structuredClone(fixtures.valid_response) as unknown as Record<string, unknown>;
    const usage = candidate.usage as Record<string, unknown>;
    usage.inputCharacters = value;
    assertInvalidResponse(candidate);
  }
});

test("request JSON codec preserves omitted constraints and accepts partial constraints", () => {
  const candidate = structuredClone(fixtures.valid_request);
  delete candidate.constraints;
  const decoded = requestFromJson(JSON.stringify(candidate));
  assert.equal(decoded.constraints, undefined);

  candidate.constraints = { timeoutMs: 250 };
  assert.deepEqual(requestFromJson(JSON.stringify(candidate)).constraints, { timeoutMs: 250, maxRetries: 0 });

  candidate.constraints = {};
  assert.deepEqual(requestFromJson(JSON.stringify(candidate)).constraints, { timeoutMs: 1_000, maxRetries: 0 });
});

test("wire encoders reject values that cannot satisfy the strict contract", () => {
  const invalidRequest = structuredClone(fixtures.valid_request);
  invalidRequest.grant.expiresAt = Number.NaN;
  assert.throws(() => requestToJson(invalidRequest), GatewayError);

  const invalidResponse = structuredClone(fixtures.valid_response);
  invalidResponse.usage.outputCharacters = -1;
  assert.throws(() => responseToJson(invalidResponse), GatewayError);
});
