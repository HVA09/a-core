import { ProviderAdapter, ProviderRequest } from "./contracts";

export class MockProvider implements ProviderAdapter {
  readonly providerId = "mock";

  constructor(private readonly latencyMs = 0, private readonly response = "mock-response") {}

  async generate(request: ProviderRequest, signal: AbortSignal): Promise<{ text: string }> {
    await new Promise<void>((resolve, reject) => {
      if (signal.aborted) return reject(signal.reason);
      const onAbort = () => {
        clearTimeout(timer);
        reject(signal.reason);
      };
      const timer = setTimeout(() => {
        signal.removeEventListener("abort", onAbort);
        resolve();
      }, this.latencyMs);
      signal.addEventListener("abort", onAbort, { once: true });
      if (signal.aborted) onAbort();
    });

    return { text: this.response + ":" + request.prompt.length };
  }
}
