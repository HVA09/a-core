import {
  CONTRACT_VERSION,
  GatewayError,
  GatewayRequest,
  GatewayResponse
} from "./contracts";

type JsonObject = Record<string, unknown>;

function isRecord(value: unknown): value is JsonObject {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function exactObject(
  value: unknown,
  required: readonly string[],
  optional: readonly string[] = []
): JsonObject {
  if (!isRecord(value)) {
    throw new GatewayError("INVALID_REQUEST", "Wire value must be a JSON object");
  }
  const allowed = new Set([...required, ...optional]);
  if (
    !required.every(key => Object.prototype.hasOwnProperty.call(value, key)) ||
    Object.keys(value).some(key => !allowed.has(key))
  ) {
    throw new GatewayError("INVALID_REQUEST", "Wire object has missing or unknown fields");
  }
  return value;
}

function stringValue(value: unknown, field: string): string {
  if (typeof value !== "string") {
    throw new GatewayError("INVALID_REQUEST", `${field} must be a string`);
  }
  return value;
}

function nonEmptyString(value: unknown, field: string): string {
  const result = stringValue(value, field);
  if (result.length === 0) {
    throw new GatewayError("INVALID_REQUEST", `${field} must not be empty`);
  }
  return result;
}

function safeInteger(value: unknown, field: string, minimum: number): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < minimum) {
    throw new GatewayError("INVALID_REQUEST", `${field} must be a safe integer >= ${minimum}`);
  }
  return value;
}

function stringArray(value: unknown, field: string): string[] {
  if (!Array.isArray(value) || !value.every(item => typeof item === "string")) {
    throw new GatewayError("INVALID_REQUEST", `${field} must be an array of strings`);
  }
  return [...value];
}

export function requestFromWire(value: unknown): GatewayRequest {
  const data = exactObject(
    value,
    ["version", "requestId", "caller", "capability", "grant", "model", "input"],
    ["constraints"]
  );
  if (data.version !== CONTRACT_VERSION) {
    throw new GatewayError("INVALID_REQUEST", "Unsupported request contract version");
  }

  const caller = exactObject(data.caller, ["serviceId", "productId"]);
  const grant = exactObject(data.grant, ["subject", "capabilities", "allowedModels", "expiresAt"]);
  const input = exactObject(data.input, ["prompt"]);

  if (
    typeof grant.expiresAt !== "number" ||
    !Number.isFinite(grant.expiresAt)
  ) {
    throw new GatewayError("INVALID_REQUEST", "grant.expiresAt must be a finite number");
  }

  let constraints: GatewayRequest["constraints"];
  if (data.constraints !== undefined) {
    const raw = exactObject(data.constraints, [], ["timeoutMs", "maxRetries"]);
    constraints = {
      timeoutMs: raw.timeoutMs === undefined
        ? 1_000
        : safeInteger(raw.timeoutMs, "constraints.timeoutMs", 1),
      maxRetries: raw.maxRetries === undefined
        ? 0
        : safeInteger(raw.maxRetries, "constraints.maxRetries", 0)
    };
  }

  const request: GatewayRequest = {
    version: CONTRACT_VERSION,
    requestId: nonEmptyString(data.requestId, "requestId"),
    caller: {
      serviceId: stringValue(caller.serviceId, "caller.serviceId"),
      productId: stringValue(caller.productId, "caller.productId")
    },
    capability: stringValue(data.capability, "capability"),
    grant: {
      subject: stringValue(grant.subject, "grant.subject"),
      capabilities: stringArray(grant.capabilities, "grant.capabilities"),
      allowedModels: stringArray(grant.allowedModels, "grant.allowedModels"),
      expiresAt: grant.expiresAt
    },
    model: stringValue(data.model, "model"),
    input: { prompt: stringValue(input.prompt, "input.prompt") }
  };
  if (constraints !== undefined) request.constraints = constraints;
  return request;
}

export function responseFromWire(value: unknown): GatewayResponse {
  const data = exactObject(value, ["version", "requestId", "model", "output", "usage"]);
  if (data.version !== CONTRACT_VERSION) {
    throw new GatewayError("INVALID_REQUEST", "Unsupported response contract version");
  }
  const usage = exactObject(data.usage, ["inputCharacters", "outputCharacters"]);
  return {
    version: CONTRACT_VERSION,
    requestId: nonEmptyString(data.requestId, "requestId"),
    model: stringValue(data.model, "model"),
    output: stringValue(data.output, "output"),
    usage: {
      inputCharacters: safeInteger(usage.inputCharacters, "usage.inputCharacters", 0),
      outputCharacters: safeInteger(usage.outputCharacters, "usage.outputCharacters", 0)
    }
  };
}

export function requestToWire(request: GatewayRequest): JsonObject {
  const validated = requestFromWire(request);
  return JSON.parse(JSON.stringify(validated)) as JsonObject;
}

export function responseToWire(response: GatewayResponse): JsonObject {
  const validated = responseFromWire(response);
  return JSON.parse(JSON.stringify(validated)) as JsonObject;
}

export function requestFromJson(json: string): GatewayRequest {
  let decoded: unknown;
  try {
    decoded = JSON.parse(json) as unknown;
  } catch {
    throw new GatewayError("INVALID_REQUEST", "Request JSON is malformed");
  }
  return requestFromWire(decoded);
}

export function responseFromJson(json: string): GatewayResponse {
  let decoded: unknown;
  try {
    decoded = JSON.parse(json) as unknown;
  } catch {
    throw new GatewayError("INVALID_REQUEST", "Response JSON is malformed");
  }
  return responseFromWire(decoded);
}

export function requestToJson(request: GatewayRequest): string {
  try {
    return JSON.stringify(requestToWire(request));
  } catch (error) {
    if (error instanceof GatewayError) throw error;
    throw new GatewayError("INVALID_REQUEST", "Request cannot be represented as valid JSON");
  }
}

export function responseToJson(response: GatewayResponse): string {
  try {
    return JSON.stringify(responseToWire(response));
  } catch (error) {
    if (error instanceof GatewayError) throw error;
    throw new GatewayError("INVALID_REQUEST", "Response cannot be represented as valid JSON");
  }
}
