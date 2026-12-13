import { GatewayError, GatewayRequest } from "./contracts";

export function authorize(request: GatewayRequest, now = Date.now()): void {
  const { caller, grant } = request;

  if (
    typeof caller?.serviceId !== "string" || caller.serviceId.length === 0 ||
    typeof caller?.productId !== "string" || caller.productId.length === 0
  ) {
    throw new GatewayError("INVALID_REQUEST", "Caller identity is malformed");
  }

  if (
    !grant ||
    grant.subject !== caller.serviceId ||
    !Array.isArray(grant.capabilities) ||
    !grant.capabilities.every(value => typeof value === "string" && value.length > 0) ||
    !Array.isArray(grant.allowedModels) ||
    !grant.allowedModels.every(value => typeof value === "string" && value.length > 0) ||
    typeof grant.expiresAt !== "number" ||
    !Number.isSafeInteger(grant.expiresAt) ||
    grant.expiresAt < 0
  ) {
    throw new GatewayError("POLICY_DENIED", "Caller grant is missing, malformed, or does not match the caller");
  }

  if (grant.expiresAt <= now) {
    throw new GatewayError("POLICY_DENIED", "Caller grant has expired");
  }

  if (!grant.capabilities.includes(request.capability)) {
    throw new GatewayError("POLICY_DENIED", "Capability is not granted");
  }

  if (!grant.allowedModels.includes(request.model)) {
    throw new GatewayError("POLICY_DENIED", "Model is not allowed by the grant");
  }
}
