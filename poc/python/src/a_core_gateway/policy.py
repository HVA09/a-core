from __future__ import annotations

import math
import time

from .contracts import Caller, GatewayError, Grant, Request


CONTRACT_VERSION = "2026-12-01"


def validate_request(request: Request) -> None:
    if not isinstance(request, Request):
        raise GatewayError("INVALID_REQUEST", "Request does not match the gateway contract")
    if (
        request.version != CONTRACT_VERSION
        or not request.request_id
        or not isinstance(request.caller, Caller)
        or not isinstance(request.grant, Grant)
        or not request.caller.service_id
        or not request.caller.product_id
        or not request.capability
        or not request.model
        or not isinstance(request.prompt, str)
        or not isinstance(request.timeout_ms, int)
        or request.timeout_ms < 1
        or not isinstance(request.max_retries, int)
        or request.max_retries < 0
    ):
        raise GatewayError("INVALID_REQUEST", "Request does not match the gateway contract")


def authorize(request: Request) -> None:
    grant = request.grant
    if (
        not math.isfinite(grant.expires_at)
        or grant.expires_at <= time.time()
        or grant.subject != request.caller.service_id
        or request.capability not in grant.capabilities
        or request.model not in grant.allowed_models
    ):
        raise GatewayError("POLICY_DENIED", "Invocation grant does not authorize this request")
