import {
  GatewayError,
  GatewayRequest,
  GatewayResponse,
  ProviderAdapter
} from "./contracts";
import { authorize } from "./policy";

class Semaphore {
  private active = 0;

  constructor(private readonly limit: number) {}

  async acquire(signal: AbortSignal): Promise<() => void> {
    while (this.active >= this.limit) {
      if (signal.aborted) throw signal.reason;
      await new Promise<void>((resolve, reject) => {
        const poll = setTimeout(resolve, 5);
        signal.addEventListener("abort", () => {
          clearTimeout(poll);
          reject(signal.reason);
        }, { once: true });
      });
    }
    if (signal.aborted) throw signal.reason;
    this.active++;
    let released = false;
    return () => {
      if (!released) {
        released = true;
        this.active--;
      }
    };
  }
}

export interface GatewayOptions {
  provider: ProviderAdapter;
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
    this.semaphore = new Semaphore(options.maxConcurrency ?? 4);
    this.maxTimeoutMs = options.maxTimeoutMs ?? 10_000;
    this.maxRetries = options.maxRetries ?? 1;
    this.retryDelayMs = options.retryDelayMs ?? 20;
  }

  async invoke(request: GatewayRequest, callerSignal?: AbortSignal): Promise<GatewayResponse> {
    this.validate(request);
    authorize(request);

    const timeoutMs = Math.min(
      Math.max(1, request.constraints?.timeoutMs ?? this.maxTimeoutMs),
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
    try {
      release = await this.semaphore.acquire(signal);
      const retries = Math.min(
        Math.max(0, request.constraints?.maxRetries ?? this.maxRetries),
        this.maxRetries
      );

      for (let attempt = 0; ; attempt++) {
        try {
          const result = await this.options.provider.generate(
            { model: request.model, prompt: request.input.prompt },
            signal
          );
          return {
            requestId: request.requestId,
            model: request.model,
            output: result.text,
            usage: {
              inputCharacters: request.input.prompt.length,
              outputCharacters: result.text.length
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
          await this.delay(this.retryDelayMs * (2 ** attempt), signal);
        }
      }
    } catch (error) {
      if (signal.aborted) throw this.abortError(signal, callerSignal);
      throw error;
    } finally {
      clearTimeout(timer);
      release?.();
    }
  }

  private validate(request: GatewayRequest): void {
    if (
      !request ||
      request.version !== "2026-12-01" ||
      !request.requestId ||
      !request.caller ||
      !request.capability ||
      !request.model ||
      typeof request.input?.prompt !== "string"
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
      const timer = setTimeout(resolve, ms);
      signal.addEventListener("abort", () => {
        clearTimeout(timer);
        reject(signal.reason);
      }, { once: true });
    });
  }
}
