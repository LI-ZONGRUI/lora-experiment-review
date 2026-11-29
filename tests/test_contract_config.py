import unittest

from tests.vector_data import load_json
from tools.compare_config import compare_config


class ConfigContractTest(unittest.TestCase):
    def test_changed_equal_and_unverified_fields(self):
        case = load_json("config.json")
        self.assertEqual(compare_config(case["a"], case["b"]), case["expected"])

    def test_bool_is_distinct_from_number(self):
        result = compare_config(
            {"src": "a#1", "values": {"flag": False}},
            {"src": "b#1", "values": {"flag": 0}},
        )
        self.assertEqual(result["fields"][0]["match"], "different")

    def test_invalid_source(self):
        case = load_json("config.json")
        case["b"]["src"] = ""
        self.assertEqual(compare_config(case["a"], case["b"]), {
            "schema_version": "0.3", "status": "error", "code": "invalid_field", "run": "B",
        })
