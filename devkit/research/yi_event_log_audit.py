"""审计 Yi 六爻运行日志是否具备现实核验所需的最小字段。

这个工具只检查日志完整性和事件身份字段，不调用排盘、分析或案例库，
也不把运行次数、结果哈希或古籍对齐分当作现实结局。

结局按协议的五态归一（`occurred`／`not_occurred`／`lost`／`unverifiable`／`pending`，
与 `devkit/research/forecast_audit.py` 的 `STATES` 同源）。只有前两态可折算 0／1 并进入
现实核验计数，其余三态一律记未知；核验时间是否合规也随状态判定，不能一律要求落在窗内。
"""

import argparse
from collections import Counter
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


CORE_FIELDS = ("event_id", "timestamp", "question", "result_hash", "outcome", "verified_on")
BASE_FIELDS = ("event_id", "timestamp", "question", "result_hash")
IDENTITY_FIELDS = (
    "person_key", "subject_key", "event_key", "role", "source", "sealed_at", "window_end",
)
IDENTITY_KEYS = ("person_key", "subject_key", "event_key")
RECEIPT_FIELD = "receipt"
RECEIPT_FIELDS = IDENTITY_FIELDS[:5] + ("result_hash",)
SHAPE_FIELDS = ("event_id", "question", "result_hash", "outcome")
RESOLVED_STATES = ("occurred", "not_occurred")
UNRESOLVED_STATES = ("lost", "unverifiable", "pending")
OUTCOME_STATES = RESOLVED_STATES + UNRESOLVED_STATES
BINARY_ALIASES = {"1": "occurred", "0": "not_occurred"}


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


def _outcome_state(value):
    """把日志的结局标签归一到协议五态；无法归一的返回 None（不猜、不当作已核）。

    整数 0／1 与字符串 "0"／"1" 是简写。布尔值不接收——协议明确结局不接受布尔值，
    它与 `forecast_audit.py` 的拒收口径一致。
    """
    if isinstance(value, str):
        label = value.strip()
        if label in OUTCOME_STATES:
            return label
        return BINARY_ALIASES.get(label)
    if isinstance(value, bool):
        return None
    if isinstance(value, int) and value in (0, 1):
        return "occurred" if value else "not_occurred"
    return None


def _receipt_payload(row):
    """返回单位收据绑定的稳定字段；缺任一字段时不猜收据。"""
    if not all(_present(row, field) for field in RECEIPT_FIELDS):
        return None
    return {field: row[field] for field in RECEIPT_FIELDS}


def _receipt_for(row):
    payload = _receipt_payload(row)
    if payload is None:
        return None
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True,
                     separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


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
    states = [_outcome_state(row.get("outcome")) if _present(row, "outcome") else None
              for row in rows]
    state_counts = Counter(state for state in states if state is not None)
    unrecognized_outcomes = Counter(
        json.dumps(row.get("outcome"), ensure_ascii=False, sort_keys=True)
        for row, state in zip(rows, states)
        if _present(row, "outcome") and state is None
    )
    time_fields = ("timestamp", "verified_on", "sealed_at", "window_end")
    parsed_by_field = {
        field: [_parse_timestamp(row.get(field)) for row in rows]
        for field in time_fields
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

    def _structural(index):
        """结构齐全：运行与身份字段都在，不预设结局是否已核。"""
        return all(_present(rows[index], field) for field in BASE_FIELDS + IDENTITY_FIELDS)

    def _resolved_in_window(index):
        """已判 0／1 且核验时间符合该状态的时间关系。"""
        state = states[index]
        if state not in RESOLVED_STATES or not _structural(index):
            return False
        if any(parsed_by_field[field][index] is None for field in time_fields):
            return False
        seal = parsed_by_field["sealed_at"][index]
        end = parsed_by_field["window_end"][index]
        verified = parsed_by_field["verified_on"][index]
        if not seal < end or verified < parsed_by_field["timestamp"][index]:
            return False
        if state == "occurred":
            return seal < verified <= end
        return verified >= end

    def _time_relations_ok(index):
        """无结局时也须成立的通用时间关系。"""
        seal = parsed_by_field["sealed_at"][index]
        end = parsed_by_field["window_end"][index]
        return seal is not None and end is not None and seal < end

    def _unknown_state_complete(index):
        """结构齐全、记未知但登记合规：可留在审计分母外，不可当已核结局。"""
        state = states[index]
        if state not in UNRESOLVED_STATES or not _structural(index):
            return False
        if parsed_by_field["timestamp"][index] is None or not _time_relations_ok(index):
            return False
        if state == "pending":
            return not _present(rows[index], "verified_on")
        verified = parsed_by_field["verified_on"][index]
        return verified is not None and verified >= parsed_by_field["window_end"][index]

    eligible_rows = sum(_resolved_in_window(i) for i in range(len(rows)))
    resolved_rows = sum(states[i] in RESOLVED_STATES and _structural(i)
                        for i in range(len(rows)))
    unresolved_complete_rows = sum(_unknown_state_complete(i) for i in range(len(rows)))
    unrecognized_rows = sum(_structural(i) and _present(rows[i], "outcome")
                            and states[i] is None for i in range(len(rows)))
    pending_with_verified_rows = sum(
        states[i] == "pending" and _present(rows[i], "verified_on") for i in range(len(rows))
    )
    occurred_outside_window_rows = sum(
        states[i] == "occurred"
        and parsed_by_field["sealed_at"][i] is not None
        and parsed_by_field["verified_on"][i] is not None
        and parsed_by_field["window_end"][i] is not None
        and not (parsed_by_field["sealed_at"][i] < parsed_by_field["verified_on"][i]
                 <= parsed_by_field["window_end"][i])
        for i in range(len(rows))
    )
    resolved_before_window_end_rows = sum(
        states[i] in ("not_occurred", "lost", "unverifiable")
        and parsed_by_field["verified_on"][i] is not None
        and parsed_by_field["window_end"][i] is not None
        and parsed_by_field["verified_on"][i] < parsed_by_field["window_end"][i]
        for i in range(len(rows))
    )
    window_derivable_rows = sum(
        (not _present(row, "sealed_at") or not _present(row, "window_end"))
        and isinstance(row.get("yingqi_window_days"), int)
        and not isinstance(row.get("yingqi_window_days"), bool)
        and row["yingqi_window_days"] > 0
        for row in rows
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
    receipt_payloads = [_receipt_payload(row) for row in rows]
    receipt_expected = [_receipt_for(row) for row in rows]
    receipt_values = [_key(row.get(RECEIPT_FIELD)) for row in rows
                      if _present(row, RECEIPT_FIELD)]
    receipt_counts = Counter(receipt_values)
    receipt_rows = sum(payload is not None for payload in receipt_payloads)
    missing_receipt_rows = sum(payload is not None and not _present(row, RECEIPT_FIELD)
                               for row, payload in zip(rows, receipt_payloads))
    invalid_receipt_rows = sum(
        _present(row, RECEIPT_FIELD) and expected is not None
        and row[RECEIPT_FIELD] != expected
        for row, expected in zip(rows, receipt_expected))
    receipt_format_rows = sum(
        _present(row, RECEIPT_FIELD)
        and (not isinstance(row[RECEIPT_FIELD], str)
             or len(row[RECEIPT_FIELD]) != 64
             or any(ch not in "0123456789abcdef" for ch in row[RECEIPT_FIELD]))
        for row in rows)
    duplicate_receipt_rows = sum(count - 1 for count in receipt_counts.values()
                                 if count > 1)
    subject_event_values = [(_key(row.get("subject_key")), _key(row.get("event_key")))
                            for row in rows
                            if _present(row, "subject_key") and _present(row, "event_key")]
    subject_event_counts = Counter(subject_event_values)
    duplicate_subject_event_rows = sum(count - 1 for count in subject_event_counts.values()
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
        "outcome_states": dict(state_counts),
        "unrecognized_outcome_values": sorted(unrecognized_outcomes),
        "rows_with_outcome": outcome_rows,
        "rows_with_verified_on": verified_rows,
        "rows_with_identity_fields": identity_complete,
        "rows_with_resolvable_outcome": resolved_rows,
        "rows_ready_for_reality_audit": eligible_rows,
        "rows_complete_but_unresolved": unresolved_complete_rows,
        "rows_complete_unrecognized_outcome": unrecognized_rows,
        "rows_resolved_but_time_invalid": resolved_rows - eligible_rows,
        "pending_with_verified_on_rows": pending_with_verified_rows,
        "occurred_resolved_outside_window_rows": occurred_outside_window_rows,
        "resolved_before_window_end_rows": resolved_before_window_end_rows,
        "window_derivable_rows": window_derivable_rows,
        "missing_identity_fields": missing_identity_fields,
        "duplicate_identity_key_rows": duplicate_identity_key_rows,
        "receipt_rows": receipt_rows,
        "missing_receipt_rows": missing_receipt_rows,
        "invalid_receipt_rows": invalid_receipt_rows,
        "receipt_format_rows": receipt_format_rows,
        "unique_receipts": len(receipt_counts),
        "duplicate_receipt_rows": duplicate_receipt_rows,
        "duplicate_subject_event_rows": duplicate_subject_event_rows,
        "conflicting_outcome_event_ids": conflicting_outcome_event_ids,
        "missing_timestamp_rows": missing_timestamp_rows,
        "timestamp_parse_failures": timestamp_parse_failures,
        "timestamp_backsteps": timestamp_backsteps,
        "verified_before_timestamp_rows": verified_before_timestamp_rows,
        "sealed_after_window_rows": sealed_after_window_rows,
        "timestamp_backsteps_adjacent": timestamp_backsteps_adjacent,
        "timestamp_backsteps_after_invalid": timestamp_backsteps_after_invalid,
        "blank_field_rows": blank_field_rows,
        "readiness_scope": "字段完整性报告，不认证现实样本、事件唯一性或结局真实性",
        "required_identity_fields": list(IDENTITY_FIELDS),
        "required_outcome_states": list(OUTCOME_STATES),
        "interpretation": [
            "相同 result_hash 只能说明结构结果相同，不能证明是同一人或同一事件。",
            "没有 outcome 和 verified_on 的记录只能说明 Yi 曾运行，不能进入现实结局分析。",
            "没有稳定对象、事件、角色和来源字段时，不能判定代占、代录或重复观测关系。",
            "receipt 是由 person_key、subject_key、event_key、role、source、result_hash 的规范 JSON 计算的 SHA-256；"
            "缺收据、伪造收据或重复 subject_key/event_key 只作结构异常，不自动合并或删除记录。",
            "lost、unverifiable、pending 记未知，只登记 completeness，不计入 rows_ready_for_reality_audit；"
            "否则失联与未回填记录会把现实分母虚增。",
            "occurred 的核验时间须落在 (sealed_at, window_end]；not_occurred、lost、unverifiable "
            "记窗末或之后；pending 不得携带核验时间。一律要求落在窗内会把合规的未发生记录误报为异常。",
            "yingqi_window_days 只说明窗口可按逐题期限推算，不等于预注册窗口；审计不自动补 window_end。",
            "rows_ready_for_reality_audit 还要求时间字段可解析且满足核验时间不早于运行时间、封存时间早于窗口结束；"
            "重复键、冲突结局、字段形状或其他异常仍须人工处理。",
        ],
    }


def _complete_row(state, event, *, sealed="2027-01-02T00:00:00Z",
                  end="2027-01-02T05:00:00Z", verified="2027-01-02T06:00:00Z"):
    """自检夹具：结构齐全的一行，只改结局状态、事件号与三个时间。"""
    row = {"event_id": event, "timestamp": "2027-01-02T01:00:00Z", "question": "q",
           "result_hash": "h-" + event, "outcome": state, "verified_on": verified}
    row.update({field: field + "-" + event for field in IDENTITY_FIELDS})
    row["sealed_at"], row["window_end"] = sealed, end
    return row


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
    if result["field_shape_violations"]["event_id"] != 0:
        raise AssertionError("字段形状正例自检失败")
    if result["outcome_states"] != {"occurred": 1, "not_occurred": 1}:
        raise AssertionError("0／1 简写未归一为两态")
    # 第二条：not_occurred 的核验时间早于窗末，属于时间关系矛盾，不得计入已核可验。
    if result["resolved_before_window_end_rows"] != 1:
        raise AssertionError("未发生记录早于窗末核定未被披露")
    if result["rows_resolved_but_time_invalid"] != 1:
        raise AssertionError("已判 0／1 但时间不合规的行未分开计数")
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
    # 负例自证：这 11 行结构齐全，若把「有 outcome」当作已核，ready 会虚增到 6。
    state_rows = [
        _complete_row("lost", "lost1"),
        _complete_row("pending", "pend1", verified=""),
        _complete_row("unverifiable", "unv1"),
        _complete_row("unknown", "unk1"),
        _complete_row(True, "bool1"),
        _complete_row("pending", "pend2"),
        _complete_row("occurred", "occ-edge", verified="2027-01-02T05:00:00Z"),
        _complete_row("not_occurred", "neg-edge", verified="2027-01-02T05:00:00Z"),
        _complete_row("occurred", "occ-late", verified="2027-01-02T07:00:00Z"),
        _complete_row("1", "bin1", verified="2027-01-02T04:00:00Z"),
        {"event_id": "derive1", "timestamp": "2027-01-02T01:00:00Z", "question": "q",
         "result_hash": "h-derive", "outcome": "occurred",
         "verified_on": "2027-01-02T04:00:00Z", "yingqi_window_days": 6},
    ]
    with TemporaryDirectory(prefix="yi-event-log-audit-states-") as directory:
        state_path = Path(directory) / "states.jsonl"
        state_path.write_text("\n".join(json.dumps(row, ensure_ascii=False) for row in state_rows) + "\n",
                              encoding="utf-8")
        state_result = audit(state_path)
    if state_result["rows_ready_for_reality_audit"] != 3:
        raise AssertionError("已核可验只应计入 occurred／not_occurred 且时间合规的三行")
    if state_result["rows_complete_but_unresolved"] != 3:
        raise AssertionError("lost／unverifiable／pending 未单列为结构齐全但未定")
    if state_result["rows_complete_unrecognized_outcome"] != 2:
        raise AssertionError("未识别结局标签或布尔值未单列")
    if "unknown" not in "".join(state_result["unrecognized_outcome_values"]):
        raise AssertionError("未识别结局的原值未披露")
    if state_result["pending_with_verified_on_rows"] != 1:
        raise AssertionError("pending 携带核验时间未被判为矛盾")
    if state_result["occurred_resolved_outside_window_rows"] != 1:
        raise AssertionError("occurred 核定时间越出窗末未被披露")
    if state_result["resolved_before_window_end_rows"] != 0:
        raise AssertionError("状态时间关系正例误报")
    if state_result["window_derivable_rows"] != 1:
        raise AssertionError("只有逐题期限的行未单列")
    if _parse_timestamp("2027-01-01T00:00:00") is not None:
        raise AssertionError("无时区时间未被拒绝")
    # 收据负例：同一 subject/event 的重复行、漏收据和伪造收据必须分别披露。
    receipt_base = _complete_row("pending", "receipt-1", verified="")
    receipt_base.update(person_key="person-1", subject_key="subject-1", event_key="event-1",
                        role="asker", source="test")
    receipt_base[RECEIPT_FIELD] = _receipt_for(receipt_base)
    receipt_duplicate = dict(receipt_base)
    receipt_missing = _complete_row("pending", "receipt-2", verified="")
    receipt_missing.update(person_key="person-2", subject_key="subject-2", event_key="event-2",
                           role="asker", source="test")
    receipt_tampered = dict(receipt_missing, event_id="receipt-3", event_key="event-3",
                            result_hash="h-receipt-3", receipt="0" * 64)
    with TemporaryDirectory(prefix="yi-event-log-audit-receipts-") as directory:
        receipt_path = Path(directory) / "receipts.jsonl"
        receipt_path.write_text("\n".join(json.dumps(row, ensure_ascii=False)
                                             for row in (receipt_base, receipt_duplicate,
                                                         receipt_missing, receipt_tampered)) + "\n",
                               encoding="utf-8")
        receipt_result = audit(receipt_path)
    if receipt_result["receipt_rows"] != 4:
        raise AssertionError("完整身份行未进入收据分母")
    if receipt_result["missing_receipt_rows"] != 1:
        raise AssertionError("漏收据未被披露")
    if receipt_result["invalid_receipt_rows"] != 1 or receipt_result["receipt_format_rows"] != 0:
        raise AssertionError("伪造收据未被披露")
    if receipt_result["duplicate_receipt_rows"] != 1 or receipt_result["duplicate_subject_event_rows"] != 1:
        raise AssertionError("subject/event 重复未被披露")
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
