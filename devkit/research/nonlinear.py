"""精确分层的非线性背景敏感性检查。只在事件先导的两条学习路径使用。

使用同一批历史分别按选定背景 X 和 (X, Z) 的全部原值分层。连续数值不分箱，
稀疏组合可能大量弃权。四人下限和 Beta(1,1) 平滑均属固定研究设定，不保证
估计可靠。方向只用于检验增量对背景表达方式的敏感性，不能证明因果或现实增益。
"""
import argparse
from collections import Counter
from copy import deepcopy
import sys

if __package__:
    from . import background, study_common as common
else:
    import background
    import study_common as common

require = common.require
MIN_SUPPORT = 4
ARMS = {
    "bazi": ("course_90d", ("bazi_support", "bazi_drain")),
    "liuyao": ("reply_7d_learned", ("liuyao_proxy",)),
}


def _validate(design, names, extra):
    require(isinstance(design, dict) and set(design) == background.TOP, "研究字段缺失或多余")
    group = {key: design[key] for key in common.GROUP}
    subject, features = group["subject"], design["features"]
    require(all(common.valid_name(v, printable=True) for v in group.values())
            and subject in ARMS and (group["topic"], names) == ARMS[subject],
            "仅允许已登记的本科事件学习专题和结构字段")
    require(isinstance(features, list) and features and all(k in background.FIELDS[subject] for k in features)
            and len(set(features)) == len(features), "须选本科允许的非重复背景字段")
    require(isinstance(extra, dict), "附加表须按匿名单位编号索引")
    end = common.timestamp(design["train_end"])
    history, predict = design["history"], design["predict"]
    seen = set()
    # 复用原背景表的时间、单位唯一性、字段和数值校验，不重复拟合逻辑回归。
    try:
        list(background._rows(history, group, end, features, seen, True, names=names, extra=extra))
        list(background._rows(predict, group, end, features, seen, False))
        eligible = [r for r in predict if r["unit_id"] in extra]
        if eligible:
            list(background._rows(eligible, group, end, features, set(), False, names=names, extra=extra))
    except ArithmeticError as exc:
        raise ValueError("数值超出可计算范围") from exc
    require(extra.keys() <= seen, "附加表包含未登记单位")
    require({r["outcome"] for r in history} == {0, 1}, "历史须同时包含 0 和 1")


def compare(design, names, extra):
    """返回按匿名单位索引的内部方向及汇总支持数。对外只报告汇总。

    调用方核实完整观察窗及结构来源。extra 必须覆盖全部历史，仅缺失预测单位时
    表示该单位结构弃权。没有对照支持时两臂都弃权，不向相近格借用样本。
    增强侧有支持的人中，另计同背景历史是否存在至少两种各自达到人数下限的
    结构取值组合。组内有对照只说明能比较，不能证明结构有用。
    """
    _validate(design, names, extra)
    history, predict = design["history"], design["predict"]
    counts, positives, supported_groups = Counter(), Counter(), Counter()

    def keys(row):
        # 保留原始数值，避免不同的大整数在转浮点后落到同一格。
        x = tuple(row["x"][k] for k in design["features"])
        uid = row["unit_id"]
        return x, x + tuple(extra[uid][k] for k in names) if uid in extra else None

    def direction(key):
        n = counts[key]
        if n < MIN_SUPPORT:
            return None
        return int((positives[key] + 1) / (n + 2) >= 0.5)

    # 两种格键的长度不同。验证集不参与支持量或方向的计算。
    for row in history:
        x, xz = keys(row)
        for key in (x, xz):
            counts[key] += 1
            positives[key] += row["outcome"]
        if counts[xz] == MIN_SUPPORT:  # 每种结构组合只在第一次达到下限时计一次。
            supported_groups[x] += 1
    predictions = {}
    with_contrast = 0
    for row in predict:
        x, xz = keys(row)
        model = direction(xz)
        predictions[row["unit_id"]] = dict(baseline=direction(x), model=model)
        if model is not None and supported_groups[x] >= 2:
            with_contrast += 1
    n = len(predict)
    info = dict(history_n=len(history), enrolled=n, min_support=MIN_SUPPORT,
                missing_structure=sum(uid not in extra for uid in predictions))
    for arm in ("baseline", "model"):
        supported = sum(r[arm] is not None for r in predictions.values())
        info[arm + "_supported"] = supported
        info[arm + "_unsupported"] = n - supported
    info["model_with_contrast"] = with_contrast
    info["model_without_contrast"] = info["model_supported"] - with_contrast
    return predictions, info


def _fixture(subject, train, future):
    topic, names = ARMS[subject]
    field = "prior_completions" if subject == "bazi" else "prior_contacts"
    design = dict(subject=subject, topic=topic, version="synthetic", features=[field],
                  train_end="2025-01-02T00:00Z", history=[], predict=[])
    extra = {}
    for part, rows in (("history", train), ("predict", future)):
        for i, (x, z, *labels) in enumerate(rows):
            uid = part[0] + str(i)
            row = dict(unit_id=uid, x={field: x})
            if part == "history":
                row.update(observed_at="2025-01-01T00:00Z", outcome=labels[0])
            else:
                row.update(as_of="2025-01-03T00:00Z")
            if z is not None:
                extra[uid] = dict(zip(names, (z, 1) if subject == "bazi" else (z,), strict=True))
            design[part].append(row)
    return design, names, extra


def _parity():
    # Z 完全是 X 的函数。用它替代第一列结构值，第二列固定，只有背景信息。
    train = [(x, x % 2, int(i < (18 if x % 2 else 2))) for x in range(4) for i in range(20)]
    design, names, extra = _fixture("bazi", train, [(x, z) for x, z, _ in train])
    expected = {f"p{i}": y for i, (_, _, y) in enumerate(train)}
    exact, info = compare(design, names, extra)
    plain = background.run(design)
    augmented = background.run_augmented(design, names, extra)

    def errors(result):
        return sum(r["baseline"] != expected[r["unit_id"]] for r in result["predictions"])

    linear = [errors(plain), errors(augmented)]
    stratified = [sum(exact[k][arm] != v for k, v in expected.items()) for arm in ("baseline", "model")]
    require(linear == [40, 8] and stratified == [8, 8] and info["model_supported"] == 80
            and info["model_with_contrast"] == 0 and info["model_without_contrast"] == 80
            and all(r["baseline"] == r["model"] for r in exact.values()), "背景奇偶反例未复现")
    return dict(synthetic_n=len(expected), linear_errors=linear, exact_errors=stratified)


def selftest():
    train = [(0, 0, 1)] * 4 + [(0, 1, 0)] * 4
    future = [(0, 0), (0, 1), (0, None), (1, 0)]
    design, names, extra = _fixture("liuyao", train, future)
    original = deepcopy((design, extra))
    predictions, info = compare(design, names, extra)
    require(predictions == {f"p{i}": dict(baseline=x, model=y) for i, (x, y) in
                            enumerate(((1, 1), (1, 0), (1, None), (None, None)))}
            and info == dict(enrolled=4, history_n=8, baseline_supported=3, model_supported=2,
                             model_with_contrast=2, model_without_contrast=0,
                             baseline_unsupported=1, model_unsupported=2, missing_structure=1, min_support=4)
            and (design, extra) == original, "平手、反向信号或弃权错误")
    reverse = dict(design, predict=design["predict"][::-1], history=design["history"][::-1])
    require(compare(reverse, names, dict(reversed(extra.items()))) == (predictions, info), "行序改变结果")
    small, cover = compare(*_fixture("liuyao", train[1:], future))
    require(small["p0"] == dict(baseline=0, model=None) and cover["model_supported"] == 1
            and cover["model_with_contrast"] == 0 and cover["model_without_contrast"] == 1,
            "结构格不足四人时错误借用样本")
    unseen, cover = compare(*_fixture("liuyao", train, [(0, None), (1, None)]))
    require(cover["model_supported"] == 0 and len(unseen) == 2, "全弃权时丢失验证单位")
    rejected = 0
    for patch in (dict(topic="reply_7d"), dict(features=[]), dict(features=["outcome"]),
                  dict(history=design["history"][:4]), dict(predict=[]), dict(outcome=1)):
        rejected += common.check_rejection(compare, dict(design, **patch), names, extra)
    for part, patch in (("history", dict(observed_at="2025-01-03T00:00Z")), ("history", dict(outcome=True)),
                        ("predict", dict(as_of=design["train_end"])), ("predict", dict(unit_id="h1")),
                        ("predict", dict(outcome=1)), ("predict", dict(x={"prior_contacts": True}))):
        bad = deepcopy(design)
        bad[part][0].update(patch)
        rejected += common.check_rejection(compare, bad, names, extra)
    for bad in (None, dict(extra, foreign=extra["h0"]), {k: v for k, v in extra.items() if k != "h0"},
                dict(extra, h1={"liuyao_proxy": True}), dict(extra, p1={"liuyao_proxy": 1.0}),
                dict(extra, p0={"liuyao_proxy": 1, "outcome": 1})):
        rejected += common.check_rejection(compare, design, names, bad)
    rejected += common.check_rejection(compare, design, ("outcome",), extra)
    return dict(selftest="ok", rejected_negative=rejected, parity=_parity())


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--selftest", action="store_true", required=True, help="只使用合成数据")
    parser.add_argument("--json", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args()
    common.print_report(selftest(), args.json)
