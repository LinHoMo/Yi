"""强背景对照：把计划选定的背景换成本科全部登记字段后，结构增量是否仍然存在。

只在两科事件学习专题使用，只读脱敏计划、结构与已核验结局，不读个人资料、不重算盘面。
非线性的精确分层检查在 nonlinear.py；本模块问的是另一件事：事件计划允许只选背景子集，
若改用全部登记字段（六爻的时间戳与互动线索、八字的课程负荷与进度都在其中）后增量消失，
则该表面增益可由背景遗漏解释，不得归因为术数结构。本模块只报逐人方向与错判计数，
不作区间、显著性、因果或现实增益声称；四臂都只能用事前登记的字段，不临时加列。
"""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

if __package__:
    from . import background, study_common as common
else:
    import background
    import study_common as common

require = common.require
ARMS = {
    "bazi": ("course_90d", ("bazi_support", "bazi_drain")),
    "liuyao": ("reply_7d_learned", ("liuyao_proxy",)),
}
LABELS = ("plan", "plan_augmented", "full", "full_augmented")


def _project(design, features):
    """按同一批行投影出只含指定背景字段的计划，不重排序、不改时间。"""
    out = dict(design, features=list(features))
    for part in ("history", "predict"):
        out[part] = [dict(row, x={k: row["x"][k] for k in features}) for row in design[part]]
    return out


def _validate(design, extra):
    require(isinstance(design, dict) and set(design) == background.TOP, "研究字段缺失或多余")
    group = {key: design[key] for key in common.GROUP}
    subject = group["subject"]
    require(all(common.valid_name(v, printable=True) for v in group.values()) and subject in ARMS
            and group["topic"] == ARMS[subject][0], "仅允许已登记的本科事件学习专题")
    names, full = ARMS[subject][1], list(background.FIELDS[subject])
    features = design["features"]
    require(isinstance(features, list) and features and len(set(features)) == len(features)
            and all(k in full for k in features), "须从本科登记背景字段中选非重复子集")
    require(design["history"] and design["predict"], "历史与预测都至少一行")
    end = common.timestamp(design["train_end"])
    seen = set()
    # 全背景口径：每行必须带齐全部登记字段，否则无法作「改用更强背景」的比较。
    try:
        list(background._rows(design["history"], group, end, full, seen, True))
        list(background._rows(design["predict"], group, end, full, seen, False))
    except ArithmeticError as exc:
        raise ValueError("数值超出可计算范围") from exc
    require(isinstance(extra, dict) and set(extra) == seen, "结构表须恰好覆盖全部单位")
    # 复用附加列校验：六爻只收二元代理，八字只收有限数值。单位唯一性须重新起账，
    # 否则上面已登记过的编号会被当成重复。
    checked = set()
    for part in ("history", "predict"):
        list(background._rows(design[part], group, end, full, checked, part == "history",
                              names=names, extra=extra))
    return subject, names, full


def compare(design, extra):
    """返回四臂逐人方向。全背景臂用本科全部登记字段，计划臂用预注册选定的子集。"""
    subject, names, full = _validate(design, extra)
    arms = {}
    for label, features, augmented in (("plan", design["features"], False),
                                       ("plan_augmented", design["features"], True),
                                       ("full", full, False),
                                       ("full_augmented", full, True)):
        study = _project(design, features)
        result = (background.run_augmented(study, names, extra) if augmented
                  else background.run(study))
        arms[label] = {row["unit_id"]: row["baseline"] for row in result["predictions"]}
    units = arms["plan"]
    require(all(set(arms[label]) == set(units) for label in LABELS), "四臂单位集合不一致")
    info = dict(history_n=len(design["history"]), enrolled=len(units),
                features=list(design["features"]), full_features=full,
                plan_equals_full=list(design["features"]) == full)
    return dict(subject=subject, topic=design["topic"],
                units={uid: {label: arms[label][uid] for label in LABELS} for uid in units},
                info=info)


def gains(result, outcomes):
    """按已核验结局统计四臂错判人数与两种增量。结局须恰好覆盖全部预测单位。"""
    units = result["units"]
    require(isinstance(outcomes, dict) and set(outcomes) == set(units), "结局须恰好覆盖全部预测单位")
    require(all(common.binary(v) for v in outcomes.values()), "结局须为整数 0 或 1")
    errors = {label: sum(units[uid][label] != outcomes[uid] for uid in units) for label in LABELS}
    plan_gain = errors["plan"] - errors["plan_augmented"]
    full_gain = errors["full"] - errors["full_augmented"]
    return dict(n=len(units), errors=errors, plan_gain=plan_gain, full_gain=full_gain,
                background_omission=plan_gain - full_gain,
                absorbed=plan_gain > 0 and full_gain <= 0, survives=full_gain > 0)


def _fields(subject, p, q):
    if subject == "liuyao":
        return {"channel_flag": q, "sent_hour": 9 + 6*q, "wait_hours": 1.5 + 2.5*p,
                "message_type_flag": p, "prior_contacts": 2 + 6*p,
                "prior_reply_hours": 6 + 12*q}
    return {"age_band": 2 + p, "enrolled_days": 3 + 10*q, "course_hours": 20 + 40*q,
            "progress_fraction": 0.1 + 0.8*q, "prior_completions": p,
            "study_sessions": 4 + 6*q, "available_hours": 5 + 3*q, "calendar_month": 1 + 6*q}


def _code(subject, kind, p, q, latent):
    """结构列值。proxy 世界只由已登记背景决定，structure 世界另含背景看不到的位。"""
    bit = int(p and q) if kind == "proxy" else int(latent or q)
    if subject == "liuyao":
        return {"liuyao_proxy": bit}
    support = 2*bit + q
    return {"bazi_support": support, "bazi_drain": 4 - support}


def _fixture(subject, kind):
    """两个世界各 192 个合成单位。格大小不等，避开恰在阈值上的混合概率。"""
    sizes = {(0, 0): 48, (0, 1): 48, (1, 0): 24, (1, 1): 72}
    design = dict(subject=subject, topic=ARMS[subject][0], version="synthetic",
                  features=["prior_contacts" if subject == "liuyao" else "prior_completions"],
                  train_end="2025-02-01T00:00:00Z", history=[], predict=[])
    extra, outcomes = {}, {}
    for part in ("history", "predict"):
        for (p, q), size in sizes.items():
            for i in range(size):
                uid = f"{part[0]}{p}{q}{i:02d}"
                latent = int(i >= size*3//4)
                label = int(p and (q or latent)) if kind == "structure" else int(p and q)
                row = dict(unit_id=uid, x=_fields(subject, p, q))
                if part == "history":
                    row.update(observed_at="2025-01-01T00:00:00Z", outcome=label)
                else:
                    row.update(as_of="2025-03-01T00:00:00Z")
                    outcomes[uid] = label
                design[part].append(row)
                extra[uid] = _code(subject, kind, p, q, latent)
    return design, extra, outcomes


def selftest():
    # 两个世界的四臂错判人数。proxy 世界已由全背景完全决定，structure 世界另有隐位。
    expected = {"proxy": dict(plan=24, plan_augmented=0, full=0, full_augmented=0,
                              plan_gain=24, full_gain=0, absorbed=True, survives=False),
                "structure": dict(plan=18, plan_augmented=0, full=6, full_augmented=0,
                                  plan_gain=18, full_gain=6, absorbed=False, survives=True)}
    report, rejected = {}, 0
    for subject in ARMS:
        report[subject] = {}
        for kind, want in expected.items():
            design, extra, outcomes = _fixture(subject, kind)
            original = deepcopy((design, extra))
            result = compare(design, extra)
            got = gains(result, outcomes)
            require((design, extra) == original, "比较过程改了输入")
            require(got["errors"] == {k: want[k] for k in LABELS}
                    and got["plan_gain"] == want["plan_gain"]
                    and got["full_gain"] == want["full_gain"]
                    and got["absorbed"] is want["absorbed"]
                    and got["survives"] is want["survives"], f"{subject} {kind} 四臂读数不符")
            # 行序与字典序不得改变读数。
            reversed_design = dict(design, history=design["history"][::-1],
                                   predict=design["predict"][::-1])
            require(gains(compare(reversed_design, dict(reversed(extra.items()))), outcomes) == got,
                    f"{subject} {kind} 行序改变读数")
            report[subject][kind] = got
            if kind == "proxy":
                require(got["background_omission"] == 24, "代理世界应完全由背景遗漏解释")
                rejected += _rejections(design, extra, outcomes)
        # 计划已选全部登记字段时，两臂必须完全重合，不得凭空报出背景遗漏。
        design, extra, outcomes = _fixture(subject, "structure")
        whole = dict(design, features=list(background.FIELDS[subject]))
        same = gains(compare(whole, extra), outcomes)
        require(same["plan_gain"] == same["full_gain"] and same["background_omission"] == 0
                and same["errors"]["plan"] == same["errors"]["full"],
                f"{subject} 全背景计划报出了遗漏")
        rejected += common.check_rejection(compare, dict(design, features=["等待"]), extra)
        report[subject]["plan_equals_full"] = same
    return dict(selftest="ok", synthetic=True, units=192, worlds=list(expected),
                subjects=report, rejected_negative=rejected,
                limits=("两个世界都只用已登记字段搭人造背景：proxy 世界结局只由计划字段与"
                        "另一已登记字段决定，结构列是两者的函数；structure 世界另有背景看不到的位，"
                        "结构列含该位。前者验「改用全背景后增量消失」，后者验该检查不是恒判无效。"
                        "这是合成方法检验，未读真实资料，不构成现实增益证据。"))


def _rejections(design, extra, outcomes):
    """负例：字段、时间、附加列与输入形状必须有牙。"""
    name = ARMS[design["subject"]][1][0]
    bad = 0
    for patch in (dict(topic="reply_7d"), dict(features=[]), dict(features=["outcome"]),
                  dict(features=["prior_contacts", "prior_contacts"]), dict(predict=[]),
                  dict(outcome=1)):
        bad += common.check_rejection(compare, dict(design, **patch), extra)
    for part, patch in (("history", dict(observed_at="2025-03-01T00:00:00Z")),
                        ("history", dict(outcome=True)),
                        ("predict", dict(as_of=design["train_end"])),
                        ("predict", dict(unit_id="h0000"))):
        row = deepcopy(design)
        row[part][0].update(patch)
        bad += common.check_rejection(compare, row, extra)
    missing = deepcopy(design)
    missing["history"][0]["x"].pop(background.FIELDS[design["subject"]][-1])
    bad += common.check_rejection(compare, missing, extra)
    bad += common.check_rejection(compare, design, {k: v for k, v in extra.items() if k != "h0000"})
    bad += common.check_rejection(compare, design, dict(extra, foreign=extra["h0000"]))
    # 结构列类型与结局表都要有牙。值域不同：六爻只收整数 0／1，八字收有限数值。
    invalid = ((True, 1.0, -1, 2, "1", None) if design["subject"] == "liuyao"
               else (True, "1", None, float("nan"), float("inf"), -float("inf")))
    for value in invalid:
        bad += common.check_rejection(compare, design,
                                      {**extra, "h0000": dict(extra["h0000"], **{name: value})})
    result = compare(design, extra)
    bad += common.check_rejection(gains, result, dict(outcomes, extra_unit=1))
    bad += common.check_rejection(gains, result, {k: v for k, v in outcomes.items() if k != "p0000"})
    bad += common.check_rejection(gains, result, dict(outcomes, p0000=True))
    bad += common.check_rejection(gains, result, dict(outcomes, p0000=1.0))
    return bad


def _summary(result, outcomes=None):
    units = result["units"]
    summary = dict(subject=result["subject"], topic=result["topic"], info=result["info"],
                   positives={label: sum(row[label] for row in units.values()) for label in LABELS})
    if outcomes is not None:
        summary.update(gains(result, outcomes))
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--selftest", action="store_true", help="只用内存合成记录自检")
    mode.add_argument("--design", type=Path, help="含全部登记背景字段的匿名计划 JSON")
    parser.add_argument("--extra", type=Path, help="结构列 JSON，键为匿名单位编号")
    parser.add_argument("--outcomes", type=Path, help="可选的结局 JSON，键为匿名单位编号、值为 0 或 1")
    parser.add_argument("--json", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args()
    try:
        if args.selftest:
            if args.design or args.extra or args.outcomes:
                parser.error("自检不接受外部文件")
            common.print_report(selftest(), args.json)
            return
        if not args.extra:
            parser.error("--design 需要 --extra")
        design = background.read_study(args.design)
        extra = background.read_study(args.extra)
        outcomes = None
        if args.outcomes:
            outcomes = common.loads(args.outcomes.read_text(encoding="utf-8-sig"))
        common.print_report(_summary(compare(design, extra), outcomes), args.json)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
