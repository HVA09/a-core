from __future__ import annotations

import json
import unittest

from a_core_gateway import (
    Caller,
    GatewayError,
    Grant,
    Request,
    RequestConstraints,
    RequestInput,
    Response,
    Usage,
    request_from_dict,
    request_from_json,
    request_to_dict,
    request_to_json,
    response_from_dict,
    response_from_json,
    response_to_dict,
    response_to_json,
)


def sample_request(**overrides) -> Request:
    values = {
        "version": "2026-12-01",
        "request_id": "wire-roundtrip-1",
        "caller": Caller("a-chat-api", "a-chat"),
        "capability": "model.invoke",
        "grant": Grant(
            "a-chat-api",
            ("model.invoke", "model.stream"),
            ("mock-small", "mock-large"),
            1_798_800_000_000,
        ),
        "model": "mock-small",
        "input": RequestInput("wire prompt"),
        "constraints": RequestConstraints(timeout_ms=2500, max_retries=2),
    }
    values.update(overrides)
    return Request(**values)


class RequestWireTests(unittest.TestCase):
    def test_request_dict_uses_exact_typescript_camel_case_shape(self):
        result = request_to_dict(sample_request())
        self.assertEqual(
            set(result),
            {"version", "requestId", "caller", "capability", "grant", "model", "input", "constraints"},
        )
        self.assertEqual(result["caller"], {"serviceId": "a-chat-api", "productId": "a-chat"})
        self.assertEqual(
            result["grant"],
            {
                "subject": "a-chat-api",
                "capabilities": ["model.invoke", "model.stream"],
                "allowedModels": ["mock-small", "mock-large"],
                "expiresAt": 1_798_800_000_000,
            },
        )
        self.assertEqual(result["input"], {"prompt": "wire prompt"})
        self.assertEqual(result["constraints"], {"timeoutMs": 2500, "maxRetries": 2})

    def test_request_dict_round_trip_preserves_logical_contract(self):
        request = sample_request()
        self.assertEqual(request_from_dict(request_to_dict(request)), request)

    def test_request_json_round_trip_preserves_contract(self):
        request = sample_request()
        serialized = request_to_json(request)
        self.assertEqual(request_from_json(serialized), request)
        self.assertEqual(json.loads(serialized)["requestId"], "wire-roundtrip-1")

    def test_optional_constraints_are_omitted_and_defaults_are_applied(self):
        request = sample_request(constraints=None)
        wire = request_to_dict(request)
        self.assertNotIn("constraints", wire)
        decoded = request_from_dict(wire)
        self.assertIsNone(decoded.constraints)

        wire["constraints"] = {}
        decoded = request_from_dict(wire)
        self.assertEqual(decoded.constraints, RequestConstraints(timeout_ms=1000, max_retries=0))

    def test_partial_constraints_apply_typescript_defaults(self):
        wire = request_to_dict(sample_request())
        wire["constraints"] = {"timeoutMs": 400}
        decoded = request_from_dict(wire)
        self.assertEqual(decoded.constraints, RequestConstraints(timeout_ms=400, max_retries=0))

    def test_rejects_unsupported_request_contract_version(self):
        wire = request_to_dict(sample_request())
        wire["version"] = "2099-01-01"
        with self.assertRaises(GatewayError) as caught:
            request_from_dict(wire)
        self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    def test_rejects_missing_or_unknown_top_level_fields(self):
        valid = request_to_dict(sample_request())
        missing = dict(valid)
        del missing["requestId"]
        unknown = {**valid, "unexpected": True}
        for malformed in (missing, unknown):
            with self.subTest(malformed=malformed):
                with self.assertRaises(GatewayError) as caught:
                    request_from_dict(malformed)
                self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    def test_rejects_unknown_nested_fields(self):
        wire = request_to_dict(sample_request())
        wire["caller"]["tenant"] = "extra"
        with self.assertRaises(GatewayError):
            request_from_dict(wire)

    def test_rejects_integer_constraints_outside_javascript_safe_range(self):
        for field in ("timeoutMs", "maxRetries"):
            wire = request_to_dict(sample_request())
            wire["constraints"][field] = 9_007_199_254_740_992
            with self.subTest(field=field):
                with self.assertRaises(GatewayError):
                    request_from_dict(wire)

    def test_rejects_boolean_numeric_constraints(self):
        wire = request_to_dict(sample_request())
        wire["constraints"]["timeoutMs"] = True
        with self.assertRaises(GatewayError):
            request_from_dict(wire)

    def test_accepts_integral_json_float_constraints_like_javascript(self):
        wire = request_to_dict(sample_request())
        wire["constraints"] = {"timeoutMs": 400.0, "maxRetries": 2.0}
        decoded = request_from_json(json.dumps(wire))
        self.assertEqual(decoded.constraints, RequestConstraints(timeout_ms=400, max_retries=2))

    def test_rejects_fractional_and_non_finite_numeric_constraints(self):
        for value in (400.5, float("inf"), float("nan")):
            wire = request_to_dict(sample_request())
            wire["constraints"]["timeoutMs"] = value
            with self.subTest(value=value):
                with self.assertRaises(GatewayError):
                    request_from_dict(wire)

    def test_rejects_invalid_grant_expiry_and_string_arrays(self):
        for field, value in (
            ("expiresAt", float("nan")),
            ("expiresAt", True),
            ("capabilities", "model.invoke"),
            ("allowedModels", [1]),
        ):
            wire = request_to_dict(sample_request())
            wire["grant"][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(GatewayError):
                    request_from_dict(wire)

    def test_request_encoder_rejects_unsupported_version_and_invalid_constraints(self):
        invalid_requests = (
            sample_request(version="2099-01-01"),
            sample_request(constraints=RequestConstraints(timeout_ms=True, max_retries=0)),
            sample_request(constraints=RequestConstraints(timeout_ms=1, max_retries=9_007_199_254_740_992)),
        )
        for request in invalid_requests:
            with self.subTest(request=request):
                with self.assertRaises(GatewayError):
                    request_to_dict(request)
                with self.assertRaises(GatewayError):
                    request_to_json(request)

    def test_request_decoder_normalizes_oversized_expiry_to_contract_error(self):
        wire = request_to_dict(sample_request())
        wire["grant"]["expiresAt"] = 10**1000
        with self.assertRaises(GatewayError) as caught:
            request_from_dict(wire)
        self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    def test_serializer_rejects_non_finite_expiry(self):
        request = sample_request(grant=Grant("a-chat-api", ("model.invoke",), ("mock-small",), float("nan")))
        with self.assertRaises(GatewayError):
            request_to_json(request)

    def test_rejects_malformed_json(self):
        for malformed in ("{", "null", "[]"):
            with self.subTest(malformed=malformed):
                with self.assertRaises(GatewayError):
                    request_from_json(malformed)


class ResponseWireTests(unittest.TestCase):
    def test_response_dict_matches_typescript_shape(self):
        response = Response(
            request_id="response-1",
            model="mock-small",
            output="generated text",
            usage=Usage(input_characters=12, output_characters=14),
        )
        self.assertEqual(
            response_to_dict(response),
            {
                "version": "2026-12-01",
                "requestId": "response-1",
                "model": "mock-small",
                "output": "generated text",
                "usage": {"inputCharacters": 12, "outputCharacters": 14},
            },
        )

    def test_response_dict_and_json_round_trip(self):
        response = Response(
            request_id="response-2",
            model="mock-large",
            output="ok",
            usage=Usage(input_characters=3, output_characters=2),
        )
        self.assertEqual(response_from_dict(response_to_dict(response)), response)
        self.assertEqual(response_from_json(response_to_json(response)), response)

    def test_response_encoder_rejects_unsupported_version_and_invalid_usage(self):
        invalid_responses = (
            Response(
                request_id="response-version-invalid",
                model="mock-small",
                output="ok",
                usage=Usage(input_characters=1, output_characters=2),
                version="2099-01-01",
            ),
            Response(
                request_id="response-negative-usage",
                model="mock-small",
                output="ok",
                usage=Usage(input_characters=-1, output_characters=2),
            ),
            Response(
                request_id="response-boolean-usage",
                model="mock-small",
                output="ok",
                usage=Usage(input_characters=True, output_characters=2),
            ),
        )
        for response in invalid_responses:
            with self.subTest(response=response):
                with self.assertRaises(GatewayError):
                    response_to_dict(response)
                with self.assertRaises(GatewayError):
                    response_to_json(response)

    def test_response_rejects_boolean_usage_counts(self):
        wire = {
            "version": "2026-12-01",
            "requestId": "response-3",
            "model": "mock-small",
            "output": "ok",
            "usage": {"inputCharacters": True, "outputCharacters": 2},
        }
        with self.assertRaises(GatewayError):
            response_from_dict(wire)

    def test_response_accepts_integral_json_float_usage_counts(self):
        wire = {
            "version": "2026-12-01",
            "requestId": "response-integral-floats",
            "model": "mock-small",
            "output": "ok",
            "usage": {"inputCharacters": 3.0, "outputCharacters": 2.0},
        }
        decoded = response_from_json(json.dumps(wire))
        self.assertEqual(decoded.usage, Usage(input_characters=3, output_characters=2))

    def test_response_rejects_fractional_usage_counts(self):
        wire = {
            "version": "2026-12-01",
            "requestId": "response-fractional",
            "model": "mock-small",
            "output": "ok",
            "usage": {"inputCharacters": 3.5, "outputCharacters": 2},
        }
        with self.assertRaises(GatewayError):
            response_from_dict(wire)

    def test_response_rejects_unsupported_contract_version(self):
        wire = response_to_dict(Response(
            request_id="response-version",
            model="mock-small",
            output="ok",
            usage=Usage(input_characters=1, output_characters=2),
        ))
        wire["version"] = "2099-01-01"
        with self.assertRaises(GatewayError) as caught:
            response_from_dict(wire)
        self.assertEqual(caught.exception.code, "INVALID_REQUEST")

    def test_response_rejects_unknown_fields(self):
        wire = {
            "version": "2026-12-01",
            "requestId": "response-4",
            "model": "mock-small",
            "output": "ok",
            "usage": {"inputCharacters": 1, "outputCharacters": 2, "extra": 3},
        }
        with self.assertRaises(GatewayError):
            response_from_dict(wire)


if __name__ == "__main__":
    unittest.main()
