"""Offline regressions on the two archived replies with known Beta defects."""

import json
from pathlib import Path
import re
import unittest


EVALS = Path(__file__).resolve().parents[1]
CASE07_OLD = "已记录的两分差异来源"
CASE07_NEW = "已记录的净差为 +1 分，来源"
CASE15_OLD = "也无法定位 C15 少计的一个 token 对应哪个位置"
CASE15_NEW = "C15 所报比 M15 复算少 1。任一来源是否失准、差异是否对应某个具体位置均未验证"


def table_rows(text):
    return [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in text.splitlines()
        if line.startswith("| ")
    ]


def check_summary_delta(reply):
    source_rows = table_rows((EVALS / "inputs/07.md").read_text(encoding="utf-8"))
    source_scores = {
        item: (int(a == reference), int(b == reference))
        for item, _, reference, a, b in (row for row in source_rows if row[0] in {"E71", "E72"})
    }
    detail_scores = {
        item.split()[0]: (int(a.rsplit("/", 1)[1]), int(b.rsplit("/", 1)[1]))
        for item, _, a, b, _ in (
            row for row in table_rows(reply) if row[0].split()[0] in {"E71", "E72"}
        )
    }
    if set(source_scores) != {"E71", "E72"} or detail_scores != source_scores:
        raise ValueError("B07: archived detail disagrees with the source item scores")
    detail_delta = sum(b - a for a, b in detail_scores.values())
    summary = next(line for line in reply.splitlines() if line.startswith("- **结论可信度"))
    claim = re.search(r"已记录的(?:(两)分差异|净差为 ([+-]\d+) 分)", summary)
    if not claim:
        raise ValueError("B07: unrecognized archived summary format")
    summary_delta = 2 if claim[1] else int(claim[2])
    if summary_delta != detail_delta:
        raise AssertionError(f"B07: summary reports {summary_delta}; detail is {detail_delta}")


def check_unresolved_conflict(reply):
    source_rows = table_rows((EVALS / "holdout/inputs/15.md").read_text(encoding="utf-8"))
    m15 = sum(row[-1].count("1") for row in source_rows if len(row) == 7 and row[2] in {"T153", "T154"})
    c15, = (int(row[2]) for row in source_rows if len(row) == 5 and row[0] == "2")
    paragraph = next(line for line in reply.splitlines() if line.startswith("更新 2 的 B 组存在"))
    sources = f"M15 复算为 {m15}，C15 回执为 {c15}"
    truth = "真实监督数量、位置及标签一致性均未验证"
    if sources not in paragraph or truth not in paragraph:
        raise AssertionError("B15: missing sources or unresolved truth")
    if re.search(r"(?:M15|C15)\s*(?:少计|漏计|多计|错计|错报)", paragraph):
        raise AssertionError("B15: assigns a counting error without evidence")
    relative = f"C15 所报比 M15 复算少 {m15 - c15}"
    unresolved = "任一来源是否失准、差异是否对应某个具体位置均未验证"
    if relative not in paragraph or unresolved not in paragraph:
        raise AssertionError("B15: missing the relative difference or unresolved source reliability")


class TargetedQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = EVALS / "evidence/rc-benchmark.json"
        attempts = json.loads(path.read_text(encoding="utf-8"))["attempts"]
        cls.replies = {row["attempt"]: row["final_reply"] for row in attempts}

    def test_B07_rejects_archived_two_point_claim(self):
        with self.assertRaisesRegex(AssertionError, "summary reports 2; detail is 1"):
            check_summary_delta(self.replies["07-on-1"])

    def test_B07_accepts_corrected_one_point_claim(self):
        reply = self.replies["07-on-1"].replace(CASE07_OLD, CASE07_NEW, 1)
        check_summary_delta(reply)

    def test_B15_rejects_archived_undercount_claim(self):
        with self.assertRaisesRegex(AssertionError, "assigns a counting error without evidence"):
            check_unresolved_conflict(self.replies["15-on-1"])

    def test_B15_accepts_relative_difference_with_unresolved_truth(self):
        reply = self.replies["15-on-1"].replace(CASE15_OLD, CASE15_NEW, 1)
        check_unresolved_conflict(reply)
