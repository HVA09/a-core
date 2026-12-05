import { GatewayError } from "./contracts";

export interface ModelCatalogEntry {
  readonly modelId: string;
  readonly providerId: string;
  readonly enabled: boolean;
}

export interface ModelCatalog {
  resolve(modelId: string): ModelCatalogEntry | undefined;
}

/**
 * Immutable in-memory catalog for the PoC. It contains routing metadata only:
 * no provider credentials, pricing, user data, or live provider discovery.
 */
export class StaticModelCatalog implements ModelCatalog {
  private readonly entries: ReadonlyMap<string, ModelCatalogEntry>;

  constructor(entries: readonly ModelCatalogEntry[]) {
    const indexed = new Map<string, ModelCatalogEntry>();
    for (const entry of entries) {
      if (
        !entry ||
        typeof entry.modelId !== "string" || entry.modelId.trim().length === 0 ||
        typeof entry.providerId !== "string" || entry.providerId.trim().length === 0 ||
        typeof entry.enabled !== "boolean"
      ) {
        throw new GatewayError("INVALID_REQUEST", "Model catalog entry is malformed");
      }
      if (indexed.has(entry.modelId)) {
        throw new GatewayError("INVALID_REQUEST", "Model catalog contains a duplicate model ID");
      }
      indexed.set(entry.modelId, Object.freeze({ ...entry }));
    }
    this.entries = indexed;
  }

  resolve(modelId: string): ModelCatalogEntry | undefined {
    return this.entries.get(modelId);
  }
}
