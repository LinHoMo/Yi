"""按 ID 配对两份同科 evaluate.py --save 的 strict 古籍案例对齐分。"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import sys


LIMITS = ("古籍案例对齐分不代表现实命中率。不能据此推断广泛改善、样本独立或未参与调参。"
          "每 ID 等权，未按事件聚类。仅比对报告提供的元数据，不能确认题面、书载期望及评分版本完全一致。"
          "总分变化不等于吉凶方向改善。"
          "双侧精确符号检验排除平分，假设非零符号独立且正负等可能。p 不衡量效应大小。"
          "无非零对时 p 为空，浮点下溢时另列 p_exact。少于两对时留一范围为空。")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "JSON 键重复")
    return obj


def load_report(path):
    path = path.resolve()
    name = path.as_posix().casefold()
    require("/data/cases/" not in name and "/library/books/" not in name,
            "请提供评测器保存的报告，禁止读取书库及案例库")
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)


def indexed(rows):
    require(isinstance(rows, list) and rows, "缺逐项复核记录")
    result = {}
    for row in rows:
        cid = row["id"]
        require(isinstance(cid, str) and cid.strip() == cid and cid and cid not in result,
                "ID 缺失或重复")
        require("error" not in row, f"{cid} 有错误")
        result[cid] = row
    return result


def number(value):
    require(type(value) in (int, float) and 0 <= value <= 100, "分数或权重越界")
    return value


def checked(doc):
    results, engine = doc["results"], doc["engine_output"]
    ly = "strict" in results
    subject = "liuyao" if ly else "bazi"
    res = results["strict"] if ly else results
    require(res["model"] == "strict" and engine["errors"] == []
            and all("error" not in obj for obj in (doc, engine, res)), "非 strict 或存在引擎错误")
    split = res["label"].removesuffix("(cached)")
    require(re.fullmatch("[a-z0-9_]+", split) and split not in ("custom", "all"),
            "须用单一具名集合，禁用 all 和 custom")
    rows, cases = indexed(res["rows"]), indexed(engine["cases"])
    require(rows.keys() == cases.keys(), "评分与引擎 ID 不对应")
    if "ids" in engine:
        ids = engine["ids"]
        require(isinstance(ids, list) and len(ids) == len(rows) and set(ids) == rows.keys(),
                "引擎 ID 清单不符")
    require(engine.get("total", len(rows)) == len(rows), "引擎总数不符")
    # 八字逐条存 profile，六爻只在 engine_output 保存 profile_id。
    profiles = {engine["profile_id"]} if ly else {row["profile"]["id"] for row in cases.values()}
    require(len(profiles) == 1, "报告内混用口径")
    profile = profiles.pop()
    require(re.fullmatch(subject + r"\.profile\.[A-Za-z0-9_]+", profile), "缺口径或口径与学科不符")
    require(engine.get("profile_id", profile) == profile, "引擎口径冲突")
    for case in cases.values():
        require(case.get("profile", {}).get("id", profile) == case.get("profile_id", profile) == profile,
                "逐项口径冲突")

    weights, scores, zero = {}, {}, []
    for cid, row in rows.items():
        dims, earned = row["dims"], 0
        weights[cid] = {}
        for dim, item in dims.items():
            require(isinstance(item, list) and len(item) == 3, f"{cid} 维度记录不完整")
            points, weight = number(item[0]), number(item[1])
            require(points <= weight, f"{cid} 维度得分超过权重")
            weights[cid][dim] = weight
            earned += points
        total = sum(weights[cid].values())
        pct = number(row["pct"])
        verified = round(earned * 100.0 / total, 1) if total else 0
        require(total == number(row["applicable"]) and pct == verified, f"{cid} 计分复核不符")
        if not total:
            zero.append(cid)
        if total or not ly:
            scores[cid] = pct

    # 六爻 evaluate() 仅在存在可评行时覆盖共享 aggregate() 的分母。
    # 全部不可评时原报告仍按所有行记零，配对分析单列这些行，不把它们算平。
    official_n = len(scores) or len(rows)
    require(type(res["n"]) is int and res["n"] == official_n, "官方分母与明细不符")
    require(number(res["avg"]) == round(sum(scores.values()) / official_n, 1), "官方均分与明细不符")
    # 旧版报告可能仅含 ID。只比对明确标注的输入和评分元数据，不将推演结果当题面。
    def fields(obj, keys):
        return {k: obj[k] for k in keys if k in obj}

    versions = ("scoring_version", "scorer_version", "evaluator_version", "dataset_version",
                "dataset_sha256", "scorer_sha256")
    inputs = ("question", "event_id", "input_sha256", "expected_sha256")
    provenance = ([fields(obj, versions) for obj in (doc, results, res, engine)],
                  {cid: (fields(cases[cid], inputs), fields(row, inputs)) for cid, row in rows.items()})
    return (subject, split, profile), weights, scores, sorted(zero), official_n, provenance


def compare(old, new):
    meta, weights, before, zero, official_n, provenance = checked(old)
    other, new_weights, after, _, _, other_provenance = checked(new)
    require(meta == other, "学科、集合或推演口径不同")
    require(weights.keys() == new_weights.keys(), "新旧 ID 不对应")
    require(provenance == other_provenance, "题面、事件、数据或评分版本标记不一致")
    for cid, dims in weights.items():
        require(dims == new_weights[cid], f"{cid} 计分维度、权重或 N/A 状态不同")
    # 官方逐项保留一位小数。用十分之一分作单位，防止浮点抵消引入假差异。
    diff = [round(after[i] * 10) - round(v * 10) for i, v in before.items()]
    n, total = len(diff), sum(diff)
    up, down = sum(x > 0 for x in diff), sum(x < 0 for x in diff)
    m = up + down
    p = p_exact = None
    if m:
        tail = sum(math.comb(m, k) for k in range(min(up, down) + 1))
        p = min(1, tail / (1 << (m - 1)))
        if p == 0:
            p = None
            p_exact = f"{tail}/2^{m - 1}"
    return dict(subject=meta[0], split=meta[1], profile=meta[2], model="strict",
                official_n=official_n, zero_applicable_ids=zero,
                excluded_ids=zero if meta[0] == "liuyao" else [],
                n=n, up=up, down=down, ties=n - m, nonzero=m,
                mean_diff=total / (10 * n) if n else None,
                loo_min=(total - max(diff)) / (10 * (n - 1)) if n > 1 else None,
                loo_max=(total - min(diff)) / (10 * (n - 1)) if n > 1 else None,
                p=p, p_exact=p_exact, limits=LIMITS)


def selftest():
    def sample(points, ly=True):
        rows = [dict(id=str(i), pct=v or 0, applicable=100 if v is not None else 0,
                     dims={"dim": [v or 0, 100 if v is not None else 0, ""]})
                for i, v in enumerate(points)]
        values = [v or 0 for v in points if not ly or v is not None] or [0] * len(rows)
        res = dict(model="strict", label="holdout", rows=rows, n=len(values),
                   avg=round(sum(values) / len(values), 1))
        cases = [dict(id=r["id"]) for r in rows]
        engine = dict(cases=cases, errors=[])
        if ly:
            engine["profile_id"] = "liuyao.profile.example"
        else:
            for row in cases:
                row["profile"] = {"id": "bazi.profile.example"}
        return dict(results={"strict": res} if ly else res, engine_output=engine)

    old = sample([0, 30, 50, None])
    new = sample([10, 40, 50, None])
    new["results"]["strict"]["rows"].reverse()
    out = compare(old, new)
    require((out["n"], out["up"], out["ties"], out["p"], out["loo_min"], out["loo_max"],
             out["excluded_ids"]) == (3, 2, 1, 0.5, 5, 10, ["3"]), "正例未通过")
    for values, ly, n in [([None], True, 0), ([0], True, 1), ([0, None], False, 2)]:
        data = sample(values, ly)
        out = compare(data, data)
        require(out["n"] == n and out["p"] is None, "无变化或 N/A 分母不符")
    tiny = compare(sample([0] * 1076), sample([1] * 1076))
    require(tiny["p"] is None and tiny["p_exact"] == "1/2^1075", "极小概率误报为零")
    bad = [sample([0, 30, 50, 0]), sample([0, 30, 50, None], False)]
    data = sample([0, 30, 50, None])
    data["engine_output"]["cases"][0]["question"] = "不同题面"
    bad.append(data)
    data = sample([0, 30, 50, None])
    data["results"]["strict"]["scoring_version"] = "different"
    bad.append(data)
    data = sample([0, 30, 50, None])
    data["engine_output"]["cases"][0]["id"] = data["results"]["strict"]["rows"][0]["id"] = "other"
    bad.append(data)
    for key, value in (("label", "all"), ("label", "custom(cached)"), ("label", "tune"),
                       ("model", "legacy"), ("n", 4), ("avg", 0)):
        data = sample([0, 30, 50, None])
        data["results"]["strict"][key] = value
        bad.append(data)
    for key, value in (("errors", [{}]), ("profile_id", "liuyao.profile.other"), ("cases", [])):
        data = sample([0, 30, 50, None])
        data["engine_output"][key] = value
        bad.append(data)
    for change in ({"id": "1"}, {"error": "x"}, {"pct": 4}, {"dims": {"x": [0, 100, ""]}},
                   {"dims": {"dim": [0, 80, ""]}, "applicable": 80}):
        data = sample([0, 30, 50, None])
        data["results"]["strict"]["rows"][0].update(change)
        bad.append(data)
    for i, invalid in enumerate(bad):
        try:
            compare(old, invalid)
        except ValueError:
            continue
        raise ValueError(f"负例 {i} 被放行")
    return {"selftest": "ok", "rejected": len(bad)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="*", type=Path, metavar="JSON", help="旧、新两份评测报告")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--selftest", action="store_true", help="仅运行内存中的正反例")
    args = parser.parse_args()
    if len(args.files) != (0 if args.selftest else 2):
        parser.error("请依次提供旧、新两份报告，或单独使用 --selftest")
    try:
        result = selftest() if args.selftest else compare(*map(load_report, args.files))
    except (ValueError, OSError, KeyError, TypeError, AttributeError, ArithmeticError) as exc:
        message = f"拒算，报告不完整或不可比（{exc}）"
        print(json.dumps({"error": message}, ensure_ascii=False) if args.json else message, file=sys.stderr)
        return 1
    if args.json or args.selftest:
        print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    else:
        if result["p_exact"] is not None:
            result["p"] = result["p_exact"]
        result = {key: "无" if value is None else value for key, value in result.items()}
        print("{subject} / {split} / {profile} / strict 古籍案例对齐分".format(**result))
        print("官方 n={official_n}，配对 n={n}，升 {up}，降 {down}，平 {ties}".format(**result))
        print("双边零适用项 {zero_applicable_ids}，配对排除 {excluded_ids}".format(**result))
        print("新减旧均差 {mean_diff}，留一范围 [{loo_min}, {loo_max}]".format(**result))
        print("非零对 {nonzero}，双侧精确符号检验 p={p}".format(**result))
        print(LIMITS)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
