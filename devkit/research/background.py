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
from datetime import datetime, timezone
import json
from math import exp, fsum, isfinite, log, log1p, sqrt
from pathlib import Path
import re
import sys


GROUP = {"subject", "topic", "version"}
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


def require(ok, message):
    if not ok:
        raise ValueError(message)


def timestamp(v):
    iso = (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
           r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
    require(isinstance(v, str) and re.fullmatch(iso, v), "须提供带时区的 ISO 时间")
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("无效日期或时间") from exc


def _loads(text):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "重复 JSON 键")
        return result

    def finite(s):
        n = float(s)
        require(isfinite(n), "非有限数")
        return n

    return json.loads(text, object_pairs_hook=unique, parse_constant=finite, parse_float=finite)


def read_study(path):
    return _loads(Path(path).read_text(encoding="utf-8-sig"))


def _name(v):
    return isinstance(v, str) and v and v == v.strip() and v.isprintable()


def _rows(rows, group, cutoff, features, seen, training):
    label, date_key = ("history", "observed_at") if training else ("predict", "as_of")
    required = {"unit_id", "x", date_key}
    if training:
        required.add("outcome")
    require(isinstance(rows, list) and rows, f"{label} 须为非空数组")
    for i, row in enumerate(rows):
        where = f"{label}[{i}] "
        require(isinstance(row, dict) and set(row) in (required, required | GROUP),
                where + "字段缺失或多余")
        require(all(row.get(k, v) == v for k, v in group.items()), where + "跨科、专题或版本")
        uid = row["unit_id"]
        require(_name(uid) and uid not in seen, where + "单位无效或重复")
        seen.add(uid)
        when = timestamp(row[date_key])
        require(when <= cutoff if training else when > cutoff, where + "时间越过分集边界")
        if training:
            require(type(row["outcome"]) is int and row["outcome"] in (0, 1),
                    where + "结局须为整数 0 或 1")
        x = row["x"]
        require(isinstance(x, dict) and set(x) == set(features), where + "x 与预选字段不符")
        for key in features:
            v = x[key]
            low, high = BOUNDS.get(key, (0, float("inf")))
            require(type(v) in (int, float) and isfinite(v) and low <= v <= high
                    and (key not in INTEGER or type(v) is int), where + key + " 非法或缺失")
        yield tuple(float(x[k]) for k in features)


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
    def loss(beta):
        margins = ((1-2*t)*_dot(r, beta) for r, t in zip(matrix, y))
        return fsum(max(v, 0)+log1p(exp(-abs(v))) for v in margins) + _dot(beta[1:], beta[1:])/2

    cols = list(zip(*matrix))
    n = len(cols)
    positives = sum(y)
    beta = [log(positives/(len(y)-positives))] + [0.0]*(n-1)
    for iteration in range(max_iter+1):
        probs = [_sigmoid(_dot(row, beta)) for row in matrix]
        residual = [p-t for p, t in zip(probs, y)]
        g = [_dot(c, residual)+(beta[j] if j else 0.0) for j, c in enumerate(cols)]
        norm = max(map(abs, g))
        require(all(map(isfinite, g)), "非有限梯度")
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
            if loss(candidate) <= start - 1e-4*scale*descent:
                beta = candidate
                break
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
    group = dict(subject=subject, topic=topic, version=version)
    require(all(_name(v) for v in group.values()) and subject in FIELDS, "无效科别、专题或版本")
    require(isinstance(features, list) and features and all(k in FIELDS[subject] for k in features)
            and len(set(features)) == len(features), "须选本科允许的非重复背景字段")
    seen = set()
    data = list(_rows(history, group, timestamp(train_end), features, seen, True))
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
    return Model(subject, topic, version, train_end, tuple(features), frozenset(seen), sum(y),
                 tuple(means), tuple(scales), beta, count, gradient)


def predict(model, rows):
    """同批预测绑定匿名单位。只使用已冻结的模型，不读结局。"""
    group = {k: getattr(model, k) for k in GROUP}
    data = list(_rows(rows, group, timestamp(model.train_end), model.features, set(model.units), False))
    result = []
    for row, x in zip(rows, data):
        p = _sigmoid(_dot(_transform(x, model.means, model.scales), model.beta))
        result.append(dict(unit_id=row["unit_id"], as_of=row["as_of"],
                           baseline=int(p >= 0.5), probability=p))
    return result


def run(study):
    require(isinstance(study, dict) and set(study) == TOP, "研究字段缺失或多余")
    try:
        model = fit(**{k: v for k, v in study.items() if k != "predict"})
        predictions = predict(model, study["predict"])
    except ArithmeticError as exc:
        raise ValueError("数值超出可计算范围") from exc
    n, pos = len(model.units), model.positives
    return dict(subject=model.subject, topic=model.topic, version=model.version,
                train_end=model.train_end, features=list(model.features),
                history=dict(n=n, positives=pos, rate=pos/n, majority=int(pos*2 >= n)),
                fit=dict(loss="sum_logloss", l2=1.0, penalize_intercept=False,
                         mean=dict(zip(model.features, model.means)),
                         scale=dict(zip(model.features, model.scales)),
                         intercept=model.beta[0], slopes=dict(zip(model.features, model.beta[1:])),
                         iterations=model.iterations, gradient_inf=model.gradient, tolerance=TOL,
                         threshold=0.5), predictions=predictions)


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

    def reject(call):
        nonlocal rejected
        try:
            call()
        except ValueError:
            rejected += 1
            return
        raise AssertionError(f"未拒绝负例 {rejected+1}")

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
        reject(lambda: run(bad))
    for key in ("outcome", "pillars", "age_band"):
        bad = deepcopy(study)
        bad["features"] = [key]
        for row in bad["history"] + bad["predict"]:
            row["x"] = {key: 0}
        reject(lambda: run(bad))
    for patch in (dict(history=study["history"][:2]), dict(history=[]), dict(predict=[]),
                  dict(features=[]), dict(features=["wait_hours"]*2), dict(extra=1)):
        reject(lambda: run(dict(study, **patch)))
    for raw in ('{"x":0,"x":1}', "NaN", "Infinity", "-Infinity", "1e999"):
        reject(lambda: _loads(raw))
    reject(lambda: _optimize([(1, -1), (1, 1)], [0, 1], max_iter=0))
    return dict(selftest="ok", synthetic_positive=4, rejected_negative=rejected)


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
        print(json.dumps(output, ensure_ascii=False, allow_nan=False, indent=None if args.json else 2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
