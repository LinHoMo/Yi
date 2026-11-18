# -*- coding: utf-8 -*-
"""定格层：书讲「透干改取、会支并用」，引擎只取藏干本气（八字科；616 批立）。

**为什么回头看起点**

611／613／614／615 四批查的是成／忌／救三层的条件项，但三层的入口都是 `pattern`——
格局名一错，后面全错得一致。而引擎的格名只有一行：

    pattern = PATTERN_BY_MONTH_GOD.get(month_main_god, "")

`month_main_god` 是**月支本气藏干**的十神。不看透干、不看会支、不看司令。
书却不这么说：

- 《子平真诠评注》源L150「月令所藏不一，而用神遂有变化……假使寅月为提，**不透甲而透丙**，
  则如知府不临郡，而**同知得以作主**」
- 《子平真诠评注》源L221「何谓透干？如甲生辰月，**透戊则用偏财，透癸则用正印，透乙则用月劫**是也。
  何谓会支？如甲生辰月，**逢申与子会局，则用水印**是也。一透则一用，兼透则兼用，
  透而又会，则透与会并用」
- 《子平真诠评注》源L134（建禄月劫）「**必看四柱有无财官煞食透干会支，另取用神**」

⇒ 书给了**两种改取路径**（透干／会支）与**兼用**（兼透则兼用），引擎一种都没有。

**本批实证两盘（现场跑，不改数据；都取书里的原例结构：甲日·辰月）**

  ① 癸亥／丙辰／甲子／乙丑：辰本气戊＝偏财 ⇒ 引擎「**偏财格**」；
     而此盘**不透戊**、透癸（正印）与乙（劫财）——按书「透癸则用正印」，格应是正印。
  ② 壬申／甲辰／甲子／乙丑：申、子、辰俱在（会局水）⇒ 书「逢申与子会局，则用水印」，
     格应是印；引擎仍「**偏财格**」，并按财格判「**破格**」（引「财轻比重，财透七煞，财格败也」）
     ——**格错，判词跟着错**。

**本批不修**：改定格要引入「透干／会支／司令」三条新路径与「兼格」表示，属新增判据
（`references/bazi_ziping_zhenquan.md` 的 L150 行早已登记「无司令/透干改取层」，但只有文字、
没有机器断言）；且两集 340 例 expected 不评 pattern、对齐分 100.0 饱和 ⇒ 改判据不动读数，
持平不构成「修对了」的证据（AGENTS §四.7）。本批只普查、只实证、只写成反向断言（修好即红）。

对应文档：`bazi/references/bazi_dingge_source.md`（616 批）。
零行为变更：只读底本、映射表与定格源码，不改任何数据、判据、表值与读数。
"""
from __future__ import annotations

import sys
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bazi_factors import _common as CM  # noqa: E402

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
STRENGTH_PY = BAZI / "scripts" / "bazi_factors" / "strength.py"
L_BIAN = 150
L_TOU = 221
L_LU = 134

# 书里的两条改取路径 ＋ 兼用（逐字）
BOOK_QUOTES = {
    L_BIAN: ("月令所藏不一，而用神遂有变化", "不透甲而透丙", "同知得以作主"),
    L_TOU: ("何谓透干？", "透戊则用偏财，透癸则用正印，透乙则用月劫",
            "逢申与子会局，则用水印", "一透则一用，兼透则兼用", "透而又会，则透与会并用"),
    L_LU: ("必看四柱有无财官煞食透干会支，另取用神",),
}

TEN_PATTERNS = {"正官格", "偏官格", "正印格", "偏印格", "食神格", "伤官格",
                "正财格", "偏财格", "建禄格", "月刃格"}

# 实证①：甲日·辰月，不透戊（本气），透癸（正印）＋乙（劫财）
P_YIN = {"year": "癸亥", "month": "丙辰", "day": "甲子", "hour": "乙丑"}
# 实证②：甲日·辰月，申子辰会局（书「逢申与子会局，则用水印」）
P_HUI = {"year": "壬申", "month": "甲辰", "day": "甲子", "hour": "乙丑"}

_OK = ("√ 定格层普查：书给「透干改取／会支并用／兼透兼用」两条路径（源L150／L221／L134 逐字），"
       "引擎定格只有一行「本气十神查表」；两盘真跑取证——甲日辰月不透戊而透癸仍判偏财格、"
       "申子辰会局仍判偏财格并按财格判破格（格错则判词跟着错）")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    key = str(path)
    if key not in _CACHE:
        _CACHE[key] = path.read_text(encoding="utf-8")
    return _CACHE[key]


def _line(n: int) -> str:
    return _text(ZP).splitlines()[n - 1]


def _bad_lines(src: str, word: str) -> list[tuple[int, str]]:
    """742 批：位置判据——token 只许出现在登记型核查函数体内，或带「核查／登记型」的注释行。

    旧判据是「全文出现即红」，642／643／644／649 批加了登记型核查的书证文案后随即误报。
    收窄后仍能抓：token 落进打分代码、裸注释、`pattern` 被后置覆盖（见 check_engine 的结构断言）。
    """
    out = []
    inside = False
    for n, line in enumerate(src.split("\n"), 1):
        if line.startswith("def "):
            name = line[4:].split("(")[0]
            inside = name.endswith("_check")
        h = line.find("#")
        in_comment = h >= 0 and ("核查" in line[h:] or "登记型" in line[h:])
        for m in re.finditer(word, line):
            ok = inside or (in_comment and m.start() > h)
            if not ok:
                out.append((n, line.strip()))
                break
    return out


def _report(errs: list[str]) -> int:
    if errs:
        print("× 定格层核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 书的三句逐字
def check_book(errs: list[str]) -> None:
    for n, frags in BOOK_QUOTES.items():
        line = _line(n)
        for frag in frags:
            if frag not in line:
                errs.append(f"源L{n} 未见「{frag}」——定格取用清单须重核")
    # 反面：书若真说「只取本气」，本批的整篇判断崩塌
    if "透" not in _line(L_TOU) or "会局" not in _line(L_TOU):
        errs.append("源L221 的「透干／会支」两问不见了——本批前提崩塌")


# ============================================================ ② 引擎定格只有一行
def check_engine(errs: list[str]) -> None:
    src = _text(STRENGTH_PY)
    target = 'pattern = PATTERN_BY_MONTH_GOD.get(month_main_god, "")'
    if target not in src:
        errs.append("定格那一行不在了——若已改成透干/会支取用，**请同步改写 616 登记**")
    for word in ("透干", "会支", "会局", "司令", "兼格"):
        for n, line in _bad_lines(src, word):
            errs.append(f"strength.py:{n} 出现「{word}」且不在登记型核查里——引擎可能已做改取，616 登记须重核")
    # 结构断言：登记型核查各写自己的键，`pattern` 必须先赋值、且不被回写
    if src.count('"pattern": pattern,') != 1:
        errs.append("返回体里 `pattern` 不再是唯一写入点——登记型不能覆盖定格")
    order = [src.find(k) for k in ('"pattern": pattern,', '"pattern_tou_gan"', '"pattern_hui_zhi"', '"pattern_jian_ge"')]
    if -1 in order or order != sorted(order):
        errs.append("`pattern` 的赋值不再早于三个登记型核查——顺序变了，覆盖风险须重核")
    # 本气唯一来源：month_main_god 只在 layer == "本气" 时赋值
    if 'if pname == "month" and layer == "本气"' not in src:
        errs.append("month_main_god 的取层条件变了——「只取本气」的登记须重核")


# ============================================================ ③ 映射表结构（无兼格位）
def check_map(errs: list[str]) -> None:
    vals = set(CM.PATTERN_BY_MONTH_GOD.values())
    if not vals <= TEN_PATTERNS:
        errs.append(f"PATTERN_BY_MONTH_GOD 出现十格之外的值：{sorted(vals - TEN_PATTERNS)}")
    if len(vals) != 10:
        errs.append(f"映射表覆盖 {len(vals)} 格（应 10）")
    if len(CM.PATTERN_BY_MONTH_GOD) != 11:
        errs.append(f"映射表 {len(CM.PATTERN_BY_MONTH_GOD)} 键（应 11：十神含七杀/偏官两名）")
    # 单值映射 ⇒ 结构上没有「兼格」的位置
    for k, v in CM.PATTERN_BY_MONTH_GOD.items():
        if not isinstance(v, str):
            errs.append(f"{k} 映射到非字符串 {v!r}——「一神一格」的前提断了")


# ============================================================ ④ 实证①：不透本气仍按本气定格
def check_probe_yin(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    c = chart_from_pillars(dict(P_YIN))
    roles = {CM._role(g["god"]) for g in CM._god_detail(c)}
    if roles != {"印", "比劫", "食伤"}:
        errs.append(f"实证①透干角色＝{sorted(roles)}——须是印＋比劫＋食伤（无财）")
    concl = analyze(c)["conclusion"]
    if concl.get("pattern") != "偏财格":
        errs.append("实证①不再判偏财格——若引擎已按透干改取，**请同步改写 616 登记**")
    basis = str((analyze(c).get("strength") or {}).get("pattern_basis") or "")
    if "月令本气十神=偏财" not in basis:
        errs.append(f"实证① pattern_basis＝{basis!r}——「本气戊＝偏财」的定格理由不在")


# ============================================================ ⑤ 实证②：会局也不改，判词跟着错
def check_probe_hui(errs: list[str]) -> None:
    from chart import chart_from_pillars
    from analyze import analyze
    c = chart_from_pillars(dict(P_HUI))
    concl = analyze(c)["conclusion"]
    if concl.get("pattern") != "偏财格":
        errs.append("实证②不再判偏财格——若引擎已按会支取印，**请同步改写 616 登记**")
    if concl.get("pattern_cheng_bai") != "破格":
        errs.append("实证②不再判破格——「格错则判词跟着错」的取证断了")
    basis = str(concl.get("pattern_cheng_bai_basis") or "")
    if "财轻比重" not in basis:
        errs.append("实证② 判词不再引「财轻比重」——取证前提断了")
    # 支上确实有申、子、辰三字（会局的前提）
    branches = {((c.get("pillars") or {}).get(p) or {}).get("branch")
                for p in ("year", "month", "day", "hour")}
    if not {"申", "子", "辰"} <= branches:
        errs.append(f"实证②支上＝{sorted(branches)}——申子辰不齐，「会局」对照不成立")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 抽掉源L221 的「逢申与子会局，则用水印」
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("逢申与子会局，则用水印是也。", "", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：抽掉「逢申与子会局」仍判通过")

    # ② 让 strength.py 假装已做透干改取（只改内存副本）
    e = []
    saved_s = _text(STRENGTH_PY)
    try:
        _CACHE[str(STRENGTH_PY)] = saved_s + "\n# 透干改取\n"
        check_engine(e)
    finally:
        _CACHE[str(STRENGTH_PY)] = saved_s
    if not e:
        errs.append("变异②未被识别：源码出现「透干」仍判通过")

    # ③ 映射表加一个「兼格」值
    e = []
    saved_m = dict(CM.PATTERN_BY_MONTH_GOD)
    try:
        CM.PATTERN_BY_MONTH_GOD["偏财"] = "偏财格+正印格"
        check_map(e)
    finally:
        CM.PATTERN_BY_MONTH_GOD.clear()
        CM.PATTERN_BY_MONTH_GOD.update(saved_m)
    if not e:
        errs.append("变异③未被识别：映射表出现兼格仍判通过")

    # ④ 实证①换月支（未月本气己＝正财）⇒ 不再是偏财格
    e = []
    saved_p = dict(P_YIN)
    try:
        P_YIN["month"] = "丙寅"
        check_probe_yin(e)
    finally:
        P_YIN.clear()
        P_YIN.update(saved_p)
    if not e:
        errs.append("变异④未被识别：把实证①月支改成寅仍判偏财格")


def main() -> int:
    errs: list[str] = []
    for name, fn in (("① 书三句", check_book),
                     ("② 引擎定格一行", check_engine),
                     ("③ 映射表无兼格", check_map),
                     ("④ 实证①", check_probe_yin),
                     ("⑤ 实证②", check_probe_hui),
                     ("⑥ 变异自证", check_mutations)):
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
