export const CONTRACT_VERSION = "2026-12-01" as const;

export interface InvocationGrant {
  subject: string;
  capabilities: string[];
  allowedModels: string[];
  expiresAt: number;
}

export interface GatewayRequest {
  version: typeof CONTRACT_VERSION;
  requestId: string;
  caller: { serviceId: string; productId: string };
  capability: string;
  grant: InvocationGrant;
  model: string;
  input: { prompt: string };
  constraints?: { timeoutMs?: number; maxRetries?: number };
}

export interface GatewayResponse {
  version: GatewayRequest["version"];
  requestId: string;
  model: string;
  output: string;
  usage: { inputCharacters: number; outputCharacters: number };
}

export interface ProviderRequest {
  model: string;
  prompt: string;
}

export interface ProviderAdapter {
  readonly providerId: string;
  generate(request: ProviderRequest, signal: AbortSignal): Promise<{ text: string }>;
}

export type GatewayErrorCode =
  | "INVALID_REQUEST"
  | "POLICY_DENIED"
  | "TIMEOUT"
  | "CANCELLED"
  | "PROVIDER_UNAVAILABLE"
  | "CONCURRENCY_LIMIT";

export class GatewayError extends Error {
  constructor(
    public readonly code: GatewayErrorCode,
    message: string,
    public readonly retryable = false
  ) {
    super(message);
    this.name = "GatewayError";
  }
}
