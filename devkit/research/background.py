"""独立背景对照 X。仅用事先选定的本科数值字段，以历史二元结局训练逻辑回归。

顶层 subject, topic, version, train_end, features, history, predict。
history 每行 unit_id, observed_at, x, outcome。predict 每行 unit_id, as_of, x。
两类行均可附完整且相同的 subject, topic, version。x 是键恰为 features 的对象。
历史截至 train_end，预测在其后。时间须带时区。匿名单位全表唯一。
完整数值输入，缺值、单类历史或未收敛整批拒绝。独立性及字段确属事前仍须人工审查。
"""

import argparse
from copy import deepcopy
from dataclasses import dataclass
import json
from math import exp, fsum, isfinite, log, log1p, sqrt
from pathlib import Path
import re
import sys

if __package__:
    from . import study_common as common
else:
    import study_common as common

require, timestamp = common.require, common.timestamp
GROUP = set(common.GROUP)
TOP = GROUP | {"train_end", "features", "history", "predict"}
FIELDS = {
    "liuyao": ("channel_flag", "sent_hour", "wait_hours", "message_type_flag",
               "prior_contacts", "prior_reply_hours"),
    "bazi": ("age_band", "enrolled_days", "course_hours", "progress_fraction",
             "prior_completions", "study_sessions", "available_hours", "calendar_month"),
}
INTEGER = {"channel_flag", "message_type_flag", "sent_hour", "prior_contacts",
           "age_band", "prior_completions", "study_sessions", "calendar_month"}
BOUNDS = {"channel_flag": (0, 1), "message_type_flag": (0, 1),
          "sent_hour": (0, 23), "calendar_month": (1, 12), "progress_fraction": (0, 1)}
TOL = 1e-8
MAX_ITER = 80


def _loads(text):
    return common.loads(text, background=True)


def read_study(path):
    return common.read_study(path, background=True)


def _rows(rows, group, cutoff, features, seen, training, *, names=(), extra=None):
    label, date_key = ("history", "observed_at") if training else ("predict", "as_of")
    required = {"unit_id", "x", date_key}
    if training:
        required.add("outcome")
    for where, row in common.checked_rows(rows, label, required, group, seen, background=True):
        when = timestamp(row[date_key])
        require(when <= cutoff if training else when > cutoff, where + "时间越过分集边界")
        if training:
            require(common.binary(row["outcome"]), where + "结局须为整数 0 或 1")
        x = row["x"]
        require(isinstance(x, dict) and set(x) == set(features), where + "x 与预选字段不符")
        for key in features:
            v = x[key]
            low, high = BOUNDS.get(key, (0, float("inf")))
            require(type(v) in (int, float) and isfinite(v) and low <= v <= high
                    and (key not in INTEGER or type(v) is int), where + key + " 非法或缺失")
        values = tuple(float(x[k]) for k in features)
        if names:
            # 仅在背景行通过原校验后按单位取值，不能依赖附加表的行序或键序。
            fields = extra.get(row["unit_id"])
            require(isinstance(fields, dict) and set(fields) == set(names), where + "附加字段缺失或多余")
            for name in names:
                v = fields[name]
                if group["subject"] == "liuyao":
                    require(common.binary(v), where + name + " 须为整数 0 或 1")
                else:
                    require(type(v) in (int, float) and isfinite(v), where + name + " 须为有限数值")
            values += tuple(float(fields[k]) for k in names)
        yield values


def _dot(a, b):
    return fsum(x*y for x, y in zip(a, b))


def _sigmoid(z):
    require(isfinite(z), "线性预测值非有限")
    e = exp(-abs(z))
    return 1 / (1+e) if z >= 0 else e / (1+e)


def _solve(h, g):
    """H 正定。Cholesky 分解后解 H step = g。"""
    n = len(g)
    l = [[0.0]*n for _ in g]
    for i in range(n):
        for j in range(i+1):
            v = h[i][j] - _dot(l[i][:j], l[j][:j])
            if i == j:
                require(isfinite(v) and v > 0, "无法稳定求解 Hessian")
                l[i][j] = sqrt(v)
            else:
                l[i][j] = v/l[j][j]
    x = [0.0]*n
    for i in range(n):
        x[i] = (g[i] - _dot(l[i][:i], x[:i]))/l[i][i]
    for i in reversed(range(n)):
        x[i] = (x[i] - fsum(l[j][i]*x[j] for j in range(i+1, n)))/l[i][i]
    return x


def _optimize(matrix, y, max_iter=MAX_ITER):
    """最小化总负对数似然加斜率平方和的一半。截距不罚。"""
    signs = [1 - 2*t for t in y]

    def loss(beta):
        margins = (s*_dot(r, beta) for r, s in zip(matrix, signs))
        return fsum(max(v, 0)+log1p(exp(-abs(v))) for v in margins) + _dot(beta[1:], beta[1:])/2

    cols = list(zip(*matrix))
    n = len(cols)

    def gradient(beta):
        # p-y = s·sigmoid(s·z)。互补标签在镜像位置用同一数值，避免相减舍入把中点判成 0。
        probs = [_sigmoid(s*_dot(row, beta)) for row, s in zip(matrix, signs)]
        residual = [s*p for s, p in zip(signs, probs)]
        g = [_dot(c, residual)+(beta[j] if j else 0.0) for j, c in enumerate(cols)]
        require(all(map(isfinite, g)), "非有限梯度")
        return probs, g, max(map(abs, g))

    positives = sum(y)
    beta = [log(positives/(len(y)-positives))] + [0.0]*(n-1)
    for iteration in range(max_iter+1):
        probs, g, norm = gradient(beta)
        if norm <= TOL:
            return tuple(beta), iteration, norm
        if iteration == max_iter:
            break
        w = [p*(1-p) for p in probs]
        h = [[fsum(a*b*v for a, b, v in zip(ci, cj, w)) + int(i == j != 0)
              for j, cj in enumerate(cols)] for i, ci in enumerate(cols)]
        step = _solve(h, g)
        start, descent = loss(beta), _dot(step, g)
        require(isfinite(start) and isfinite(descent) and descent > 0, "无有效下降方向")
        for k in range(40):
            scale = 0.5**k
            candidate = [b-scale*d for b, d in zip(beta, step)]
            value = loss(candidate)
            if value <= start - 1e-4*scale*descent:
                beta = candidate
                break
            # 近极小点的损失降幅可小于浮点分辨率。凸目标的满步若已满足原梯度门槛，直接收敛。
            if k == 0 and isfinite(value):
                _, _, next_norm = gradient(candidate)
                if next_norm <= TOL:
                    return tuple(candidate), iteration + 1, next_norm
        else:
            raise ValueError("线搜索失败")
    raise ValueError("未收敛，拒绝预测")


def _transform(row, means, scales):
    # 历史常数列始终置零，未来的取值不影响训练或尺度。
    return (1.0, *(0.0 if s == 0 else (v-m)/s for v, m, s in zip(row, means, scales)))


@dataclass(frozen=True)
class Model:
    subject: str
    topic: str
    version: str
    train_end: str
    features: tuple
    units: frozenset
    positives: int
    means: tuple
    scales: tuple
    beta: tuple
    iterations: int
    gradient: float


def fit(*, subject, topic, version, train_end, features, history):
    """只接收历史集。冻结特征顺序、历史均值、总体标准差及回归参数。"""
    return _fit(subject=subject, topic=topic, version=version, train_end=train_end,
                features=features, history=history)


def _fit(*, subject, topic, version, train_end, features, history, names=(), extra=None):
    group = dict(subject=subject, topic=topic, version=version)
    require(all(common.valid_name(v, printable=True) for v in group.values()) and subject in FIELDS,
            "无效科别、专题或版本")
    require(isinstance(features, list) and features and all(k in FIELDS[subject] for k in features)
            and len(set(features)) == len(features), "须选本科允许的非重复背景字段")
    seen = set()
    data = list(_rows(history, group, timestamp(train_end), features, seen, True, names=names, extra=extra))
    y = [r["outcome"] for r in history]
    require(set(y) == {0, 1}, "历史须同时包含 0 和 1，未建立背景模型")
    means, scales = [], []
    for col in zip(*data):
        mean = fsum(col)/len(y)
        deviation = sqrt(fsum((v-mean)**2 for v in col)/len(y)) if min(col) != max(col) else 0.0
        require(isfinite(mean) and isfinite(deviation) and (deviation > 0 or min(col) == max(col)),
                "训练数值超出可计算范围")
        means.append(mean)
        scales.append(deviation)
    design = [_transform(r, means, scales) for r in data]
    beta, count, gradient = _optimize(design, y)
    return Model(subject, topic, version, train_end, tuple(features) + names, frozenset(seen), sum(y),
                 tuple(means), tuple(scales), beta, count, gradient)


def predict(model, rows):
    """同批预测绑定匿名单位。只使用已冻结的模型，不读结局。"""
    return _predict(model, rows)


def _predict(model, rows, *, names=(), extra=None):
    group = {k: getattr(model, k) for k in GROUP}
    seen = set(model.units)
    features = model.features[:-len(names)] if names else model.features
    if names and isinstance(rows, list) and not rows:
        data = []  # 仅增强入口允许外层已把全部预测行标为弃权。
    else:
        data = list(_rows(rows, group, timestamp(model.train_end), features, seen, False,
                          names=names, extra=extra))
    if names:
        require(extra.keys() == seen, "附加表须恰好覆盖历史和预测单位")
    result = []
    for row, x in zip(rows, data):
        p = _sigmoid(_dot(_transform(x, model.means, model.scales), model.beta))
        result.append(dict(unit_id=row["unit_id"], as_of=row["as_of"],
                           baseline=int(p >= 0.5), probability=p))
    return result


def run(study):
    return _run(study)


def run_augmented(design, feature_names, extra_by_id) -> dict:
    """仅供研究模块传入事前定义的结构特征。调用方负责来源、历史完整窗口及弃权记录。

    六爻只允许七天回复学习专题使用一列通用方向。方向作为协变量，系数由历史结局拟合。
    同一份筛选后的设计中，每个历史及预测单位均须有完整特征。允许筛选后预测集为空。
    不接受将这些列直接放进背景 x，也不从命令行或用户文件提取附加列名。
    """
    require(isinstance(design, dict) and design.get("subject") in ("bazi", "liuyao"), "无效增强比较科别")
    if design["subject"] == "liuyao":
        require(design.get("topic") == "reply_7d_learned" and feature_names == ("liuyao_proxy",),
                "六爻增强比较仅允许 reply_7d_learned 的 liuyao_proxy 单列")
    reserved = TOP.union(*FIELDS.values(), {"unit_id", "outcome", "observed_at", "as_of", "x",
                                           "model", "baseline", "probability", "state", "resolved_at"})
    require(isinstance(feature_names, tuple) and 1 <= len(feature_names) <= 3
            and all(isinstance(k, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", k)
                    and k.lower() not in reserved for k in feature_names)
            and len(set(feature_names)) == len(feature_names), "附加字段须为 1 至 3 个独立英文标识")
    require(isinstance(extra_by_id, dict), "附加表须按匿名单位编号索引")
    return _run(design, names=feature_names, extra=extra_by_id)


def _run(study, *, names=(), extra=None):
    require(isinstance(study, dict) and set(study) == TOP, "研究字段缺失或多余")
    try:
        model = _fit(**{k: v for k, v in study.items() if k != "predict"}, names=names, extra=extra)
        predictions = _predict(model, study["predict"], names=names, extra=extra)
    except ArithmeticError as exc:
        raise ValueError("数值超出可计算范围") from exc
    n, pos = len(model.units), model.positives
    return dict(subject=model.subject, topic=model.topic, version=model.version,
                train_end=model.train_end, features=list(model.features),
                history=common.history_summary(n, pos),
                fit=dict(loss="sum_logloss", l2=1.0, penalize_intercept=False,
                         mean=dict(zip(model.features, model.means)),
                         scale=dict(zip(model.features, model.scales)),
                         intercept=model.beta[0], slopes=dict(zip(model.features, model.beta[1:])),
                         iterations=model.iterations, gradient_inf=model.gradient, tolerance=TOL,
                         threshold=0.5), predictions=predictions)


def _test_augmented(study, reference):
    # 背景列与附加列在历史中均为常数。预测列即使变化，也只能输出原历史方向。
    history = study["history"]
    rows = history + study["predict"]
    constant = {r["unit_id"]: {"fixed": 0.25} for r in rows}
    constant["p0"]["fixed"] = -1
    no_gain = run_augmented(study, ("fixed",), constant)
    require(no_gain["predictions"] == reference["predictions"] and no_gain["fit"]["scale"]["fixed"] == 0
            and all(p["baseline"] == 0 for p in no_gain["predictions"]), "常数特征改变方向")

    balanced = deepcopy(study)
    balanced["history"][-1]["outcome"] = 1
    names = ("z_fixed", "signal", "a_fixed")
    extra = {r["unit_id"]: {"a_fixed": 2, "signal": value, "z_fixed": -0.5}
             for r, value in zip(rows, (-1, -1, 1, 1, -1, 0, 1))}
    extra = dict(reversed(extra.items()))
    original = deepcopy((balanced, extra))
    base = run(balanced)
    result = run_augmented(balanced, names, extra)
    slope = result["fit"]["slopes"]["signal"]
    require(result["features"] == balanced["features"] + list(names)
            and abs(slope - 4/(1+exp(slope))) < 1e-7
            and [r["baseline"] for r in base["predictions"]] == [1, 1, 1]
            and [r["baseline"] for r in result["predictions"]] == [0, 1, 1]
            and (balanced, extra) == original, "附加特征未按指定单位和列序拟合")
    changed = run_augmented(balanced, names, dict(extra, p2=dict(extra["p2"], signal=-10)))
    require(result["fit"] == changed["fit"] and result["predictions"][:2] == changed["predictions"][:2]
            and changed["predictions"][2]["baseline"] == 0, "预测特征泄漏到拟合或其他预测")
    alone = run_augmented(dict(balanced, predict=[]), names, {r["unit_id"]: extra[r["unit_id"]] for r in history})
    require(alone["fit"] == result["fit"] and alone["predictions"] == [], "全弃权预测集影响拟合")

    rejected = 0
    for invalid in ((), ["a"], ("a", "a"), ("a", "b", "c", "d"), ("outcome",),
                    ("course_hours",), ("age_band",), ("非法",), (" field",)):
        rejected += common.check_rejection(run_augmented, balanced, invalid,
                                           {uid: dict.fromkeys(invalid, 1) for uid in extra})
    for bad in (None, dict(extra, foreign=extra["p0"]), dict(extra, h0={}),
                dict(extra, p1=dict(extra["p1"], outcome=1)),
                {k: v for k, v in extra.items() if k != "h1"},
                {k: v for k, v in extra.items() if k != "p2"}):
        rejected += common.check_rejection(run_augmented, balanced, names, bad)
    for value in (None, True, "1", float("nan"), float("inf"), float("-inf"), 10**400):
        for uid in ("h1", "p0"):
            bad = {**extra, uid: dict(extra[uid], signal=value)}
            rejected += common.check_rejection(run_augmented, balanced, names, bad)
    for part, patch in (("history", {"observed_at": rows[-1]["as_of"]}), ("history", {"x": {}}),
                        ("predict", {"unit_id": "h0"}), ("predict", {"outcome": 1}),
                        ("predict", {"as_of": study["train_end"]})):
        bad = deepcopy(balanced)
        bad[part][0].update(patch)
        rejected += common.check_rejection(run_augmented, bad, names, extra)
    rejected += common.check_rejection(run_augmented, dict(study, subject="liuyao"), names, extra)
    bad = deepcopy(study)
    bad["features"].append("signal")
    for row in bad["history"] + bad["predict"]:
        row["x"]["signal"] = 1
    rejected += common.check_rejection(run, bad)
    return rejected


def _test_liuyao_proxy(study):
    plan = deepcopy(study)
    plan["topic"] = "reply_7d_learned"
    rows = plan["history"] + plan["predict"]
    for row in rows:
        if "topic" in row:
            row["topic"] = plan["topic"]
        row["x"] = {"wait_hours": 1}
    names = ("liuyao_proxy",)
    # 合成历史中代理方向与结局相反。若把通用方向直接当成七天预测，方向断言会失败。
    extra = {r["unit_id"]: {"liuyao_proxy": v} for r, v in zip(rows, (1, 1, 0, 0, 1, 0, 1))}
    result = run_augmented(plan, names, extra)
    require(result["fit"]["slopes"]["liuyao_proxy"] < 0 and result["history"] == run(plan)["history"]
            and [r["baseline"] for r in result["predictions"]] == [0, 1, 0], "六爻代理列未按历史拟合")
    rejected = common.check_rejection(run_augmented, study, names, extra)
    for wrong in (("proxy",), ("liuyao_proxy", "other"), ["liuyao_proxy"]):
        rejected += common.check_rejection(run_augmented, plan, wrong, {k: dict.fromkeys(wrong, 0) for k in extra})
    for uid in ("h0", "p0"):
        for value in (True, 1.0, -1, 2, "1", None):
            rejected += common.check_rejection(run_augmented, plan, names, {**extra, uid: {"liuyao_proxy": value}})
    plan["features"].extend(names)
    for row in rows:
        row["x"].update(extra[row["unit_id"]])
    return rejected + common.check_rejection(run, plan)


def selftest():
    group = dict(subject="liuyao", topic="synthetic", version="v1")
    early, end, later = "2025-01-01T00:00Z", "2025-01-02T00:00Z", "2025-01-03T00:00Z"
    study = dict(**group, train_end=end, features=["wait_hours"],
                 history=[dict(**group, unit_id=f"h{i}", observed_at=early,
                               x={"wait_hours": 2*y}, outcome=y) for i, y in enumerate((0, 0, 1, 1))],
                 predict=[dict(unit_id=f"p{i}", as_of=later, x={"wait_hours": i}) for i in range(3)])
    result = run(_loads(json.dumps(study)))
    info = result["fit"]
    slope = info["slopes"]["wait_hours"]
    require(abs(slope - 4/(1+exp(slope))) < 1e-7 and abs(info["intercept"]) < TOL and
            info["mean"] == info["scale"] == {"wait_hours": 1.0} and
            [p["baseline"] for p in result["predictions"]] == [0, 1, 1], "对称解析验证失败")
    # 各四个对称样本的旧截距略小于零。两边相距极近的非同分者仍须区分。
    mirror = dict(study, history=[dict(r, unit_id=f"h{i}") for i, r in enumerate(study["history"] * 2)],
                  predict=[dict(r, x={"wait_hours": 1 + d}) for r, d in
                           zip(study["predict"], (-1e-12, 0, 1e-12))])
    centered = run(mirror)
    require(centered["fit"]["intercept"] == 0 and centered["predictions"][1]["probability"] == 0.5
            and [p["baseline"] for p in centered["predictions"]] == [0, 1, 1], "镜像中点或邻域方向错误")
    flat = [dict(unit_id=f"h{i}", observed_at=early, x={"wait_hours": x}, outcome=y)
            for i, (x, y) in enumerate(zip((0, 1, 2, 3, 3, 5), (0, 1, 1, 0, 0, 0)))]
    require(run(dict(study, history=flat))["fit"]["gradient_inf"] <= TOL, "接近极小值时线搜索停滞")
    changed = deepcopy(study)
    changed["predict"][-1]["x"]["wait_hours"] = 1e9
    second = run(changed)
    require(second["fit"] == info and second["predictions"][:2] == result["predictions"][:2],
            "预测集影响拟合或其他预测")
    other = deepcopy(study)
    other.update(subject="bazi", features=["course_hours", "available_hours"])
    for row in other["history"] + other["predict"]:
        row["x"] = {"course_hours": 2, "available_hours": 1}
        if "subject" in row:
            row["subject"] = "bazi"
    other["history"][-1]["outcome"] = 0
    other["predict"][0]["x"]["course_hours"] = 200
    fit2 = run(other)
    require(abs(fit2["fit"]["intercept"] + log(3)) < TOL and
            abs(fit2["predictions"][0]["probability"] - 0.25) < TOL and
            fit2["history"]["majority"] == 0,
            "常数列或截距验证失败")
    # 仿射变换后的两列完全共线。正则化最优解唯一，两斜率应相同。
    paired = deepcopy(study)
    paired["features"].append("prior_reply_hours")
    for row in paired["history"] + paired["predict"]:
        row["x"]["prior_reply_hours"] = 3*row["x"]["wait_hours"] + 5
    multi = run(paired)
    a, b = multi["fit"]["slopes"].values()
    require(abs(a-b) < TOL and abs(a-4/(1+exp(2*a))) < 1e-7 and
            multi["fit"]["mean"]["prior_reply_hours"] == 8 and
            multi["fit"]["scale"]["prior_reply_hours"] == 3, "共线多字段验证失败")
    rejected = 0

    for part, key, value in (
            ("history", "version", "v2"), ("history", "topic", "other"),
            ("history", "subject", "bazi"), ("history", "observed_at", later),
            ("history", "outcome", True), ("history", "outcome", 2),
            ("history", "x", {"wait_hours": 1, "outcome": 1}),
            ("predict", "unit_id", "h1"), ("predict", "unit_id", "p1"),
            ("predict", "as_of", end), ("predict", "as_of", "2025-01-02T07:59+08:00"),
            ("predict", "as_of", "2025-01-02T14:00"), ("predict", "outcome", None),
            ("predict", "x", {}), ("predict", "x", {"wait_hours": True}),
            ("predict", "x", {"wait_hours": None}), ("predict", "x", {"wait_hours": -1}),
            ("predict", "x", {"wait_hours": float("inf")}),
            ("predict", "x", {"wait_hours": 1, "pillar": 0})):
        bad = deepcopy(study)
        bad[part][0][key] = value
        rejected += common.check_rejection(run, bad)
    for key in ("outcome", "pillars", "age_band"):
        bad = deepcopy(study)
        bad["features"] = [key]
        for row in bad["history"] + bad["predict"]:
            row["x"] = {key: 0}
        rejected += common.check_rejection(run, bad)
    for patch in (dict(history=study["history"][:2]), dict(history=[]), dict(predict=[]),
                  dict(features=[]), dict(features=["wait_hours"]*2), dict(extra=1)):
        rejected += common.check_rejection(run, dict(study, **patch))
    for raw in ('{"x":0,"x":1}', "NaN", "Infinity", "-Infinity", "1e999"):
        rejected += common.check_rejection(_loads, raw)
    rejected += common.check_rejection(_optimize, [(1, -1), (1, 1)], [0, 1], max_iter=0)
    rejected += _test_augmented(other, fit2)
    rejected += _test_liuyao_proxy(study)
    return dict(selftest="ok", synthetic_positive=11, rejected_negative=rejected)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False,
                                     formatter_class=argparse.RawDescriptionHelpFormatter,
                                     epilog="\n".join(k+"  "+", ".join(v) for k, v in FIELDS.items()))
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="单科单题单版 JSON")
    mode.add_argument("--selftest", action="store_true", help="仅用内存合成记录自检")
    parser.add_argument("--json", action="store_true", help="输出紧凑 JSON")
    args = parser.parse_args()
    try:
        output = selftest() if args.selftest else run(read_study(args.input))
        common.print_report(output, args.json)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
