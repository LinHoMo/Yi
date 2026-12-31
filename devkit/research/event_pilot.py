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
    from . import background, nonlinear, social_context, verify_study
    from .forecast_audit import DATES, OUTCOMES, audit
    from .study_common import GROUP, check_analysis, check_rejection, print_report, read_study, require, timestamp
else:
    import background
    import nonlinear
    import social_context
    import verify_study
    from forecast_audit import DATES, OUTCOMES, audit
    from study_common import GROUP, check_analysis, check_rejection, print_report, read_study, require, timestamp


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
    files = ("event_pilot", "background", "nonlinear", "study_common", "verify_study",
             "matched_control", "forecast_audit", "social_context", Path(module.__file__).stem)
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


def _check_adult(analysis, sealed_at):
    """两处日期各自核验。转日或字段错位导致的弃权不能把未达年龄者送去补位。"""
    when = timestamp(sealed_at).date()
    for section, field in (("birth", "datetime"), ("input_status", "birth_date")):
        block = analysis.get(section)
        raw = block.get(field) if isinstance(block, dict) else None
        if not isinstance(raw, str):
            continue
        try:
            born = date.fromisoformat(raw.strip()[:10])
        except ValueError:
            continue  # 资料缺失或畸形仍由提取器弃权，入组资格须外部核实。
        # 无出生地时区，UTC 日期仍在十八岁生日当天也需暂停。
        require((when.year - born.year, when.month, when.day) > (18, born.month, born.day),
                "出生与封存日期不满足成年试点的保守筛查")


def _prepare(plan):
    require(type(plan) is dict and PLAN <= set(plan) <= PLAN | {"social_context", "source_holdout"},
            "计划字段缺失或多余")
    grouped = "social_context" in plan
    require(not grouped or plan["social_context"] is True, "社群诊断须事前显式启用")
    holdout = "source_holdout" in plan
    require(not holdout or (grouped and plan["source_holdout"] is True), "来源留出须与社群诊断同时显式启用")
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
    versions = set()

    def extract(row):
        check_analysis(row["analysis"], versions)
        if bazi:
            _check_adult(row["analysis"], row["sealed_at"])
            return adapter.extract(row["analysis"])
        method = adapter.research_feature if learned else adapter.extract
        seal = row["sealed_at"]
        return method(row["analysis"], sealed_at=seal,
                      window_end=(timestamp(seal) + duration).isoformat())

    shared = {"unit_id", "sealed_at", "x"}
    if grouped:
        shared.update(("cluster", "source"))
    history = _index(plan["history"], shared | {"outcome", "observed_at"} | ({"analysis"} if learned else set()))
    future = _index(plan["predict"], shared | {"analysis"})
    require(not history.keys() & future.keys(), "训练和验证单位重叠")
    design = dict(**group, features=plan["features"], train_end=plan["train_end"], history=[], predict=[])
    study = dict(**group, **{k: plan[k] for k in DATES}, unit_definition="独立匿名单位首件",
                 event_definition=event, history=[], pairs=[])
    units = None
    if grouped:
        # 只绑定在各自的历史或个人收据中。不进入学习器，也不向结果文件回显分组。
        units = [{key: row[key] for key in ("unit_id", "cluster", "source")}
                 for rows in (history, future) for row in rows.values()]
        labels = social_context.validate_units(dict(group, history=history.values(), pairs=future.values()), units)
        if holdout:
            counts = social_context.source_counts(history.values(), future.values(), labels)
            require(counts["overlap"] == 0, "留出来源已出现在训练材料中")
        study["unit_definition"] = "每人首件，允许同簇相关"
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
    stratified = {}
    if learned:
        # 两臂使用完全相同的训练人群。只有预测阶段允许单侧缺失，原分母及回退由 audit 管理。
        eligible = [r for r in design["predict"] if r["unit_id"] in extra]
        augmented = background.run_augmented(dict(design, predict=eligible), adapter.FEATURES, extra)
        constant = [k for k in adapter.FEATURES if augmented["fit"]["scale"][k] == 0]
        candidate = {r["unit_id"]: r["baseline"] for r in augmented["predictions"]}
        require(candidate.keys() == extra.keys() - history.keys(), "结构预测与合格单位不一致")
        stratified, support = nonlinear.compare(design, adapter.FEATURES, extra)
        require(stratified.keys() == future.keys(), "非线性对照须保留所有验证单位")
        require(all(p["model"] is None or (p["baseline"] is not None and uid in candidate)
                    for uid, p in stratified.items()), "非线性配对缺背景或合格结构")
    for row in study["pairs"]:
        uid = row["unit_id"]
        row["baseline"] = primary[uid]
        if learned:
            row["model"] = candidate.get(uid)
    audit(study, plan["analysis_at"], descriptive=grouped)
    answered = sum(r["model"] is not None for r in study["pairs"])
    require(answered + sum(reasons.values()) == len(future), "弃权与实际覆盖不一致")
    inputs = verify_study._fingerprint(study, design)
    code = _revision(adapter)
    # 每份收据可在该人入组时单独生成，不依赖其他验证人。全组摘要可由独立保管的收据重建。
    training = _digest(["yi-event-pilot/2", code, dict(plan, history=history, predict=[])])
    receipts = [_digest([training, future[row["unit_id"]], row, stratified.get(row["unit_id"])])
                for row in study["pairs"]]
    seal = _digest(sorted(receipts))
    report = dict(**group, scope="feasibility_only", real_world_gain="not_established",
                  hours=hours, analysis_at=plan["analysis_at"], mapping_sha256=code,
                  sealed_sha256=seal, unit_receipts=receipts, history_n=len(history), enrolled=len(future), answered=answered,
                  abstentions=dict(reasons), background_features=base["features"],
                  omitted_background=sorted(set(background.FIELDS[subject])-set(base["features"])),
                  candidate_features=list(adapter.FEATURES) if learned else [],
                  constant_in_training=constant,
                  limits="只核对给定材料。无法证明已事前封存、盘面真实、样本独立或没有泄漏。")
    if bazi:
        report["limits"] += "须在入组前独立核验成年资格，包括缺出生资料和结构弃权者。"
    if learned:
        report["nonlinear"] = dict(
            scope="sensitivity_only", support=support,
            limits="非主终点。按背景及加结构后的精确取值分格，支持不足则弃权。"
                   "增强侧未支持数含结构缺失。净少错只比较四路共同作答且结局已核验者，"
                   "按背景错数减增强错数计算，不补位，不能外推或认定结构有独立贡献。")
    if grouped:
        report["social_context"] = dict(scope="descriptive_only")
        if holdout:
            report["source_holdout"] = True
            report["limits"] += "只核对所给来源标签互斥，未证明来源真实或未参与选模。"
    return report, study, design, inputs, stratified, units


def _sensitivity(pairs, stratified, primary):
    """只在已经核对封存和结局的同一批人上复算两种错判差。"""
    missing = dict(lost=0, unverifiable=0, pending=0)
    verified = 0
    errors = dict(nonlinear_baseline=0, nonlinear_model=0, linear_baseline=0, linear_model=0)
    for row in pairs:
        exact = stratified[row["unit_id"]]
        if exact["model"] is None:
            continue
        y = OUTCOMES.get(row["state"])
        if y is None:
            missing[row["state"]] += 1
            continue
        verified += 1
        for arm in ("baseline", "model"):
            errors["nonlinear_" + arm] += exact[arm] != y
            errors["linear_" + arm] += row[arm] != y
    cells = primary["cells"]
    main_net = cells["model_only"] - cells["baseline_only"] if primary["verified"] else None
    net = errors["nonlinear_baseline"] - errors["nonlinear_model"] if verified else None
    flags = []
    if any(r["model"] is not None and stratified[r["unit_id"]]["model"] is None for r in pairs):
        flags.append("insufficient_support")
    if net is not None and main_net is not None and net * main_net < 0:
        flags.append("opposes_primary")
    return dict(joint=verified + sum(missing.values()), verified=verified, missing_by_state=missing,
                primary_verified=primary["verified"], primary_net=main_net, flags=flags,
                errors=errors if verified else None,
                nonlinear_net=net,
                linear_net=errors["linear_baseline"] - errors["linear_model"] if verified else None)


def registry_entry(plan):
    """单人入组时显式导出。独立保管人须当场留存，按同一组追加 entries。"""
    report = run(plan)
    require(report["enrolled"] == 1, "仅单人计划可导出事前登记条目")
    row = plan["predict"][0]
    entry = dict(unit_id=row["unit_id"], sealed_at=row["sealed_at"], receipt=report["unit_receipts"][0])
    return dict({k: plan[k] for k in GROUP}, entries=[entry])


def _match_registry(registry, report, pairs):
    if isinstance(registry, Path):
        registry = read_study(registry)
    require(type(registry) is dict and set(registry) == {*GROUP, "entries"}
            and all(registry[k] == report[k] for k in GROUP), "登记表与试点分组不符")
    entries = _index(registry["entries"], {"unit_id", "sealed_at", "receipt"})
    require(entries.keys() == {p["unit_id"] for p in pairs}, "登记表须逐人覆盖全部入组单位")
    for pair, receipt in zip(pairs, report["unit_receipts"], strict=True):
        entry = entries[pair["unit_id"]]
        require(timestamp(entry["sealed_at"]) == timestamp(pair["sealed_at"]), "登记时点与封存不符")
        require(entry["receipt"] == receipt, "逐人登记收据与复算不符")
    return len(entries)


def run(plan, *, outcomes=None, sealed_sha256=None, registry=None):
    """先核对独立留存的登记表或单时点摘要，匹配后才读取盲核表。"""
    require(outcomes is not None or sealed_sha256 is None, "须同时给结局表和原始摘要")
    require(outcomes is None or registry is not None or sealed_sha256 is not None,
            "须同时给结局表和原始登记表或摘要")
    report, study, design, inputs, stratified, units = _prepare(plan)
    pairs = study["pairs"]
    batches = len({timestamp(row["sealed_at"]) for row in pairs})
    matched = _match_registry(registry, report, pairs) if registry is not None else None
    report["registration"] = dict(batches=batches, matched=matched)
    report["limits"] += "名单匹配只说明给定条目一致，名单完整性及留存时间须外部核实。"
    if outcomes is None:
        return report
    require(batches == 1 or matched is not None, "跨时点入组须提供逐人登记表，不能只凭合并摘要核验")
    if sealed_sha256 is not None:
        require(sealed_sha256 == report["sealed_sha256"], "输入、版本或方向已偏离封存")
    if isinstance(outcomes, Path):
        outcomes = read_study(outcomes)
    require(type(outcomes) is dict and set(outcomes) == {*GROUP, "results"}
            and all(outcomes[k] == plan[k] for k in GROUP), "核验表与试点分组不符")
    by_id = _index(outcomes["results"], {"unit_id", "state", "resolved_at", "receipt"})
    require(by_id.keys() == {p["unit_id"] for p in study["pairs"]}, "核验表必须覆盖全部入组单位")
    for row, receipt in zip(study["pairs"], report["unit_receipts"], strict=True):
        outcome = by_id[row["unit_id"]]
        require(outcome["receipt"] == receipt, "核验行与该单位的原始封存不符")
        row.update(state=outcome["state"], resolved_at=outcome["resolved_at"])
    result = verify_study.verify(study, design, plan["analysis_at"], sealed_sha256=inputs, descriptive=units is not None)
    report["audit"] = result
    if units is not None:
        context = social_context.diagnose(study, plan["analysis_at"], units=units)
        primary = result[result["primary"]]
        require(context["mature"] == result["mature"] and context["verified"] == primary["verified"]
                and all(context["person"][k] == primary[k] for k in ("observed_delta", "delta_bounds")),
                "社群诊断与主项不一致")
        report["social_context"] = context
    if stratified:
        comparison = _sensitivity(study["pairs"], stratified, result[result["primary"]])
        report["nonlinear"]["audit"] = comparison
        if "opposes_primary" in comparison["flags"]:
            report["nonlinear"]["warning"] = (
                "分层净少错与全体已核验主项方向相反。分层为非主终点，须核对支持范围和回退影响。")
    if not report["answered"]:
        report["interpretation"] = "全部弃权。主比较只反映历史多数类回退，不能归因于推演。"
    elif report["candidate_features"] and report["constant_in_training"] == report["candidate_features"]:
        report["interpretation"] = "训练期结构列全部恒定，无法识别增量贡献。"
    elif not result["background"]["verified"]:
        report["interpretation"] = "没有可核实的共同作答，无法检验本人结构的贡献。"
    else:
        report["interpretation"] = "仅供先导排错。须独立确认，不能据此更新推演权重。"
    if units is not None and any(report["social_context"][group][key]
                                 for group in ("cluster", "source")
                                 for key in ("equal_weight_flip", "leave_one_out_flip")):
        report["interpretation"] += "群组等权或去掉单组可使结果反向，不能外推至其他人群。"
    elif units is not None and any(context[g][k] for g in ("cluster", "source")
                                   for k in ("equal_weight_erases_gain", "leave_one_out_erases_gain")):
        report["interpretation"] += "群组等权或去掉单组可使表面优势归零。"
    if units is not None and any(context[g]["insufficient_groups"] for g in ("cluster", "source")):
        report["interpretation"] += "至少一个分组维度缺少两个有核验的组，不能判断删组稳定性。"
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


def _check_registry(plan, outcomes):
    """最后一位缺资料者在首批到期后入组，整段试验的时间表从第一份收据起固定。"""
    from tempfile import TemporaryDirectory

    plan, outcomes = deepcopy((plan, outcomes))
    rows = plan["predict"]
    later = timestamp(plan["validation_end"]) + timedelta(hours=1)
    rows[-1]["sealed_at"] = later.isoformat()
    end = (later + timedelta(hours=PILOTS[plan["subject"]][1])).isoformat()
    plan.update(validation_end=end, analysis_at=end)
    outcomes["results"][-1]["resolved_at"] = end
    registry = dict({k: plan[k] for k in GROUP}, entries=[])
    entries = registry["entries"]
    for row, result in zip(rows, outcomes["results"], strict=True):
        item = registry_entry(dict(plan, predict=[row]))
        entries.extend(item["entries"])
        result["receipt"] = entries[-1]["receipt"]
    entries[0]["sealed_at"] = entries[0]["sealed_at"].replace("+00:00", "Z")
    pre = run(plan, registry=registry)
    require("audit" not in pre and pre["registration"] == dict(batches=2, matched=4),
            "事前名单核对计数错误")
    replay = run(plan, registry=dict(registry, entries=entries[::-1]), outcomes=outcomes)
    require(replay["sealed_sha256"] == pre["sealed_sha256"] and replay["audit"]["mature"] == 4
            and replay["audit"]["states"]["lost"] == 1 and replay["abstentions"]["missing_analysis"] == 1
            and "valid-0" not in json.dumps(replay), "滚动核验分母或匿名性错误")
    rejected = check_rejection(registry_entry, plan)
    rejected += check_rejection(run, plan, outcomes=outcomes, sealed_sha256=pre["sealed_sha256"])
    rejected += check_rejection(run, plan, outcomes=outcomes, registry=registry, sealed_sha256="0" * 64)
    rejected += check_rejection(run, plan, registry=dict(registry, version="changed"))
    rejected += check_rejection(run, plan, registry=dict(registry, entries=entries + entries[:1]))
    for patch in (dict(unit_id="renamed"), dict(sealed_at=rows[0]["sealed_at"]),
                  dict(receipt=entries[0]["receipt"]), dict(outcome=1)):
        altered = entries[:-1] + [dict(entries[-1], **patch)]
        rejected += check_rejection(run, plan, registry=dict(registry, entries=altered))
    # 名单不符或分析截止未到期时必须先拒收。如提前打开不存在的核验表，OSError 会使自检失败。
    with TemporaryDirectory() as directory:
        unopened = Path(directory) / "_unread.json"
        early = dict(plan, analysis_at=(timestamp(end) - timedelta(seconds=1)).isoformat())
        rejected += check_rejection(run, early, registry=registry, outcomes=unopened)
        rejected += check_rejection(run, plan, registry=dict(registry, entries=entries[:-1]), outcomes=unopened)
    for index in (2, 3):  # 同时从计划和盲核表中删失访或弃权者，再提交重算摘要。
        p, o = deepcopy((plan, outcomes))
        p["predict"].pop(index)
        o["results"].pop(index)
        rejected += check_rejection(run, p, registry=registry, outcomes=o, sealed_sha256=run(p)["sealed_sha256"])
    return rejected


def _check_context(plan, outcomes, ordinary):
    """启用分组只改变报告与封存。不能靠分组泄漏信息、换人或删失访者。"""
    p, o = deepcopy(plan), deepcopy(outcomes)
    p["social_context"] = True
    for kind in ("history", "predict"):
        for i, row in enumerate(p[kind]):
            row.update(cluster=f"private_{kind}_{i//2}", source=f"private_site_{i%2}")
    _bind_fixture(p, o)
    before = run(p)
    digest = before["sealed_sha256"]
    require(before["social_context"] == {"scope": "descriptive_only"}
            and digest != ordinary["sealed_sha256"], "分组未封存或过早计算")
    receipts = [registry_entry(dict(p, predict=[r]))["entries"][0] for r in p["predict"]]
    registry = dict({key: p[key] for key in GROUP}, entries=receipts)
    observed = run(p, outcomes=o, registry=registry)
    audit = observed["audit"]
    require(observed["social_context"]["missing"] == 1 and "private_" not in json.dumps(observed)
            and "matched_control" not in audit, "分组复算泄漏标签或删除缺失者")
    for key in ("background", "background_with_fallback", "historical"):
        expected = {k: v for k, v in ordinary["audit"][key].items()
                    if k not in ("p_two_sided", "p_underflow", "bootstrap")}
        require(audit[key] == expected, "引入分组改变配对或保留了独立性推断")
    rejected = check_rejection(run, dict(p, social_context=1))
    rejected += check_rejection(run, dict(p, source_holdout=True))
    rejected += check_rejection(run, dict(plan, source_holdout=True))
    unseen = deepcopy(p)
    for row in unseen["predict"]:
        row["source"] = "new_site"
    rejected += check_rejection(run, dict(unseen, source_holdout=1))
    holdout = dict(unseen, source_holdout=True)
    require(run(unseen)["sealed_sha256"] != run(holdout)["sealed_sha256"], "留出设置未封存")
    fresh = deepcopy(o)
    _bind_fixture(holdout, fresh)
    held = run(holdout, outcomes=fresh, sealed_sha256=run(holdout)["sealed_sha256"])
    require(held["source_holdout"] and held["social_context"]["source_counts"] ==
            dict(training=2, validation=1, overlap=0), "留出来源计数错误")
    for kind, key in (("history", "source"), ("predict", "cluster")):
        altered = deepcopy(p)
        altered[kind][0][key] = "changed"
        rejected += check_rejection(run, altered, registry=registry)
        del altered[kind][0][key]
        rejected += check_rejection(run, altered)
    p["predict"][0]["cluster"] = p["history"][0]["cluster"]
    return rejected + check_rejection(run, p)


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
    if plan["topic"] == "reply_7d":
        require("nonlinear" not in data, "直接判向混入了学习组")
    else:
        support = before["nonlinear"]["support"]
        check = data["nonlinear"]["audit"]
        require("audit" not in before["nonlinear"] and support["baseline_supported"] == 4
                and support["model_supported"] == 3 and support["missing_structure"] == 1
                and check["joint"] == 3 and check["verified"] == 2 and check["missing_by_state"]["lost"] == 1
                and check["linear_net"] == check["nonlinear_net"] == 0, "同人支持量或失访分母错误")
        sparse = deepcopy(plan)
        for row in sparse["predict"]:
            row["x"][plan["features"][0]] = 3  # 历史未见的背景，候选结构仍可用。
        updated = deepcopy(outcomes)
        _bind_fixture(sparse, updated)
        empty = run(sparse, outcomes=updated, sealed_sha256=run(sparse)["sealed_sha256"])
        require(empty["answered"] == 3 and empty["nonlinear"]["support"]["baseline_supported"] == 0
                and empty["nonlinear"]["audit"]["linear_net"] is None
                and empty["nonlinear"]["audit"]["flags"] == ["insufficient_support"]
                and empty["nonlinear"]["audit"]["nonlinear_net"] is None, "无支持仍比较或影响了主分析")
    rejected = _check_context(plan, outcomes, data) + _check_registry(plan, outcomes)
    for rows in (plan["history"], plan["predict"], outcomes["results"]):
        rows.reverse()
    require(replay() == data, "行顺序改变封存复算")
    for patch in ({"extra": [{"resolved_at": plan["analysis_at"]}]}, {"extra": {"firstReplyAt": None}},
                  {"lineage": dict(engine_revision="changed", sources_revision="different",
                                   rule_set_version=plan["predict"][-1]["analysis"].get("rule_set_version", "test"))}):
        bad = deepcopy(plan)
        row = bad["predict"][-1]
        row["analysis"] = dict(row["analysis"], **patch)
        rejected += check_rejection(run, bad)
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
        rejected += check_rejection(run, dict(plan, nonlinear=before["nonlinear"]))
        rejected += check_rejection(replay, sparse, updated)
    if subject == "bazi":
        bad = deepcopy(plan)
        bad["history"][0]["sealed_at"] = "1999-01-01T00:00:00Z"
        rejected += check_rejection(run, bad)
        # 预测行即使因子时、日期错位或结构不全弃权，也不能绕开入组年龄要求。
        for clock, day in (("2010-06-15 23:30", "2010-06-15"), ("2030-06-15 12:30", "2000-06-15"),
                           ("2000-06-15 12:30", "2010-06-15"), (None, "2008-06-14")):
            probe = _adapter(subject).fixture_analysis()
            probe["birth"]["datetime"] = clock
            probe["input_status"].update(birth_date=day, representative_time="23:30")
            bad = deepcopy(plan)
            bad["predict"][0]["analysis"] = probe
            rejected += check_rejection(run, bad)
        probe["birth"]["datetime"] = "2000-06-16 12:30"
        probe["input_status"].update(birth_date="2000-06-15", representative_time="12:30")
        require(run(bad)["abstentions"].get("time_mismatch") == 1, "成年日期错位须保留一般弃权")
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
    if "nonlinear" in fallback:
        require(fallback["nonlinear"]["support"]["missing_structure"] == 4
                and fallback["nonlinear"]["audit"]["joint"] == 0, "结构全缺仍有可比单位")
    return dict(rejected=rejected, answered=before["answered"], abstentions=before["abstentions"])


def selftest(subject=None):
    # 同一封存下，仅改变人工结局，净少错必须反号。没有结局不能算作零收益。
    pairs = [dict(unit_id="one", baseline=1, model=0)]
    exact = {"one": dict(baseline=0, model=1)}
    for state, expected in (("occurred", (1, -1)), ("not_occurred", (-1, 1)), ("lost", (None, None))):
        pairs[0]["state"] = state
        primary = dict(verified=int(state != "lost"),
                       cells=dict(model_only=int(state == "not_occurred"), baseline_only=int(state == "occurred")))
        observed = _sensitivity(pairs, exact, primary)
        require((observed["nonlinear_net"], observed["linear_net"]) == expected, "同人错判差方向错误")
        require(observed["flags"] == ([] if state == "lost" else ["opposes_primary"]), "主项反号诊断错误")
    checks = {}
    for name in ([subject] if subject else PILOTS):
        checks[name] = dict(adapter=_adapter(name).selftest(), integrated=_check(name))
        if name == "liuyao":
            checks[name]["learned"] = _check(name, learned_reply=True)
    return dict(selftest="ok", synthetic=True, checks=checks, social_context=social_context.selftest())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    modes = ap.add_mutually_exclusive_group(required=True)
    modes.add_argument("--plan", type=Path, help="事前计划与脱敏分析，单独提供时只生成摘要与覆盖计数")
    modes.add_argument("--selftest", action="store_true", help="只用合成输入检查映射、封存和核验")
    ap.add_argument("--subject", choices=PILOTS, help="仅在自检时选择本科")
    ap.add_argument("--registry-entry", action="store_true", help="单人事前计划仅导出匿名登记条目，须当场独立保存")
    ap.add_argument("--registry", type=Path, help="显式核对独立保管的全员登记表，跨时点核验必需")
    ap.add_argument("--sealed-sha256", help="独立保管的事前摘要，须与核验表一起提供，单一时点可代替登记表")
    ap.add_argument("--outcomes", type=Path, help="全体入组单位的独立核验表")
    ap.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = ap.parse_args()
    checking = args.outcomes or args.sealed_sha256 is not None or args.registry
    if args.selftest and (checking or args.registry_entry):
        ap.error("合成自检不接受核验文件、登记选项或摘要")
    if args.plan and args.subject:
        ap.error("真实文件由计划指定科别")
    if args.registry_entry and checking:
        ap.error("--registry-entry 仅接受单人计划")
    if (args.outcomes is None and args.sealed_sha256 is not None
            or args.outcomes and args.sealed_sha256 is None and not args.registry):
        ap.error("须同时给 --outcomes 和 --sealed-sha256 或 --registry")
    try:
        if args.selftest:
            result = selftest(args.subject)
        else:
            plan = read_study(args.plan, background=True)
            if args.registry_entry:
                result = registry_entry(plan)
            else:
                result = run(plan, outcomes=args.outcomes, sealed_sha256=args.sealed_sha256, registry=args.registry)
        print_report(result, args.json)
    except (OSError, ValueError, ArithmeticError) as exc:
        ap.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
