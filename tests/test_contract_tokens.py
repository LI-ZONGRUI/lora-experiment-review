import unittest

from tests.vector_data import change_fields, load_json, source_lines
from tools.audit_tokens import audit_tokens


class TokensContractTest(unittest.TestCase):
    def test_equal_totals_and_different_steps(self):
        expected = load_json("run-pair.expected.json")
        fields = ("schema_version", "status", "steps", "token_total", "stepwise", "loss_micro", "run_src")
        self.assertEqual(audit_tokens(iter(source_lines())), {key: expected[key] for key in fields})

    def test_missing_step_is_not_zero(self):
        lines = source_lines()
        del lines[3]  # A, optimizer update 2
        result = audit_tokens(lines)
        self.assertEqual(result["steps"][1]["tokens"], [None, 2, None])
        self.assertEqual(result["token_total"], [None, 4, None])
        self.assertEqual(result["stepwise"], "different")
        self.assertEqual(result["loss_micro"], [None, 1, None])

    def test_zero_denominator(self):
        lines = source_lines()
        for number in (3, 4):
            change_fields(lines, number, supervised_tokens=0, loss_sum=0, loss_denominator=0)
        result = audit_tokens(lines)
        self.assertEqual(result["token_total"], [0, 4, 4])
        self.assertEqual(result["loss_micro"], [None, 1, None])

    def test_invalid_boolean_count(self):
        lines = source_lines()
        change_fields(lines, 3, supervised_tokens=False)
        self.assertEqual(audit_tokens(lines), {
            "schema_version": "0.2", "status": "error", "code": "invalid_field", "line": 3,
        })

    def test_replaced_labels_and_moved_positions(self):
        lines = source_lines()
        common = {"complete": True, "coord_basis": "tile-pos@1", "vocab": "tile-v@1"}
        change_fields(lines, 3, supervised_tokens=2, loss_denominator=2,
                      targets={**common, "positions": [["t1", 1, 1, 40], ["t1", 1, 2, 41]]})
        change_fields(lines, 5,
                      targets={**common, "positions": [["t1", 1, 1, 42], ["t1", 1, 3, 41]]})
        result = audit_tokens(lines)
        self.assertEqual(result["steps"][0]["target_diff"], {
            "left": [["t1", 1, 2]], "entered": [["t1", 1, 3]], "replaced": [["t1", 1, 1, 40, 42]],
        })
