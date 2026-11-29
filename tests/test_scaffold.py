"""Packaging and fixture checks. These tests never execute the three algorithms."""

import inspect
import json
import unittest

from tests.vector_data import load_json, source_lines
from tools.audit_tokens import audit_tokens
from tools.compare_config import compare_config
from tools.compare_eval import compare_eval


class ScaffoldTest(unittest.TestCase):
    def test_entry_points(self):
        for function, parameters in (
            (compare_config, ["a", "b"]),
            (audit_tokens, ["lines"]),
            (compare_eval, ["lines"]),
        ):
            with self.subTest(function=function.__name__):
                self.assertEqual(list(inspect.signature(function).parameters), parameters)

    def test_jsonl_fixture_can_be_read(self):
        records = [json.loads(line) for line in source_lines()]
        self.assertEqual(len(records), 10)
        self.assertEqual({row["run"] for row in records}, {"A", "B"})
        self.assertEqual({row["schema_version"] for row in records}, {"0.2"})
        self.assertEqual({row["kind"] for row in records}, {"run", "step", "item"})

    def test_expected_output_fixtures_can_be_read(self):
        config = load_json("config.json")
        self.assertEqual(set(config), {"a", "b", "expected"})
        result = load_json("run-pair.expected.json")
        self.assertEqual(result["schema_version"], "0.2")
        self.assertEqual(len(result["steps"]), 2)
        self.assertEqual(len(result["items"]), 2)
