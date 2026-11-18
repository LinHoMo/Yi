# -*- coding: utf-8 -*-
"""病药四病四药逐条回指：书有八条、引擎只实现「旺＋损」一支（八字科；606 批立）。

**为什么查这一块**

603 批核《神峰通考·病药说类》时登记了一件事：引擎的五行层只做「旺」这一支，
书里的**雕／枯／弱**三病与**益／生／长**三药**零实现**。那是一条「有欠账」的登记，
但当时只引了章名（源L42–45／L46–50），没有逐条回指——「书里到底有哪八条、每条怎么判」
没落到纸面，读者也就无从判断「零实现」到底是漏了哪几块。

本批把八条逐条回到底本（零手抄），并把**引擎与书的口径差**点破：

    引擎的「药」＝**局内的一个字**（用金以制之）——对应书的**损药**
    书的处置**多以行运立论**（行比劫／行财／行官杀／行水木运）——不是局内取字

对应文档：`bazi/references/bazi_bingyao_sibing.md`。零行为变更：本批**只读底本**，
不改任何数据、判据与读数（603 批的 `references/bazi_bingyao.md` 是总纲，本篇是它的下卷）。
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for sub in ("core", "scripts"):
    if str(BAZI / sub) not in sys.path:
        sys.path.insert(0, str(BAZI / sub))

from bazi_factors import _common as CM  # noqa: E402

SRC = BAZI / "data" / "sources"
SF = SRC / "shenfeng_tongkao_dz.dz.txt"      # 《神峰通考》dz（雕枯旺弱四病 L42–45／损益生长四药 L46–50）

# 四病：判据句逐条（底本行号即行）
BING = {
    "雕": (42, "如见官星未曾有伤官，见财星未曾有比劫，见印绶未曾有财星"),
    "枯": (43, "苟若官星无根，官从何出？财星无根，财从何生？"),
    "旺": (44, "宜行比劫动以去财星；印星太旺者，宜行财星运以破其印是；日干太旺者，宜行官杀运以制其日主"),
    "弱": (45, "若官星太弱，宜行官旺之乡；财星太弱，宜行财旺之地；日主太弱，宜行身旺之地"),
}
# 四药：定义句逐条
YAO = {
    "损": (47, "损者，损其有余也"),
    "益": (48, "益者，益其不及也"),
    "生": (49, "何以谓之生也？六阳生处，真为生也"),
    "长": (50, "生者长初，长者生之继也"),
}
# 损药的两条逐字例——引擎的「药＝所克」就出自这里
SUN_LI = (47, "若木有余之病，用金以制之；金气有余之病，用火以克之")
# 引擎零实现的那些字样（不得出现在规则表里）
NOT_IMPLEMENTED = ("雕", "枯", "益", "生长")

_LINES: list[str] | None = None


def sf_lines() -> list[str]:
    global _LINES
    if _LINES is None:
        _LINES = SF.read_text(encoding="utf-8").splitlines()
    return _LINES


def hit(line: int, quote: str) -> bool:
    ls = sf_lines()
    if not (0 < line <= len(ls)):
        return False
    return quote in ls[line - 1]


OK_MSG = ("√ 病药四病四药：书有 8 条（雕／枯／旺／弱＋损／益／生／长）逐条逐字命中源L42–50；"
          "引擎只实现「旺＋损」一支，三病三药零实现已钉；书的处置多以行运立论、引擎取局内一字")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 病药四病四药核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 四病逐条
def check_bing(errs: list[str]) -> None:
    for name, (ln, q) in BING.items():
        if not hit(ln, q):
            errs.append(f"病「{name}」：源L{ln} 未见「{q[:22]}」")


# ============================================================ ② 四药逐条
def check_yao(errs: list[str]) -> None:
    for name, (ln, q) in YAO.items():
        if not hit(ln, q):
            errs.append(f"药「{name}」：源L{ln} 未见「{q[:22]}」")


# ============================================================ ③ 损药两例（＝引擎「药＝所克」的出处）
def check_sun_li(errs: list[str]) -> None:
    ln, q = SUN_LI
    if not hit(ln, q):
        errs.append(f"损药两例：源L{ln} 未见「{q[:22]}」")
    # 引擎表里木→金、金→火 两对必须与底本同向
    if CM.BING_RULES_BY_KE.get("木", ("", "", ""))[1] != "金":
        errs.append("五行层 木 的药不是「金」，与底本「木有余之病，用金以制之」不合")
    if CM.BING_RULES_BY_KE.get("金", ("", "", ""))[1] != "火":
        errs.append("五行层 金 的药不是「火」，与底本「金气有余之病，用火以克之」不合")


# ============================================================ ④ 引擎零实现
def check_zero_impl(errs: list[str]) -> None:
    """书有的雕／枯／益／生长，引擎规则表里**不得**出现同名键。"""
    keys = set(CM.BING_RULES_BY_KE) | {g[0] for g in CM.BING_RULES_BY_GOD}
    for w in NOT_IMPLEMENTED:
        for k in keys:
            if w in k:
                errs.append(f"规则表出现了「{k}」——若已实现，须同步更新本文档的「零实现」登记")
    if len(CM.BING_RULES_BY_KE) != 5:
        errs.append(f"五行层应仍为 5 键（只做旺一支），实为 {len(CM.BING_RULES_BY_KE)}")


# ============================================================ ⑤ 口径差：行运 vs 局内一字
def check_koujing_diff(errs: list[str]) -> None:
    """书对三病的处置都是**行运**；引擎的「药」是**局内的一个字**——两者不是同一层。"""
    for name, (ln, q) in (("旺", BING["旺"]), ("弱", BING["弱"])):
        if "宜行" not in q:
            errs.append(f"病「{name}」的判据句里没有「宜行」——口径差登记的前提变了")
    # 引擎的「药」是五行之一（局内字），不是运
    for axis, (_name, yao, _p) in CM.BING_RULES_BY_KE.items():
        if yao not in ("木", "火", "土", "金", "水"):
            errs.append(f"五行层 {axis} 的药「{yao}」不是五行——「药＝局内一字」的前提变了")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    saved = dict(BING)
    try:
        BING["旺"] = (44, "宜行比劫以去财星")   # 「动」字改没了
        check_bing(e)
        if not e:
            errs.append("变异①未被识别：判据句改字后仍判通过")
    finally:
        BING.update(saved)
    e = []
    saved_y = dict(YAO)
    try:
        YAO["益"] = (48, "益者，益其有余也")
        check_yao(e)
        if not e:
            errs.append("变异②未被识别：药的定义句改字后仍判通过")
    finally:
        YAO.update(saved_y)
    e = []   # 假装引擎实现了「枯」这一支 → 零实现登记必须报红
    saved_ke = dict(CM.BING_RULES_BY_KE)
    try:
        CM.BING_RULES_BY_KE["枯"] = ("枯木无根", "水", "source_informed_generalization")
        check_zero_impl(e)
    finally:
        CM.BING_RULES_BY_KE.clear()
        CM.BING_RULES_BY_KE.update(saved_ke)
    if not e:
        errs.append("变异③未被识别：零实现登记的判定失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 四病逐条", check_bing),
        ("② 四药逐条", check_yao),
        ("③ 损药两例", check_sun_li),
        ("④ 引擎零实现", check_zero_impl),
        ("⑤ 口径差", check_koujing_diff),
        ("⑥ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
