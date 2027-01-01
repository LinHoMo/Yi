"""合成方法自检。分离资料可用性与结构值，不读取研究文件，不作现实预测。"""
import argparse
import sys

if __package__:
    from . import background
    from .study_common import print_report, require
else:
    import background
    from study_common import print_report, require


# 六爻正式增强入口只收一列二元代理。这里两科都用公开背景回归的数值列承载
# 人造 X、M、Z，字段不取业务含义，不模拟原始盘，也不放宽任何试点输入。
COLUMNS = {
    "bazi": ("prior_completions", "study_sessions", "available_hours"),
    "liuyao": ("prior_contacts", "channel_flag", "wait_hours"),
}


def _population(prefix):
    cells = [(x, z, i) for x in (0, 1) for z, size in ((None, 40), (1, 20), (2, 20))
             for i in range(size)]
    return {f"{prefix}{j}": row for j, row in enumerate(cells)}


def _label(row, scenario):
    x, z, i = row
    if scenario == "reversed":
        # 保持 X 的边际阳性数不变，交换可用和缺失两组的阳性比例。
        positives = (28, 36)[x] if z is None else (2, 6)[x]
    elif z is None:
        positives = (4, 12)[x]
    elif scenario == "signal":
        positives = (2, 6)[x] if z == 1 else 18
    else:
        positives = (14, 18)[x]  # 同一 X 下，每个可用 Z 格的阳性数相同。
    return int(i < positives)


def _predict(subject, train, future, scenario):
    measured = [z for _, z, _ in train.values() if z is not None]
    center = sum(measured) / len(measured)
    names = dict(zip("XMZ", COLUMNS[subject]))

    def fit(columns, *, complete=False, zero_fill=False):
        def rows(source):
            for uid, (x, z, _) in source.items():
                if complete and z is None:
                    continue
                # 训练均值填入后，标准化的结构列在缺失处为零。直接填 0 仅作反例。
                values = dict(X=x, M=int(z is not None), Z=z if z is not None else (0 if zero_fill else center))
                yield dict(unit_id=uid, x={names[k]: values[k] for k in columns})

        history = [dict(r, observed_at="2025-01-01T00:00:00Z", outcome=_label(train[r["unit_id"]], scenario))
                   for r in rows(train)]
        predict = [dict(r, as_of="2025-03-01T00:00:00Z") for r in rows(future)]
        run = background.run(dict(subject=subject, topic="synthetic", version="availability",
                                  features=[names[k] for k in columns], train_end="2025-02-01T00:00:00Z",
                                  history=history, predict=predict))
        return {r["unit_id"]: r["probability"] for r in run["predictions"]}

    base, mask, joint = fit("X"), fit("XM"), fit("XMZ")
    missing = {uid for uid, (_, z, _) in future.items() if z is None}
    # 仅填均值不能保证两次拟合的背景系数相同。缺资料者复制对照的完整概率。
    changed = sum(abs(mask[k] - joint[k]) > 1e-9 for k in missing)
    joint.update({uid: mask[uid] for uid in missing})
    models = dict(X=base, XM=mask, XMZ=joint)
    if scenario == "availability":
        models.update(complete_X=base | fit("X", complete=True),
                      complete_XZ=base | fit("XZ", complete=True), zero_fill=fit("XZ", zero_fill=True))
        require(mask == joint and models["complete_X"] == models["complete_XZ"],
                "层内无结构信号时，同名单对照的逐人概率应相同")
    require(all(p.keys() == future.keys() for p in models.values()) and all(joint[k] == mask[k] for k in missing),
            "分母改变或无结构者未复制可用性对照")
    return models, changed


def _score(future, models, scenario):
    labels = {k: _label(v, scenario) for k, v in future.items()}
    errors = {arm: sum((p >= 0.5) != labels[k] for k, p in scores.items()) for arm, scores in models.items()}
    return dict(errors=errors, mask_net=errors["X"] - errors["XM"], structure_net=errors["XM"] - errors["XMZ"])


def _check(subject):
    train, future = _population("h"), _population("v")
    null, _ = _predict(subject, train, future, "availability")
    ordinary = _score(future, null, "availability")
    reversed_mask = _score(future, null, "reversed")  # 冻结同一批概率，只改合成核验标签。
    injected, changed = _predict(subject, train, future, "signal")
    signal = _score(future, injected, "signal")
    signal["missing_probability_changes_before_copy"] = changed
    errors = ordinary["errors"]
    require(ordinary["mask_net"] == 32 and ordinary["structure_net"] == 0
            and errors["complete_X"] == errors["complete_XZ"] < errors["X"]
            and errors["zero_fill"] < errors["X"], "完整者筛选或直接填零的假增益未显现")
    require(reversed_mask["mask_net"] == -64 and reversed_mask["structure_net"] == 0
            and signal["structure_net"] == 24 and changed == 80, "可用性反转或人为注入结构信号的正对照失败")
    return dict(history_n=len(train), n=len(future), available=sum(z is not None for _, z, _ in future.values()),
                availability_only=ordinary, availability_reversed=reversed_mask, positive_control=signal)


def selftest(subject=None):
    require(subject is None or subject in tuple(COLUMNS), "无效科别")
    return dict(selftest="ok", synthetic=True, real_world_gain="not_established",
                subjects={s: _check(s) for s in ((subject,) if subject else COLUMNS)},
                limits=("两科各用同一合成设计。X 为背景，M 为可用标志，Z 为虚构数值。"
                        "errors 为全员错判人数，净胜为减少的错判人数。complete 两项只用完整者训练，"
                        "缺资料时回退 X。zero_fill 将缺失 Z 直接填零。结构值增量只比较 XM 与 XMZ，"
                        "缺资料时两臂同用 XM。正对照另计复制前缺资料者概率差超过十亿分之一的人数。"
                        "仅验证统计方法，未读取盘面或核验现实效应。"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--selftest", action="store_true", required=True, help="仅运行内置合成反例和正对照")
    parser.add_argument("--subject", choices=tuple(COLUMNS), help="只核对指定科别")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = parser.parse_args()
    try:
        print_report(selftest(args.subject), args.json)
    except (ValueError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
