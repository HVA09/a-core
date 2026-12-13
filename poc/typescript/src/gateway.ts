import {
  CONTRACT_VERSION,
  GatewayError,
  GatewayRequest,
  GatewayResponse,
  ProviderAdapter,
  GatewayErrorCode
} from "./contracts";
import { authorize } from "./policy";
import { GatewayTelemetry } from "./telemetry";
import { ModelCatalog } from "./model-catalog";

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

function hasExactKeys(
  value: Record<string, unknown>,
  required: readonly string[],
  optional: readonly string[] = []
): boolean {
  const keys = Object.keys(value);
  const allowed = new Set([...required, ...optional]);
  return required.every(key => Object.prototype.hasOwnProperty.call(value, key)) &&
    keys.every(key => allowed.has(key));
}

const MAX_TIMER_DELAY_MS = 2_147_483_647;

interface Waiter {
  signal: AbortSignal;
  resolve: (release: () => void) => void;
  reject: (error: unknown) => void;
  onAbort: () => void;
}

class Semaphore {
  private active = 0;
  private readonly queue: Waiter[] = [];

  constructor(private readonly limit: number) {
    if (!Number.isSafeInteger(limit) || limit < 1) {
      throw new GatewayError("INVALID_REQUEST", "Concurrency limit must be a positive integer");
    }
  }

  acquire(signal: AbortSignal): Promise<() => void> {
    if (signal.aborted) return Promise.reject(signal.reason);
    if (this.active < this.limit && this.queue.length === 0) {
      this.active++;
      return Promise.resolve(this.createRelease());
    }

    return new Promise((resolve, reject) => {
      const waiter: Waiter = {
        signal,
        resolve,
        reject,
        onAbort: () => {
          const index = this.queue.indexOf(waiter);
          if (index !== -1) this.queue.splice(index, 1);
          signal.removeEventListener("abort", waiter.onAbort);
          reject(signal.reason);
          this.drain();
        }
      };
      this.queue.push(waiter);
      signal.addEventListener("abort", waiter.onAbort, { once: true });
      if (signal.aborted) waiter.onAbort();
    });
  }

  private createRelease(): () => void {
    let released = false;
    return () => {
      if (released) return;
      released = true;
      this.active--;
      this.drain();
    };
  }

  private drain(): void {
    while (this.active < this.limit && this.queue.length > 0) {
      const waiter = this.queue.shift()!;
      waiter.signal.removeEventListener("abort", waiter.onAbort);
      if (waiter.signal.aborted) {
        waiter.reject(waiter.signal.reason);
        continue;
      }
      this.active++;
      waiter.resolve(this.createRelease());
    }
  }
}

export interface GatewayOptions {
  provider: ProviderAdapter;
  catalog: ModelCatalog;
  telemetry?: GatewayTelemetry;
  maxConcurrency?: number;
  maxTimeoutMs?: number;
  maxRetries?: number;
  retryDelayMs?: number;
}

export class ModelGateway {
  private readonly semaphore: Semaphore;
  private readonly maxTimeoutMs: number;
  private readonly maxRetries: number;
  private readonly retryDelayMs: number;

  constructor(private readonly options: GatewayOptions) {
    const maxTimeoutMs = options.maxTimeoutMs ?? 10_000;
    const maxRetries = options.maxRetries ?? 1;
    const retryDelayMs = options.retryDelayMs ?? 20;
    if (
      !Number.isSafeInteger(maxTimeoutMs) || maxTimeoutMs < 1 || maxTimeoutMs > MAX_TIMER_DELAY_MS ||
      !Number.isSafeInteger(maxRetries) || maxRetries < 0 ||
      !Number.isSafeInteger(retryDelayMs) || retryDelayMs < 0
    ) {
      throw new GatewayError("INVALID_REQUEST", "Gateway timeout, retry, or delay limits are invalid");
    }
    this.semaphore = new Semaphore(options.maxConcurrency ?? 4);
    this.maxTimeoutMs = maxTimeoutMs;
    this.maxRetries = maxRetries;
    this.retryDelayMs = retryDelayMs;
  }

  async invoke(request: GatewayRequest, callerSignal?: AbortSignal): Promise<GatewayResponse> {
    this.validate(request);
    authorize(request);
    this.validateCatalog(request.model);

    const startedAt = Date.now();
    const timeoutMs = Math.min(
      Math.max(1, request.constraints?.timeoutMs ?? 1_000),
      this.maxTimeoutMs
    );
    const controller = new AbortController();
    const timer = setTimeout(
      () => controller.abort(new GatewayError("TIMEOUT", "Gateway deadline exceeded")),
      timeoutMs
    );
    const signal = callerSignal
      ? AbortSignal.any([controller.signal, callerSignal])
      : controller.signal;

    let release: (() => void) | undefined;
    let providerInFlight = false;
    let invocationFinished = false;
    let attempts = 0;
    let outputCharacters = 0;
    let outcome: "success" | "failure" = "failure";
    let errorCode: GatewayErrorCode | "INTERNAL" | undefined;
    try {
      release = await this.semaphore.acquire(signal);
      // A queued invocation may outlive its grant; re-check authorization at dispatch.
      authorize(request);
      this.validateCatalog(request.model);
      const retries = Math.min(
        Math.max(0, request.constraints?.maxRetries ?? 0),
        this.maxRetries
      );

      for (let attempt = 0; ; attempt++) {
        attempts++;
        try {
          providerInFlight = true;
          const result = await this.generateWithAbort(
            { model: request.model, prompt: request.input.prompt },
            signal,
            () => {
              providerInFlight = false;
              if (invocationFinished) release?.();
            }
          );
          if (!result || typeof result.text !== "string") {
            throw new GatewayError("PROVIDER_UNAVAILABLE", "Provider returned an invalid response");
          }
          outputCharacters = Array.from(result.text).length;
          outcome = "success";
          return {
            version: request.version,
            requestId: request.requestId,
            model: request.model,
            output: result.text,
            usage: {
              inputCharacters: Array.from(request.input.prompt).length,
              outputCharacters
            }
          };
        } catch (error) {
          if (signal.aborted) throw this.abortError(signal, callerSignal);
          const retryable = error instanceof GatewayError && error.retryable;
          if (!retryable || attempt >= retries) {
            throw error instanceof GatewayError
              ? error
              : new GatewayError("PROVIDER_UNAVAILABLE", "Provider request failed");
          }
          const backoffMs = Math.min(
            this.retryDelayMs * (2 ** Math.min(attempt, 31)),
            this.maxTimeoutMs
          );
          await this.delay(backoffMs, signal);
        }
      }
    } catch (error) {
      if (signal.aborted) {
        const normalized = this.abortError(signal, callerSignal);
        errorCode = normalized.code;
        throw normalized;
      }
      errorCode = error instanceof GatewayError ? error.code : "INTERNAL";
      throw error;
    } finally {
      clearTimeout(timer);
      invocationFinished = true;
      // Keep the concurrency slot until a non-cooperative adapter actually settles.
      // This prevents timed-out work from escaping the gateway's concurrency bound.
      if (!providerInFlight) release?.();
      this.recordTelemetry({
        requestId: request.requestId,
        callerServiceId: request.caller.serviceId,
        productId: request.caller.productId,
        model: request.model,
        outcome,
        durationMs: Math.max(0, Date.now() - startedAt),
        attempts,
        inputCharacters: Array.from(request.input.prompt).length,
        outputCharacters,
        errorCode
      });
    }
  }

  private generateWithAbort(
    input: { model: string; prompt: string },
    signal: AbortSignal,
    onProviderSettled: () => void
  ): Promise<{ text: string }> {
    return new Promise((resolve, reject) => {
      let wrapperSettled = false;
      const cleanup = () => signal.removeEventListener("abort", onAbort);
      const onAbort = () => {
        if (wrapperSettled) return;
        wrapperSettled = true;
        cleanup();
        reject(signal.reason ?? new GatewayError("CANCELLED", "Request was cancelled"));
      };

      if (signal.aborted) {
        onProviderSettled();
        onAbort();
        return;
      }
      signal.addEventListener("abort", onAbort, { once: true });
      const providerPromise = Promise.resolve().then(() => {
        if (signal.aborted) throw signal.reason;
        return this.options.provider.generate(input, signal);
      });
      providerPromise.then(
        result => {
          onProviderSettled();
          if (!wrapperSettled) {
            wrapperSettled = true;
            cleanup();
            resolve(result);
          }
        },
        error => {
          onProviderSettled();
          if (!wrapperSettled) {
            wrapperSettled = true;
            cleanup();
            reject(error);
          }
        }
      );
    });
  }

  private validateCatalog(modelId: string): void {
    // Every invocation must resolve through the injected authoritative catalog.
    const entry = this.options.catalog.resolve(modelId);
    if (!entry || !entry.enabled || entry.providerId !== this.options.provider.providerId) {
      throw new GatewayError("POLICY_DENIED", "Model is unavailable for the configured provider");
    }
  }

  private recordTelemetry(event: Omit<import("./telemetry").GatewayTelemetryEvent, "event" | "providerId">): void {
    if (!this.options.telemetry) return;
    try {
      this.options.telemetry.record({
        event: "gateway.invocation.completed",
        providerId: this.options.provider.providerId,
        ...event
      });
    } catch {
      // Telemetry must never change invocation behavior.
    }
  }

  private validate(request: GatewayRequest): void {
    const candidate = request as unknown;
    if (
      !isRecord(candidate) ||
      !hasExactKeys(candidate, [
        "version", "requestId", "caller", "capability", "grant", "model", "input"
      ], ["constraints"]) ||
      candidate.version !== CONTRACT_VERSION ||
      typeof candidate.requestId !== "string" || candidate.requestId.length === 0 ||
      !isRecord(candidate.caller) ||
      !hasExactKeys(candidate.caller, ["serviceId", "productId"]) ||
      !isRecord(candidate.grant) ||
      !hasExactKeys(candidate.grant, [
        "subject", "capabilities", "allowedModels", "expiresAt"
      ]) ||
      !isRecord(candidate.input) ||
      !hasExactKeys(candidate.input, ["prompt"]) ||
      typeof candidate.capability !== "string" || candidate.capability.length === 0 ||
      typeof candidate.model !== "string" || candidate.model.length === 0 ||
      typeof candidate.input.prompt !== "string" ||
      (candidate.constraints !== undefined && (
        !isRecord(candidate.constraints) ||
        !hasExactKeys(candidate.constraints, [], ["timeoutMs", "maxRetries"]) ||
        (candidate.constraints.timeoutMs !== undefined &&
          (!Number.isSafeInteger(candidate.constraints.timeoutMs) || (candidate.constraints.timeoutMs as number) < 1)) ||
        (candidate.constraints.maxRetries !== undefined &&
          (!Number.isSafeInteger(candidate.constraints.maxRetries) || (candidate.constraints.maxRetries as number) < 0))
      ))
    ) {
      throw new GatewayError("INVALID_REQUEST", "Request does not match the gateway contract");
    }
  }

  private abortError(signal: AbortSignal, callerSignal?: AbortSignal): GatewayError {
    if (callerSignal?.aborted) {
      return new GatewayError("CANCELLED", "Caller cancelled the request");
    }
    const reason = signal.reason;
    return reason instanceof GatewayError
      ? reason
      : new GatewayError("CANCELLED", "Request was cancelled");
  }

  private delay(ms: number, signal: AbortSignal): Promise<void> {
    return new Promise((resolve, reject) => {
      if (signal.aborted) return reject(signal.reason);
      const onAbort = () => {
        clearTimeout(timer);
        reject(signal.reason);
      };
      const timer = setTimeout(() => {
        signal.removeEventListener("abort", onAbort);
        resolve();
      }, ms);
      signal.addEventListener("abort", onAbort, { once: true });
      if (signal.aborted) onAbort();
    });
  }
}
