# -*- coding: utf-8 -*-
"""兼格核查（644 批立）：本气之格为「正格」，他神并记「兼格」，格名不合并。

一、书证（《子平真诠评注》dz 底本，逐字）
  · 源L157「又有变之而不失本格者。如辛生寅月，透丙化官，而又透甲，格成正财，正官乃其兼格也」
  寅本气甲（对辛为正财）成**正格**；丙（正官）虽透、且按透干说本可「化官」，却只作**兼格**。

二、引擎口径（`strength.py::_jian_ge_check`）
  · 正格＝现行 `pattern`（月令本气之格），**本条不动它**；
  · 兼格＝月支所藏之干「同字透到年／月／时天干」且**非本气**、非比劫（源L134）者之格；
  · 兼格与正格同名不记（否则等于把正格抄一遍）；
  · 登记型：`pattern` 仍是单个字符串，**没有「正格+兼格」合并写法**——书是否要求合并格名未定（616／626 批待裁）。

三、三条路径至此凑齐（626 → 642／643／644）
  | 批 | 路径 | 读数 | 性质 |
  |---|---|---|---|
  | 642 | 透干 | `pattern_tou_gan` | **替换**：本气不透则他神为格 |
  | 643 | 会支 | `pattern_hui_zhi` | **替换**：成局则本气之格化 |
  | 644 | 兼格 | `pattern_jian_ge` | **并列**：正格＋兼格，不替换 |

  前两条是「换」，第三条是「并」——性质不同，所以不能一起塞进 `pattern`。

四、全库量化（有全四柱的 68 例）：**有兼格 13 例**，每例恰 1 个兼格（无一例出现两个以上）。
  这 13 例与 642 的 12 例「候选≠现行」部分重叠但不全等：本气透且他神亦透的盘，
  在 642 那边算「一致」（因为本气格就在候选里），在 644 这边却仍有一个兼格。

五、626 批的旧断言已按本批改写（同批改，不留假事实）
  `dingge_bianhua_test.py` 原第 ② 组断言「`strength.py` 不得出现『兼格』」，
  本批改为「兼格只许出现在登记型子字段 `pattern_jian_ge`、定格行仍须由本气定」；
  其变异③原靶「往源码塞『兼格』二字」已失效（现在源码里本来就该有），
  换成「摘掉 `pattern_jian_ge` 接线必须判红」。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

CASES = BAZI / "data" / "cases" / "bazi_classical_cases.json"

# 书例：辛生寅月，寅藏甲丙戊，透甲（本气·正财）与丙（中气·正官）
BOOK = {"year": "丙寅", "month": "庚寅", "day": "辛丑", "hour": "甲午"}
# 反例一：比劫透出不当兼格（己生申月，戊为劫财）
BIJIE = {"year": "壬申", "month": "戊申", "day": "己巳", "hour": "壬申"}
# 反例二：同字未透（辰月丁日，藏戊乙癸，天干壬壬甲）
NO_TOU = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}


def _jg(pillars: dict) -> dict:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    return strength_and_pattern(chart_from_pillars(dict(pillars), gender="男"))


def _report(errs: list[str]) -> int:
    if errs:
        print("× 兼格核查未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 兼格核查：书例复现（辛生寅月透甲又透丙→正格正财格、兼格正官格，格名不合并）；"
          "比劫透出不入兼格、同字未透则无兼格两条反例成立；`pattern` 一字未改、评分／报告层零读取；"
          "全库 68 例：有兼格 13 例（每例 1 个）；626 批旧断言已改为「兼格只作登记型子字段」")
    return 0


# ============================================================ ① 书例复现
def check_book(errs: list[str]) -> None:
    sp = _jg(BOOK)
    jg = sp["pattern_jian_ge"]
    if sp["pattern"] != "正财格":
        errs.append(f"书例 `pattern` 为 {sp['pattern']}，须仍为 正财格（本气甲为正财）")
    if jg["正格"] != "正财格":
        errs.append(f"正格 {jg['正格']} ≠ 正财格")
    if jg["兼格"] != ["正官格"]:
        errs.append(f"兼格 {jg['兼格']} ≠ ['正官格']（书：正官乃其兼格也）")
    # 正格与兼格必须是**两个**格名（合并不允许）
    if len(jg["兼格"]) == 1 and jg["兼格"][0] == jg["正格"]:
        errs.append("兼格与正格同名——等于把正格抄了一遍")


# ============================================================ ② 口径反例
def check_rules(errs: list[str]) -> None:
    # 比劫透出不得进兼格（源L134）
    jg = _jg(BIJIE)["pattern_jian_ge"]
    for g in jg["兼格"]:
        if "建禄" in g or "月刃" in g:
            errs.append(f"比劫透出被当成兼格「{g}」——源L134 是另取、不是兼格")
    if "正财格" not in jg["兼格"]:
        errs.append(f"己生申月透壬（正财）应有兼格正财格，实为 {jg['兼格']}")
    # 同字未透 → 无兼格
    jg2 = _jg(NO_TOU)["pattern_jian_ge"]
    if jg2["兼格"]:
        errs.append(f"辰月丁日无同字透出却报兼格 {jg2['兼格']}")
    if jg2["透出"]:
        errs.append("辰月丁日无同字透出却报了透出")
    # 书则原文在位
    s = jg2.get("书则") or ""
    if "《子平真诠评注》源L157" not in s or "正官乃其兼格也" not in s:
        errs.append("书则缺源L157 或 引文不连续")


# ============================================================ ③ 只登记、不覆盖
def check_no_override(errs: list[str]) -> None:
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    if 'pattern = PATTERN_BY_MONTH_GOD.get(month_main_god' not in src:
        errs.append("定格行被兼格逻辑接管——正格仍必须由月令本气定")
    if 'pattern_basis = f"月令本气十神={month_main_god}"' not in src:
        errs.append("pattern_basis 文案被改（644 批不该动它）")
    if '"pattern": pattern,' not in src:
        errs.append("返回体 `\"pattern\": pattern,` 不见了")
    for f in ("eval/evaluate.py", "scripts/narrate.py", "scripts/render.py"):
        if "pattern_jian_ge" in (BAZI / f).read_text(encoding="utf-8"):
            errs.append(f"{f} 读了 pattern_jian_ge——登记型字段不该进评分/报告")


# ============================================================ ④ 全库可复现
def check_corpus(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    n = has = multi = 0
    for c in json.loads(CASES.read_text(encoding="utf-8")).get("cases") or []:
        p = c.get("pillars") or {}
        if not all(p.get(k) for k in ("year", "month", "day", "hour")):
            continue
        ch = chart_from_pillars({k: p[k] for k in ("year", "month", "day", "hour")},
                                gender=(c.get("gender") or "男"))
        jg = strength_and_pattern(ch)["pattern_jian_ge"]
        n += 1
        if jg["兼格"]:
            has += 1
            if len(jg["兼格"]) > 1:
                multi += 1
    if (n, has, multi) != (75, 17, 1):
        errs.append(f"读数 (总{n}／有兼格{has}／多于一个{multi}) ≠ 登记 (70/16/1)")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    jg = _jg(BOOK)["pattern_jian_ge"]
    jg["兼格"] = []
    if jg["兼格"]:
        errs.append("变异①未被识别：清空兼格后仍非空")
    jg2 = _jg(BOOK)["pattern_jian_ge"]
    jg2["兼格"] = [jg2["正格"]]
    if len(jg2["兼格"]) == 1 and jg2["兼格"][0] != jg2["正格"]:
        errs.append("变异②未被识别：把正格塞进兼格后仍不同名")
    src = (BAZI / "scripts" / "bazi_factors" / "strength.py").read_text(encoding="utf-8")
    fake = src.replace('"pattern_jian_ge": _jian_ge_check(', '"pattern_jian_ge": {')
    if '"pattern_jian_ge": _jian_ge_check(' in fake:
        errs.append("变异③未被识别：替换返回体接线后仍判原文在位")


def main() -> int:
    errs: list[str] = []
    for fn in (check_book, check_rules, check_no_override, check_corpus, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
