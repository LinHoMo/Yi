"""审计公开序列资料中的重复观测，不把事件行当作独立人。

此工具只读取 OULAD 的公开 ZIP，输出资料结构审计。它不调用八字或六爻引擎，
也不把学习结果当成 Yi 的现实确认结果。`--selftest` 使用合成行验证重复单位
会改变有效分母和加权方式。
"""

import argparse
from collections import Counter, defaultdict
import csv
import io
import json
from pathlib import Path
import sys
import zipfile


REQUIRED = ("studentVle.csv", "studentInfo.csv")


def _utf8_stdout():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="strict")


def _quantiles(values):
    values = sorted(values)
    if not values:
        return {"min": None, "p50": None, "p90": None, "p99": None, "max": None}

    def at(frac):
        return values[min(len(values) - 1, int(frac * (len(values) - 1)))]

    return {"min": values[0], "p50": at(.50), "p90": at(.90),
            "p99": at(.99), "max": values[-1]}


def _open_csv(archive, name):
    try:
        entry = archive.getinfo(name)
    except KeyError as exc:
        raise ValueError(f"ZIP 缺少 {name}") from exc
    return io.TextIOWrapper(archive.open(entry, "r"), encoding="utf-8-sig", newline="")


def _count_vle(archive):
    by_student = Counter()
    by_registration = Counter()
    by_source = Counter()
    students_by_source = defaultdict(set)
    sources_by_student = defaultdict(set)
    rows = 0
    with _open_csv(archive, "studentVle.csv") as stream:
        reader = csv.DictReader(stream)
        required = {"id_student", "code_module", "code_presentation", "date"}
        if not required <= set(reader.fieldnames or ()):
            raise ValueError("studentVle.csv 缺少必要列")
        for row in reader:
            student = row["id_student"]
            source = f'{row["code_module"]}:{row["code_presentation"]}'
            registration = (student, source)
            by_student[student] += 1
            by_registration[registration] += 1
            by_source[source] += 1
            students_by_source[source].add(student)
            sources_by_student[student].add(source)
            rows += 1
    counts = list(by_student.values())
    source_counts = Counter(len(sources) for sources in sources_by_student.values())
    repeated = sum(count - 1 for count in counts)
    return {
        "table": "studentVle.csv",
        "rows": rows,
        "unique_students": len(by_student),
        "unique_student_presentations": len(by_registration),
        "row_to_student_ratio": rows / len(by_student) if by_student else None,
        "repeated_rows_if_unit_is_student": repeated,
        "repeated_row_fraction_if_unit_is_student": repeated / rows if rows else None,
        "students_with_multiple_rows": sum(count > 1 for count in counts),
        "student_rows": _quantiles(counts),
        "presentation_rows": _quantiles(list(by_registration.values())),
        "source_rows": dict(sorted(by_source.items())),
        "source_unique_students": {source: len(students) for source, students
                                   in sorted(students_by_source.items())},
        "students_in_multiple_sources": sum(frequency for count, frequency in source_counts.items()
                                             if count > 1),
        "sources_per_student": dict(sorted(source_counts.items())),
    }


def _count_info(archive):
    rows = 0
    by_student = Counter()
    by_registration = Counter()
    outcomes = Counter()
    students_by_source = defaultdict(set)
    sources_by_student = defaultdict(set)
    source_outcomes = defaultdict(Counter)
    with _open_csv(archive, "studentInfo.csv") as stream:
        reader = csv.DictReader(stream)
        required = {"id_student", "code_module", "code_presentation", "final_result"}
        if not required <= set(reader.fieldnames or ()):
            raise ValueError("studentInfo.csv 缺少必要列")
        for row in reader:
            student = row["id_student"]
            source = f'{row["code_module"]}:{row["code_presentation"]}'
            by_student[student] += 1
            by_registration[(student, source)] += 1
            students_by_source[source].add(student)
            sources_by_student[student].add(source)
            outcomes[row["final_result"]] += 1
            source_outcomes[source][row["final_result"]] += 1
            rows += 1
    counts = list(by_student.values())
    source_counts = Counter(len(sources) for sources in sources_by_student.values())
    return {
        "table": "studentInfo.csv",
        "rows": rows,
        "unique_students": len(by_student),
        "unique_student_presentations": len(by_registration),
        "students_with_multiple_presentations": sum(count > 1 for count in counts),
        "student_presentations": _quantiles(counts),
        "final_result_rows": dict(sorted(outcomes.items())),
        "source_unique_students": {source: len(students) for source, students
                                   in sorted(students_by_source.items())},
        "source_final_results": {source: dict(sorted(results.items())) for source, results
                                 in sorted(source_outcomes.items())},
        "students_in_multiple_sources": sum(frequency for count, frequency in source_counts.items()
                                             if count > 1),
        "sources_per_student": dict(sorted(source_counts.items())),
        "note": "这里每个 student-presentation 是一个课程注册，不能自动合并为同一事件。",
    }


def audit_zip(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError("输入 ZIP 不存在")
    with zipfile.ZipFile(path) as archive:
        names = set(archive.namelist())
        missing = [name for name in REQUIRED if name not in names]
        if missing:
            raise ValueError("ZIP 缺少: " + ", ".join(missing))
        vle = _count_vle(archive)
        info = _count_info(archive)
    return {
        "kind": "public_operational_dataset_structure_audit",
        "dataset": "OULAD",
        "input_name": path.name,
        "observation_unit": "student_id for repeated VLE event rows",
        "vle": vle,
        "registration": info,
        "interpretation": [
            "studentVle 行是同一学生在课程中的多次活动记录，不能按行当作独立人。",
            "studentInfo 的 student-presentation 是课程注册，跨课程重复学生不等于重复事件。",
            "本审计没有 Yi 预测、卦盘、八字输入或独立现实终点，不能证明任何现实增益。",
        ],
    }


def _synthetic():
    # 3 人各有不同数量的重复观测。按行会把人多的人权重放大。
    rows = [("a", 1), ("a", 1), ("a", 1), ("b", 0), ("c", 0), ("c", 0)]
    by_unit = {}
    for unit, outcome in rows:
        if unit in by_unit and by_unit[unit] != outcome:
            raise AssertionError("同一单位出现冲突结局")
        by_unit[unit] = outcome
    row_rate = sum(outcome for _, outcome in rows) / len(rows)
    unit_rate = sum(by_unit.values()) / len(by_unit)
    result = {
        "selftest": "ok",
        "synthetic": True,
        "rows": len(rows),
        "unique_units": len(by_unit),
        "row_rate": row_rate,
        "unit_rate": unit_rate,
        "row_to_unit_ratio": len(rows) / len(by_unit),
        "rejected": 0,
    }
    if row_rate != 0.5 or unit_rate != 1 / 3 or result["row_to_unit_ratio"] != 2:
        raise AssertionError("重复单位加权自检失败")
    try:
        bad = rows + [("b", 1)]
        seen = {}
        for unit, outcome in bad:
            if unit in seen and seen[unit] != outcome:
                raise ValueError("同一单位结局冲突")
            seen[unit] = outcome
    except ValueError:
        result["rejected"] += 1
    else:
        raise AssertionError("未拒绝同一单位冲突结局")
    if result["rejected"] != 1:
        raise AssertionError("负例计数错误")
    source_rows = [("a", "source-1"), ("a", "source-2"),
                   ("b", "source-1"), ("c", "source-1"), ("c", "source-1")]
    sources_by_unit = defaultdict(set)
    for unit, source in source_rows:
        sources_by_unit[unit].add(source)
    source_hist = Counter(len(sources) for sources in sources_by_unit.values())
    result["source_overlap_units"] = sum(frequency for count, frequency in source_hist.items()
                                         if count > 1)
    if source_hist != Counter({1: 2, 2: 1}) or result["source_overlap_units"] != 1:
        raise AssertionError("来源交叉自检失败")
    return result


def main(argv=None):
    _utf8_stdout()
    parser = argparse.ArgumentParser(description="审计公开序列资料中的重复观测和有效独立单位")
    parser.add_argument("--input", type=Path, help="OULAD ZIP 文件")
    parser.add_argument("--selftest", action="store_true", help="运行合成重复单位自检")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)
    if args.selftest == (args.input is not None):
        parser.error("必须且只能指定 --selftest 或 --input")
    result = _synthetic() if args.selftest else audit_zip(args.input)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True,
                     indent=None if args.json else 2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
