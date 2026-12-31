"""逐科复算背景模型，再按独立单位和时间核对已封存的预测。仅读脱敏的外部研究文件。"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import background
from forecast_audit import audit, read_study, require, timestamp


def verify(study, design, as_of):
    # 先由两端各自的输入校验处理重复 ID、时间区间和类型。
    pred = background.run(design)
    result = audit(study, as_of)
    for key in ("subject", "topic", "version"):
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
        for area, patch in [
            ("history", {"unit_id": "foreign"}), ("history", {"outcome": 1}),
            ("pairs", {"unit_id": "other"}), ("pairs", {"baseline": 1}),
            ("pairs", {"baseline": None}), ("predict", {"as_of": "2025-03-01T01:00:01Z"}),
        ]:
            copy_study, copy_design = deepcopy(study), deepcopy(design)
            (copy_design if area == "predict" else copy_study)[area][0].update(patch)
            try:
                verify(copy_study, copy_design, cutoff)
            except ValueError:
                rejected += 1
            else:
                raise ValueError(f"{area} 错配未被拒绝")
    return dict(selftest="ok", subjects=2, rejected=rejected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", type=Path, help="封存预测与核验结果")
    parser.add_argument("--background", type=Path, help="历史与事前特征")
    parser.add_argument("--as-of", help="带时区的统计截止时刻")
    parser.add_argument("--selftest", action="store_true", help="只验两科合成夹具")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON")
    args = parser.parse_args()
    flags = [args.study, args.background, args.as_of]
    if (args.selftest and any(flags)) or (not args.selftest and not all(flags)):
        parser.error("单独使用 --selftest 或提供 --study、--background、--as-of")
    try:
        data = selftest() if args.selftest else verify(
            read_study(args.study), background.read_study(args.background), args.as_of)
        print(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=None if args.json else 2))
    except (ValueError, OSError, ArithmeticError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
