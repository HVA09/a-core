import { ProviderAdapter, ProviderRequest } from "./contracts";

export class MockProvider implements ProviderAdapter {
  readonly providerId = "mock";

  constructor(private readonly latencyMs = 0, private readonly response = "mock-response") {}

  async generate(request: ProviderRequest, signal: AbortSignal): Promise<{ text: string }> {
    await new Promise<void>((resolve, reject) => {
      if (signal.aborted) return reject(signal.reason);
      const timer = setTimeout(resolve, this.latencyMs);
      signal.addEventListener("abort", () => {
        clearTimeout(timer);
        reject(signal.reason);
      }, { once: true });
    });

    return { text: this.response + ":" + request.prompt.length };
  }
}
