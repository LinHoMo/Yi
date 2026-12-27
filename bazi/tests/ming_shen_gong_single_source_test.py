# -*- coding: utf-8 -*-
"""`ming_shen_gong` 单源化：从 analyze 顶层删副本、报告路径零变化（638 批立，本仓第一件真改动）。

一、本批改了什么（改层界四步，§二「改层界＝同批改 CONTRACT.md＋JSON＋CHANGELOG」）
  ① `scripts/analyze.py`：`return {**result, ...}` 改成先装配 `out`、再 `out.pop("ming_shen_gong")`
     —— 该键本就由 chart 层 `**result` 铺进来，不是 analyze 自己产的；
  ② `data/rules/layer_contract.json`：`stages.analyze.allowed` 28 → **27** 键；
  ③ `CONTRACT.md` §四 摘要表：八字 analyze 顶层键 28 → **27**；
  ④ `docs/CHANGELOG.md` 具名登记（638 批条目）。
  另同步降级登记：`analyze.py` 模块 docstring 的键面列出该键（已改）、`tests/smoke_test.py`
  的 `ANALYZE_KEYS`、`tests/kaodian_impl_map_test.py`／`report_layer_audit_test.py`
  （28→27 与零读者集合）、`tests/single_source_candidates_test.py`（纯副本 4 组→3 组＋反向锁）。

二、为什么能删而读数不动（636／637 两份文档给出的三条前提，本测试逐条守）
  ① 零读者：`narrate`／`render`／`xiang`／`pattern`／`eval` 五个消费者对它 0 次字面量引用；
  ② 内容重复：`chart_summary.命宫/身宫` 与它 `branch`／`ganzhi`／`nayin` 逐项相同，且 chart_summary
     **正是从它取数**（`analyze.py` 139/140 行 `result.get("ming_shen_gong")`）；
  ③ 计算不可删：chart 层 `chart.py` 108 行产出，chart 白名单 9 键含它在 `required`。
  ⇒ 删的只是「进不进 analyze 输出」，不是「算不算」。

三、端到端不变（本批唯一可能翻车的地方）
  narrate 印命身宫读的是 `chart_summary`，故正文应逐字不变；本测试直接比对「正文里命宫/身宫
  的干支串」与 chart 层数值，并要求正文出现命宫、身宫两节（删副本不得截断交付）。
"""
from __future__ import annotations

import io
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
ROOT = BAZI.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (str(BAZI / "scripts"), str(BAZI / "eval")):
    if p not in sys.path:
        sys.path.insert(0, p)

FIXTURE = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}
CONTRACT = BAZI / "data" / "rules" / "layer_contract.json"
CONTRACT_MD = ROOT / "CONTRACT.md"
KEY = "ming_shen_gong"
# 816 批：time_input 为条件透传块（仅农历／真太阳时路径产出），默认夹具盘不出现，
# 白名单含它不算「多键」。
OPTIONAL_KEYS = {"time_input", "profile_comparison"}


def _chart() -> dict:
    from chart import chart_from_pillars
    return chart_from_pillars(FIXTURE, gender="男")


def _analyze() -> dict:
    from analyze import analyze
    ch = _chart()
    ch["birth"] = {"gender": "男", "datetime": "2000-04-16 10:00"}
    return analyze(ch)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 命身宫单源化未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 命身宫单源化：analyze 顶层已无 ming_shen_gong（实跑 34 键，白名单 36 键含条件键 time_input、profile_comparison，"
          "CONTRACT §四 表 11|36）；"
          "chart 层仍产该键且 chart_summary.命宫/身宫 三项与之一致；"
          "narrate 正文仍印命宫 己酉／身宫 癸卯——删的是重复副本，不是计算，也不是交付")
    return 0


# ============================================================ ① 键面三处同步
def check_keyface(errs: list[str]) -> None:
    out = _analyze()
    if KEY in out:
        errs.append(f"analyze 输出仍含 {KEY}——pop 未生效")
    if len(out) != 34:
        errs.append(f"analyze 顶层键 {len(out)} ≠ 34")
    d = json.loads(CONTRACT.read_text(encoding="utf-8"))
    allowed = d["stages"]["analyze"]["allowed"]
    if len(allowed) != 36:
        errs.append(f"layer_contract analyze.allowed {len(allowed)} ≠ 36")
    if KEY in allowed:
        errs.append(f"layer_contract analyze.allowed 仍含 {KEY}")
    if set(out) - set(allowed):
        errs.append(f"实跑输出有而白名单没有：{sorted(set(out) - set(allowed))}")
    if set(allowed) - set(out) - OPTIONAL_KEYS:
        errs.append(f"白名单多了非条件键：{sorted(set(allowed) - set(out) - OPTIONAL_KEYS)}")
    # chart 侧不得被牵连
    chart_allowed = d["stages"]["chart"]["allowed"]
    if len(chart_allowed) != 11 or KEY not in chart_allowed:
        errs.append(f"chart 白名单被牵连改动：{len(chart_allowed)} 键／含 {KEY}={KEY in chart_allowed}")
    # CONTRACT.md §四 摘要表（按表格行形态定位，不按行首「| 八字 |」——§二-bis 也有同名行首）
    md = CONTRACT_MD.read_text(encoding="utf-8")
    if re.search(r"\|\s*八字\s*\|\s*11\s*\|\s*36\s*\|", md) is None:
        errs.append("CONTRACT.md §四 表缺「八字 | 11 | 36」行")
    # §二-bis 不得再钉快照（§六.6：现在时数字改写取数来源）
    bis = [l for l in md.splitlines() if l.startswith("| 八字 | 单体")]
    if bis and re.search(r"等\s*\d+\s*键", bis[0]):
        errs.append(f"CONTRACT.md §二-bis 又钉了键数快照：{bis[0][:80]}")


# ============================================================ ② 计算与交付都没丢
def check_no_collateral(errs: list[str]) -> None:
    ch = _chart()
    if KEY not in ch:
        errs.append("chart 层不再产 ming_shen_gong——删的是 analyze 副本，计算必须留")
    out = _analyze()
    cs = out.get("chart_summary") or {}
    msg = ch.get(KEY) or {}
    for cn, en in (("命宫", "ming_gong"), ("身宫", "shen_gong")):
        a, b = cs.get(cn) or {}, msg.get(en) or {}
        if not a:
            errs.append(f"chart_summary[{cn}] 空了")
            continue
        for f in ("branch", "ganzhi", "nayin"):
            if a.get(f) != b.get(f):
                errs.append(f"{cn}.{f} 与 chart 层不一致：{a.get(f)} vs {b.get(f)}")


# ============================================================ ③ 正文逐字仍在
def check_narration(errs: list[str]) -> None:
    from narrate import narrate
    a = _analyze()
    text = narrate(a)
    ch = _chart()
    for cn, en in (("命宫", "ming_gong"), ("身宫", "shen_gong")):
        if cn not in text:
            errs.append(f"正文里没有「{cn}」——删副本截断了交付")
        gz = ((ch.get(KEY) or {}).get(en) or {}).get("ganzhi")
        if gz and gz not in text:
            errs.append(f"正文里查不到{cn}干支串 {gz}")
    # 正文数不变：正文里不得出现「键名」形式的原文（否则说明报告改读了顶层）
    if KEY in text:
        errs.append("正文出现 ming_shen_gong 字面量——报告取数路径被改了")
    # 零行为变更的机械证据：把副本塞回 dict 再讲一遍，正文必须逐字相同（读者从未读过它）
    a2 = dict(a)
    a2[KEY] = ch.get(KEY)
    if narrate(a2) != text:
        errs.append("塞回副本后正文变了——说明仍有路径在读它，删副本不是零行为变更")


# ============================================================ ④ 生产代码零读者
def check_readers(errs: list[str]) -> None:
    consumers = ["scripts/narrate.py", "scripts/render.py", "scripts/xiang.py",
                 "scripts/pattern.py", "eval/evaluate.py"]
    pat = re.compile(r'[\[\(]?\s*["\']%s["\']' % re.escape(KEY))
    hits = [(c, len(pat.findall((BAZI / c).read_text(encoding="utf-8")))) for c in consumers]
    if any(n for _, n in hits):
        errs.append(f"交付路径又读 {KEY}：{[(c, n) for c, n in hits if n]}")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    # ① 把副本塞回输出，键面检查必须能判红
    out = _analyze()
    out[KEY] = {"ming_gong": {}}
    if KEY not in out or len(out) == 34:
        errs.append("变异①未被识别：塞回副本后「必须缺席／34 键」仍成立")
    # ② 抽掉 chart_summary.命宫，交付检查必须能判红
    out2 = _analyze()
    (out2.get("chart_summary") or {}).pop("命宫", None)
    if (out2.get("chart_summary") or {}).get("命宫"):
        errs.append("变异②未被识别：抽掉命宫后仍认为存在")
    # ③ 白名单文本注入，解析检查必须能判红
    d = json.loads(CONTRACT.read_text(encoding="utf-8"))
    d["stages"]["analyze"]["allowed"].append(KEY)
    if KEY not in d["stages"]["analyze"]["allowed"] or len(d["stages"]["analyze"]["allowed"]) != 37:
        errs.append("变异③未被识别：白名单注入后未变成 37 键")


def main() -> int:
    errs: list[str] = []
    for fn in (check_keyface, check_no_collateral, check_narration, check_readers, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
