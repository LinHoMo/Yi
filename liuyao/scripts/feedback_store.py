# -*- coding: utf-8 -*-
"""发布面可用的最小反馈落盘器（`scripts/yi_liuyao.py --feedback` 专用）。

发布包按依赖闭包只带 `scripts/`、`core/` 等运行目录，`dev_tools/` 明确排除；
因此交付路径的反馈落盘不能从 `dev_tools.feedback_store` 取实现。本模块只负责
把一键闭环收来的记录写入 `data/feedback/`，判定口径仍唯一真值源
`yishu_core.yingqi`，不新增第二套窗口表、不参与引擎调参。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from kernel_path import ensure_kernel_on_path
    ensure_kernel_on_path(__file__)
except ImportError:
    pass

from yishu_core.yingqi import judge_window  # noqa: E402


def discipline_root(start_file: str | Path) -> Path:
    path = Path(start_file).resolve()
    for candidate in (path, *path.parents):
        if (candidate / "SKILL.md").is_file():
            return candidate
    return Path(start_file).resolve().parents[1]


def extract_yingqi_dates(analyze_json: dict) -> list[str]:
    dates: list[str] = []
    conclusion = analyze_json.get("conclusion") or {}
    window = conclusion.get("应期窗口") or {}
    if window.get("所问时段") or window.get("期限限制") or window.get("所问单位"):
        return list(window.get("候选") or [])
    for item in conclusion.get("应期明细") or []:
        value = (item.get("date") or "").strip() if isinstance(item, dict) else ""
        if re.fullmatch(r"\d{4}-\d{1,2}-\d{1,2}", value):
            dates.append(value)
    if not dates:
        for text in conclusion.get("应期") or []:
            match = re.search(r"(\d{4}-\d{1,2}-\d{1,2})", str(text))
            if match:
                dates.append(match.group(1))
    return dates


def save_feedback(record: dict, discipline: str = "liuyao") -> str:
    """写入一条反馈记录，返回记录 id；数据永不参与调参。"""
    now = datetime.now()
    analyze_json = record.get("analyze_json") or {}
    if analyze_json and "chart_id" not in record:
        payload = json.dumps(analyze_json, ensure_ascii=False, sort_keys=True, default=str)
        record["chart_id"] = hashlib.sha1(payload.encode("utf-8")).hexdigest()[:10]
    dates = record.setdefault("predicted_dates", extract_yingqi_dates(analyze_json))
    record.setdefault("predicted_main_yingqi", dates[0] if dates else "")
    if "predicted_window" not in record:
        record["predicted_window"] = (
            f"相对窗 [{dates[0]}..{dates[-1]}]" if dates else "缺预测应期")
    actual = record.get("actual_date") or ""
    judgment = judge_window(dates, actual) if actual else {"hit_strict": False, "hit_loose": False}
    record.setdefault("hit_strict", judgment["hit_strict"])
    record.setdefault("hit_loose", judgment["hit_loose"])
    rid = record.get("id") or "fb_{:%Y%m%d}_{}".format(now, os.urandom(3).hex())
    record["id"] = rid
    record.setdefault("timestamp", now.isoformat(timespec="seconds"))
    record.setdefault("discipline", discipline)
    target = discipline_root(__file__) / "data" / "feedback"
    target.mkdir(parents=True, exist_ok=True)
    (target / f"{rid}.json").write_text(
        json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return rid
