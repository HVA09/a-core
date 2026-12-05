from __future__ import annotations

import time
import unittest

from a_core_gateway import (
    Caller,
    Grant,
    ModelEntry,
    ModelGateway,
    Request,
    RequestConstraints,
    RequestInput,
    StaticModelCatalog,
)


class UnicodeUsageParityTests(unittest.IsolatedAsyncioTestCase):
    async def test_usage_counts_unicode_code_points(self):
        prompt = "A😀B"
        output = "😀ok"

        class UnicodeProvider:
            provider_id = "unicode-provider"

            async def generate(self, model, prompt):
                return output

        provider = UnicodeProvider()
        gateway = ModelGateway(
            provider,
            StaticModelCatalog([ModelEntry("unicode-model", provider.provider_id)]),
        )
        request = Request(
            version="2026-12-01",
            request_id="unicode-count-1",
            caller=Caller("a-core-test", "a-core"),
            capability="model.invoke",
            grant=Grant(
                "a-core-test",
                ("model.invoke",),
                ("unicode-model",),
                int((time.time() + 60) * 1000),
            ),
            model="unicode-model",
            input=RequestInput(prompt),
            constraints=RequestConstraints(timeout_ms=500, max_retries=0),
        )

        response = await gateway.invoke(request)
        self.assertEqual(response.usage.input_characters, 3)
        self.assertEqual(response.usage.output_characters, 3)


if __name__ == "__main__":
    unittest.main()
