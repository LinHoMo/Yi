"""离线复核事前登记的同题二元预测。每份文件限一科、一题、一版、每独立单位一条。

仅接收带时区的 ISO 时间。模型与背景判断同时封存，整数 0/1 为方向，null 为弃权。
occurred 的 resolved_at 指窗内发生时刻，其他已结状态记录窗末或之后的核定时刻。
窗口为 (sealed_at=window_start, window_end]。v1 限一人首件且各人独立，不支持相关簇。
主比较对双方弃权分别补历史多数类。共同作答仅供诊断，次比较为补位后模型对历史多数类。
"""

import argparse
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from random import Random
import re
import sys
from tempfile import TemporaryDirectory


GROUP = ("subject", "topic", "version")
DATES = ("train_end", "registered_at", "validation_start", "validation_end")
TOP = {*GROUP, *DATES, "unit_definition", "event_definition", "history", "pairs"}
HISTORY = {*GROUP, "unit_id", "observed_at", "outcome"}
PAIR = {*GROUP, "unit_id", "sealed_at", "window_start", "window_end",
        "model", "baseline", "state", "resolved_at"}
OUTCOMES = {"occurred": 1, "not_occurred": 0}
STATES = (*OUTCOMES, "lost", "unverifiable", "pending")
BOOTSTRAP_SEED = 20261231
BOOTSTRAP_REPS = 10_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def timestamp(value):
    pattern = (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
               r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
    require(isinstance(value, str) and re.fullmatch(pattern, value), "须提供带时区的 ISO 时间")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("无效日期或时间") from exc


def read_study(path):
    def reject_number(_):
        raise ValueError("不接受浮点数或非有限数")

    def unique(items):
        require(len(dict(items)) == len(items), "JSON 键重复")
        return dict(items)

    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_float=reject_number, parse_constant=reject_number)


def exact_p(b, c):
    """零假设下，独立不一致对的胜数服从 Binomial(b+c, 1/2)。无分歧时不作检验。"""
    n = b + c
    if not n:
        return None
    term = tail = 1
    for k in range(1, min(b, c) + 1):
        term = term * (n - k + 1) // k
        tail += term
    return min(1.0, tail / (1 << (n - 1)))


def paired_bootstrap(n, wins, losses):
    """按已核验独立人重抽完整配对。将配对差排为 -1、0、1，避免输入行序影响复算。"""
    result = {"method": "paired_percentile_nearest_rank", "unit": "person",
              "confidence_level": 0.95, "seed": BOOTSTRAP_SEED, "replicates": BOOTSTRAP_REPS,
              "completed": 0, "ci95": None, "reason": None}
    if wins + losses == 0:
        result["reason"] = "no_discordance"
    elif n < 30:
        result["reason"] = "fewer_than_30_verified"
    elif n == wins or n == losses:
        result["reason"] = "constant_paired_difference"
    else:
        # 每一项代表一人两次预测在同一结局上的错判差，不能分别对两臂抽样。
        differences = [-1] * losses + [0] * (n - wins - losses) + [1] * wins
        rng = Random(BOOTSTRAP_SEED)
        sums = sorted(sum(rng.choices(differences, k=n)) for _ in range(BOOTSTRAP_REPS))
        result["completed"] = len(sums)
        bounds = [round(sums[(len(sums) * q - 1) // 40] / n, 4) for q in (1, 39)]
        if bounds[0] < bounds[1]:
            result["ci95"] = bounds
        else:
            result["reason"] = "degenerate_interval"
    return result


def compare(rows, majority, *, historical=False, fallback=False):
    cells = dict.fromkeys(("both_correct", "model_only", "baseline_only", "both_wrong"), 0)
    abstain = dict.fromkeys(("model_only", "baseline_only", "both"), 0)
    missing = dict.fromkeys(("lost", "unverifiable", "pending"), 0)
    unknown_discordant = 0
    for row in rows:
        a, b = row["model"], majority if historical else row["baseline"]
        if fallback or historical:
            a = majority if a is None else a
            b = majority if b is None else b
        if a is None or b is None:
            key = "both" if a is b else ("model_only" if a is None else "baseline_only")
            abstain[key] += 1
            continue
        outcome = OUTCOMES.get(row["state"])
        if outcome is None:
            missing[row["state"]] += 1
            unknown_discordant += a != b
        elif a == b:
            cells["both_correct" if a == outcome else "both_wrong"] += 1
        else:
            cells["model_only" if a == outcome else "baseline_only"] += 1

    verified = sum(cells.values())
    joint = verified + sum(missing.values())
    wins, losses = cells["model_only"], cells["baseline_only"]
    diff = wins - losses
    # 同方向缺失项无论结局如何均抵消。只有分歧缺失项能令净胜数上下浮动。
    p = exact_p(wins, losses)
    return {
        "joint": joint, "coverage": joint / len(rows) if rows else None,
        "abstentions": abstain, "verified": verified, "missing": sum(missing.values()),
        "missing_by_state": missing, "missing_discordant": unknown_discordant,
        "cells": cells, "discordant": wins + losses,
        "p_two_sided": p if p != 0 else None, "p_underflow": p == 0,
        "observed_delta": diff / verified if verified else None,
        "bootstrap": paired_bootstrap(verified, wins, losses),
        "delta_bounds": [(diff - unknown_discordant) / joint,
                         (diff + unknown_discordant) / joint] if joint else None,
    }


def audit(study: dict, as_of: str) -> dict:
    """按给定统计截止时刻重算。拒收未来信息、重复单位、混组、分数及多余字段。"""
    cutoff = timestamp(as_of)
    require(isinstance(study, dict) and set(study) == TOP, "研究字段缺失或多余")
    require(study["subject"] in ("bazi", "liuyao"), "科别无效")
    for key in (*GROUP, "unit_definition", "event_definition"):
        v = study[key]
        require(isinstance(v, str) and v and v == v.strip(), f"{key} 需为非空文字且首尾无空白")
    train, registered, start, end = (timestamp(study[k]) for k in DATES)
    require(train <= registered < start < end and start <= cutoff, "训练、登记、验证或统计时间倒置")
    seen = set()
    positives = 0
    mature = []
    for name, schema in (("history", HISTORY), ("pairs", PAIR)):
        rows = study[name]
        require(isinstance(rows, list) and rows, f"{name} 须为非空数组")
        for index, row in enumerate(rows):
            where = f"{name}[{index}] "
            require(isinstance(row, dict) and set(row) == schema, where + "字段缺失或多余")
            require(all(row[k] == study[k] for k in GROUP), where + "跨科、跨专题或跨版本")
            uid = row["unit_id"]
            require(isinstance(uid, str) and uid and uid.strip() == uid and uid not in seen,
                    where + "独立单位标识无效或重复")
            seen.add(uid)
            for key in (("outcome",) if name == "history" else ("model", "baseline")):
                v = row[key]
                require((v is None and key != "outcome") or (type(v) is int and v in (0, 1)),
                        where + key + " 仅接受 0、1，只有预测可用 null 弃权")
            if name == "history":
                require(timestamp(row["observed_at"]) <= train, where + "历史结局晚于训练截止")
                positives += row["outcome"]
                continue
            seal, lo, hi = (timestamp(row[k]) for k in ("sealed_at", "window_start", "window_end"))
            require(start <= seal == lo < hi <= end and seal <= cutoff, where + "须在窗首封存且事件窗合法")
            state = row["state"]
            require(state in STATES, where + "结局状态无效")
            if state == "pending":
                require(row["resolved_at"] is None, where + "未回填记录不得有核定时间")
            else:
                resolved = timestamp(row["resolved_at"])
                require(resolved <= cutoff and (lo < resolved <= hi if state == "occurred"
                                                else hi <= resolved), where + "结局时间越界")
            if hi <= cutoff:
                mature.append(row)

    n = len(study["history"])
    majority = int(2 * positives >= n)
    counts = Counter(row["state"] for row in mature)
    pre_fallback = {}
    for arm in ("model", "baseline"):
        answered = sum(row[arm] is not None for row in mature)
        pre_fallback[arm] = {"answered": answered, "coverage": answered / len(mature) if mature else None,
                             "fallback": len(mature) - answered}
    return {
        **{k: study[k] for k in (*GROUP, *DATES, "unit_definition", "event_definition")},
        "as_of": cutoff.isoformat(),
        "history": {"n": n, "positives": positives, "rate": positives / n, "majority": majority},
        "enrolled": len(study["pairs"]), "mature": len(mature), "not_due": len(study["pairs"]) - len(mature),
        "states": {s: counts[s] for s in STATES},
        "pre_fallback": pre_fallback,
        "primary": "background_with_fallback",
        "background": compare(mature, majority),
        "background_with_fallback": compare(mature, majority, fallback=True),
        "historical": compare(mature, majority, historical=True),
        "notes": [
            "主比较对双方弃权分别补历史多数类，平票取 1。共同作答仅供诊断，次比较为补位后模型对历史多数类。",
            "错判率降幅为对照减模型，正值有利于模型。双侧精确 McNemar 只用已核实分歧对。缺失上下界不是置信区间。",
            "v1 限一人首件、各人独立，不支持相关簇。配对百分位区间仅重抽已核验者，无法消除失访偏差。",
            "少于 30 件、无分歧或配对差恒定时不报区间。稀疏分歧时区间可能不稳，30 件不保证检验力。",
            "null 合并弃权与未能作答，需另核原因。工具不训练背景模型、不检查分层、负对照或预注册门槛。",
            "离线校验无法证明真实封存、独立性、盲核、基线公正或样本完整。分析仅供复核，不自动验收。",
        ],
    }


def selftest():
    def t(day):
        return f"2020-01-{day:02d}T00:00:00Z"

    group = dict(subject="liuyao", topic="synthetic", version="v1")
    study = dict(**group, unit_definition="独立合成个体，每人首件", event_definition="合成事件",
                 train_end=t(2), registered_at=t(3), validation_start=t(4), validation_end=t(15),
                 history=[dict(**group, unit_id=f"h{i}", observed_at=t(1), outcome=i)
                          for i in (0, 1)], pairs=[])
    pairs = study["pairs"]
    for a, b, state in ([(1, 0, "occurred")] * 8 + [(1, 0, "not_occurred"),
                       (1, 1, "occurred"), (0, 0, "occurred"), (0, 1, "lost"),
                       (1, 1, "unverifiable"), (0, 1, "pending"), (None, 0, "occurred"),
                       (0, None, "occurred"), (None, None, "occurred"), (1, 0, "occurred")]):
        pairs.append(dict(**group, unit_id=str(len(pairs)), sealed_at=t(4), window_start=t(4),
                          window_end=t(7), model=a, baseline=b, state=state,
                          resolved_at=None if state == "pending" else t(6 if state == "occurred" else 8)))
    pairs[-1]["window_end"] = t(12)
    pairs[1]["resolved_at"] = t(7)  # 右端点计入
    accepted = rejected = 0
    with TemporaryDirectory(prefix="forecast-audit-") as folder:
        path = Path(folder) / "synthetic.json"

        def run(data):
            nonlocal accepted
            path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")
            result = audit(read_study(path), t(10))
            accepted += 1
            return result

        result = run(study)
        diag = result["background"]
        require(result["mature"] == 17 and result["not_due"] == 1 and diag["coverage"] == 14 / 17
                and diag["cells"] == dict(both_correct=1, model_only=8, baseline_only=1, both_wrong=1)
                and diag["p_two_sided"] == 10 / 256 and diag["delta_bounds"] == [5 / 14, 9 / 14]
                and diag["missing_by_state"] == dict(lost=1, unverifiable=1, pending=1)
                and diag["abstentions"] == dict(model_only=1, baseline_only=1, both=1), "共同作答自检失败")
        full = result["background_with_fallback"]
        require(result["primary"] == "background_with_fallback"
                and full["joint"] == 17 and full["delta_bounds"] == [5 / 17, 9 / 17]
                and full["cells"] == dict(both_correct=2, model_only=9, baseline_only=2, both_wrong=1)
                and full["bootstrap"]["reason"] == "fewer_than_30_verified"
                and result["historical"]["joint"] == 17 and result["history"]["majority"] == 1
                and result["pre_fallback"] == {arm: dict(answered=15, coverage=15 / 17, fallback=2)
                                               for arm in ("model", "baseline")},
                "补位或历史比较自检失败")
        empty = run(dict(study, pairs=pairs[-1:]))["background"]
        require(empty["coverage"] is None and empty["delta_bounds"] is None
                and empty["p_two_sided"] is None, "未到期自检失败")
        other = deepcopy(study)
        for row in [other, *other["history"], *other["pairs"]]:
            row["subject"] = "bazi"
        other["history"][1]["outcome"] = 0
        require(run(other)["history"]["majority"] == 0, "另一科独立基率自检失败")
        cohort = [dict(pairs[i % 10], unit_id=str(i)) for i in range(30)]
        ci = run(dict(study, pairs=cohort))["background_with_fallback"]["bootstrap"]
        require(ci["completed"] == BOOTSTRAP_REPS and ci["reason"] is None
                and ci["ci95"][0] < 0.7 < ci["ci95"][1]
                and ci == paired_bootstrap(30, 24, 3), "配对区间复算自检失败")
        for row, reason in ((pairs[0], "constant_paired_difference"), (pairs[9], "no_discordance")):
            cohort = [dict(row, unit_id=str(i)) for i in range(30)]
            skipped = run(dict(study, pairs=cohort))["background_with_fallback"]["bootstrap"]
            require(skipped["reason"] == reason and skipped["ci95"] is None, "退化区间自检失败")

        def reject(data):
            nonlocal rejected
            try:
                run(data)
            except ValueError:
                rejected += 1
                return
            raise AssertionError(f"负例 {rejected + 1} 被接收")

        for key, value in (("subject", "bazi"), ("topic", "different"), ("version", "v2"),
                           ("unit_id", "h0"), ("unit_id", "1"), ("sealed_at", t(5)),
                           ("window_end", t(16)), ("window_start", t(3)), ("resolved_at", t(11)),
                           ("window_start", t(5)), ("resolved_at", t(4)), ("resolved_at", t(8)),
                           ("state", "not_occurred"), ("state", "pending"), ("state", "unknown"),
                           ("model", True), ("baseline", 2), ("model", 0.5), ("score", 1),
                           ("sealed_at", "2020-01-04T00:00:00"), ("resolved_at", None)):
            invalid = deepcopy(study)
            invalid["pairs"][0][key] = value
            reject(invalid)
        for patch in (dict(history=[]), dict(pairs=[]), dict(train_end=t(5)), dict(registered_at=t(4)),
                      dict(train_end="2020-02-31T00:00:00Z")):
            reject(dict(study, **patch))
        reject(dict(study, history=[dict(study["history"][0], observed_at=t(3))]))
        raw = json.dumps(study)
        for number in ("NaN", "Infinity", "-Infinity", "1e999", "1.0"):
            reject(raw.replace('"model": 1', '"model": ' + number, 1))
        reject(raw.replace('"model": 1', '"model": 1, "model": 1', 1))
    return {"selftest": "ok", "synthetic_positive": accepted, "rejected_negative": rejected}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="单项登记研究 JSON")
    mode.add_argument("--selftest", action="store_true", help="仅用临时合成数据自检")
    parser.add_argument("--as-of", help="统计截止 ISO 时间，须带时区")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON 输出")
    args = parser.parse_args()
    if args.selftest != (args.as_of is None):
        parser.error("--input 必须配合 --as-of，--selftest 不接受 --as-of")
    try:
        result = selftest() if args.selftest else audit(read_study(args.input), args.as_of)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=None if args.json else 2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
