from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from a_core_gateway import (
    GatewayError,
    ModelEntry,
    ModelGateway,
    MockProvider,
    StaticModelCatalog,
    request_from_dict,
    response_from_dict,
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
                    request = request_from_dict(mutate(FIXTURES["valid_request"], case))
                    await make_gateway().invoke(request)
                self.assertEqual(caught.exception.code, case["expected_error"])

    def test_all_shared_invalid_response_fixtures_are_rejected(self):
        for case in FIXTURES["invalid_responses"]:
            with self.subTest(case=case["id"]):
                with self.assertRaises(GatewayError) as caught:
                    response_from_dict(mutate(FIXTURES["valid_response"], case))
                self.assertEqual(caught.exception.code, case["expected_error"])


if __name__ == "__main__":
    unittest.main()
