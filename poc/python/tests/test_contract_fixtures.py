from __future__ import annotations

import copy
import json
from dataclasses import replace
import unittest
from pathlib import Path

from a_core_gateway import (
    GatewayError,
    ModelEntry,
    ModelGateway,
    MockProvider,
    StaticModelCatalog,
    request_from_dict,
    request_from_json,
    request_to_json,
    response_from_dict,
    response_from_json,
    response_to_json,
    response_to_dict,
)


FIXTURE_PATH = Path(__file__).resolve().parents[2] / "contracts" / "fixtures" / "gateway-wire-v1.json"
FIXTURES = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))


def mutate(source: dict, case: dict) -> dict:
    value = copy.deepcopy(source)
    operation = case["mutate"]
    if operation == "version":
        value["version"] = case["value"]
    elif operation == "remove":
        del value[case["field"]]
    elif operation == "add":
        value[case["field"]] = case["value"]
    elif operation in ("nested-add", "nested-set", "nested-remove"):
        target = value
        for key in case["path"][:-1]:
            target = target[key]
        leaf = case["path"][-1]
        if operation == "nested-remove":
            del target[leaf]
        else:
            target[leaf] = case["value"]
    else:
        raise AssertionError(f"Unknown fixture mutation: {operation}")
    return value


def make_gateway() -> ModelGateway:
    provider = MockProvider(prefix="mock")
    return ModelGateway(
        provider,
        StaticModelCatalog([ModelEntry("mock-small", provider.provider_id)]),
    )


class SharedContractFixtureTests(unittest.IsolatedAsyncioTestCase):
    async def test_shared_valid_request_and_response_fixture(self):
        request = request_from_dict(FIXTURES["valid_request"])
        response = await make_gateway().invoke(request)
        self.assertEqual(response_to_dict(response), FIXTURES["valid_response"])

    async def test_all_shared_invalid_request_fixtures_are_rejected(self):
        for case in FIXTURES["invalid_requests"]:
            with self.subTest(case=case["id"]):
                with self.assertRaises(GatewayError) as caught:
                    request_from_dict(mutate(FIXTURES["valid_request"], case))
                self.assertEqual(caught.exception.code, case["expected_error"])

    def test_all_shared_invalid_response_fixtures_are_rejected(self):
        for case in FIXTURES["invalid_responses"]:
            with self.subTest(case=case["id"]):
                with self.assertRaises(GatewayError) as caught:
                    response_from_dict(mutate(FIXTURES["valid_response"], case))
                self.assertEqual(caught.exception.code, case["expected_error"])

    def test_valid_request_and_response_json_round_trip(self):
        request = request_from_dict(FIXTURES["valid_request"])
        response = response_from_dict(FIXTURES["valid_response"])
        self.assertEqual(json.loads(request_to_json(request)), FIXTURES["valid_request"])
        self.assertEqual(json.loads(response_to_json(response)), FIXTURES["valid_response"])
        self.assertEqual(request_from_json(request_to_json(request)), request)
        self.assertEqual(response_from_json(response_to_json(response)), response)

    def test_request_and_response_json_decoders_reject_malformed_json_and_non_object_roots(self):
        for value in ("{", "null", "[]", "true"):
            with self.subTest(request_value=value):
                with self.assertRaises(GatewayError):
                    request_from_json(value)
        for value in ("{", "null", "[]", "false"):
            with self.subTest(response_value=value):
                with self.assertRaises(GatewayError):
                    response_from_json(value)

    def test_request_json_codec_preserves_omitted_constraints_and_normalizes_partial_constraints(self):
        candidate = copy.deepcopy(FIXTURES["valid_request"])
        candidate.pop("constraints")
        decoded = request_from_json(json.dumps(candidate))
        self.assertIsNone(decoded.constraints)
        self.assertNotIn("constraints", json.loads(request_to_json(decoded)))

        candidate["constraints"] = {"timeoutMs": 250}
        decoded = request_from_json(json.dumps(candidate))
        self.assertEqual(decoded.constraints.timeout_ms, 250)
        self.assertEqual(decoded.constraints.max_retries, 0)

        candidate["constraints"] = {}
        decoded = request_from_json(json.dumps(candidate))
        self.assertEqual(decoded.constraints.timeout_ms, 1000)
        self.assertEqual(decoded.constraints.max_retries, 0)

    def test_wire_json_encoders_reject_values_outside_the_contract(self):
        request = request_from_dict(FIXTURES["valid_request"])
        invalid_request = replace(
            request,
            grant=replace(request.grant, expires_at=float("nan")),
        )
        with self.assertRaises(GatewayError):
            request_to_json(invalid_request)

        response = response_from_dict(FIXTURES["valid_response"])
        invalid_response = replace(
            response,
            usage=replace(response.usage, output_characters=-1),
        )
        with self.assertRaises(GatewayError):
            response_to_json(invalid_response)

    def test_request_json_rejects_nonstandard_numeric_constants(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                candidate = copy.deepcopy(FIXTURES["valid_request"])
                candidate["grant"]["expiresAt"] = float(constant.replace("Infinity", "inf"))
                with self.assertRaises(GatewayError):
                    request_from_json(json.dumps(candidate))

    def test_response_json_rejects_nonstandard_numeric_constants(self):
        for constant in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(constant=constant):
                candidate = copy.deepcopy(FIXTURES["valid_response"])
                candidate["usage"]["outputCharacters"] = float(constant.replace("Infinity", "inf"))
                with self.assertRaises(GatewayError):
                    response_from_json(json.dumps(candidate))


if __name__ == "__main__":
    unittest.main()
