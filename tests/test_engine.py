"""Unit test: rumus CF, penanganan input salah, dan validasi basis pengetahuan."""
import json
import unittest

from engine import certainty
from engine.inference_engine import InferenceEngine, InputError
from knowledge_base.loader import KB_PATH, validate, load_knowledge_base


class CertaintyTests(unittest.TestCase):
    def test_combine_matches_hand_calculation(self):
        self.assertAlmostEqual(certainty.combine(0.9, 0.64), 0.964)

    def test_combine_never_exceeds_one(self):
        self.assertLessEqual(certainty.combine(0.99, 0.99), 1.0)


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = InferenceEngine(load_knowledge_base())

    def test_empty_input_does_not_crash(self):
        result = self.engine.diagnose({})
        self.assertEqual(result["diagnoses"], [])
        self.assertTrue(result["message"])

    def test_unknown_symptom_is_ignored_with_warning(self):
        result = self.engine.diagnose({"G99": 1.0})
        self.assertTrue(result["warnings"])

    def test_invalid_values_raise_input_error(self):
        for bad in ({"G01": 1.5}, {"G01": "ya"}, {"G01": True}, ["G01"]):
            with self.assertRaises(InputError):
                self.engine.diagnose(bad)

    def test_contradicting_symptoms_warn(self):
        result = self.engine.diagnose({"G01": 1.0, "G02": 1.0})
        self.assertTrue(any("bertentangan" in w for w in result["warnings"]))

    def test_each_rule_fires_once(self):
        result = self.engine.diagnose({s: 1.0 for s in self.engine.kb.symptoms})
        ids = [r["id"] for d in result["diagnoses"] for r in d["fired_rules"]]
        self.assertEqual(len(ids), len(set(ids)))


class KnowledgeBaseTests(unittest.TestCase):
    def test_shipped_knowledge_base_is_valid(self):
        self.assertEqual(validate(json.loads(KB_PATH.read_text(encoding="utf-8"))), [])

    def test_validation_catches_problems(self):
        raw = json.loads(KB_PATH.read_text(encoding="utf-8"))
        raw["rules"].append({"id": "R99", "if": ["G77"], "then": "P01", "cf": 1.4})
        raw["rules"].append(dict(raw["rules"][0], id="R98"))
        problems = " ".join(validate(raw))
        self.assertIn("G77", problems)
        self.assertIn("CF di luar", problems)
        self.assertIn("duplikat", problems)


if __name__ == "__main__":
    unittest.main()
