"""独立单位确认试验的事前准入。只接收 event_pilot 的未揭晓预览。

同一人是否换号、记录及封存是否确在事前、跨单位依赖和取样完整性仍须人工核查。
齐列不代表背景充分。恒定和线性冗余仅作训练期风险提示，不据此删列或改模型。
"""
from collections import Counter
from datetime import timedelta
from math import fsum, sqrt

if __package__:
    from . import background, event_pilot as pilot
    from .study_common import GROUP, check_rejection, require, timestamp
else:
    import background
    import event_pilot as pilot
    from study_common import GROUP, check_rejection, require, timestamp


def validate_design(design):
    fields = {"delta_bp", "min_coverage_bp", "min_verified_bp", "target_n"}
    require(type(design) is dict and set(design) == fields, "确认设计字段缺失或多余")
    require(all(type(x) is int for x in design.values()), "确认设计各项须为非布尔整数")
    require(0 <= design["delta_bp"] <= 9999, "最小增量须为 0 至 9999 基点")
    require(all(1 <= design[k] <= 10000 for k in ("min_coverage_bp", "min_verified_bp")),
            "覆盖和核验门槛须为 1 至 10000 基点")
    require(design["target_n"] >= 2, "固定入组人数至少为 2")


def _extend(basis, column):
    """训练列去均值并按极差缩放。两轮正交化后的微小残差只触发提醒。"""
    low, high = min(column), max(column)
    if low == high:
        return "constant"
    values = [(x - low) / (high - low) for x in column]
    mean = fsum(values) / len(values)
    residual = [v - mean for v in values]
    for _ in range(2):
        for axis in basis:
            scale = fsum(x*y for x, y in zip(axis, residual))
            residual = [y - scale*x for x, y in zip(axis, residual)]
    norm = sqrt(fsum(x*x for x in residual))
    if norm <= 1e-10:
        return "redundant"
    basis.append([x/norm for x in residual])
    return "varying"


def _candidate(subject, adapter, row):
    if row["analysis"] is None:
        return None
    if subject == "bazi":
        item = adapter.extract(row["analysis"])
    else:
        seal = row["sealed_at"]
        end = timestamp(seal) + timedelta(hours=pilot.PILOTS[subject][1])
        item = adapter.research_feature(row["analysis"], sealed_at=seal, window_end=end.isoformat())
    return item["x"] if item["status"] == "ok" else None


def concentration(plan):
    """整批准入后仅统计候验输入组合。相同不等于同人，不同也不能证明独立。"""
    subject = plan["subject"]
    adapter = pilot._adapter(subject)
    groups, backgrounds = Counter(), set()
    for row in plan["predict"]:
        x = tuple(row["x"][k] for k in background.FIELDS[subject])
        backgrounds.add(x)
        candidate = _candidate(subject, adapter, row)
        z = None if candidate is None else tuple(candidate[k] for k in adapter.FEATURES)
        groups[timestamp(row["sealed_at"]), x, z] += 1
    largest = max(groups.values(), default=0)
    flags = []
    if largest > 1:
        flags.append("repeated_predictor_inputs")
    if len(backgrounds) == 1:
        flags.append("single_validation_background")
    return dict(n=len(plan["predict"]), distinct_inputs=len(groups), largest_group=largest,
                distinct_backgrounds=len(backgrounds), flags=flags)


def _warnings(subject, history, preview):
    """仅用训练列，不读取候验结构、作答、结局或登记批次来决定提醒。"""
    basis, flags = [], []
    for name in background.FIELDS[subject]:
        status = _extend(basis, [float(row["x"][name]) for row in history])
        if status != "varying":
            flags.append(status + "_background")
    if not basis:
        flags.append("all_background_constant")
    adapter = pilot._adapter(subject)
    require(preview.get("candidate_features") == list(adapter.FEATURES), "候选结构列与专题不符")
    candidates = []
    for row in history:
        item = _candidate(subject, adapter, row)
        require(item is not None, "历史候选结构不完整")
        candidates.append(item)
    constant, extended = [], basis.copy()
    for name in adapter.FEATURES:
        col = [float(x[name]) for x in candidates]
        status = _extend(extended, col)
        if status == "constant":
            constant.append(name)
        elif status == "redundant":
            flags.append("candidate_redundant_with_background"
                         if _extend(basis.copy(), col) == "redundant" else "redundant_candidate")
    require(constant == preview.get("constant_in_training"), "训练候选恒定列与预览不符")
    require(len(constant) < len(adapter.FEATURES), "训练候选列全部恒定，无法检验增量")
    if constant:
        flags.append("partial_constant_candidate")
    return sorted(set(flags))


def validate(plan, design, preview, *, single=False):
    """上游以当前计划调用 pilot.run，校验时间和字段值。此处核对事前设计及齐列。

    single 仅用于逐人出具登记条目，不把最终目标人数改成一人。
    """
    validate_design(design)
    require(type(single) is bool, "逐人登记开关须为布尔值")
    require(type(plan) is dict and set(plan) == pilot.PLAN, "仅限无分组的完整独立单位计划")
    require(type(preview) is dict and not {"audit", "social_context", "source_holdout"} & preview.keys(),
            "仅限未揭晓的独立单位预览")
    subject = plan["subject"]
    require((subject, plan["topic"]) in (("bazi", "course_90d"), ("liuyao", "reply_7d_learned"))
            and all(plan[k] == preview.get(k) for k in GROUP), "确认专题或预览分组不符")
    fields, features = background.FIELDS[subject], plan["features"]
    require(type(features) is list and len(features) == len(fields) and all(k in features for k in fields)
            and preview.get("background_features") == features and preview.get("omitted_background") == [],
            "须事前固定本科全部背景字段，不得遗漏、重复或另增")
    shared = {"unit_id", "sealed_at", "analysis", "x"}
    history = pilot._index(plan["history"], shared | {"observed_at", "outcome"})
    future = pilot._index(plan["predict"], shared)
    require(not history.keys() & future.keys(), "训练与确认单位重叠")
    require(type(preview.get("enrolled")) is int and preview["enrolled"] == len(future)
            == (1 if single else design["target_n"]), "实际入组人数、预览与登记设计不符")
    require(type(preview.get("history_n")) is int and preview["history_n"] == len(history),
            "训练人数与预览不符")
    expected = set(fields)
    for rows in (history, future):
        require(all(type(r["x"]) is dict and r["x"].keys() == expected for r in rows.values()),
                "每一行均须具备完整背景字段")
    return _warnings(subject, history.values(), preview)


def _check_concentration(plan):
    first, _, other = plan["predict"][:3]  # 相同背景，不同候选值
    clean = concentration(dict(plan, predict=[first, other]))
    require(clean == dict(n=2, distinct_inputs=2, largest_group=1, distinct_backgrounds=1,
                          flags=["single_validation_background"]), "不同结构被混为一组")
    clone = dict(first, unit_id="renamed", analysis=dict(first["analysis"], metadata={"note": "synthetic"}))
    clone["sealed_at"] = timestamp(first["sealed_at"]).isoformat().replace("+00:00", "Z")
    masked = concentration(dict(plan, predict=[first, clone, other]))
    require(masked == dict(n=3, distinct_inputs=2, largest_group=2, distinct_backgrounds=1,
                           flags=["repeated_predictor_inputs", "single_validation_background"]),
            "换号、非预测元数据或等价时区不应掩盖重复输入")
    missing, invalid = dict(first, analysis=None), dict(clone, analysis={})
    check = concentration(dict(plan, predict=[missing, invalid, other]))
    require(check == masked, "弃权须统一计入，不能因缺失原因不同而拆分")
    later = (timestamp(first["sealed_at"]) + timedelta(minutes=1)).isoformat()
    sample = [missing, dict(invalid, sealed_at=later), other, plan["predict"][-1]]
    require(concentration(dict(plan, predict=sample)) == dict(
        n=4, distinct_inputs=4, largest_group=1, distinct_backgrounds=2, flags=[]),
        "不同时点或背景不应合并")


def selftest(subject=None):
    if __package__:
        from .confirmation_probe import _plan
    else:
        from confirmation_probe import _plan

    require(subject is None or subject in tuple(pilot.PILOTS), "无效科别")
    subjects = (subject,) if subject else tuple(pilot.PILOTS)
    low = dict(delta_bp=0, min_coverage_bp=1, min_verified_bp=1, target_n=2)
    validate_design(low)
    validate_design(dict(low, delta_bp=9999, min_coverage_bp=10000, min_verified_bp=10000))
    bad = [None, [], dict(low, extra=0), dict(low, target_n=1), dict(low, delta_bp=-1),
           dict(low, delta_bp=10000)]
    for key in low:
        bad.append({k: v for k, v in low.items() if k != key})
        bad.extend(dict(low, **{key: v}) for v in (True, False, float(low[key]), str(low[key])))
    for key in ("min_coverage_bp", "min_verified_bp"):
        bad.extend(dict(low, **{key: v}) for v in (0, 10001))
    rejected = sum(check_rejection(validate_design, d) for d in bad)
    for subject in subjects:
        plan, design, _ = _plan(subject)
        _check_concentration(plan)
        preview = pilot.run(plan)
        flags = validate(plan, design, preview)
        require(flags == ["constant_background"], "训练常数背景须提示")
        single = dict(plan, predict=plan["predict"][:1])
        first = pilot.run(single)
        require(validate(single, design, first, single=True) == flags, "逐人登记改变了训练提醒")
        rejected += check_rejection(validate, single, design, first)
        rejected += check_rejection(validate, plan, design, preview, single=True)
        rejected += check_rejection(validate, single, design, first, single=1)
        rejected += check_rejection(validate, plan, dict(design, target_n=len(plan["predict"])-1), preview)
        for changes in (dict(social_context=False), dict(source_holdout=True), dict(topic="reply_7d"),
                        dict(features=plan["features"][:-1]), dict(features=plan["features"]*2)):
            rejected += check_rejection(validate, dict(plan, **changes), design, preview)
        for changes in (dict(omitted_background=["missing"]), dict(candidate_features=[]),
                        dict(audit={}), dict(enrolled=True), dict(social_context={})):
            rejected += check_rejection(validate, plan, design, dict(preview, **changes))
        for part in ("history", "predict"):
            rows = plan[part]
            missing = dict(rows[0], x={})
            for row in (missing, rows[1]):
                altered = dict(plan, **{part: [row, *rows[1:]]})
                rejected += check_rejection(validate, altered, design, preview)
        history = plan["history"]
        fixed = dict(plan, history=[dict(r, analysis=history[0]["analysis"]) for r in history])
        rejected += check_rejection(validate, fixed, design, pilot.run(fixed))
        rejected += check_rejection(validate, fixed, design, preview)
        # 训练背景全平坦仍可登记。候验结构缺失的人也要保留在完整名单和目标分母。
        plain = dict(plan, history=[dict(r, x=history[0]["x"]) for r in history])
        require("all_background_constant" in validate(plain, design, pilot.run(plain)), "未识别全平坦背景")
        end = (timestamp(plan["validation_end"]) + timedelta(days=1)).isoformat()
        later = dict(plan["predict"][0], analysis=None,
                     sealed_at=(timestamp(plan["validation_start"]) + timedelta(days=1)).isoformat())
        mixed = dict(plan, predict=[later, *plan["predict"][1:]], validation_end=end, analysis_at=end)
        pre = pilot.run(mixed)
        require(pre["registration"]["batches"] == 2 and validate(mixed, design, pre) == flags,
                "多时点或结构弃权不应改变训练提醒")
        # 将一个合成候选同时复制到两列背景。只提醒 L2 惩罚变弱风险，不改原预测。
        for row in history:
            if subject == "liuyao":
                z = int(row["analysis"]["conclusion"]["方向"] == "吉")
                row["x"].update(channel_flag=z, message_type_flag=1-z)
            else:
                z = row["analysis"]["strength"]["sheng_fu"]
                row["x"].update(course_hours=z, available_hours=10-z)
        risks = validate(plan, design, pilot.run(plan))
        require({"redundant_background", "candidate_redundant_with_background"} <= set(risks),
                "完全复制与反向编码未提示冗余")
    return dict(selftest="ok", synthetic=True, rejected=rejected, multiple_batches=True)
