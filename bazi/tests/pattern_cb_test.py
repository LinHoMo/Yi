# -*- coding: utf-8 -*-
"""格局成败救应引文：15 条三态落进数据层 ＋ 8 条补源L可回验（八字科；604 批立）。

**为什么查这一块**

`judge_pattern_cheng_bai`（`congrge.py`）把「成／忌／救应」三层判定写进
`conclusion.pattern_cheng_bai_basis`，其引文真值源是 `data/verdicts.json` 的
「格局成败引文」节。578 批已把这一节 15 条短语做过三态分类（逐字连续／节录拼接／
概述改写），但**分类只落在文档里**——值本身仍是「判据短语（《子平真诠·论用神成败救应》）」
这种形态：**没有 `源L`、没有 `「」`**，所以对门不可见、无法逐字回验，读者还会把它
误读成书源句。

**604 批把三态落进数据层（本文件守的就是这个状态）**

    8 条可逐字回指 → 值内补「《书名》源L####「引文」」（对门可见、可被回验）
        4 条逐字连续：cai_po_shenruo_guan／cai_po_sha／cai_jiu_shi_hua／jiu_cheng
        3 条节录拼接：yin_jiu_he_cai／jianlu_jiu_he_shang／cai_po_bi
        1 条属另一书：shang_jin_shui_yao_jian_guan（《渊海子平》七言诀）
    7 条概述改写／结构标签 → 值内加「（概述改写·非书源逐字）」标记
        （它们在《子平真诠评注》全库**连续命中 0**，本测试逐条复算这个 0）
    另：cai_po_bi 原跳「财透七煞，」六字且未标省略 → 604 批改取底本全句，今为逐字连续
    另：`_三态` 键逐条登记「状态｜回指行号」，由本测试逐条复算

对应文档：`bazi/references/bazi_chengbai_jiuying.md`；三态原文见
`bazi/references/bazi_ziping_zhenquan.md` §三（578 批）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = BAZI / "data" / "sources"
VERDICTS = BAZI / "data" / "verdicts.json"
ZP = SRC / "ziping_zhenquan_pingzhu_dz.dz.txt"   # 《子平真诠评注》
YH = SRC / "yuanhai_ziping_dz.dz.txt"           # 《渊海子平》

# 可回指的 8 条：(键, 底本文件, 行号, 状态)
LITERAL = {
    "cai_po_shenruo_guan": (ZP, 144, "逐字连续"),
    "cai_po_sha": (ZP, 140, "逐字连续"),
    "cai_jiu_shi_hua": (ZP, 146, "逐字连续"),
    "jiu_cheng": (ZP, 142, "逐字连续"),
    "yin_jiu_he_cai": (ZP, 146, "节录拼接"),
    "jianlu_jiu_he_shang": (ZP, 146, "节录拼接"),
    "cai_po_bi": (ZP, 140, "逐字连续"),
    "shang_jin_shui_yao_jian_guan": (YH, 179, "另一书"),
}
# 概述改写／结构标签的 7 条：底本里没有对应的连续句
OVERVIEW = ("sha_ren_yin_po", "shang_pei_sha_yin", "cai_cheng_guan_shi",
            "cai_jiu_sha", "cheng_wu_ji", "cheng_structure", "po_no_jiu")
# 消费方为 0 的条目（登记用；不是错，是没人取）
DEAD_KEYS = ("shang_jin_shui_yao_jian_guan",)
# 三命通会三条是**并列登记的书源旁证**（dict 值自带 quote/locator，由 check_verdicts_quotes 守），
# 不参与「分支键」口径：既不入 _三态，也不要求引擎取值。
SIDEBOOK_KEYS = ("zheng_guan_chun_yi_sanming", "pian_guan_zhi_hua_sanming",
                 "ge_cheng_bai_sanming")

QUOTE_RE = re.compile(r"《[^》]+》源L(\d+)「([^」]+)」")

_LINES: dict[Path, list[str]] = {}


def lines_of(path: Path) -> list[str]:
    if path not in _LINES:
        _LINES[path] = path.read_text(encoding="utf-8").splitlines()
    return _LINES[path]


def cb_section() -> dict:
    return json.loads(VERDICTS.read_text(encoding="utf-8"))["格局成败引文"]


def strip_marks(v: str) -> str:
    """取值里的书证主体（去掉书名/源L/引号），用于概述短语的 0 命中检查。"""
    m = QUOTE_RE.search(v)
    if m:
        return m.group(2)
    return v.split("（")[0]


OK_MSG = ("√ 格局成败引文：15 条三态落进数据层（8 条可回指补源L并逐字命中、7 条概述标「非书源逐字」"
          "且全库 0 连续命中）；_三态 表 15 条与实测逐条相符；零消费条目已登记")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 格局成败引文核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 8 条可回指逐条回验
def check_literal(errs: list[str], sec: dict | None = None) -> None:
    sec = cb_section() if sec is None else sec
    for key, (path, ln, _state) in LITERAL.items():
        v = sec.get(key) or ""
        m = QUOTE_RE.search(v)
        if not m:
            errs.append(f"{key}：值内没有「《书名》源L####「引文」」形态 → {v[:40]}")
            continue
        got_ln, quote = int(m.group(1)), m.group(2)
        if got_ln != ln:
            errs.append(f"{key}：源L{got_ln} ≠ 登记的 L{ln}")
        lines = lines_of(path)
        if not (0 < got_ln <= len(lines)):
            errs.append(f"{key}：源L{got_ln} 超出 {path.name} 行数")
            continue
        seg = lines[got_ln - 1]
        if not all(p in seg for p in quote.split("…")):
            errs.append(f"{key}：源L{got_ln} 非逐字 → 「{quote[:26]}」")


# ============================================================ ② 7 条概述改写
def check_overview(errs: list[str], sec: dict | None = None) -> None:
    sec = cb_section() if sec is None else sec
    zp_all = "".join(lines_of(ZP)).replace("，", "").replace("。", "")
    for key in OVERVIEW:
        v = sec.get(key) or ""
        if "概述改写" not in v:
            errs.append(f"{key}：概述改写条未标「（概述改写…）」 → {v[:34]}")
            continue
        phrase = strip_marks(v).replace("／", "").replace("/", "").replace(" ", "")
        if phrase and phrase in zp_all:
            errs.append(f"{key}：短语竟在《子平真诠评注》连续命中 —— 「概述改写」的定性作废，须重核")


# ============================================================ ③ _三态 表逐条复算
def check_santai(errs: list[str], sec: dict | None = None) -> None:
    sec = cb_section() if sec is None else sec
    st = sec.get("_三态") or {}
    if len(st) != 15:
        errs.append(f"_三态 应 15 条，实得 {len(st)}")
    keys = [k for k in sec if not k.startswith("_") and k not in SIDEBOOK_KEYS]
    for k in keys:
        if k not in st:
            errs.append(f"{k}：_三态 表里缺登记")
    for k, row in st.items():
        if k not in keys:
            errs.append(f"_三态 表里的「{k}」在节里不存在（表与数据脱节）")
            continue
        if k in LITERAL:
            path, ln, state = LITERAL[k]
            if state not in row:
                errs.append(f"_三态[{k}]：状态应含「{state}」→ {row[:40]}")
            if f"源L{ln}" not in row:
                errs.append(f"_三态[{k}]：回指行号应为 源L{ln} → {row[:40]}")
        elif k in OVERVIEW:
            if "概述改写" not in row:
                errs.append(f"_三态[{k}]：概述条状态应为「概述改写」→ {row[:40]}")


# ============================================================ ④ 消费方存在性
def check_consumers(errs: list[str]) -> None:
    """分支键必须真的被引擎取用；死条目登记在案（不改，只钉住）。"""
    blob = ""
    for sub in ("scripts", "core"):
        for p in (BAZI / sub).rglob("*.py"):
            blob += p.read_text(encoding="utf-8", errors="replace")
    sec = cb_section()
    for key in [k for k in sec if not k.startswith("_") and k not in SIDEBOOK_KEYS]:
        if key in DEAD_KEYS:
            continue
        if f'"{key}"' not in blob:
            errs.append(f"{key}：引擎里已无取值——死条目须登记进 DEAD_KEYS 或恢复消费")


# ============================================================ ⑤ cai_po_bi 已取全句
def check_bi_full_sentence(errs: list[str]) -> None:
    v = cb_section().get("cai_po_bi") or ""
    if "财透七煞" not in v:
        errs.append(f"cai_po_bi：应取底本全句（含「财透七煞，」）→ {v[:40]}")
    seg = lines_of(ZP)[139]
    if "财轻比重，财透七煞，财格败也" not in seg:
        errs.append("《子平真诠评注》源L140 未见全句「财轻比重，财透七煞，财格败也」")


# ============================================================ ⑥ 门可见性
def check_gate_visible(errs: list[str]) -> None:
    sec = cb_section()
    n = sum(1 for k, v in sec.items() if not k.startswith("_") and isinstance(v, str)
            and "源L" in v)
    if n != 8:
        errs.append(f"值内带源L 的应 8 条，实得 {n}")
    for k in SIDEBOOK_KEYS:
        v = sec.get(k)
        if not isinstance(v, dict) or not v.get("locator"):
            errs.append(f"{k}：三命通会旁证条目应带 locator（自证由 check_verdicts_quotes 守）")
    for key in LITERAL:
        if key not in sec:
            errs.append(f"{key}：节里缺该键")


# ============================================================ ⑦ 变异自证
def check_mutations(errs: list[str]) -> None:
    sec = cb_section()
    e: list[str] = []
    bad = dict(sec)
    bad["cai_po_sha"] = "《子平真诠评注》源L140「财透七煞，财格败也呀」"   # 加一字
    check_literal(e, bad)
    if not e:
        errs.append("变异①未被识别：引文改一字仍判通过")
    e = []
    bad = dict(sec)
    bad["shang_pei_sha_yin"] = "伤官带煞而透印，格之成也"                  # 抹掉概述标记
    check_overview(e, bad)
    if not e:
        errs.append("变异②未被识别：概述标记被抹掉仍判通过")
    e = []
    bad = dict(sec)
    bad["_三态"] = {k: v for k, v in sec["_三态"].items() if k != "jiu_cheng"}
    check_santai(e, bad)
    if not e:
        errs.append("变异③未被识别：_三态 少一条仍判通过")
    e = []
    bad = dict(sec)
    bad["cai_po_bi"] = "《子平真诠评注》源L140「财轻比重，财格败也」"      # 退回跳字版
    check_literal(e, bad)
    if not e:
        errs.append("变异④未被识别：cai_po_bi 退回跳字版仍判通过")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 八条可回指逐条回验", check_literal),
        ("② 七条概述改写", check_overview),
        ("③ _三态 表逐条复算", check_santai),
        ("④ 消费方存在性", check_consumers),
        ("⑤ cai_po_bi 取全句", check_bi_full_sentence),
        ("⑥ 门可见性", check_gate_visible),
        ("⑦ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
