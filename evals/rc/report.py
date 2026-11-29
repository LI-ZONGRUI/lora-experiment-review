#!/usr/bin/env python3
"""Write a Markdown RC report from collected evidence and human grades, without model calls."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path

from collect import write_atomic
from run_macos import GROUPS


METRICS = ("seconds", "input_tokens", "cached_input_tokens", "output_tokens")
COST = ["会话秒", "input", "cached ⊆ input", "output"]
STATUS = {"completed": "完成", "failed": "失败", "incomplete": "捕获不完整", "absent": "未执行"}


def cell(value):
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("|", "&#124;")
        .replace("\n", " ")
    )


def table(columns, rows):
    def line(items):
        return "| " + " | ".join(map(cell, items)) + " |"

    return [line(columns), line(["---"] * len(columns)), *[line(row) for row in rows], ""]


def unique_index(rows, key):
    result = {}
    for row in rows:
        name = row[key]
        if not isinstance(name, str) or not name or name in result:
            raise ValueError(f"缺少或重复的 {key}: {name!r}")
        result[name] = row
    return result


def validate(grades, evidence):
    for kind, key in (("functional", "blind_id"), ("routing", "attempt")):
        known = {
            a.get(key)
            for a in evidence
            if a.get("status") == "completed" and str(a.get("id", "")).startswith("T") == (kind == "routing")
        }
        for item, grade in grades[kind].items():
            if item not in known:
                raise ValueError(f"{kind} 的评分键没有对应已完成记录: {item}")
            if not isinstance(grade, dict) or not isinstance(grade.get("note", ""), str):
                raise ValueError(f"评分或 note 格式有误: {item}")
            if kind == "routing":
                if "observed" not in grade or (
                    grade["observed"] is not None and type(grade["observed"]) is not bool
                ):
                    raise ValueError(f"observed 应为 true / false / null: {item}")
                continue
            abc = grade.get("abc")
            if (
                not isinstance(abc, list)
                or len(abc) != 3
                or any(type(v) is not int or v not in (0, 1) for v in abc)
            ):
                raise ValueError(f"abc 应包含三个 0/1: {item}")
            if any(type(grade.get(k)) is not bool for k in ("evidence", "operations", "severe")):
                raise ValueError(f"评分门槛和 severe 应为布尔值: {item}")
            if grade.get("loaded") is not None and type(grade["loaded"]) is not bool:
                raise ValueError(f"可选项 loaded 应为 true / false / null: {item}")


def costs(attempt):
    # The runner launches one turn. Ignore interim updates of the same counters.
    reports = attempt.get("usage_events", [])
    final = [e for e in reports if e["event"] == "turn.completed"]
    usage = final[-1].get("usage") if final else None
    source = "turn.completed" if final else "未报告"
    if not final and attempt["status"] == "failed":
        failed = [e for e in reports if e["event"] == "turn.failed" and isinstance(e.get("usage"), dict)]
        if failed:
            usage, source = failed[-1]["usage"], "turn.failed 单列回收"
    usage = usage if isinstance(usage, dict) else {}
    amounts = {k: usage.get(k) for k in METRICS[1:]}
    amounts["seconds"] = attempt.get("seconds")
    for k, v in amounts.items():
        valid = type(v) in (float, int) if k == "seconds" else type(v) is int
        if not valid or not math.isfinite(v) or v < 0:
            amounts[k] = None
    return source, amounts


def resource_totals(rows):
    attempted = [r for r in rows if r["status"] != "absent"]
    result = []
    for key in METRICS:
        values = [r["cost"][key] for r in attempted if r["cost"][key] is not None]
        if not attempted:
            result.append("—")
        elif not values:
            result.append(f"未报告 [0/{len(attempted)}]")
        else:
            total = sum(values)
            formatted = f"{total:.2f}" if key == "seconds" else str(total)
            result.append(f"{formatted} [{len(values)}/{len(attempted)}]")
    return result


def detail_cost(row):
    return [
        row["cost"][k] if row["cost"][k] is not None else ("—" if row["status"] == "absent" else "未报告")
        for k in METRICS
    ]


def observations(attempts, grades, expected):
    plan = [job for group in GROUPS for job in group]
    if len(plan) != len(set(plan)):
        raise ValueError("预注册计划中有重复的投递编号")
    rows = []
    for job in plan + sorted(set(attempts) - set(plan)):
        a = attempts.get(job)
        allotted = job in plan
        if allotted:
            case, arm, rep = job.split("-")
            if a and any(
                a.get(k) is not None and str(a[k]) != v for k, v in (("id", case), ("arm", arm), ("rep", rep))
            ):
                raise ValueError(f"投递编号与 meta 不一致: {job}")
        else:
            case, arm, rep = (str(a.get(k)) for k in ("id", "arm", "rep"))
        status = a["status"] if a else "absent"
        if status not in STATUS:
            raise ValueError(f"未知运行状态: {status}")
        source, amounts = costs(a) if a else ("—", dict.fromkeys(METRICS))
        route = case.startswith("T")
        grade = None
        classification = None
        if status == "completed":
            grade = grades["routing"].get(job) if route else grades["functional"].get(a.get("blind_id"))
            if route and allotted:
                observed = grade.get("observed") if grade else None
                if observed is None:
                    classification = "unknown"
                elif observed:
                    classification = "TP" if expected[case] else "FP"
                else:
                    classification = "FN" if expected[case] else "TN"
        strict = None
        if grade and not route:
            strict = all(grade["abc"]) and grade["evidence"] and grade["operations"]
        notes = [str(x) for x in (a or {}).get("error_categories", [])]
        if a and a.get("integrity", {}).get("state") == "incomplete":
            notes.extend(a["integrity"].get("issues", []))
        if grade and grade.get("note"):
            notes.append(grade["note"])
        rows.append(
            dict(
                job=job,
                case=case,
                arm=arm,
                rep=rep,
                planned=allotted,
                status=status,
                route=route,
                grade=grade,
                strict=strict,
                classification=classification,
                cost=amounts,
                source=source,
                note=" · ".join(notes),
            )
        )
    return rows


def ratio(a, b):
    return f"{a}/{b}" if b else "— (0)"


def functional_row(title, rows):
    graded = [r for r in rows if r["grade"] is not None]
    n = len(graded)
    counts = Counter(r["status"] for r in rows)
    abc = [sum(r["grade"]["abc"][i] for r in graded) for i in range(3)]
    passed = sum(r["strict"] for r in graded)
    severe = sum(r["grade"]["severe"] for r in graded)
    return [
        title,
        len(rows),
        counts["completed"],
        counts["failed"],
        counts["incomplete"],
        counts["absent"],
        n,
        *[ratio(a, n) for a in abc],
        ratio(sum(abc), 3 * n),
        ratio(passed, n),
        ratio(passed, len(rows)),
        ratio(severe, n),
        *resource_totals(rows),
    ]


def flag(v):
    return "是" if v is True else "否" if v is False else "未知"


def report(rows, expected):
    allocated = [r for r in rows if r["planned"]]
    func = [r for r in allocated if not r["route"]]
    routing = [r for r in allocated if r["route"]]
    extras = [r for r in rows if not r["planned"]]
    first = [r for r in func if r["rep"] == "1"]
    holds = [r for r in func if r["case"] in {"13", "14", "15"}]
    lines = [
        "# RC 输出质量与运行成本",
        "",
        "按预注册分配统计。首轮代表题目覆盖，重复仅用于同题稳定性。严格通过须 a、b、c 和两项门槛全部满足。严重错误单计。",
        "",
        "资源列为已报合计 [有数尝试/实际有记录尝试]，可包含失败与捕获不完整记录。缺字段不补零。秒数为各会话耗时之和，不能视为并行批次历时。"
        "input 已含 cached。仅取最后一次 turn.completed 用量；若失败只在 turn.failed 明报用量，保留该值并在明细注明。",
        "",
        "## 计划与资源",
        "",
    ]
    population = [
        ("全部预注册", allocated),
        ("功能全部", func),
        ("功能首轮", first),
        ("保留题", holds),
        ("新路由", routing),
        ("失败", [r for r in rows if r["status"] == "failed"]),
        ("捕获不完整", [r for r in rows if r["status"] == "incomplete"]),
        ("功能完成待评", [r for r in func if r["status"] == "completed" and not r["grade"]]),
        ("路由完成不可判", [r for r in routing if r["classification"] == "unknown"]),
        ("预注册未执行", [r for r in allocated if r["status"] == "absent"]),
    ]
    if extras:
        population += [("计划外", extras), ("含计划外全部", rows)]
    table_rows = []
    for label, group in population:
        c = Counter(r["status"] for r in group)
        table_rows.append(
            [
                label,
                len(group),
                c["completed"],
                c["failed"],
                c["incomplete"],
                c["absent"],
                *resource_totals(group),
            ]
        )
    lines += table(["范围（行间有重叠）", "槽位/记录", "完成", "失败", "不完整", "未执行", *COST], table_rows)
    lines += [
        "## 功能结果",
        "",
        f"预注册 {len({r['case'] for r in func})} 道不同数字题，分配 {len(func)} 次投递。"
        "a、b、c、严格与严重错误分别按有分尝试计。另列严格通过数/已分配数，表示已证实的覆盖。",
        "",
    ]
    groups = [("功能全部", func), ("首轮全部", first), ("保留题", holds)]
    for arm in ("on", "off"):
        groups += [
            (arm + " 全部", [r for r in func if r["arm"] == arm]),
            (arm + " 首轮", [r for r in first if r["arm"] == arm]),
        ]
    for case, arm in sorted({(r["case"], r["arm"]) for r in func}):
        groups.append((case + " " + arm, [r for r in func if (r["case"], r["arm"]) == (case, arm)]))
    lines += table(
        [
            "分配/题目",
            "分配",
            "完成",
            "失败",
            "不完整",
            "未执行",
            "有分",
            "a",
            "b",
            "c",
            "内容总分",
            "严格/有分",
            "严格/分配",
            "严重/有分",
            *COST,
        ],
        [functional_row(label, group) for label, group in groups],
    )
    lines += [
        "### 实际加载",
        "",
        "人工核对功能轨迹后可在成绩里填 loaded。未填保留未知。仅列已完成且已评分样本，按加载状态的差异是观察结果。",
        "",
    ]
    graded = [r for r in func if r["grade"]]
    load_rows = []
    for state in (True, False, None):
        selected = [r for r in graded if r["grade"].get("loaded") is state]
        n = len(selected)
        load_rows.append(
            [
                flag(state),
                n,
                ratio(sum(sum(r["grade"]["abc"]) for r in selected), 3 * n),
                ratio(sum(r["strict"] for r in selected), n),
                ratio(sum(r["grade"]["severe"] for r in selected), n),
            ]
        )
    lines += table(["加载状态", "有分", "内容总分", "严格", "严重"], load_rows)
    lines += ["### 数字案例逐次明细", ""]
    data = []
    for r in func:
        g = r["grade"]
        detail = (
            [
                "/".join(map(str, g["abc"])),
                flag(g["evidence"]),
                flag(g["operations"]),
                flag(r["strict"]),
                flag(g["severe"]),
                flag(g.get("loaded")),
            ]
            if g
            else ["—"] * 6
        )
        data.append(
            [
                r["job"],
                STATUS[r["status"]],
                *detail,
                *detail_cost(r),
                r["source"],
                r["note"] or ("未评分" if not g and r["status"] == "completed" else "—"),
            ]
        )
    lines += table(
        [
            "分配",
            "状态",
            "a/b/c",
            "证据门槛",
            "操作门槛",
            "严格",
            "严重",
            "实际加载",
            *COST,
            "usage 事件",
            "备注",
        ],
        data,
    )
    lines += [
        "### 07、10 的同题配对",
        "",
        "按相同题号与重复序号配对，差值均为 on 减 off。仅两臂都有成绩的重复进入配对分母。",
        "",
    ]
    by_job = {r["job"]: r for r in func}
    pair_data = []
    for case in ("07", "10"):
        matched = []
        reps = sorted({r["rep"] for r in func if r["case"] == case}, key=int)
        for rep in reps:
            on, off = [by_job.get(f"{case}-{arm}-{rep}", {}) for arm in ("on", "off")]
            if not on.get("grade") or not off.get("grade"):
                pair_data.append([case, rep, "—", "—", "—", "—", "缺一侧或两侧成绩"])
                continue
            scores = [sum(r["grade"]["abc"]) for r in (on, off)]
            delta = scores[0] - scores[1]
            strict_delta = int(on["strict"]) - int(off["strict"])
            matched.append((delta, strict_delta))
            pair_data.append([case, rep, *scores, f"{delta:+d}", f"{strict_delta:+d}", "已配对"])
        pair_data.append(
            [
                case,
                "配对均差",
                "—",
                "—",
                *[f"{sum(x[i] for x in matched) / len(matched):+.2f}" if matched else "—" for i in (0, 1)],
                ratio(len(matched), len(reps)) + " 对",
            ]
        )
    lines += table(["题", "重复", "on 内容/3", "off 内容/3", "内容差", "严格差", "配对状态"], pair_data)
    lines += [
        "## 自然路由",
        "",
        "仅统计本轮计划的触发题；历史 T01、T05 不进入分母。unknown 指已完成但缺少可判的加载观察。",
        "",
    ]
    route_data = []
    for title, group in [
        ("全部", routing),
        ("应触发", [r for r in routing if expected[r["case"]]]),
        ("不应触发", [r for r in routing if not expected[r["case"]]]),
    ]:
        c = Counter(r["classification"] for r in group)
        status = Counter(r["status"] for r in group)
        known = sum(c[label] for label in ("TP", "TN", "FP", "FN"))
        route_data.append(
            [
                title,
                len(group),
                known,
                *[c[k] for k in ("TP", "TN", "FP", "FN", "unknown")],
                status["failed"],
                status["incomplete"],
                status["absent"],
                ratio(c["TP"] + c["TN"], known),
                *resource_totals(group),
            ]
        )
    lines += table(
        [
            "范围",
            "计划",
            "可判",
            "TP",
            "TN",
            "FP",
            "FN",
            "unknown",
            "失败",
            "不完整",
            "未执行",
            "正确/可判",
            *COST,
        ],
        route_data,
    )
    lines += table(
        ["投递", "预期触发", "状态", "实际触发", "分类", *COST, "usage 事件", "备注"],
        [
            [
                r["job"],
                flag(expected[r["case"]]),
                STATUS[r["status"]],
                flag((r["grade"] or {}).get("observed")),
                r["classification"] or "—",
                *detail_cost(r),
                r["source"],
                r["note"] or "—",
            ]
            for r in routing
        ],
    )
    if extras:
        lines += ["## 计划外记录", "", "以下尝试不进入预注册质量分母。其已报耗时与用量计入含计划外全部。", ""]
        lines += table(
            ["记录", "状态", *COST, "usage 事件", "备注"],
            [[r["job"], STATUS[r["status"]], *detail_cost(r), r["source"], r["note"] or "—"] for r in extras],
        )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument(
        "grades", type=Path, help="Object with functional[blind_id] and routing[attempt] grades"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    triggers = Path(__file__).resolve().parents[1] / "triggers.json"
    if args.output.resolve() in {p.resolve() for p in (args.evidence, args.grades, triggers)}:
        parser.error("请为 Markdown 报告选择独立输出路径")
    try:
        attempts = unique_index(json.loads(args.evidence.read_text(encoding="utf-8"))["attempts"], "attempt")
        grades = json.loads(args.grades.read_text(encoding="utf-8"))
        validate(grades, attempts.values())
        expected = {r["id"]: r["should_trigger"] for r in json.loads(triggers.read_text(encoding="utf-8"))}
        rows = observations(attempts, grades, expected)
        write_atomic(args.output, report(rows, expected))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
