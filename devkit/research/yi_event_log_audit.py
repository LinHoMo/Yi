"""审计 Yi 六爻运行日志是否具备现实核验所需的最小字段。

这个工具只检查日志完整性和事件身份字段，不调用排盘、分析或案例库，
也不把运行次数、结果哈希或古籍对齐分当作现实结局。
"""

import argparse
from collections import Counter
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


CORE_FIELDS = ("event_id", "timestamp", "question", "result_hash", "outcome", "verified_on")
IDENTITY_FIELDS = (
    "person_key", "subject_key", "event_key", "role", "source", "sealed_at", "window_end",
)
IDENTITY_KEYS = ("person_key", "subject_key", "event_key")
SHAPE_FIELDS = ("event_id", "question", "result_hash", "outcome")


def _present(row, field):
    value = row.get(field)
    return value is not None and (not isinstance(value, str) or bool(value.strip()))


def _key(value):
    """为异常的 JSON 数组/对象提供可计数键，审计不能因坏字段崩溃。"""
    try:
        hash(value)
        return value
    except TypeError:
        return ("json", json.dumps(value, ensure_ascii=False, sort_keys=True))


def _parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _utf8_stdout():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="strict")


def _read(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError(f"输入日志不存在: {path}")
    rows = []
    malformed = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            malformed += 1
            continue
        if not isinstance(row, dict):
            malformed += 1
            continue
        rows.append(row)
    return rows, malformed


def audit(path):
    rows, malformed = _read(path)
    event_ids = [_key(row.get("event_id")) for row in rows if _present(row, "event_id")]
    result_hashes = [_key(row.get("result_hash")) for row in rows if _present(row, "result_hash")]
    hash_counts = Counter(result_hashes)
    field_shape_violations = {
        field: sum(_present(row, field)
                   and not isinstance(row.get(field), (str, int, float, bool))
                   for row in rows)
        for field in SHAPE_FIELDS
    }
    outcome_types = Counter(type(row.get("outcome")).__name__
                            for row in rows if _present(row, "outcome"))
    outcome_value_counts = Counter(
        json.dumps(row["outcome"], ensure_ascii=False, sort_keys=True)
        for row in rows if _present(row, "outcome")
    )
    outcome_rows = sum(_present(row, "outcome") for row in rows)
    verified_rows = sum(_present(row, "verified_on") for row in rows)
    identity_complete = sum(all(_present(row, field) for field in IDENTITY_FIELDS)
                            for row in rows)
    parsed_by_field = {
        field: [_parse_timestamp(row.get(field)) for row in rows]
        for field in ("timestamp", "verified_on", "sealed_at", "window_end")
    }
    verified_before_timestamp_rows = sum(
        parsed_by_field["timestamp"][i] is not None
        and parsed_by_field["verified_on"][i] is not None
        and parsed_by_field["verified_on"][i] < parsed_by_field["timestamp"][i]
        for i in range(len(rows))
    )
    sealed_after_window_rows = sum(
        parsed_by_field["sealed_at"][i] is not None
        and parsed_by_field["window_end"][i] is not None
        and parsed_by_field["sealed_at"][i] >= parsed_by_field["window_end"][i]
        for i in range(len(rows))
    )
    verified_after_window_rows = sum(
        parsed_by_field["verified_on"][i] is not None
        and parsed_by_field["window_end"][i] is not None
        and parsed_by_field["verified_on"][i] > parsed_by_field["window_end"][i]
        for i in range(len(rows))
    )
    eligible_rows = sum(
        all(_present(row, field) for field in CORE_FIELDS + IDENTITY_FIELDS)
        and all(parsed_by_field[field][i] is not None
                for field in ("timestamp", "verified_on", "sealed_at", "window_end"))
        and parsed_by_field["verified_on"][i] >= parsed_by_field["timestamp"][i]
        and parsed_by_field["sealed_at"][i] < parsed_by_field["window_end"][i]
        for i, row in enumerate(rows)
    )
    missing_identity_fields = {
        field: sum(not _present(row, field) for row in rows)
        for field in IDENTITY_FIELDS
    }
    blank_field_rows = {
        field: sum(isinstance(row.get(field), str) and not row[field].strip() for row in rows)
        for field in CORE_FIELDS + IDENTITY_FIELDS
    }
    duplicate_identity_key_rows = {}
    for field in IDENTITY_KEYS:
        values = [_key(row.get(field)) for row in rows if _present(row, field)]
        counts = Counter(values)
        duplicate_identity_key_rows[field] = sum(count - 1 for count in counts.values()
                                                 if count > 1)
    outcomes_by_event = defaultdict(set)
    for row in rows:
        event_id = _key(row.get("event_id"))
        if _present(row, "event_id") and _present(row, "outcome"):
            outcomes_by_event[event_id].add(_key(row["outcome"]))
    conflicting_outcome_event_ids = sum(len(values) > 1 for values in outcomes_by_event.values())
    missing_timestamp_rows = sum(not _present(row, "timestamp") for row in rows)
    timestamp_parse_failures = sum(
        _present(row, "timestamp") and parsed_by_field["timestamp"][i] is None
        for i, row in enumerate(rows)
    )
    timestamp_points = [(i, parsed_by_field["timestamp"][i])
                        for i in range(len(rows)) if parsed_by_field["timestamp"][i] is not None]
    timestamp_backsteps_adjacent = sum(
        current < previous and current_index == previous_index + 1
        for (previous_index, previous), (current_index, current)
        in zip(timestamp_points, timestamp_points[1:])
    )
    timestamp_backsteps_after_invalid = sum(
        current < previous and current_index > previous_index + 1
        for (previous_index, previous), (current_index, current)
        in zip(timestamp_points, timestamp_points[1:])
    )
    timestamp_backsteps = timestamp_backsteps_adjacent + timestamp_backsteps_after_invalid
    return {
        "kind": "yi_event_log_readiness_audit",
        "input_name": Path(path).name,
        "rows": len(rows),
        "malformed_rows": malformed,
        "unique_event_ids": len(set(event_ids)),
        "duplicate_event_id_rows": len(event_ids) - len(set(event_ids)),
        "missing_event_id_rows": sum(not _present(row, "event_id") for row in rows),
        "unique_result_hashes": len(hash_counts),
        "duplicate_result_hash_rows": sum(count - 1 for count in hash_counts.values()),
        "field_shape_violations": field_shape_violations,
        "outcome_types": dict(outcome_types),
        "outcome_value_counts": dict(outcome_value_counts),
        "rows_with_outcome": outcome_rows,
        "rows_with_verified_on": verified_rows,
        "rows_with_identity_fields": identity_complete,
        "rows_ready_for_reality_audit": eligible_rows,
        "missing_identity_fields": missing_identity_fields,
        "duplicate_identity_key_rows": duplicate_identity_key_rows,
        "conflicting_outcome_event_ids": conflicting_outcome_event_ids,
        "missing_timestamp_rows": missing_timestamp_rows,
        "timestamp_parse_failures": timestamp_parse_failures,
        "timestamp_backsteps": timestamp_backsteps,
        "verified_before_timestamp_rows": verified_before_timestamp_rows,
        "sealed_after_window_rows": sealed_after_window_rows,
        "verified_after_window_rows": verified_after_window_rows,
        "timestamp_backsteps_adjacent": timestamp_backsteps_adjacent,
        "timestamp_backsteps_after_invalid": timestamp_backsteps_after_invalid,
        "blank_field_rows": blank_field_rows,
        "readiness_scope": "字段完整性报告，不认证现实样本、事件唯一性或结局真实性",
        "required_identity_fields": list(IDENTITY_FIELDS),
        "interpretation": [
            "相同 result_hash 只能说明结构结果相同，不能证明是同一人或同一事件。",
            "没有 outcome 和 verified_on 的记录只能说明 Yi 曾运行，不能进入现实结局分析。",
            "没有稳定对象、事件、角色和来源字段时，不能判定代占、代录或重复观测关系。",
            "rows_ready_for_reality_audit 还要求时间字段可解析且满足核验时间不早于运行时间、封存时间早于窗口结束；重复键、冲突结局、字段形状或其他异常仍须人工处理。",
        ],
    }


def _selftest():
    rows = [
        {"event_id": "", "timestamp": "2027-01-01T00:00:00Z", "question": "q", "result_hash": "h",
         "outcome": "", "verified_on": ""},
        {"event_id": "b", "timestamp": "2027-01-01T02:00:00Z", "question": "q", "result_hash": "h2",
         "outcome": "1", "verified_on": "2027-01-01T03:00:00Z",
         **{field: ("2027-01-01T00:00:00Z" if field == "sealed_at"
                   else "2027-01-01T05:00:00Z" if field == "window_end"
                   else field) for field in IDENTITY_FIELDS}},
        {"event_id": "b", "timestamp": "2027-01-01T01:00:00Z", "question": "q", "result_hash": "h2",
         "outcome": "0", "verified_on": "2027-01-01T00:30:00Z",
         **{field: ("2027-01-01T04:00:00Z" if field == "sealed_at"
                   else "2027-01-01T03:00:00Z" if field == "window_end"
                   else field + "-2") for field in IDENTITY_FIELDS}},
    ]
    with TemporaryDirectory(prefix="yi-event-log-audit-") as directory:
        path = Path(directory) / "selftest.jsonl"
        path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
                        encoding="utf-8")
        result = audit(path)
    if result["rows"] != 3 or result["unique_result_hashes"] != 2:
        raise AssertionError("基本计数自检失败")
    if result["rows_with_outcome"] != 2 or result["rows_with_identity_fields"] != 2:
        raise AssertionError("字段完整性自检失败")
    if result["rows_ready_for_reality_audit"] != 1:
        raise AssertionError("现实核验资格自检失败")
    if result["missing_event_id_rows"] != 1 or result["duplicate_event_id_rows"] != 1:
        raise AssertionError("事件键异常自检失败")
    if result["conflicting_outcome_event_ids"] != 1 or result["timestamp_backsteps"] != 1:
        raise AssertionError("冲突结局或时间顺序自检失败")
    if result["blank_field_rows"]["event_id"] != 1:
        raise AssertionError("空白字段未按缺失处理")
    if result["verified_before_timestamp_rows"] != 1 or result["sealed_after_window_rows"] != 1:
        raise AssertionError("时间字段先后关系自检失败")
    if result["verified_after_window_rows"] != 0 or result["field_shape_violations"]["event_id"] != 0:
        raise AssertionError("窗口或字段形状正例自检失败")
    shape_rows = [dict(rows[1], event_id=["bad"], outcome={"bad": True})]
    with TemporaryDirectory(prefix="yi-event-log-audit-shape-") as directory:
        shape_path = Path(directory) / "shape.jsonl"
        shape_path.write_text(json.dumps(shape_rows[0], ensure_ascii=False) + "\n", encoding="utf-8")
        shape_result = audit(shape_path)
    if shape_result["field_shape_violations"]["event_id"] != 1 \
            or shape_result["field_shape_violations"]["outcome"] != 1:
        raise AssertionError("非标量字段形状未被披露")
    invalid_rows = [
        {"timestamp": "2027-01-01T02:00:00Z"},
        {"timestamp": "bad"},
        {"timestamp": "2027-01-01T01:00:00Z"},
    ]
    with TemporaryDirectory(prefix="yi-event-log-audit-order-") as directory:
        order_path = Path(directory) / "order.jsonl"
        order_path.write_text("\n".join(json.dumps(row) for row in invalid_rows) + "\n", encoding="utf-8")
        order_result = audit(order_path)
    if order_result["timestamp_backsteps_adjacent"] != 0 \
            or order_result["timestamp_backsteps_after_invalid"] != 1:
        raise AssertionError("无效时间后的倒序未分开披露")
    if _parse_timestamp("2027-01-01T00:00:00") is not None:
        raise AssertionError("无时区时间未被拒绝")
    return {"selftest": "ok", **result}


def main(argv=None):
    _utf8_stdout()
    parser = argparse.ArgumentParser(description="审计 Yi 六爻日志的现实核验字段")
    parser.add_argument("--input", type=Path, help="JSONL 运行日志")
    parser.add_argument("--selftest", action="store_true", help="运行临时合成自检")
    parser.add_argument("--json", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args(argv)
    if args.selftest == (args.input is not None):
        parser.error("必须且只能指定 --selftest 或 --input")
    result = _selftest() if args.selftest else audit(args.input)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True,
                     indent=None if args.json else 2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
