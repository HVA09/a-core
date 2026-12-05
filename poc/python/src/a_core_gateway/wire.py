from __future__ import annotations

import json
import math
from typing import Any

from .contracts import (
    Caller,
    CONTRACT_VERSION,
    GatewayError,
    Grant,
    Request,
    RequestConstraints,
    RequestInput,
    Response,
    Usage,
    normalize_safe_integer,
)


def _object(
    value: object,
    required: set[str],
    optional: set[str] | None = None,
) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise GatewayError("INVALID_REQUEST", "Wire value must be a JSON object")
    keys = set(value)
    allowed = required | (optional or set())
    if not required.issubset(keys) or not keys.issubset(allowed):
        raise GatewayError("INVALID_REQUEST", "Wire object has missing or unknown fields")
    return value


def _string(value: object, field: str) -> str:
    if not isinstance(value, str):
        raise GatewayError("INVALID_REQUEST", f"{field} must be a string")
    return value


def _non_empty_string(value: object, field: str) -> str:
    result = _string(value, field)
    if not result:
        raise GatewayError("INVALID_REQUEST", f"{field} must not be empty")
    return result


def _integer(value: object, field: str, minimum: int) -> int:
    normalized = normalize_safe_integer(value, minimum)
    if normalized is None:
        raise GatewayError("INVALID_REQUEST", f"{field} must be an integer >= {minimum}")
    return normalized


def _string_array(value: object, field: str) -> tuple[str, ...]:
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise GatewayError("INVALID_REQUEST", f"{field} must be an array of strings")
    return tuple(value)


def request_to_dict(request: Request) -> dict[str, Any]:
    """Serialize a validated logical request to the TypeScript camelCase wire shape."""
    result: dict[str, Any] = {
        "version": request.version,
        "requestId": request.request_id,
        "caller": {
            "serviceId": request.caller.service_id,
            "productId": request.caller.product_id,
        },
        "capability": request.capability,
        "grant": {
            "subject": request.grant.subject,
            "capabilities": list(request.grant.capabilities),
            "allowedModels": list(request.grant.allowed_models),
            "expiresAt": request.grant.expires_at,
        },
        "model": request.model,
        "input": {"prompt": request.input.prompt},
    }
    if request.constraints is not None:
        result["constraints"] = {
            "timeoutMs": request.constraints.timeout_ms,
            "maxRetries": request.constraints.max_retries,
        }
    # Keep encoder behavior aligned with TypeScript: never emit a value the
    # strict decoder would reject, even when callers construct dataclasses directly.
    request_from_dict(result)
    return result


def request_from_dict(value: object) -> Request:
    data = _object(
        value,
        {"version", "requestId", "caller", "capability", "grant", "model", "input"},
        {"constraints"},
    )
    caller_data = _object(data["caller"], {"serviceId", "productId"})
    grant_data = _object(data["grant"], {"subject", "capabilities", "allowedModels", "expiresAt"})
    input_data = _object(data["input"], {"prompt"})

    expiry = grant_data["expiresAt"]
    try:
        expiry_is_finite = (
            isinstance(expiry, (int, float))
            and not isinstance(expiry, bool)
            and math.isfinite(expiry)
        )
    except OverflowError:
        # Python integers are unbounded; values outside the JSON/JS finite
        # numeric domain must fail as a contract error, not leak OverflowError.
        expiry_is_finite = False
    if not expiry_is_finite:
        raise GatewayError("INVALID_REQUEST", "grant.expiresAt must be a finite number")

    constraints = None
    if "constraints" in data:
        constraints_data = _object(data["constraints"], set(), {"timeoutMs", "maxRetries"})
        constraints = RequestConstraints(
            timeout_ms=_integer(constraints_data.get("timeoutMs", 1000), "constraints.timeoutMs", 1),
            max_retries=_integer(constraints_data.get("maxRetries", 0), "constraints.maxRetries", 0),
        )

    version = _string(data["version"], "version")
    if version != CONTRACT_VERSION:
        raise GatewayError("INVALID_REQUEST", "Unsupported request contract version")

    return Request(
        version=version,
        request_id=_non_empty_string(data["requestId"], "requestId"),
        caller=Caller(
            service_id=_string(caller_data["serviceId"], "caller.serviceId"),
            product_id=_string(caller_data["productId"], "caller.productId"),
        ),
        capability=_string(data["capability"], "capability"),
        grant=Grant(
            subject=_string(grant_data["subject"], "grant.subject"),
            capabilities=_string_array(grant_data["capabilities"], "grant.capabilities"),
            allowed_models=_string_array(grant_data["allowedModels"], "grant.allowedModels"),
            expires_at=expiry,
        ),
        model=_string(data["model"], "model"),
        input=RequestInput(prompt=_string(input_data["prompt"], "input.prompt")),
        constraints=constraints,
    )


def response_to_dict(response: Response) -> dict[str, Any]:
    result = {
        "version": response.version,
        "requestId": response.request_id,
        "model": response.model,
        "output": response.output,
        "usage": {
            "inputCharacters": response.usage.input_characters,
            "outputCharacters": response.usage.output_characters,
        },
    }
    # Enforce the same strict validation on outbound data as inbound data.
    response_from_dict(result)
    return result


def response_from_dict(value: object) -> Response:
    data = _object(value, {"version", "requestId", "model", "output", "usage"})
    version = _string(data["version"], "version")
    if version != CONTRACT_VERSION:
        raise GatewayError("INVALID_REQUEST", "Unsupported response contract version")
    usage_data = _object(data["usage"], {"inputCharacters", "outputCharacters"})
    return Response(
        request_id=_non_empty_string(data["requestId"], "requestId"),
        version=version,
        model=_string(data["model"], "model"),
        output=_string(data["output"], "output"),
        usage=Usage(
            input_characters=_integer(usage_data["inputCharacters"], "usage.inputCharacters", 0),
            output_characters=_integer(usage_data["outputCharacters"], "usage.outputCharacters", 0),
        ),
    )


def request_to_json(request: Request) -> str:
    try:
        return json.dumps(request_to_dict(request), separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as error:
        raise GatewayError("INVALID_REQUEST", "Request cannot be represented as valid JSON") from error


def request_from_json(value: str) -> Request:
    try:
        decoded = json.loads(value)
    except (TypeError, json.JSONDecodeError) as error:
        raise GatewayError("INVALID_REQUEST", "Request JSON is malformed") from error
    return request_from_dict(decoded)


def response_to_json(response: Response) -> str:
    try:
        return json.dumps(response_to_dict(response), separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as error:
        raise GatewayError("INVALID_REQUEST", "Response cannot be represented as valid JSON") from error


def response_from_json(value: str) -> Response:
    try:
        decoded = json.loads(value)
    except (TypeError, json.JSONDecodeError) as error:
        raise GatewayError("INVALID_REQUEST", "Response JSON is malformed") from error
    return response_from_dict(decoded)
