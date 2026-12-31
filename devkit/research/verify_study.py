"""逐科复算背景模型，再按独立单位和时间核对已封存的预测。仅读脱敏的外部研究文件。"""
import argparse
from collections import defaultdict
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

if __package__:
    from . import background, matched_control
    from .forecast_audit import OUTCOMES, audit
    from .study_common import GROUP, check_rejection, print_report, read_study, require, timestamp
else:
    import background
    import matched_control
    from forecast_audit import OUTCOMES, audit
    from study_common import GROUP, check_rejection, print_report, read_study, require, timestamp


def _fingerprint(study, design):
    """按单位排序。只允许回填本轮结局及核定时间，历史结局和未到期行也参与核对。"""
    def ordered(doc, keys):
        out = dict(doc)
        for k in keys:
            out[k] = sorted(doc[k], key=lambda r: r["unit_id"])
        return out

    frozen = ordered(study, ("history", "pairs"))
    frozen["pairs"] = [{k: v for k, v in row.items() if k not in ("state", "resolved_at")}
                       for row in frozen["pairs"]]
    inputs = ["yi-forecast-inputs/1", frozen, ordered(design, ("history", "predict"))]
    canonical = json.dumps(inputs, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def _diagnostics(study, design, result):
    """同一组内允许重排方向。日期、小时、窗长、背景和弃权掩码全部固定。"""
    features = {r["unit_id"]: tuple(r["x"][k] for k in design["features"])
                for r in design["predict"]}
    cutoff = timestamp(result["as_of"])
    blocks = defaultdict(list)
    for row in study["pairs"]:
        end = timestamp(row["window_end"])
        if end > cutoff:
            continue
        start = timestamp(row["sealed_at"])
        abstained = row["model"] is None
        key = (start.date(), start.hour, end - start, features[row["unit_id"]], abstained)
        model = result["history"]["majority"] if abstained else row["model"]
        blocks[key].append((model, row["baseline"], OUTCOMES.get(row["state"])))
    verified = [[r for r in rows if r[2] is not None] for rows in blocks.values()]
    check = matched_control.matched_control(verified)
    check["excess_bounds"] = matched_control.excess_bounds(list(blocks.values()))
    main = result[result["primary"]]
    require(check["n"] == main["verified"] and check["observed_delta"] == main["observed_delta"]
            and sum(map(len, blocks.values())) == result["mature"], "错配对照与主比较不一致")
    flags = []
    if result["not_due"] or cutoff < timestamp(study["validation_end"]):
        flags.append("interim_only")
    if not check["n"]:
        flags.append("no_verified_outcomes")
    else:
        if main["observed_delta"] <= 0:
            flags.append("no_observed_gain")
        elif main["delta_bounds"][0] <= 0:
            flags.append("missing_can_erase_gain")
        if check["variable_n"] < check["n"]:
            flags.append("limited_exchangeability")
        if check["excess_delta"] <= 0:
            flags.append("shuffle_matches_or_beats_observed")
        elif check["excess_bounds"][0] <= 0:
            flags.append("missing_can_erase_excess")
        if main["observed_delta"] > 0 and (result["background"]["observed_delta"] or 0) <= 0:
            flags.append("gain_requires_fallback")
    check.update(scope="exploratory", flags=flags)
    return check


def verify(study, design, as_of, *, sealed_sha256=None, descriptive=False):
    # 先由两端各自的输入校验处理重复 ID、时间区间和类型。
    pred = background.run(design)
    result = audit(study, as_of, descriptive=descriptive)
    for key in GROUP:
        require(study[key] == pred[key], f"背景与预测的 {key} 不一致")
    require(timestamp(study["train_end"]) == timestamp(pred["train_end"]), "两侧训练截止不同")

    def history(doc):
        return {r["unit_id"]: (timestamp(r["observed_at"]), r["outcome"]) for r in doc["history"]}

    require(history(study) == history(design), "两侧历史样本、时间或结局不一致")
    by_id = {p["unit_id"]: p for p in pred["predictions"]}
    require(len(by_id) == len(pred["predictions"]) == len(study["pairs"])
            and by_id.keys() == {r["unit_id"] for r in study["pairs"]}, "两侧验证单位不一致")
    for row in study["pairs"]:
        p = by_id[row["unit_id"]]
        require(timestamp(p["as_of"]) <= timestamp(row["sealed_at"]), "背景资料晚于封存")
        # 事后填回一个未曾封存的判断会改变主分析，禁止替换原值。
        require(p["baseline"] == row["baseline"], "背景复算与封存方向不同或缺少原始方向")
    fingerprint = _fingerprint(study, design)
    if sealed_sha256 is not None:
        require(fingerprint == sealed_sha256, "研究输入与提供的事前摘要不符")
    result["inputs_sha256"] = fingerprint
    result["input_check"] = "unverified" if sealed_sha256 is None else "matched"
    if not descriptive:
        result["matched_control"] = _diagnostics(study, design, result)
        result["notes"].append(
            "配对复核另做探索性错配。固定全部背景取值、UTC 封存日与小时、窗长和模型弃权。"
            "p_ge 只检验可变层内关联。层内可交换性、独立性及事前摘要真实性仍须外部审查。")
    result["background_replay"] = {
        "matched": len(by_id), "features": pred["features"],
        "limits": "仅复核给定特征与记录的一致性。无法认定封存真实、特征采集无泄漏或事件相互独立。",
    }
    return result


def fixture(subject):
    group = dict(subject=subject, topic="synthetic", version="fixture")
    key = "prior_contacts" if subject == "liuyao" else "prior_completions"
    train = "2025-01-01T00:00:00Z"
    t = "2025-03-01T01:00:00Z"
    end = "2025-03-02T01:00:00Z"
    design = dict(**group, train_end=train, features=[key], history=[], predict=[])
    study = dict(**group, train_end=train, unit_definition="独立合成编号", event_definition="测试事件",
                 registered_at="2025-02-01T00:00:00Z", validation_start="2025-03-01T00:00:00Z",
                 validation_end="2025-04-01T00:00:00Z", history=[], pairs=[])
    for i in range(20):
        h = dict(unit_id=f"h{i}", observed_at="2024-12-01T00:00:00Z", outcome=i % 2)
        design["history"].append(dict(**h, x={key: i % 2}))
        study["history"].append(dict(**group, **h))
    for i in range(4):
        uid = f"v{i}"
        design["predict"].append(dict(unit_id=uid, as_of=t, x={key: i % 2}))
        study["pairs"].append(dict(**group, unit_id=uid, sealed_at=t, window_start=t, window_end=end,
                                   model=[None, 1, 1, 0][i], baseline=i % 2,
                                   state=["occurred", "lost", "not_occurred", "occurred"][i],
                                   resolved_at=end))
    design["predict"].reverse()
    return study, design, end


def selftest():
    rejected = 0
    for subject in ("bazi", "liuyao"):
        study, design, cutoff = fixture(subject)
        data = verify(study, design, cutoff)
        require(data["background_replay"]["matched"] == 4 and data["background"]["joint"] == 3
                and data["background_with_fallback"]["joint"] == 4, "配对分母错误")
        pending = deepcopy(study)
        for row in pending["pairs"]:
            row.update(state="pending", resolved_at=None)
        first = verify(pending, design, pending["pairs"][0]["sealed_at"])
        require(first["matched_control"]["status"] == "empty" and first["input_check"] == "unverified",
                "未到期或无独立摘要时错误认定可验证")
        digest = first["inputs_sha256"]
        swapped = deepcopy(design)
        for key in ("history", "predict"):
            swapped[key].reverse()
        replay = verify(study, swapped, cutoff, sealed_sha256=digest)
        require(replay["input_check"] == "matched" and replay["matched_control"] == data["matched_control"],
                "合法回填或行序影响核对")
        # 赋值改变但回归分类方向相同，旧的按方向复核不会发现。
        swapped["predict"][1]["x"][design["features"][0]] = 2
        require(verify(study, swapped, cutoff)["inputs_sha256"] != digest, "背景变更未改变摘要")
        rejected += check_rejection(verify, study, swapped, cutoff, sealed_sha256=digest)
        pending["pairs"][0]["model"] = 1
        rejected += check_rejection(verify, pending, design, cutoff, sealed_sha256=digest)
        for area, patch in [
            ("history", {"unit_id": "foreign"}), ("history", {"outcome": 1}),
            ("pairs", {"unit_id": "other"}), ("pairs", {"baseline": 1}),
            ("pairs", {"baseline": None}), ("predict", {"as_of": "2025-03-01T01:00:01Z"}),
        ]:
            copy_study, copy_design = deepcopy(study), deepcopy(design)
            (copy_design if area == "predict" else copy_study)[area][0].update(patch)
            rejected += check_rejection(verify, copy_study, copy_design, cutoff)
        _check_controls(subject)
    return dict(selftest="ok", subjects=2, rejected=rejected, control=matched_control.selftest())


def _check_controls(subject):
    study, design, _ = fixture(subject)
    cutoff = study["validation_end"]
    for row in design["predict"]:
        row["x"][design["features"][0]] = 0
    for i, row in enumerate(study["pairs"]):
        row.update(model=i % 2, baseline=0, state="occurred" if i % 2 else "not_occurred")

    def check():
        return verify(study, design, cutoff)["matched_control"]

    gain = check()
    require(gain["observed_delta"] == gain["excess_delta"] == 0.5 and gain["p_ge"] == 1/6
            and gain["excess_bounds"] == [0.5, 0.5], "同层配对增益错误")
    # 只靠封存小时即可分开的组，或只靠多数补位的组，无法识别本人配对的增益。
    for row in study["pairs"][1::2]:
        for key in ("sealed_at", "window_start", "window_end", "resolved_at"):
            row[key] = row[key].replace("T01:", "T13:")
    timed = check()
    require(timed["observed_delta"] == timed["expected_shuffled_delta"] == 0.5
            and timed["status"] == "no_variation" and timed["p_ge"] is None,
            "钟点差异误计为个人增益")
    for row in study["pairs"][1::2]:
        row["model"] = None
        for key in ("sealed_at", "window_start", "window_end", "resolved_at"):
            row[key] = row[key].replace("T13:", "T01:")
    filled = check()
    require(filled["status"] == "no_variation" and "gain_requires_fallback" in filled["flags"],
            "多数补位误计为个人增益")
    for row in study["pairs"][1::2]:
        row["model"] = 1
    for row in study["pairs"][2:]:
        row["state"] = "lost"
    missing = check()
    require(missing["excess_bounds"] == [0.0, 0.5] and "missing_can_erase_excess" in missing["flags"]
            and "missing_can_erase_gain" in missing["flags"], "缺失可抹平的表面优势未识别")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, help="封存预测与核验结果")
    parser.add_argument("--background", type=Path, help="历史与事前特征")
    parser.add_argument("--as-of", help="带时区的统计截止时刻")
    parser.add_argument("--sealed-sha256", help="独立保存的事前 inputs_sha256，核对全部非结局输入")
    parser.add_argument("--selftest", action="store_true", help="只验两科合成夹具")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = parser.parse_args()
    flags = [args.study, args.background, args.as_of]
    if (args.selftest and (any(flags) or args.sealed_sha256 is not None)) or (not args.selftest and not all(flags)):
        parser.error("单独使用 --selftest 或提供 --study、--background、--as-of")
    try:
        data = selftest() if args.selftest else verify(
            read_study(args.study), background.read_study(args.background), args.as_of,
            sealed_sha256=args.sealed_sha256)
        print_report(data, args.json)
    except (ValueError, OSError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
