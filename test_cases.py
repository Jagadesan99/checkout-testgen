import json
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from pydantic import ValidationError
from shop import build
from testgen import ROOT, Suite, evaluate, generate


class TestDesign(unittest.TestCase):
    def setUp(self):
        self.examples = Suite.model_validate_json((ROOT / "examples.json").read_bytes())

    def test_negative_controls(self):
        report = evaluate(self.examples)
        self.assertEqual(report["accepted"], 9)
        self.assertEqual(report["survived"], [])
        self.assertEqual(len(report["rejected"]), 2)

    def test_bad_oracle_cannot_kill(self):
        result = evaluate(Suite(cases=self.examples.cases[-1:]))
        self.assertEqual(result["mutation_score"], 0)

    def test_unknown_fields(self):
        bad = self.examples.model_dump()
        bad["cases"][0]["path"] = "/other"
        with self.assertRaises(ValidationError):
            Suite.model_validate(bad)

    @patch("testgen.urlopen")
    def test_local_provider_contract(self, request):
        raw = {"message": {"content": self.examples.model_dump_json()}}
        request.return_value.__enter__.return_value.read.return_value = json.dumps(raw).encode()
        self.assertEqual(generate("fixture", "Boundaries"), self.examples)

    def test_boolean_is_not_price(self):
        with TestClient(build()) as api:
            response = api.post("/quote", json={"subtotal": True, "member": True, "coupon": "NONE"})
            self.assertEqual(response.status_code, 422)
