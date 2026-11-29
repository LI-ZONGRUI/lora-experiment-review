import unittest

from tests.vector_data import change_fields, load_json, source_lines
from tools.compare_eval import compare_eval


class EvalContractTest(unittest.TestCase):
    def test_complete_set_with_regression(self):
        expected = load_json("run-pair.expected.json")
        fields = ("schema_version", "status", "items", "coverage", "paired_points", "paired_max",
                  "paired_micro", "report_scope", "run_src")
        self.assertEqual(compare_eval(iter(source_lines())), {key: expected[key] for key in fields})

    def test_missing_item_limits_scope(self):
        lines = source_lines()
        del lines[9]  # B, item e2
        result = compare_eval(lines)
        self.assertEqual(result["items"][1]["match"], "missing")
        self.assertEqual(result["coverage"], {"paired": 1, "expected": [2, 2], "observed": [2, 1]})
        self.assertEqual(result["paired_points"], [1, 1, 0])
        self.assertEqual(result["paired_max"], 1)
        self.assertEqual(result["report_scope"], "subset")

    def test_incompatible_rubric(self):
        lines = source_lines()
        change_fields(lines, 2, rubric="points@2")
        result = compare_eval(lines)
        self.assertEqual([row["match"] for row in result["items"]], ["incompatible", "incompatible"])
        self.assertEqual(result["paired_micro"], [None, None, None])
        self.assertEqual(result["report_scope"], "none")

    def test_duplicate_item(self):
        lines = source_lines()
        lines.append(lines[-1])
        self.assertEqual(compare_eval(lines), {
            "schema_version": "0.2", "status": "error", "code": "duplicate_key", "line": 11,
        })
