"""按科生成固定时长的事前研究摘要，或从同份材料和独立核定结果回放。仅供可行性研究。"""
import argparse
from collections import Counter
from copy import deepcopy
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import background, verify_study
    from .forecast_audit import DATES, audit
    from .study_common import GROUP, check_rejection, print_report, read_study, require, timestamp
else:
    import background
    import verify_study
    from forecast_audit import DATES, audit
    from study_common import GROUP, check_rejection, print_report, read_study, require, timestamp


PILOTS = {
    "bazi": ("course_90d", 2160, "自愿报名的首门非学历兴趣课在窗内首次达到平台结课标准"),
    "liuyao": ("reply_7d", 168, "自然发出的首条合格私信在窗内获指定朋友原会话首次人工文字回复"),
}
PLAN = {*GROUP, *DATES, "analysis_at", "features", "history", "predict"}


def _adapter(subject):
    if subject == "bazi":
        if __package__:
            from . import bazi_features as module
        else:
            import bazi_features as module
    else:
        if __package__:
            from . import liuyao_direction as module
        else:
            import liuyao_direction as module
    return module


def _digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(raw.encode("ascii")).hexdigest()


def _revision(module):
    files = ("event_pilot", "background", "study_common", "verify_study",
             "matched_control", "forecast_audit", Path(module.__file__).stem)
    return _digest({name: Path(__file__).with_name(name + ".py").read_text(encoding="utf-8")
                    for name in files})


def _index(rows, fields):
    require(type(rows) is list and rows, "每组须为非空数组")
    result = {}
    for i, row in enumerate(rows):
        require(type(row) is dict and set(row) == fields, f"第 {i+1} 行字段缺失或多余")
        uid = row["unit_id"]
        require(isinstance(uid, str) and uid.strip() == uid and uid and uid.isprintable()
                and uid not in result, f"第 {i+1} 行匿名单位无效或重复")
        result[uid] = row
    return dict(sorted(result.items()))


def _prepare(plan):
    require(type(plan) is dict and set(plan) == PLAN, "计划字段缺失或多余")
    group = {k: plan[k] for k in GROUP}
    subject = group["subject"]
    require(isinstance(subject, str) and subject in PILOTS, "无效科别")
    topic, hours, event = PILOTS[subject]
    bazi = subject == "bazi"
    allowed = (topic,) if bazi else (topic, "reply_7d_learned")
    require(group["topic"] in allowed, "科别与固定试点不匹配")
    learned = group["topic"] != "reply_7d"
    duration = timedelta(hours=hours)
    end = timestamp(plan["validation_end"])
    cutoff = timestamp(plan["analysis_at"])
    train = timestamp(plan["train_end"])
    require(cutoff >= end, "统计时间不得早于最后观察窗")
    adapter = _adapter(subject)
    def extract(row):
        if bazi:
            value = adapter.extract(row["analysis"])
            if value["status"] == "ok":
                born = date.fromisoformat(row["analysis"]["birth"]["datetime"][:10])
                when = timestamp(row["sealed_at"]).date()
                # 无出生地时区的生日当日留给人工核实。资格须在两臂入组前统一检查。
                require((when.year - born.year, when.month, when.day) > (18, born.month, born.day),
                        "出生与封存日期不满足成年试点的保守筛查")
            return value
        method = adapter.research_feature if learned else adapter.extract
        seal = row["sealed_at"]
        return method(row["analysis"], sealed_at=seal,
                      window_end=(timestamp(seal) + duration).isoformat())

    shared = {"unit_id", "sealed_at", "x"}
    history = _index(plan["history"], shared | {"outcome", "observed_at"} | ({"analysis"} if learned else set()))
    future = _index(plan["predict"], shared | {"analysis"})
    require(not history.keys() & future.keys(), "训练和验证单位重叠")
    design = dict(**group, features=plan["features"], train_end=plan["train_end"], history=[], predict=[])
    study = dict(**group, **{k: plan[k] for k in DATES}, unit_definition="独立匿名单位首件",
                 event_definition=event, history=[], pairs=[])
    extra = {}
    for uid, row in history.items():
        # observed_at 指全窗结束后的核定时刻。提前发生者也须等窗结束，避免右删失选择。
        require(timestamp(row["sealed_at"]) + duration <= timestamp(row["observed_at"]) <= train,
                "历史窗口不完整或核定时间晚于训练截止")
        h = {k: row[k] for k in ("unit_id", "observed_at", "outcome")}
        study["history"].append(dict(**group, **h))
        design["history"].append(dict(**h, x=row["x"]))
        if learned:
            require(type(row["analysis"]) is dict, "历史结构不完整，暂停两臂训练")
            feature = extract(row)
            require(feature["status"] == "ok", "历史结构无法核实，暂停两臂训练")
            extra[uid] = feature["x"]

    reasons = Counter()
    for uid, row in future.items():
        seal = row["sealed_at"]
        deadline = (timestamp(seal) + duration).isoformat()
        analysis = row["analysis"]
        require(analysis is None or type(analysis) is dict, "结构须为本科分析对象或显式 null")
        design["predict"].append(dict(unit_id=uid, as_of=seal, x=row["x"]))
        pair = dict(**group, unit_id=uid, sealed_at=seal, window_start=seal, window_end=deadline,
                    baseline=None, model=None, state="pending", resolved_at=None)
        study["pairs"].append(pair)
        if analysis is None:
            reasons["missing_analysis"] += 1
            continue
        value = extract(row)
        if value["status"] == "abstain":
            reasons[value["reason"]] += 1
        elif learned:
            extra[uid] = value["x"]
        else:
            pair["model"] = value["model"]

    base = background.run(design)
    primary = {r["unit_id"]: r["baseline"] for r in base["predictions"]}
    constant = []
    if learned:
        # 两臂使用完全相同的训练人群。只有预测阶段允许单侧缺失，原分母及回退由 audit 管理。
        eligible = [r for r in design["predict"] if r["unit_id"] in extra]
        augmented = background.run_augmented(dict(design, predict=eligible), adapter.FEATURES, extra)
        constant = [k for k in adapter.FEATURES if augmented["fit"]["scale"][k] == 0]
        candidate = {r["unit_id"]: r["baseline"] for r in augmented["predictions"]}
        require(candidate.keys() == extra.keys() - history.keys(), "结构预测与合格单位不一致")
    for row in study["pairs"]:
        uid = row["unit_id"]
        row["baseline"] = primary[uid]
        if learned:
            row["model"] = candidate.get(uid)
    audit(study, plan["analysis_at"])
    answered = sum(r["model"] is not None for r in study["pairs"])
    require(answered + sum(reasons.values()) == len(future), "弃权与实际覆盖不一致")
    inputs = verify_study._fingerprint(study, design)
    code = _revision(adapter)
    # 每份收据可在该人入组时单独生成，不依赖其他验证人。全组摘要可由独立保管的收据重建。
    training = _digest(["yi-event-pilot/1", code, dict(plan, history=history, predict=[])])
    receipts = [_digest([training, future[row["unit_id"]], row]) for row in study["pairs"]]
    seal = _digest(sorted(receipts))
    report = dict(**group, scope="feasibility_only", real_world_gain="not_established",
                  hours=hours, analysis_at=plan["analysis_at"], mapping_sha256=code,
                  sealed_sha256=seal, unit_receipts=receipts, history_n=len(history), enrolled=len(future), answered=answered,
                  abstentions=dict(reasons), background_features=base["features"],
                  omitted_background=sorted(set(background.FIELDS[subject])-set(base["features"])),
                  candidate_features=list(adapter.FEATURES) if learned else [],
                  constant_in_training=constant,
                  limits="只核对给定材料。无法证明已事前封存、盘面真实、样本独立或没有泄漏。")
    return report, study, design, inputs


def run(plan, *, outcomes=None, sealed_sha256=None):
    """结局保存在单独的盲核表中。先复算事前摘要，匹配后才接入结局。"""
    require((outcomes is None) == (sealed_sha256 is None), "核验必须同时给结局表和原始摘要")
    report, study, design, inputs = _prepare(plan)
    if outcomes is None:
        return report
    require(sealed_sha256 == report["sealed_sha256"], "输入、版本或方向已偏离封存")
    require(type(outcomes) is dict and set(outcomes) == {*GROUP, "results"}
            and all(outcomes[k] == plan[k] for k in GROUP), "核验表与试点分组不符")
    by_id = _index(outcomes["results"], {"unit_id", "state", "resolved_at", "receipt"})
    require(by_id.keys() == {p["unit_id"] for p in study["pairs"]}, "核验表必须覆盖全部入组单位")
    for row, receipt in zip(study["pairs"], report["unit_receipts"], strict=True):
        outcome = by_id[row["unit_id"]]
        require(outcome["receipt"] == receipt, "核验行与该单位的原始封存不符")
        row.update(state=outcome["state"], resolved_at=outcome["resolved_at"])
    result = verify_study.verify(study, design, plan["analysis_at"], sealed_sha256=inputs)
    report["audit"] = result
    if not report["answered"]:
        report["interpretation"] = "全部弃权。主比较只反映历史多数类回退，不能归因于推演。"
    elif report["candidate_features"] and report["constant_in_training"] == report["candidate_features"]:
        report["interpretation"] = "训练期结构列全部恒定，无法识别增量贡献。"
    elif not result["background"]["verified"]:
        report["interpretation"] = "没有可核实的共同作答，无法检验本人结构的贡献。"
    else:
        report["interpretation"] = "仅供先导排错。须独立确认，不能据此更新推演权重。"
    return report


def fixture(subject, *, learned_reply=False):
    """只使用合成资料，历史与验证窗相隔足够久。"""
    adapter = _adapter(subject)
    topic, hours, _ = PILOTS[subject]
    if subject == "bazi":
        analysis = adapter.fixture_analysis()
        start = timestamp("2026-06-14T04:00:00Z")
        key = "prior_completions"
    else:
        analysis, seal, end = adapter.fixture_analysis()
        start = timestamp(seal)
        require(timestamp(end) - start == timedelta(hours=hours), "六爻夹具时长不符")
        key = "prior_contacts"
    stop = start + timedelta(hours=hours)
    if learned_reply:
        require(subject == "liuyao", "限六爻试点")
        topic = "reply_7d_learned"
    group = dict(subject=subject, topic=topic, version="synthetic")
    plan = dict(**group, features=[key], history=[], predict=[],
                train_end=(start - timedelta(days=10)).isoformat(),
                registered_at=(start - timedelta(days=9)).isoformat(),
                validation_start=start.isoformat(), validation_end=stop.isoformat(),
                analysis_at=stop.isoformat())
    if learned_reply:
        # 单独检查时序隔离。历史样本使用与试验期不同日期的合成分析。
        first = start
        analysis, newer_seal, newer_end = adapter.fixture_later()
        start, stop = timestamp(newer_seal), timestamp(newer_end)
        plan.update(train_end=(first + timedelta(days=8)).isoformat(),
                    registered_at=(first + timedelta(days=9)).isoformat(),
                    validation_start=start.isoformat(), validation_end=stop.isoformat(),
                    analysis_at=stop.isoformat())
    results = dict(**group, results=[])
    for i in range(8):
        h = dict(unit_id=f"train-{i}", sealed_at=(start - timedelta(days=125)).isoformat(),
                 observed_at=(start - timedelta(days=15)).isoformat(), x={key: i % 2}, outcome=i % 2)
        if subject == "bazi":
            h["analysis"] = analysis
        if learned_reply:
            # 仅拼合已登记的合成夹具，禁止在同一题上重新起卦。
            h["analysis"], h["sealed_at"], h["observed_at"] = adapter.fixture_analysis()
        plan["history"].append(h)
    for i in range(4):
        uid = f"valid-{i}"
        plan["predict"].append(dict(unit_id=uid, sealed_at=start.isoformat(),
                                    x={key: i % 2}, analysis=analysis if i != 3 else None))
        results["results"].append(dict(unit_id=uid, state=("occurred", "not_occurred", "lost", "occurred")[i],
                                       resolved_at=stop.isoformat()))
    _bind_fixture(plan, results)
    return plan, results


def _bind_fixture(plan, outcomes):
    # 只给合成测试使用。实际盲核表的收据来自事前独立保管人。
    for row, receipt in zip(sorted(outcomes["results"], key=lambda r: r["unit_id"]),
                            run(plan)["unit_receipts"], strict=True):
        row["receipt"] = receipt


def _check(subject, *, learned_reply=False):
    plan, outcomes = fixture(subject, learned_reply=learned_reply)
    before = run(plan)
    digest = before["sealed_sha256"]
    require("audit" not in before and before["enrolled"] == 4 and before["answered"] <= 3
            and before["answered"] == (0 if plan["topic"] == "reply_7d" else 3), "事前覆盖错误")

    def replay(p=plan, o=outcomes):
        return run(p, outcomes=o, sealed_sha256=digest)

    data = replay()
    report = data["audit"]
    require(report["input_check"] == "matched" and report["mature"] == 4
            and report["background_with_fallback"]["verified"] == 3
            and "valid-0" not in json.dumps(data), "封存分母或匿名性错误")
    for rows in (plan["history"], plan["predict"], outcomes["results"]):
        rows.reverse()
    require(replay() == data, "行顺序改变封存复算")
    rejected = 0
    for area, patch in [
        ("predict", {"window_end": plan["validation_end"]}),
        ("predict", {"model": 1}), ("predict", {"outcome": 0}),
        ("history", {"observed_at": plan["history"][0]["sealed_at"]}),
        ("history", {"unit_id": plan["predict"][0]["unit_id"]}),
        ("predict", {"analysis": []}),
    ]:
        bad = deepcopy(plan)
        bad[area][0].update(patch)
        rejected += check_rejection(run, bad)
    if subject == "bazi" or learned_reply:
        bad = deepcopy(plan)
        bad["history"][0]["analysis"] = None
        rejected += check_rejection(run, bad)
    if subject == "bazi":
        bad = deepcopy(plan)
        bad["history"][0]["sealed_at"] = "1999-01-01T00:00:00Z"
        rejected += check_rejection(run, bad)
    if learned_reply:
        bad = deepcopy(plan)
        bad["history"][0]["sealed_at"] = "2026-06-15T03:59:00Z"
        rejected += check_rejection(run, bad)
    bad = deepcopy(plan)
    bad["predict"][0]["x"][plan["features"][0]] = 3
    rejected += check_rejection(replay, bad)
    rejected += check_rejection(replay, dict(plan, version="changed"))
    rejected += check_rejection(replay, plan, dict(outcomes, results=outcomes["results"][:-1]))
    wrong = deepcopy(outcomes)
    wrong["results"][0]["receipt"] = wrong["results"][1]["receipt"]
    rejected += check_rejection(replay, plan, wrong)
    single = [run(dict(plan, predict=[row]))["unit_receipts"][0] for row in plan["predict"]]
    require(_digest(sorted(single)) == digest, "逐人入组与一次性封存的方向或输入不一致")
    rejected += check_rejection(run, plan, outcomes=outcomes)
    for row in plan["predict"]:
        row["analysis"] = None
    blank = run(plan)
    rejected += check_rejection(replay, plan)
    _bind_fixture(plan, outcomes)
    fallback = run(plan, outcomes=outcomes, sealed_sha256=blank["sealed_sha256"])
    require(fallback["answered"] == 0 and fallback["audit"]["background"]["joint"] == 0
            and fallback["audit"]["background_with_fallback"]["joint"] == 4, "全弃权删掉了单位")
    return dict(rejected=rejected, answered=before["answered"], abstentions=before["abstentions"])


def selftest(subject=None):
    checks = {}
    for name in ([subject] if subject else PILOTS):
        checks[name] = dict(adapter=_adapter(name).selftest(), integrated=_check(name))
        if name == "liuyao":
            checks[name]["learned"] = _check(name, learned_reply=True)
    return dict(selftest="ok", synthetic=True, checks=checks)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--plan", type=Path, help="事前计划与脱敏分析，单独提供时只生成摘要与覆盖计数")
    modes.add_argument("--selftest", action="store_true", help="只用合成输入检查映射、封存和核验")
    ap.add_argument("--subject", choices=PILOTS, help="仅在自检时选择本科")
    ap.add_argument("--sealed-sha256", help="独立保管的事前摘要，须与核验表一起提供")
    ap.add_argument("--outcomes", type=Path, help="全体入组单位的独立核验表")
    ap.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = ap.parse_args()
    if args.selftest and (args.outcomes is not None or args.sealed_sha256 is not None):
        ap.error("合成自检不接受核验文件或摘要")
    if args.plan and args.subject:
        ap.error("真实文件由计划指定科别")
    if (args.outcomes is None) != (args.sealed_sha256 is None):
        ap.error("须同时给 --outcomes 和 --sealed-sha256")
    try:
        if args.selftest:
            result = selftest(args.subject)
        else:
            plan = read_study(args.plan, background=True)
            facts = read_study(args.outcomes) if args.outcomes is not None else None
            if args.outcomes is not None:
                require(isinstance(facts, dict), "核验表格式不符")
            result = run(plan, outcomes=facts, sealed_sha256=args.sealed_sha256)
        print_report(result, args.json)
    except (OSError, ValueError, ArithmeticError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
