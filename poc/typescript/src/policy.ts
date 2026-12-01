import { GatewayError, GatewayRequest } from "./contracts";

export function authorize(request: GatewayRequest, now = Date.now()): void {
  const { caller, grant } = request;

  if (
    !caller?.serviceId ||
    !caller?.productId ||
    !grant ||
    grant.subject !== caller.serviceId ||
    !Array.isArray(grant.capabilities) ||
    !Array.isArray(grant.allowedModels)
  ) {
    throw new GatewayError("POLICY_DENIED", "Caller grant is missing or does not match the caller");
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
