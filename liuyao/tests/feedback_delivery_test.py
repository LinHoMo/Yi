# -*- coding: utf-8 -*-
"""交付路径反馈落盘器回归：发布包闭包不得依赖 dev_tools/。

`yi_liuyao.py --feedback` 是交互入口，check.py 的假例自检此前只覆盖开发门
`dev_tools/feedback_store.py`，发布包缺 dev_tools 时才会暴露。本测试用
tempfile 作落盘点，验证 scripts/ 内的交付实现可用且判定口径来自内核。
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DISC / "scripts"))

from feedback_store import extract_yingqi_dates, save_feedback  # noqa: E402


def test_feedback_delivery_feasible_without_dev_tools() -> None:
    analyze = {"conclusion": {"应期": ["2026-10-05（冲空填实）"]}}
    assert extract_yingqi_dates(analyze) == ["2026-10-05"]
    with tempfile.TemporaryDirectory(prefix="yi_fb_delivery_") as td:
        target = Path(td)
        import feedback_store as module
        original_root = module.discipline_root
        try:
            module.discipline_root = lambda _start, _target=target: _target
            rid = save_feedback({"analyze_json": analyze, "actual_date": "2026-10-06"})
            record = json.loads((target / "data" / "feedback" / f"{rid}.json").read_text(encoding="utf-8"))
        finally:
            module.discipline_root = original_root
    assert record["discipline"] == "liuyao"
    assert record["hit_strict"] is True
    assert record["predicted_dates"] == ["2026-10-05"]


if __name__ == "__main__":
    test_feedback_delivery_feasible_without_dev_tools()
    print("交付反馈落盘器 √")
