import { GatewayErrorCode } from "./contracts";

export type GatewayOutcome = "success" | "failure";

export interface GatewayTelemetryEvent {
  readonly event: "gateway.invocation.completed";
  readonly requestId: string;
  readonly callerServiceId: string;
  readonly productId: string;
  readonly model: string;
  readonly providerId: string;
  readonly outcome: GatewayOutcome;
  readonly durationMs: number;
  readonly attempts: number;
  readonly inputCharacters: number;
  readonly outputCharacters: number;
  readonly errorCode?: GatewayErrorCode | "INTERNAL";
}

/**
 * Receives metadata-only events. Implementations must not add prompts,
 * completions, credentials, grants, or raw exception messages.
 */
export interface GatewayTelemetry {
  record(event: GatewayTelemetryEvent): void;
}
