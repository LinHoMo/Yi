"""六爻首次人工文字回复的分层时间研究。只收外部盲核资料，输出聚合诊断。"""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import timedelta
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import liuyao_direction as direction, study_common as common
else:
    import liuyao_direction as direction
    import study_common as common


require, timestamp = common.require, common.timestamp
WINDOW = timedelta(hours=168)
OBS = {"first_reply_at", "followed_until", "observed_at"}
DATES = ("train_end", "registered_at", "validation_start", "validation_end", "analysis_at")
PLAN = {*common.GROUP, *DATES, "horizons_hours", "history", "predict"}
CHANNEL = ["channel_flag"]
CONTACTS = [*CHANNEL, "prior_contacts"]


def observation(row, start, cutoff):
    """首件事件取实际时长。无事件只认已核实的随访，核定统一等到全窗结束。"""
    follow, observed = timestamp(row["followed_until"]), timestamp(row["observed_at"])
    require(start < follow and follow - start <= WINDOW, "随访终点超出事件窗")
    require(observed - start >= WINDOW and observed <= cutoff, "核定过早或超出截止时间")
    if row["first_reply_at"] is None:
        return follow - start, False
    event = timestamp(row["first_reply_at"])
    require(start < event <= follow, "首次人工回复不在有效随访内")
    return event - start, True


def _proxy(analysis, start, versions):
    if analysis is None:
        return None
    common.check_analysis(analysis, versions)
    feature = direction.research_feature(analysis, sealed_at=start.isoformat(),
                                         window_end=(start + WINDOW).isoformat())
    return feature["x"]["liuyao_proxy"] if feature["status"] == "ok" else None


def validate(plan):
    require(isinstance(plan, dict) and set(plan) in (PLAN, PLAN | {"features"}), "计划字段缺失或多余")
    fields = plan.get("features", CHANNEL)
    require(fields in (CHANNEL, CONTACTS), "背景须预选渠道或渠道加既往联系次数")
    require(plan["subject"] == "liuyao" and plan["topic"] == "reply_7d_learned"
            and common.valid_name(plan["version"], printable=True), "试点或版本无效")
    train, registered, begin, end, cutoff = (timestamp(plan[k]) for k in DATES)
    require(train <= registered < begin < end <= cutoff, "训练、登记、验证或统计时间倒置")
    hours = plan["horizons_hours"]
    require(isinstance(hours, list) and hours and all(type(h) is int and 1 <= h <= 168 for h in hours),
            "期限须为 1 至 168 的正整数小时数组")
    shared = {"unit_id", "sealed_at", "x", "analysis"}
    history, predict, seen = {}, {}, set()
    versions = set()
    for name, schema, cohort in (("history", shared | OBS, history), ("predict", shared, predict)):
        for where, row in common.checked_rows(plan[name], name, schema, plan, seen):
            uid, x, start = row["unit_id"], row["x"], timestamp(row["sealed_at"])
            require(uid.isprintable(), where + "匿名标识无效")
            require(isinstance(x, dict) and set(x) == set(fields) and common.binary(x["channel_flag"]),
                    where + "背景字段不匹配或渠道非二元")
            if fields == CONTACTS:
                require(type(x["prior_contacts"]) is int and x["prior_contacts"] >= 0,
                        where + "既往联系次数须为非负整数")
            obs = None
            if name == "history":
                obs = observation(row, start, train)
            else:
                require(begin <= start and end - start >= WINDOW, where + "预测窗越界")
            proxy = _proxy(row["analysis"], start, versions)
            require(name != "history" or proxy is not None, where + "历史结构不合格，暂停两臂训练")
            cohort[uid] = start, tuple(x[k] for k in fields), proxy, obs
    return history, predict


MIN_HISTORY = 8
MIN_RISK = 3


def estimate(samples, hours, *, exact=False):
    """按风险集人数精算 Kaplan–Meier。默认返回浮点数，配对核验保留分数。"""
    stops = {}
    for duration, event in samples:
        stops.setdefault(duration, [0, 0])[int(event)] += 1
    deadlines = {timedelta(hours=h): h for h in hours}
    n = risk = len(samples)
    observed = 0
    survival = Fraction(1)
    result = {}
    for time in sorted(stops.keys() | deadlines.keys()):
        censored, events = stops.get(time, (0, 0))
        # 同刻先计事件，再移除事件和删失。期限当刻两者都在风险集内。
        if events:
            observed += events
            survival *= Fraction(risk - events, risk)
        if time in deadlines:
            reason = None
            if n < MIN_HISTORY:
                reason = "insufficient_history"
            elif not risk:
                reason = "empty_risk_set"
            elif risk < MIN_RISK:
                reason = "insufficient_risk"
            probability = lower = upper = None
            if reason is None:
                # 只有严格早于期限的删失结局未知。
                lower, upper = Fraction(observed, n), Fraction(n - risk + events, n)
                probability = 1 - survival
                if not exact:
                    probability, lower, upper = map(float, (probability, lower, upper))
            result[deadlines[time]] = dict(probability=probability, lower=lower,
                                           upper=upper, at_risk=risk, reason=reason)
        risk -= events + censored
    return result


def _digest(value):
    frozen = json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(frozen.encode("ascii")).hexdigest()


def _seals(plan, predict):
    """每批只绑定固定的历史与设计及该批事前输入，后续入组不得重写前批。"""
    sources = [Path(__file__), Path(common.__file__), Path(direction.__file__)]
    code = [p.read_text(encoding="utf-8") for p in sources]
    fixed = _digest([code, dict(plan, history=sorted(plan["history"], key=lambda r: r["unit_id"]), predict=[])])
    batches = defaultdict(list)
    for row in sorted(plan["predict"], key=lambda r: r["unit_id"]):
        batches[predict[row["unit_id"]][0]].append(row)
    return sorted(_digest([fixed, rows]) for rows in batches.values())


def _results(plan, predict, outcomes):
    require(isinstance(outcomes, dict) and set(outcomes) == {*common.GROUP, "results"}
            and all(outcomes[k] == plan[k] for k in common.GROUP), "核验分组不符")
    cutoff = timestamp(plan["analysis_at"])
    results = {}
    for _, row in common.checked_rows(outcomes["results"], "results", OBS | {"unit_id"}, plan, set()):
        uid = row["unit_id"]
        require(uid in predict, "核验单位不在预测组内")
        results[uid] = observation(row, predict[uid][0], cutoff)
    require(results.keys() == predict.keys(), "核验须覆盖所有人，包括弃权")
    return results


def _mean(values):
    return float(sum(values) / len(values)) if values else None


def _audit(pairs, results, hour):
    deadline = timedelta(hours=hour)
    base, aug, lows, highs = [], [], [], []
    events = 0
    for uid, b, a in pairs:
        duration, event = results[uid]
        p, q = b["probability"], a["probability"]
        if not event and duration < deadline:
            # 同一单位的两臂只能取同一个未知标签。
            diff = [(p-y)**2 - (q-y)**2 for y in (0, 1)]
            lows.append(min(diff))
            highs.append(max(diff))
        else:
            y = int(event and duration <= deadline)
            events += y
            base.append((p-y)**2)
            aug.append((q-y)**2)
            lows.append(base[-1] - aug[-1])
            highs.append(lows[-1])
    excluded = results.keys() - {uid for uid, _, _ in pairs}
    other = [results[uid] for uid in excluded]
    # 先按精确配对差求和、判号，最后转为 JSON 数字。浮点相减可把同分变成微小正差。
    low, high = sum(lows), sum(highs)
    bounds = [float(low / len(pairs)), float(high / len(pairs))] if pairs else None
    # 非共同作答者没有可观测配对差。只利用平方损失在 [0,1] 的范围作敏感性分析。
    enrolled = [float((low-len(other))/len(results)), float((high+len(other))/len(results))]
    return dict(verified=len(base), unknown=len(pairs)-len(base), events=events,
                excluded_n=len(other), excluded_events=sum(e and t <= deadline for t, e in other),
                excluded_unknown=sum(not e and t < deadline for t, e in other),
                brier_background=_mean(base), brier_augmented=_mean(aug),
                brier_difference=_mean([b-a for b, a in zip(base, aug)]),
                difference_bounds=bounds, enrolled_bounds=enrolled,
                sign_robust=None if not pairs else low > 0 or high < 0)


def run(plan, *, outcomes=None, sealed_sha256=None):
    """核验可传已解析对象或文件路径。命令行只在摘要匹配且曲线冻结后打开核验表。"""
    require((outcomes is None) == (sealed_sha256 is None), "核验须同时给结局和原始摘要")
    history, predict = validate(plan)
    seals = _seals(plan, predict)
    if outcomes is not None:
        supplied = sealed_sha256 if isinstance(sealed_sha256, list) else [sealed_sha256]
        require(all(isinstance(s, str) for s in supplied) and sorted(supplied) == seals,
                "请逐批提供原始封存摘要，核对计划和脚本")
    hours = plan["horizons_hours"]
    groups = defaultdict(list)
    for _, x, proxy, obs in history.values():
        groups[x, None].append(obs)
        groups[x, proxy].append(obs)
    # 只拟合所需历史层。缺层弃权，不临时放宽匹配条件。
    deadlines = {1, *hours}
    needed = {(x, k) for _, x, proxy, _ in predict.values() for k in (None, proxy)}
    curves = {key: estimate(groups[key], deadlines, exact=True) for key in needed if key in groups}
    missing = estimate([], deadlines)
    results = None
    if outcomes is not None:
        if isinstance(outcomes, Path):
            outcomes = common.read_study(outcomes)
        results = _results(plan, predict, outcomes)
    reports = {}
    for h in sorted(deadlines):
        pairs, reasons = [], Counter()
        n_base = n_aug = 0
        for uid, (_, x, proxy, _) in predict.items():
            b = curves.get((x, None), missing)[h]
            a = curves.get((x, proxy), missing)[h] if proxy is not None else {"reason": "missing_proxy"}
            n_base += b["reason"] is None
            n_aug += a["reason"] is None
            if b["reason"] or a["reason"]:
                reasons[a["reason"] or b["reason"]] += 1
            else:
                pairs.append((uid, b, a))
        # 风险集只减不增。保持同一人群，防止退出改变均值方向。
        if h == 1:
            reference = len(pairs)

        def summary(index):
            return {k: _mean([pair[index][k] for pair in pairs]) if len(pairs) == reference else None
                    for k in ("probability", "lower", "upper")}

        deadline = timedelta(hours=h)
        censored = sum(not e and t < deadline for _, _, _, (t, e) in history.values())
        row = dict(hours=h, history_unknown=censored, same_cohort=len(pairs) == reference,
                   background_n=n_base, augmented_n=n_aug, joint=len(pairs),
                   abstentions=dict(reasons), background=summary(1), augmented=summary(2))
        if results is not None:
            row["audit"] = _audit(pairs, results, h)
        reports[h] = row
    return dict(scope="research_only", real_world_gain="not_established", batches=len(seals),
                sealed_sha256=seals[0] if len(seals) == 1 else _digest(seals),
                background_features=list(plan.get("features", CHANNEL)),
                history_n=len(history), enrolled=len(predict), reference_n=reference,
                horizons=[deepcopy(reports[h]) for h in hours])


def fixture():
    """方向与首答频率故意反向的合成投影，仅用来检验统计路径。"""
    old, start, end = direction.fixture_analysis()
    new, future, stop = direction.fixture_later()
    group = dict(subject="liuyao", topic="reply_7d_learned", version="synthetic")
    plan = dict(**group, train_end=end, registered_at=end, validation_start=future,
                validation_end=stop, analysis_at=stop, horizons_hours=[168, 1, 2, 2],
                history=[], predict=[])
    results = dict(**group, results=[])
    negative = deepcopy(old)
    con = negative["conclusion"]
    con["方向"] = con["verdict"] = "凶"
    con["judgment"].update(direction="不成", cell="不成·高", base_cell="不成·高", verdict_now="凶")
    negative["thinking_chain"]["step5_synthesis"].update(
        verdict="凶", present_verdict="凶", rescue_verdict="凶")

    def at(origin, hours):
        return (timestamp(origin) + timedelta(hours=hours)).isoformat()

    for i in range(16):
        event = {0: 1, 1: 1, 4: 2}.get(i) if i < 8 else (1 if i < 13 else None)
        plan["history"].append(dict(unit_id=f"train-{i}", sealed_at=start, x={"channel_flag": 0},
                                    analysis=deepcopy(old if i < 8 else negative),
                                    first_reply_at=at(start, event) if event else None,
                                    followed_until=at(start, 1) if i in (2, 3) else end, observed_at=end))
    for i in range(4):
        uid = f"test-{i}"
        plan["predict"].append(dict(unit_id=uid, sealed_at=future, x={"channel_flag": 0},
                                    analysis=deepcopy(new) if i != 3 else None))
        results["results"].append(dict(unit_id=uid, first_reply_at=None, observed_at=stop,
                                       followed_until=at(future, 1) if i == 2 else stop))
    return plan, results


def _check_score_tie():
    """背景首答 7/21，增强首答 6/9。两人恰一人首答时两臂精确同分。"""
    plan, facts = fixture()
    at = (timestamp(plan["validation_start"]) + timedelta(hours=1)).isoformat()
    history = []
    for n, events, template in ((9, 6, plan["history"][0]), (12, 1, plan["history"][-1])):
        first = (timestamp(template["sealed_at"]) + timedelta(hours=1)).isoformat()
        for i in range(n):
            history.append(dict(template, unit_id=f"tie-{len(history)}", followed_until=plan["train_end"],
                                first_reply_at=first if i < events else None))
    plan.update(history=history, predict=plan["predict"][:2], horizons_hours=[1, 168])
    facts["results"] = facts["results"][:2]
    seal = run(plan)["sealed_sha256"]
    for events, expected in enumerate((-1/3, 0, 1/3)):
        for i, row in enumerate(facts["results"]):
            row["first_reply_at"] = at if i < events else None
        for horizon in run(plan, outcomes=facts, sealed_sha256=seal)["horizons"]:
            audit = horizon["audit"]
            require(audit["brier_difference"] == expected
                    and audit["difference_bounds"] == audit["enrolled_bounds"] == [expected, expected]
                    and audit["sign_robust"] is (expected != 0), "同分或反向配对差判号错误")


def selftest():
    _check_score_tie()
    plan, results = fixture()
    before = run(plan)
    seal = before["sealed_sha256"]

    def replay(p=plan, r=results):
        return run(p, outcomes=r, sealed_sha256=seal)

    report = replay()
    last, one, two, again = report["horizons"]
    require(two == again and one["joint"] == 3 and one["background_n"] == 4
            and one["augmented"]["probability"] == 1/4
            and two["augmented"] == last["augmented"] == dict(probability=7/16, lower=3/8, upper=5/8)
            and one["background"]["probability"] == 7/16, "风险集、并列或重复期限错误")
    require(one["audit"]["verified"] == 3 and last["audit"]["unknown"] == 1
            and one["audit"]["brier_difference"] > 0 and "test-0" not in json.dumps(report),
            "删失核验、配对方向或匿名错误")
    flipped = deepcopy(results)
    for row in flipped["results"]:
        row["first_reply_at"] = (timestamp(plan["validation_start"]) + timedelta(hours=1)).isoformat()
    opposite = replay(plan, flipped)
    require(opposite["horizons"][1]["audit"]["brier_difference"] < 0, "未检出反向效果")
    for row in opposite["horizons"]:
        del row["audit"]
    require(opposite == before, "验证结局改变事前结果")
    require(run(dict(plan, history=plan["history"][:7]))["reference_n"] == 0,
            "历史不足仍给出估计")
    for n in (0, 2, 3):
        trial = deepcopy(plan)
        for i, row in enumerate(trial["history"][:8]):
            row.update(first_reply_at=None, followed_until=plan["train_end"] if i < n else
                       (timestamp(row["sealed_at"]) + timedelta(hours=1)).isoformat())
        require(run(trial)["horizons"][0]["joint"] == (3 if n == 3 else 0), "风险门槛错误")
    rejected = 0
    for patch in ({"extra": [{"state": "occurred"}]}, {"rule_set_version": "other"}):
        bad = deepcopy(plan)
        row = bad["predict"][0]
        row["analysis"] = dict(row["analysis"], **patch)
        rejected += common.check_rejection(run, bad)
    for area, patch in (("history", {"observed_at": plan["validation_end"]}),
                        ("history", {"first_reply_at": plan["history"][0]["sealed_at"]}),
                        ("history", {"analysis": None}), ("predict", {"outcome": 1}),
                        ("predict", {"unit_id": "train-0"}), ("predict", {"x": {"channel_flag": True}})):
        bad = deepcopy(plan)
        bad[area][0].update(patch)
        rejected += common.check_rejection(run, bad)
    rejected += common.check_rejection(run, dict(plan, horizons_hours=[169]))
    rejected += common.check_rejection(replay, dict(plan, horizons_hours=[1]))
    rejected += common.check_rejection(replay, plan, dict(results, results=results["results"][:-1]))
    require(one["history_unknown"] == 0 and last["history_unknown"] == 2
            and one["audit"]["excluded_n"] == 1 and one["audit"]["sign_robust"]
            and one["audit"]["enrolled_bounds"][0] < 0, "删失或选择偏差界错误")
    matched = deepcopy(dict(plan, features=CONTACTS))
    for row in matched["history"] + matched["predict"]:
        row["x"]["prior_contacts"] = 2
    require(run(matched)["horizons"] == before["horizons"], "常数背景改变估计")
    matched["predict"][0]["x"]["prior_contacts"] = 3
    require(run(matched)["reference_n"] == 2, "缺层时放宽了匹配条件")
    matched["predict"][0]["x"]["prior_contacts"] = True
    rejected += common.check_rejection(run, matched)
    rolling, facts = fixture()
    late = rolling["predict"][-1]
    late["sealed_at"] = rolling["validation_end"]
    end = (timestamp(late["sealed_at"]) + WINDOW).isoformat()
    rolling.update(validation_end=end, analysis_at=end)
    facts["results"][-1].update(followed_until=end, observed_at=end)
    seals = [run(dict(rolling, predict=batch))["sealed_sha256"]
             for batch in ([late], rolling["predict"][:-1])]
    require(run(rolling, outcomes=facts, sealed_sha256=seals)["batches"] == 2, "跨批核验错误")
    rejected += common.check_rejection(run, rolling, outcomes=facts, sealed_sha256=run(rolling)["sealed_sha256"])
    return dict(selftest="ok", synthetic=True, rejected=rejected, reversed_effect=True,
                real_world_gain="not_established")


def main():
    ap = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest", action="store_true", help="只用合成记录自检")
    mode.add_argument("--input", type=Path, help="事前计划与独立历史随访 JSON")
    ap.add_argument("--outcomes", type=Path, help="另存的全组盲核 JSON")
    ap.add_argument("--sealed-sha256", action="append", help="独立保管的原始摘要，每个封存时刻提供一次")
    ap.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = ap.parse_args()
    if (args.outcomes is None) != (args.sealed_sha256 is None) or (args.selftest and args.outcomes):
        ap.error("只有输入模式可同时提供核验文件和摘要")
    try:
        if args.selftest:
            report = selftest()
        else:
            plan = common.read_study(args.input, background=True)
            report = run(plan, outcomes=args.outcomes, sealed_sha256=args.sealed_sha256)
        common.print_report(report, args.json)
    except (OSError, UnicodeError, RecursionError, ArithmeticError, json.JSONDecodeError):
        ap.error("无法读取或处理研究输入，请核查文件、编码、格式及时间范围")
    except ValueError as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
