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


def _present(row, field):
    value = row.get(field)
    return value not in (None, "")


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
    event_ids = [row.get("event_id") for row in rows if _present(row, "event_id")]
    result_hashes = [row.get("result_hash") for row in rows if _present(row, "result_hash")]
    hash_counts = Counter(result_hashes)
    outcome_rows = sum(_present(row, "outcome") for row in rows)
    verified_rows = sum(_present(row, "verified_on") for row in rows)
    identity_complete = sum(all(_present(row, field) for field in IDENTITY_FIELDS)
                            for row in rows)
    eligible_rows = sum(
        all(_present(row, field) for field in CORE_FIELDS + IDENTITY_FIELDS)
        for row in rows
    )
    missing_identity_fields = {
        field: sum(not _present(row, field) for row in rows)
        for field in IDENTITY_FIELDS
    }
    duplicate_identity_key_rows = {}
    for field in IDENTITY_KEYS:
        values = [row.get(field) for row in rows if _present(row, field)]
        counts = Counter(values)
        duplicate_identity_key_rows[field] = sum(count - 1 for count in counts.values()
                                                 if count > 1)
    outcomes_by_event = defaultdict(set)
    for row in rows:
        event_id = row.get("event_id")
        if _present(row, "event_id") and _present(row, "outcome"):
            outcomes_by_event[event_id].add(row["outcome"])
    conflicting_outcome_event_ids = sum(len(values) > 1 for values in outcomes_by_event.values())
    missing_timestamp_rows = sum(not _present(row, "timestamp") for row in rows)
    parsed_timestamps = []
    timestamp_parse_failures = 0
    for row in rows:
        if not _present(row, "timestamp"):
            continue
        parsed = _parse_timestamp(row["timestamp"])
        if parsed is None:
            timestamp_parse_failures += 1
        else:
            parsed_timestamps.append(parsed)
    timestamp_backsteps = sum(current < previous
                              for previous, current in zip(parsed_timestamps, parsed_timestamps[1:]))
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
        "readiness_scope": "字段完整性报告，不认证现实样本、事件唯一性或结局真实性",
        "required_identity_fields": list(IDENTITY_FIELDS),
        "interpretation": [
            "相同 result_hash 只能说明结构结果相同，不能证明是同一人或同一事件。",
            "没有 outcome 和 verified_on 的记录只能说明 Yi 曾运行，不能进入现实结局分析。",
            "没有稳定对象、事件、角色和来源字段时，不能判定代占、代录或重复观测关系。",
            "rows_ready_for_reality_audit 只表示必需字段齐全；重复键、冲突结局或时间异常仍须人工处理。",
        ],
    }


def _selftest():
    rows = [
        {"event_id": "", "timestamp": "2027-01-01T00:00:00Z", "question": "q", "result_hash": "h",
         "outcome": "", "verified_on": ""},
        {"event_id": "b", "timestamp": "2027-01-01T02:00:00Z", "question": "q", "result_hash": "h2",
         "outcome": "1", "verified_on": "v", **{field: field for field in IDENTITY_FIELDS}},
        {"event_id": "b", "timestamp": "2027-01-01T01:00:00Z", "question": "q", "result_hash": "h2",
         "outcome": "0", "verified_on": "v2", **{field: field + "-2" for field in IDENTITY_FIELDS}},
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
    if result["rows_ready_for_reality_audit"] != 2:
        raise AssertionError("现实核验资格自检失败")
    if result["missing_event_id_rows"] != 1 or result["duplicate_event_id_rows"] != 1:
        raise AssertionError("事件键异常自检失败")
    if result["conflicting_outcome_event_ids"] != 1 or result["timestamp_backsteps"] != 1:
        raise AssertionError("冲突结局或时间顺序自检失败")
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
