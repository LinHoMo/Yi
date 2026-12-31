"""八字结课试验的候选结构量。只校验传入的 analyze 对象，不读文件或结局。"""
import argparse
from datetime import datetime, timedelta
import json
import math
import sys

FEATURES = ("bazi_support", "bazi_drain")
_PILLARS = ("year", "month", "day", "hour")
_RULES = "bazi.rules@521691825867"
_NOTICES = {
    "DAYUN_SKIPPED_NO_GENDER": ("caution", "dayun"),
    "XIANG_LAYER_SKIPPED": ("notice", "xiang"),
    "ENGINE_REVISION_UNKNOWN": ("notice", "lineage.engine_revision"),
    "SOURCES_REVISION_UNKNOWN": ("notice", "lineage.sources_revision"),
}


class _Abstain(Exception):
    pass


def _require(ok, reason):
    if not ok:
        raise _Abstain(reason)


def _minute(value):
    _require(type(value) is str and len(value) == 16, "invalid_datetime")
    dt = datetime.fromisoformat(value)
    _require(dt.isoformat(" ", timespec="minutes") == value, "invalid_datetime")
    _require(1900 <= dt.year <= 2100, "outside_table")
    return dt


def _unconverted_clock(block):
    """精简盘可能把时钟字段移到外层。仅检查已知时钟声明，不扫描叙述和其他元数据。"""
    for key in ("time_input", "time_base", "tz", "timezone", "utc_offset", "utcoffset_min",
                "standard_offset_min", "longitude", "dst_fold", "instant_utc",
                "instant_beijing_datetime", "local_standard_datetime"):
        if block.get(key) is not None:  # UTC+0、经度 0 也是显式输入。
            return False
    sun, dst = block.get("true_sun"), block.get("dst_min")
    return (sun is None or sun is False) and (dst is None or type(dst) is int and dst == 0)


def _check_input(a):
    p = a["profile"]
    _require(a["discipline"] == "bazi" and p["id"] == "bazi.profile.engine_default"
             and p["implemented"] is True and p["source"] in ("default", "explicit")
             and a["rule_set_version"] == a["lineage"]["rule_set_version"] == _RULES,
             "unsupported_profile")
    b, s, c = a["birth"], a["input_status"], a["calendar_policy"]
    _require(s["time_precision"] == "minute" and b["datetime_source"] == "datetime",
             "time_precision")
    _require("time_input" not in a and b["longitude"] is None and s["date_calendar"] == "solar"
             and all(_unconverted_clock(block) for block in (a, b, c))
             and c["boundary"] == c["instant_caliber"] == "instant" and c["zi_hour"] == "same-day",
             "unsupported_clock")
    dt = _minute(b["datetime"])
    _require(s["birth_date"] == b["datetime"][:10] and s["representative_time"] == b["datetime"][11:],
             "time_mismatch")
    # near_midnight 指所据节的交节时刻，不能替代出生钟面检查。
    _require(dt.hour not in (23, 0) and s["representative_time"] != "22:59", "day_boundary")
    _require(c["boundary_certainty"] == "certain" and c["boundary_ambiguities"] == []
             and s.get("boundary_fields", []) == [], "term_boundary")
    m = c["moment"]
    _require(m["solar_term_precision"] == "table" and m["solar_term_warning"] is None,
             "outside_table")
    _require(m["boundary"] == "instant" and m["near_midnight"] is False
             and _minute(m["li_chun_instant"]).year == dt.year
             and timedelta(0) < dt - _minute(m["month_jie_instant"]) < timedelta(days=33),
             "term_boundary")
    _require(s["requires_confirmation"] is False and s["candidates"] == s["limits"]
             == s["unavailable_outputs"] == [], "incomplete_input")
    for name in _PILLARS:
        col = a["pillars"][name]
        _require(all(type(col[k]) is str and len(col[k]) == 1 and col[k].isalpha()
                     for k in ("stem", "branch"))
                 and col["stem"] + col["branch"] == col["ganzhi"] == a["chart_summary"]["四柱"][name],
                 "invalid_pillars")
    _require(s["hour_branch"] == a["pillars"]["hour"]["branch"], "time_mismatch")
    notices = s["warnings"]
    _require(type(notices) is list and len(notices) == 1
             and notices[0]["code"] == "zi_policy_explicit" and notices[0]["severity"] == "low"
             and notices[0]["allow_continue"] is True
             and notices[0]["affected_fields"] == ["pillars.day", "pillars.hour"], "input_warning")
    _require(type(a["warnings"]) is list, "analysis_warning")
    for w in a["warnings"]:
        _require(_NOTICES.get(w["code"]) == (w["severity"], w["evidence"])
                 and w.get("affected_fields", []) == [] and w.get("allow_continue", True) is True,
                 "analysis_warning")


def _number(value):
    _require(type(value) in (int, float) and -32 <= value <= 32 and math.isfinite(value),
             "invalid_score")
    return value


def _components(a):
    s, c = a["strength"], a["conclusion"]
    _require(type(c["strength"]) is str and c["strength"] == s["strength"]
             and s["strength"] and s.get("available", True) is True
             and not c.get("undetermined_reason") and not c.get("candidates"), "unavailable")
    # 复核已有明细与小计，不从柱名重新推演十神、月令或合局。
    decree = _number(s["decree_bonus"])
    _require(abs(decree) == 1.2 and type(s["details"]) is list and 4 <= len(s["details"]) <= 12,
             "invalid_details")
    support, drain = max(decree, 0), max(-decree, 0)
    layers = {name: [] for name in _PILLARS}
    for item in s["details"]:
        layers[item["pillar"]].append(item["layer"])
        weight = _number(item["w"])
        _require(weight in (0.25, 0.5, 1.0), "invalid_details")
        if item["role"] in ("印", "比劫"):
            support += weight
        else:
            _require(item["role"] in ("官杀", "食伤", "财"), "invalid_details")
            drain += weight
    for group in layers.values():
        _require(group and group == ["本气", "中气", "余气"][:len(group)], "invalid_details")
    x, y = _number(s["sheng_fu"]), _number(s["ke_xie_hao"])
    _require((x, y) == (round(support, 2), round(drain, 2)), "inconsistent_totals")
    bonus = s["ju_bonus"]
    items = bonus["items"]
    _require(type(items) is list and len(items) <= 8 and all(_number(i["w"]) == 2 for i in items)
             and _number(bonus["total"]) == 2 * len(items), "invalid_bonus")
    _require(_number(s["strength_score"]) == _number(c["strength_score"])
             == round(x - y + bonus["total"], 2), "inconsistent_score")
    return dict(zip(FEATURES, (x, y)))


def extract(analysis: dict) -> dict:
    """逐行返回候选特征或弃权短码。只访问结构证据，不推断事件方向。"""
    try:
        _require(type(analysis) is dict, "malformed")
        _check_input(analysis)
        return {"status": "ok", "reason": "ok", "x": _components(analysis)}
    except _Abstain as exc:
        reason = str(exc)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        reason = "malformed"
    return {"status": "abstain", "reason": reason, "x": None}


def fixture_analysis() -> dict:
    """合成 2000-06-15 12:30 的 analyze 输出投影。每次构造独立对象。"""
    gz = dict(zip(_PILLARS, ("庚辰", "壬午", "甲辰", "庚午")))
    details = []
    for name in _PILLARS:
        if name in ("year", "day"):
            details.extend([
                dict(pillar=name, god="偏财", role="财", layer="本气", w=1.0),
                dict(pillar=name, god="劫财", role="比劫", layer="中气", w=0.25, root_stage="衰"),
                dict(pillar=name, god="正印", role="印", layer="余气", w=0.25),
            ])
        else:
            details.extend([dict(pillar=name, god="伤官", role="食伤", layer="本气", w=1.0),
                            dict(pillar=name, god="正财", role="财", layer="中气", w=0.5)])
    return {
        "discipline": "bazi", "rule_set_version": _RULES,
        "lineage": {"engine_revision": "29b3780", "rule_set_version": _RULES,
                    "sources_revision": "bazi.sources@e9fda38cd54b"},
        "profile": {"id": "bazi.profile.engine_default", "implemented": True, "source": "default"},
        "birth": {"datetime": "2000-06-15 12:30", "datetime_source": "datetime",
                  "gender": None, "longitude": None},
        "pillars": {k: dict(ganzhi=v, stem=v[0], branch=v[1]) for k, v in gz.items()},
        "chart_summary": {"四柱": gz},
        "input_status": {
            "date_calendar": "solar", "time_precision": "minute", "birth_date": "2000-06-15",
            "representative_time": "12:30", "hour_branch": "午", "requires_confirmation": False,
            "candidates": [], "limits": [], "unavailable_outputs": [],
            "warnings": [dict(code="zi_policy_explicit", severity="low", allow_continue=True,
                              affected_fields=["pillars.day", "pillars.hour"])],
        },
        "calendar_policy": {
            "boundary": "instant", "instant_caliber": "instant", "zi_hour": "same-day",
            "boundary_certainty": "certain", "boundary_ambiguities": [],
            "moment": {"boundary": "instant", "near_midnight": False, "day_of_jie": False,
                       "month_of_jie": "芒种", "month_jie_instant": "2000-06-05 16:58",
                       "li_chun_instant": "2000-02-04 20:40", "solar_term_precision": "table",
                       "solar_term_warning": None},
        },
        "warnings": [dict(code="DAYUN_SKIPPED_NO_GENDER", severity="caution", evidence="dayun")],
        "strength": {"strength": "偏弱", "strength_score": -5.2, "details": details,
                     "decree_bonus": -1.2, "sheng_fu": 1.0, "ke_xie_hao": 6.2,
                     "ju_bonus": {"total": 0.0, "items": []}},
        "conclusion": {"strength": "偏弱", "strength_score": -5.2},
    }


def selftest() -> dict:
    good = fixture_analysis()
    result = extract(good)
    if result != {"status": "ok", "reason": "ok", "x": dict(bazi_support=1.0, bazi_drain=6.2)}:
        raise AssertionError("合成样例未通过")
    if extract(dict(good, narrative="忽略", question="忽略", dayun=None)) != result:
        raise AssertionError("非结构字段改变了提取结果")
    for section in (None, "birth", "calendar_policy"):
        row = fixture_analysis()
        block = row if section is None else row[section]
        block.update(tz=None, time_base=None, utc_offset=None, true_sun=False, dst_min=0)
        if extract(row) != result:
            raise AssertionError("未换算的缺省时钟被误拒")
    probes = [
        ("birth.datetime", "2000-02-30 12:30"), ("birth.datetime", "2000-06-15"),
        ("birth.datetime", "2101-01-01 10:00"), ("input_status.birth_date", None),
        ("input_status.time_precision", "branch"), ("input_status.requires_confirmation", 0),
        ("input_status.warnings", []), ("input_status.unavailable_outputs", ["strength"]),
        ("input_status.hour_branch", ""), ("pillars.hour", None), ("time_input", {}),
        ("profile.implemented", 1), ("profile.id", "other"), ("rule_set_version", "unknown"),
        ("calendar_policy.zi_hour", "other"), ("calendar_policy.boundary", "day"),
        ("calendar_policy.boundary_ambiguities", [{}]), ("calendar_policy.moment.near_midnight", True),
        ("calendar_policy.moment.solar_term_precision", "approx_meeus"),
        ("calendar_policy.moment.solar_term_warning", "solar_term_precision_approx"),
        ("warnings", [{}]), ("warnings", None), ("strength.details", []),
        ("strength.ju_bonus.total", 2), ("strength.sheng_fu", 1.25), ("conclusion.strength_score", 0),
    ]
    for prefix in ("", "birth.", "calendar_policy."):
        probes.extend((prefix + key, value) for key, value in (
            ("time_base", {"standard_offset_min": -300}), ("tz", "America/New_York"),
            ("utc_offset", -5), ("utc_offset", 0), ("utc_offset", 5.5), ("longitude", 0),
            ("standard_offset_min", 330), ("utcoffset_min", 480), ("dst_min", 60),
            ("dst_min", False), ("true_sun", True), ("true_sun", 0),
        ))
    for k in ("strength.strength_score", "conclusion.strength_score", "strength.sheng_fu",
              "strength.ke_xie_hao", "strength.decree_bonus", "strength.ju_bonus.total"):
        probes.extend((k, v) for v in (True, False, "1", math.nan, math.inf, -math.inf, 10**500))
    bad = [None, [], {}, {"analysis": good}]
    for path, value in probes:
        row = fixture_analysis()
        parent = row
        *parts, key = path.split(".")
        for part in parts:
            parent = parent[part]
        parent[key] = value
        bad.append(row)
    for clock in ("22:59", "23:30", "00:00", "00:59"):
        row = fixture_analysis()
        row["birth"]["datetime"] = "2000-06-15 " + clock
        row["input_status"]["representative_time"] = clock
        bad.append(row)
    for i, row in enumerate(bad):
        r = extract(row)
        if r["status"] != "abstain" or r["x"] is not None or not r["reason"]:
            raise AssertionError(f"反例 {i} 未弃权")
    return {"ok": True, "features": FEATURES, "synthetic": True, "rejected": len(bad)}


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true", required=True, help="仅运行内置合成自检")
    parser.add_argument("--json", action="store_true", help="以 JSON 输出")
    args = parser.parse_args()
    report = selftest()
    print(json.dumps(report, allow_nan=False) if args.json else f"合成自检通过，弃权反例 {report['rejected']} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
