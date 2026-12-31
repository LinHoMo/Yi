"""背景对照、预测审计与配对复核共用的研究输入契约。"""
from datetime import datetime, timezone
import json
from math import isfinite
from pathlib import Path
import re


GROUP = ("subject", "topic", "version")
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
                 r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    require(isinstance(value, str) and ISO.fullmatch(value), "须提供带时区的 ISO 时间")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("无效日期或时间") from exc


def loads(text, *, background=False):
    """两表都拒绝重复键和非有限数。只有背景特征表允许有限浮点数。"""
    def unique(items):
        result = dict(items)
        require(len(result) == len(items), "重复 JSON 键" if background else "JSON 键重复")
        return result

    def number(token):
        require(background, "不接受浮点数或非有限数")
        value = float(token)
        require(isfinite(value), "非有限数")
        return value

    return json.loads(text, object_pairs_hook=unique, parse_float=number, parse_constant=number)


def read_study(path, *, background=False):
    return loads(Path(path).read_text(encoding="utf-8-sig"), background=background)


def valid_name(value, *, printable=False):
    return (isinstance(value, str) and bool(value) and value == value.strip()
            and (not printable or value.isprintable()))


def binary(value):
    return type(value) is int and value in (0, 1)


def check_analysis(analysis, versions):
    """仅核验送入研究的事前结构。禁止把无版本精简投影与具名版本混算。"""
    require(type(analysis) is dict, "分析须为对象")
    pending = [analysis]
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            require(not any(isinstance(k, str) and k.replace("_", "").casefold() in OBSERVATION_KEYS
                            for k in value), "分析混入核验状态或结局")
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    if "lineage" not in analysis and "rule_set_version" not in analysis:
        versions.add(None)
    else:
        lineage = analysis.get("lineage")
        keys = ("engine_revision", "rule_set_version", "sources_revision")
        require(isinstance(lineage, dict) and all(valid_name(lineage.get(k), printable=True) for k in keys)
                and analysis.get("rule_set_version", lineage["rule_set_version"]) == lineage["rule_set_version"],
                "原盘版本字段不完整或相互冲突")
        versions.add(tuple(lineage[k] for k in keys))
    require(len(versions) == 1, "原盘的引擎、规则或书源版本混用")


OBSERVATION_KEYS = frozenset(("outcome", "observedat", "firstreplyat", "followeduntil",
                              "resolvedat", "state", "receipt"))


def checked_rows(rows, label, schema, group, seen, *, background=False):
    """逐行核对字段和独立单位。背景表可整体省略分组字段，提供时必须与顶层一致。"""
    require(isinstance(rows, list) and rows, f"{label} 须为非空数组")
    allowed = (schema, schema.union(GROUP)) if background else (schema,)
    for index, row in enumerate(rows):
        where = f"{label}[{index}] "
        require(isinstance(row, dict) and set(row) in allowed, where + "字段缺失或多余")
        require(all(row.get(k, group[k]) == group[k] for k in GROUP),
                where + ("跨科、专题或版本" if background else "跨科、跨专题或跨版本"))
        uid = row["unit_id"]
        require(valid_name(uid, printable=background) and uid not in seen,
                where + ("单位无效或重复" if background else "独立单位标识无效或重复"))
        seen.add(uid)
        yield where, row


def history_summary(n, positives):
    return dict(n=n, positives=positives, rate=positives / n, majority=int(2 * positives >= n))


def print_report(result, compact):
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=None if compact else 2))


def check_rejection(function, *args, **kwargs):
    """仅统计自检中确实触发 ValueError 的负例，其余异常原样抛出。"""
    try:
        function(*args, **kwargs)
    except ValueError:
        return 1
    raise AssertionError(f"{function.__name__} 未拒绝合成负例")
