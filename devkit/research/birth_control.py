"""八字结课试验的原始出生信息对照。只读原始出生记录，不读推演得分或结局。

协议要求另设一个使用原始年龄、出生季节与出生时间精度的对照，检查结构量的增量
是否只是这些原始变量的代理。本模块给出两件事：从 analyze 输出提取自然变量的
`extract`，以及用合成记录演示代理与真实增量的 `--selftest`。自然变量须另行
预注册，不并入现行背景表，也不改变 `bazi_features` 的结构提取与弃权规则。
"""
import argparse
from datetime import date, datetime, timedelta, timezone
import sys

if __package__:
    from . import background, bazi_features, study_common as common
else:
    import background
    import bazi_features
    import study_common as common

NATURAL = ("age_days", "birth_month", "birth_precision")
PRECISION = {"unknown": 0, "branch": 1, "minute": 2}
_SOURCE = {"minute": "datetime", "branch": "hour_branch", "unknown": "date"}
# 出生记录按北京时间标准钟面书写；封存时刻按 UTC 记录，这里折算回同一钟面。
_BEIJING = timezone(timedelta(hours=8))
# 合成反例只用本科背景回归里已登记的数值列承载人造 X、年龄与季节，不模拟真实盘。
CARRIERS = {"x": "prior_completions", "age": "age_band", "season": "calendar_month"}
_UNITS = 24


class _Abstain(Exception):
    pass


def _require(ok, reason):
    if not ok:
        raise _Abstain(reason)


def _birth_date(text):
    _require(type(text) is str and len(text) == 10, "invalid_birth_date")
    try:
        day = date.fromisoformat(text)
    except ValueError:
        raise _Abstain("invalid_birth_date")
    _require(day.isoformat() == text and 1900 <= day.year <= 2100, "outside_table")
    return day


def _minute_stamp(text):
    _require(type(text) is str and len(text) == 16, "time_mismatch")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        raise _Abstain("time_mismatch")


def extract(analysis: dict, *, sealed_at: str) -> dict:
    """返回原始出生信息自然变量；只核原始字段，不读强弱、格局或四柱读数。"""
    try:
        _require(type(analysis) is dict and analysis.get("discipline") == "bazi",
                 "unsupported_subject")
        birth, status = analysis.get("birth"), analysis.get("input_status")
        _require(type(birth) is dict and type(status) is dict, "malformed")
        _require(status.get("date_calendar") == "solar", "unsupported_calendar")
        precision = status.get("time_precision")
        _require(type(precision) is str and precision in PRECISION, "unsupported_precision")
        _require(birth.get("datetime_source") == _SOURCE[precision], "time_mismatch")
        _require(all(bazi_features._unconverted_clock(block)
                     for block in (analysis, birth, analysis.get("calendar_policy") or {})),
                 "unsupported_clock")
        day = _birth_date(status.get("birth_date"))
        if precision == "minute":
            stamp = _minute_stamp(birth.get("datetime"))
            _require(stamp.isoformat(" ", timespec="minutes") == birth["datetime"]
                     and birth["datetime"][:10] == day.isoformat(), "time_mismatch")
        try:
            moment = common.timestamp(sealed_at).astimezone(_BEIJING)
        except ValueError:
            raise _Abstain("invalid_sealed_at")
        days = (moment.date() - day).days
        _require(days >= 0, "sealed_before_birth")
        return {"status": "ok", "reason": "ok",
                "x": {"age_days": days, "birth_month": day.month,
                      "birth_precision": PRECISION[precision]}}
    except _Abstain as exc:
        reason = str(exc)
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
        reason = "malformed"
    return {"status": "abstain", "reason": reason, "x": None}


def _population(prefix, world):
    """八格 (X, 年龄, 季节) 等量合成单位。结构列只由季节、年龄或潜变量决定。"""
    rows = {}
    for x in (0, 1):
        for age in (0, 1):
            for season in (0, 1):
                for i in range(_UNITS):
                    if world == "proxy":
                        label = int(x == 1 and (season == 1 or age == 1))
                        support = season + age
                    else:
                        latent = int(i >= _UNITS // 2)
                        label = int(x == 1 and (season == 1 or age == 1 or latent == 1))
                        support = 2 * latent + season + age
                    rows[f"{prefix}{x}{age}{season}{i:02d}"] = dict(
                        x=x, age=age, season=season, label=label,
                        extra={"bazi_support": support,
                               "bazi_drain": (2 if world == "proxy" else 4) - support})
    return rows


def _plan(rows, features, training):
    def x_of(row):
        values = {CARRIERS["x"]: row["x"], CARRIERS["age"]: row["age"],
                  CARRIERS["season"]: 7 if row["season"] else 1}
        return {name: values[name] for name in features}

    if training:
        body = [dict(unit_id=uid, observed_at="2025-01-01T00:00:00Z", x=x_of(row),
                     outcome=row["label"]) for uid, row in rows.items()]
    else:
        body = [dict(unit_id=uid, as_of="2025-03-01T00:00:00Z", x=x_of(row))
                for uid, row in rows.items()]
    return dict(subject="bazi", topic="synthetic", version="birth_control",
                train_end="2025-02-01T00:00:00Z", features=list(features), **{
                    "history" if training else "predict": body})


def _arms(world):
    history, future = _population("h", world), _population("p", world)
    extra = {uid: item["extra"] for group in (history, future) for uid, item in group.items()}
    base = (CARRIERS["x"],)
    natural = (CARRIERS["x"], CARRIERS["age"], CARRIERS["season"])
    structure = ("bazi_support", "bazi_drain")
    fitted = {
        "X": background.run(_plan(history, base, True) | {"predict": _plan(future, base, False)["predict"]}),
        "X+N": background.run(_plan(history, natural, True)
                              | {"predict": _plan(future, natural, False)["predict"]}),
        "X+U": background.run_augmented(
            _plan(history, base, True) | {"predict": _plan(future, base, False)["predict"]},
            structure, extra),
        "X+N+U": background.run_augmented(
            _plan(history, natural, True) | {"predict": _plan(future, natural, False)["predict"]},
            structure, extra),
    }
    errors = {name: sum(pred["baseline"] != future[pred["unit_id"]]["label"]
                        for pred in run["predictions"])
              for name, run in fitted.items()}
    return dict(errors=errors,
                structure_gain=errors["X"] - errors["X+U"],
                natural_gain=errors["X"] - errors["X+N"],
                residual_gain=errors["X+N"] - errors["X+N+U"])


def selftest() -> dict:
    good = bazi_features.fixture_analysis()
    seal = "2025-03-01T04:00:00Z"
    expected = {"age_days": (date(2025, 3, 1) - date(2000, 6, 15)).days,
                "birth_month": 6, "birth_precision": 2}
    result = extract(good, sealed_at=seal)
    if result != {"status": "ok", "reason": "ok", "x": expected}:
        raise AssertionError("合成样例未通过")
    # 自然变量只读原始记录：改推演得分与四柱读数不得改变结果。
    row = bazi_features.fixture_analysis()
    row["strength"] = {"strength": "偏旺", "sheng_fu": 0.0, "ke_xie_hao": 0.0}
    row["conclusion"] = {"strength": "偏旺", "strength_score": 0.0}
    row["pillars"] = {k: dict(ganzhi="甲子", stem="甲", branch="子") for k in row["pillars"]}
    if extract(row, sealed_at=seal) != result:
        raise AssertionError("推演读数改变了自然变量")
    # 时辰与日期两种较粗精度仍可计算自然变量，精度码随原始输入变化。
    for precision, source, stamp, code in (("branch", "hour_branch", "2000-06-15 12:00", 1),
                                           ("unknown", "date", "2000-06-15", 0)):
        row = bazi_features.fixture_analysis()
        row["input_status"]["time_precision"] = precision
        row["birth"]["datetime_source"] = source
        row["birth"]["datetime"] = stamp
        got = extract(row, sealed_at=seal)
        if got != {"status": "ok", "reason": "ok", "x": dict(expected, birth_precision=code)}:
            raise AssertionError(f"{precision} 精度的自然变量不符")
    cases = [
        ("discipline", "liuyao", "unsupported_subject"),
        ("input_status.date_calendar", "lunar", "unsupported_calendar"),
        ("input_status.time_precision", "period", "unsupported_precision"),
        ("input_status.birth_date", "2000-02-30", "invalid_birth_date"),
        ("input_status.birth_date", "2101-01-01", "outside_table"),
        ("birth.datetime", "2000-06-16 12:30", "time_mismatch"),
        ("birth.datetime", "2000-06-15 12:30:00", "time_mismatch"),
        ("birth.datetime_source", "hour_branch", "time_mismatch"),
        ("true_sun", True, "unsupported_clock"),
        ("birth.tz", "Asia/Shanghai", "unsupported_clock"),
        ("calendar_policy.utc_offset", 8, "unsupported_clock"),
    ]
    for path, value, reason in cases:
        row = bazi_features.fixture_analysis()
        target, keys = row, path.split(".")
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        if extract(row, sealed_at=seal) != {"status": "abstain", "reason": reason, "x": None}:
            raise AssertionError(f"反例未按预期弃权：{path}")
    for bad in (None, [], {}, {"analysis": good}):
        if extract(bad, sealed_at=seal)["status"] != "abstain":
            raise AssertionError("畸形输入未弃权")
    for stop, reason in (("2025-03-01T04:00:00", "invalid_sealed_at"),
                         ("2000-06-14T15:59:00Z", "sealed_before_birth")):
        if extract(good, sealed_at=stop) != {"status": "abstain", "reason": reason, "x": None}:
            raise AssertionError(f"封存时刻未按预期弃权：{stop}")
    proxy, signal = _arms("proxy"), _arms("structure")
    if not (proxy["structure_gain"] > 0 and proxy["residual_gain"] == 0
            and proxy["natural_gain"] == proxy["structure_gain"]
            and signal["residual_gain"] > 0):
        raise AssertionError("代理反例或结构正对照未成立")
    return dict(selftest="ok", synthetic=True, natural=list(NATURAL),
                precision_codes=PRECISION, proxy=proxy, positive_control=signal,
                limits=("合成反例只用背景回归的数值列承载人造 X、年龄与季节。"
                        "proxy 世界结局只由 X、年龄与季节决定，结构列是它们的代理；"
                        "positive_control 世界另有结构列可观测的潜变量。"
                        "errors 为预测集错判人数，gain 为相对 X 少错的净人数。"
                        "自然变量须另行预注册，不并入现行背景表，也未读取真实资料。"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest", action="store_true", help="只用内存合成记录自检")
    mode.add_argument("--input", help="显式指定单份八字 analyze JSON")
    parser.add_argument("--sealed-at", help="带时区的 ISO 封存时刻")
    parser.add_argument("--json", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args()
    try:
        if args.selftest:
            if args.sealed_at is not None:
                parser.error("自检不接受外部时间")
            result = selftest()
        else:
            if not args.sealed_at:
                parser.error("--input 需要 --sealed-at")
            result = extract(common.read_study(args.input, background=True),
                             sealed_at=args.sealed_at)
        common.print_report(result, args.json)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
