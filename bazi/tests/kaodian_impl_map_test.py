# -*- coding: utf-8 -*-
"""考点 → 实现的映射表：15 个 expected 键各走哪条通道，`dayun` 顺逆分支是双端死路径（633 批立）。

一、15 个 expected 键的三类承载通道
  A. 进对齐分（8 个加权维度，`WEIGHTS` 之和 100）
     | expected 键 | 维度 | 口径 |
     |---|---|---|
     | pillars | `pillars`(24) | 四柱逐柱 6 |
     | ten_gods | `ten_gods`(16) | 逐位比 |
     | hidden_stems | `hidden_stems`(8) | `factors[pos].hidden_stems` 本气 |
     | tiaohou | `tiaohou`(16) | 主神 10＋佐神 6 |
     | pattern / pattern_cheng_bai | `pattern`(12) | 格名 8＋成败 4 |
     | cong_ge / from_kind / from_type | `cong_ge`(4) | 布尔 2＋类 1＋真假 1 |
     | shensha | `shensha`(8) | 集合命中比例 |
     | dayun | `dayun`(12) | 顺逆 8＋起运 4 ※**双端死路径，见二** |
  B. 不进对齐分、但有独立回验通道（三条，均为"见证／报告"形态）
     · `strength`／`strength_book_category`（57 例，全 external）→ `strength_tally` ＋
       `print_strength_reading`：report-only，不设门槛（§四.7 外集只报数）；
     · `bing_yao`（2 例，witness）→ 见证集，不参与对齐分；
     · `hua_type`（22 例）→ **门 [18] 第六层「化格命例回验」逐例比对 `hua_judge()`**，
       下限 `HUA_CASE_FLOOR = 22`（即 22/22 才算过）。632 批记「split=None 不计分」，
       本批补上另一半——**它有另一条验证通道，不是无人管**。
  C. 无承载（本批实测为空集）。

二、`dayun` 是一条**双端死路径**（631／632 未覆盖，本批首度量出）
  · 数据端：评分器读 `exp.get("dayun_direction")` / `exp.get("dayun_start_age")`，
    而全库这两个键 **0 例**；12 例（DY001–DY012）写的是结构化字典
    `dayun: {排法, 运序, 书判, 流年, 成格变格}`。两套键名互不相交 ⇒ 分支永不进入。
  · 引擎端：`analyze` 输出**顶层无 `dayun_direction`**（本测试现场跑取证），
    `dayun_table()` 的记录只有 `index/ganzhi/start_age/start_age_years_decimal/start_age_months/start_age_days/start_datetime/end_age/ten_god/approximate`，
    无 `direction` 字段 ⇒ 即便补期望，`eng.get("dayun_direction")` 恒 None，顺逆必判 ×。
  · 所以本维现态是「代码有分支、数据无对应、引擎无该键」——三头都不接。真实验证走
    门 [18] 二层（12/12 排运逐字一致），对齐分这一维保持 N/A（365 批已关账）。
  · **风险**：若无人在此补期望，它静默无害；一旦有人按 `dayun_direction` 补，
    正确案例会被**永久判 ×**——这是潜伏的判错通道，须先裁后动。

三、本批不改代码
  修它要动评分口径（键名对齐、或给 analyze 加顶层键），按 §四.4「指标口径变了须声明
  新旧读数不可比」与 §六.2「改实现必须回头改登记」，先裁再动。本批只把映射量准、锁进测试。
对应文档：`bazi/references/bazi_kaodian_impl_map.md`（633 批）。
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

CASES_DIR = BAZI / "data" / "cases"
EVAL = BAZI / "eval" / "evaluate.py"
CONTRACT = BAZI / "data" / "rules" / "layer_contract.json"
DAYUN_GATE = BAZI / "dev_tools" / "check_dayun_cases.py"

WEIGHTS = {"pillars": 24, "ten_gods": 16, "hidden_stems": 8, "tiaohou": 16,
           "pattern": 12, "cong_ge": 4, "shensha": 8, "dayun": 12}
KEYS = {
    "pillars": "pillars", "ten_gods": "ten_gods", "hidden_stems": "hidden_stems",
    "tiaohou": "tiaohou", "pattern": "pattern", "pattern_cheng_bai": "pattern",
    "cong_ge": "cong_ge", "from_kind": "cong_ge", "from_type": "cong_ge",
    "shensha": "shensha", "dayun": "dayun",
    "strength": "B", "strength_book_category": "B", "bing_yao": "B", "hua_type": "B",
}
ENGINE_KEYS = {"pillars", "factors", "tiaohou", "strength", "shensha", "dayun", "bing_yao"}
FIXTURE = {"year": "甲子", "month": "丙寅", "day": "戊辰", "hour": "庚申"}
DAYUN_REC_KEYS = ["approximate", "end_age", "ganzhi", "index", "start_age",
                  "start_age_days", "start_age_months", "start_age_years_decimal",
                  "start_datetime", "ten_god"]
HUA_FLOOR = 22

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _cases() -> list[dict]:
    out = []
    for dirpath, _, files in os.walk(CASES_DIR):
        for f in files:
            if not f.endswith(".json"):
                continue
            d = json.loads(_text(Path(dirpath) / f))
            cs = d if isinstance(d, list) else (d.get("cases") or [])
            out.extend(cs)
    return out


def _engine_out() -> dict:
    from chart import chart_from_pillars
    from analyze import analyze
    return analyze(chart_from_pillars(FIXTURE, gender="男"))


def _has_dir(out: dict) -> bool:
    return "dayun_direction" in out


def _report(errs: list[str]) -> int:
    if errs:
        print("× 考点→实现映射未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 考点→实现映射：15 个 expected 键分三条通道——8 个进对齐分（WEIGHTS 和 100）、"
          "3 个走独立见证／报告通道（strength 57 例 report-only、bing_yao 2 例见证、"
          "hua_type 22 例由门 [18] 第六层逐例回验、下限 22）、0 个无承载；"
          "`dayun` 为双端死路径：数据侧 expected.dayun 12 例与评分器读的 "
          "dayun_direction/dayun_start_age（全库 0 例）键名互不相交，引擎侧 analyze 现场跑"
          "顶层无 dayun_direction、dayun 记录无 direction ⇒ 顺逆分支永不进入，若补期望必判 ×")
    return 0


# ============================================================ ① 权重组与归并
def check_weights(errs: list[str]) -> None:
    body = _text(EVAL).split("WEIGHTS = {", 1)[1].split("}", 1)[0]
    got = {m.group(1): int(m.group(2)) for m in re.finditer(r'"(\w+)":\s*(\d+)', body)}
    if got != WEIGHTS:
        errs.append(f"WEIGHTS 变了：{got}")
    if sum(got.values()) != 100:
        errs.append(f"WEIGHTS 之和 {sum(got.values())} ≠ 100")
    cs = [c for c in _cases() if (c.get("expected") or {})]
    used = {k for c in cs for k in c["expected"]}
    if used != set(KEYS):
        errs.append(f"入册 expected 键集变了：多了 {sorted(used - set(KEYS))}／少了 {sorted(set(KEYS) - used)}")
    for k, dim in KEYS.items():
        if dim != "B" and dim not in WEIGHTS:
            errs.append(f"`{k}` 归到不存在的维度 `{dim}`")


# ============================================================ ② dayun 双端死路径
def check_dayun_dead_path(errs: list[str]) -> None:
    cs = _cases()
    n_dayun = sum(1 for c in cs if "dayun" in (c.get("expected") or {}))
    n_dir = sum(1 for c in cs if "dayun_direction" in (c.get("expected") or {}))
    n_age = sum(1 for c in cs if "dayun_start_age" in (c.get("expected") or {}))
    if (n_dayun, n_dir, n_age) != (12, 0, 0):
        errs.append(f"dayun 键面变了：expected.dayun {n_dayun}／dayun_direction {n_dir}／"
                    f"dayun_start_age {n_age}（登记 12／0／0）——若已对齐须重核")
    out = _engine_out()
    if _has_dir(out):
        errs.append("analyze 输出顶层出现 `dayun_direction`——引擎端死路径登记须重核")
    rec = (out.get("dayun") or [{}])[0]
    if "direction" in rec:
        errs.append("dayun 记录出现 `direction` 字段——引擎端登记须重核")
    if sorted(rec) != DAYUN_REC_KEYS:
        errs.append(f"dayun 记录键面变了：{sorted(rec)}（登记 {DAYUN_REC_KEYS}）")


# ============================================================ ③ 三条独立回验通道仍在位
def check_alt_channels(errs: list[str]) -> None:
    gate = _text(DAYUN_GATE)
    if f"HUA_CASE_FLOOR = {HUA_FLOOR}" not in gate:
        errs.append(f"门 [18] 的化格下限不是 {HUA_FLOOR}——化格回验通道登记须重核")
    if '"hua_type"' not in gate:
        errs.append("门 [18] 未读 expected.hua_type——化格回验通道消失")
    ev = _text(EVAL)
    if "strength_tally" not in ev:
        errs.append("evaluate.py 无 strength_tally——strength report-only 通道消失")
    if "hua_type" in ev:
        errs.append("evaluate.py 出现 `hua_type`——化格已进对齐分，本批映射须重核")


# ============================================================ ④ 白名单覆盖
def check_contract(errs: list[str]) -> None:
    d = json.loads(_text(CONTRACT))
    allowed = set(d["stages"]["analyze"]["allowed"])
    if len(allowed) != 36:
        errs.append(f"analyze 白名单 {len(allowed)} 键 ≠ 36（808 批增 warnings／rule_set_version／lineage；816 批增 time_input；866 批增问题历法、规则轨迹与同盘对照）")
    miss = sorted(ENGINE_KEYS - allowed)
    if miss:
        errs.append(f"评分器要读的引擎键不在白名单：{miss}")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    got = dict(WEIGHTS, pattern=13)
    if sum(got.values()) == 100:
        errs.append("变异①未被识别：权重改成 101 后「和＝100」断言仍成立")
    cs = _cases()
    target = next(c for c in cs if c.get("expected"))
    target.setdefault("expected", {})["dayun_direction"] = "forward"
    if sum(1 for c in cs if "dayun_direction" in (c.get("expected") or {})) == 0:
        errs.append("变异②未被识别：补 dayun_direction 期望后键面计数不变")
    fake = dict(_engine_out(), dayun_direction="forward")
    if not _has_dir(fake):
        errs.append("变异③未被识别：注入 dayun_direction 后谓词仍报「不存在」")
    fake_rec = dict((_engine_out().get("dayun") or [{}])[0], direction="forward")
    if "direction" not in fake_rec:
        errs.append("变异③b未被识别：注入 direction 字段后谓词仍报「不存在」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_weights, check_dayun_dead_path, check_alt_channels,
               check_contract, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
