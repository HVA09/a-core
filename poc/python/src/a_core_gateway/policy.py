from __future__ import annotations

import math
import time

from .contracts import (
    Caller,
    GatewayError,
    Grant,
    Request,
    RequestConstraints,
    RequestInput,
    MAX_SAFE_INTEGER,
)


CONTRACT_VERSION = "2026-12-01"


def _non_empty_string(value: object) -> bool:
    return isinstance(value, str) and len(value) > 0


def validate_request(request: Request) -> None:
    if not isinstance(request, Request):
        raise GatewayError("INVALID_REQUEST", "Request does not match the gateway contract")

    constraints = request.constraints
    if constraints is None:
        constraints = RequestConstraints()

    if (
        request.version != CONTRACT_VERSION
        or not _non_empty_string(request.request_id)
        or not isinstance(request.caller, Caller)
        or not isinstance(request.grant, Grant)
        or not _non_empty_string(request.caller.service_id)
        or not _non_empty_string(request.caller.product_id)
        or not _non_empty_string(request.capability)
        or not _non_empty_string(request.model)
        or not isinstance(request.input, RequestInput)
        or not isinstance(request.input.prompt, str)
        or not isinstance(constraints, RequestConstraints)
        or not isinstance(constraints.timeout_ms, int)
        or isinstance(constraints.timeout_ms, bool)
        or constraints.timeout_ms < 1
        or constraints.timeout_ms > MAX_SAFE_INTEGER
        or not isinstance(constraints.max_retries, int)
        or isinstance(constraints.max_retries, bool)
        or constraints.max_retries < 0
        or constraints.max_retries > MAX_SAFE_INTEGER
    ):
        raise GatewayError("INVALID_REQUEST", "Request does not match the gateway contract")


def authorize(request: Request) -> None:
    grant = request.grant
    expiry = grant.expires_at
    try:
        valid_expiry = (
            isinstance(expiry, (int, float))
            and not isinstance(expiry, bool)
            and math.isfinite(expiry)
        )
    except (OverflowError, TypeError, ValueError):
        valid_expiry = False

    # expires_at is Unix epoch milliseconds in both language implementations.
    if (
        not _non_empty_string(grant.subject)
        or not isinstance(grant.capabilities, tuple)
        or not all(_non_empty_string(value) for value in grant.capabilities)
        or not isinstance(grant.allowed_models, tuple)
        or not all(_non_empty_string(value) for value in grant.allowed_models)
        or not valid_expiry
        or expiry <= time.time() * 1000
        or grant.subject != request.caller.service_id
        or request.capability not in grant.capabilities
        or request.model not in grant.allowed_models
    ):
        raise GatewayError("POLICY_DENIED", "Invocation grant does not authorize this request")
