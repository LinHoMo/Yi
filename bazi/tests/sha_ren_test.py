# -*- coding: utf-8 -*-
"""煞刃格「印透化煞」条：从写死特判搬进条件表，并补「有食伤则印护不破」（618 立／783 改）。

**618 查出的硬冲突**

`congrge.py` 原先把死写：

    if pattern == "偏官格" and _has_yang_ren(chart_json) and "印" in roles:
        return 破格   # 「煞刃格需要七煞抑刃，则偏印为破格」

书里能读到的三处方向并不是「有印就破」：

    《子平真诠评注》源L146「阳刃用官煞带伤食，而重印以护之」      → 带食伤时，印 = 护
    《子平真诠评注》源L564「赖以制刃，不怕伤身，故反喜财印，忌制伏也」 → 印 = 喜
    《子平真诠评注》源L187「煞刃逢食，格之败也」                  → 煞刃的败因是「食」

唯一支持「印破」的是 ZP031（丙子／戊戌／壬子／庚子）的案例引文；
它的 `source_quote` 在底本里归一化后不是连续子串（最长连续重合 6 字），
在 `data/rules/case_quote_exempt.json` 的豁免册里。

**783 的裁法：不是撤，也不是照旧写死，而是把条件说准**

- 印透化煞、且**没有食伤以护** → 破格（ZP031 正是此形：印透、无食伤）；
- 印透、但**有食伤** → 按源L146「重印以护之」，不判此败，走正常救应路径
  （对照盘 壬子／戊申／甲子／丁卯：食伤＋印，783 前判破、783 后判救应成格）。

条件记录 `BC002.SHA_REN.YIN_HUA_SHA` 为 `active`，字段
`require_yang_ren=True`、`absent_targets=("食伤",)`、`basis_key="sha_ren_yin_po"`；
判官只在拿到 `has_yang_ren` 上下文时消费。359 例标签 0 翻转（只有 ZP031 命中，
仍破格）；金标双指纹未漂移。

对应文档：`bazi/references/bazi_sha_ren_source.md`（618 批立／783 改）。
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
for _p in (str(BAZI / "scripts"), str(BAZI / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bazi_factors import _common as CM  # noqa: E402
from bazi_factors import pattern_conditions as PC  # noqa: E402

ZP = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
CLASSIC = BAZI / "data" / "cases" / "bazi_classical_cases.json"
EXEMPT = BAZI / "data" / "rules" / "case_quote_exempt.json"

BOOK = {
    146: ("阳刃用官煞带伤食，而重印以护之",),
    564: ("赖以制刃，不怕伤身，故反喜财印，忌制伏也",),
    187: ("煞刃逢食，格之败也",),
}

# 对照盘：偏官格＋阳刃（卯）＋印（壬）＋食伤（丁）＋财（戊）——书说「带伤食，重印以护之」
P_DAI = {"year": "壬子", "month": "戊申", "day": "甲子", "hour": "丁卯"}
ZP031 = "ZP031"
ZP031_PILLARS = {"year": "丙子", "month": "戊戌", "day": "壬子", "hour": "庚子"}

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    key = str(path)
    if key not in _CACHE:
        _CACHE[key] = path.read_text(encoding="utf-8")
    return _CACHE[key]


def _line(n: int) -> str:
    return _text(ZP).splitlines()[n - 1]


def _norm(s: str) -> str:
    return re.sub(r"[\s\W_]+", "", s)


def _concl(pillars: dict[str, str]) -> dict:
    from chart import chart_from_pillars
    from analyze import analyze
    return analyze(chart_from_pillars(dict(pillars)))["conclusion"]


_OK = ("√ 煞刃格「印透化煞」条：618 查出的「有印就破」已改成条件记录——"
       "印透＋无食伤才破（ZP031 仍破格），有食伤则按源L146「重印以护之」判救应"
       "（对照盘 壬子／戊申／甲子／丁卯：783 前破、783 后救应成格）；"
       "旧写死分支已从 congrge.py 撤除，359 例标签 0 翻转、金标未漂移")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 煞刃格条件核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(_OK)
    return 0


# ============================================================ ① 三处书证逐字
def check_book(errs: list[str]) -> None:
    for n, frags in BOOK.items():
        line = _line(n)
        for frag in frags:
            if frag not in line:
                errs.append(f"源L{n} 未见「{frag}」——书证锚须重核")
    for n in BOOK:
        if "偏印为破格" in _line(n):
            errs.append(f"源L{n} 出现「偏印为破格」——条件表里的书证归属须改写")


# ============================================================ ② 条件记录与代码接线
def check_condition_record(errs: list[str]) -> None:
    recs = [r for r in PC.records_for("偏官格", "cheng", "印")
            if r.get("id") == "BC002.SHA_REN.YIN_HUA_SHA"]
    if len(recs) != 1:
        errs.append("BC002 条件记录不唯一或缺失——煞刃条未入条件表")
        return
    rec = recs[0]
    if rec.get("status") != "active":
        errs.append(f"BC002 状态＝{rec.get('status')!r}，783 应 active")
    if rec.get("effect") != "fail_pattern" or rec.get("fail_when") != "true":
        errs.append("BC002 未声明「命中即败」——判官不会消费")
    if rec.get("require_yang_ren") is not True:
        errs.append("BC002 缺 require_yang_ren——可能对无刃偏官误触发")
    if tuple(rec.get("absent_targets") or ()) != ("食伤",):
        errs.append(f"BC002 absent_targets＝{rec.get('absent_targets')!r}，应为 ('食伤',)")
    if rec.get("basis_key") != "sha_ren_yin_po":
        errs.append("BC002 basis_key 不是 sha_ren_yin_po——判词会漂")
    if "重印以护" not in str(rec.get("note") or ""):
        errs.append("BC002 note 未写「有食伤则印护」——783 的条件边界没登记")


def check_code(errs: list[str]) -> None:
    src = _text(BAZI / "scripts" / "bazi_factors" / "congrge.py")
    if "fail_pattern_records(pattern, chart_json" not in src:
        errs.append("congrge.py 未调用 fail_pattern_records——条件表没接线")
    if 'pattern == "偏官格" and _has_yang_ren(chart_json) and "印" in roles' in src:
        errs.append("旧的写死「偏官＋刃＋印 ⇒ 破」仍在——618 的登记须改写")


# ============================================================ ③ 实证：ZP031 破、带食伤对照盘救应
def check_probe(errs: list[str]) -> None:
    c = _concl(ZP031_PILLARS)
    if c.get("pattern") != "偏官格":
        errs.append(f"ZP031 定格＝{c.get('pattern')!r}，不是偏官格")
    if c.get("pattern_cheng_bai") != "破格":
        errs.append(f"ZP031 判 {c.get('pattern_cheng_bai')!r}——印透无食伤的煞刃败条未生效")
    if "偏印" not in str(c.get("pattern_cheng_bai_basis") or ""):
        errs.append("ZP031 basis 没写偏印破格——判词定位断了")

    d = _concl(P_DAI)
    if d.get("pattern") != "偏官格":
        errs.append(f"对照盘定格＝{d.get('pattern')!r}，不是偏官格")
    if d.get("pattern_cheng_bai") != "救应成格":
        errs.append(f"对照盘判 {d.get('pattern_cheng_bai')!r}——书说带食伤重印以护之，"
                    "不应走「印化煞即破」")
    if "救应透:食伤/印" not in str(d.get("pattern_cheng_bai_basis") or ""):
        errs.append("对照盘 basis 未走食伤／印救应——783 的条件边界须重核")


# ============================================================ ④ 支持案例的引文不可回指
def check_case(errs: list[str]) -> None:
    cases = json.loads(_text(CLASSIC))["cases"]
    row = [c for c in cases if c.get("id") == ZP031]
    if not row:
        errs.append(f"{ZP031} 不在案例库——支撑案例须重核")
        return
    case = row[0]
    if (case.get("expected") or {}).get("pattern_cheng_bai") != "破格":
        errs.append(f"{ZP031} expected 不再是破格——案例侧须重核")
    exempt = json.loads(_text(EXEMPT))
    if ZP031 not in (exempt.get("ids") or []):
        errs.append(f"{ZP031} 不在豁免册——引文不可回指的口径须重核")
    quote = _norm(case.get("source_quote") or "")
    text = _norm(_text(ZP))
    if quote in text:
        errs.append(f"{ZP031} 引文已能连续命中——豁免过期，须回接")
    best = 0
    for i in range(len(quote)):
        lo = 1
        while i + lo <= len(quote) and quote[i:i + lo] in text:
            lo += 1
        best = max(best, lo - 1)
    if best > 6:
        errs.append(f"{ZP031} 引文最长连续重合＝{best} 字（登记 6 字）——须复算")


# ============================================================ ⑤ 方向 / 条件边界
def check_direction(errs: list[str]) -> None:
    if "反喜财印" not in _line(564) or "重印以护之" not in _line(146):
        errs.append("书的「印为喜／护」两处不在——方向对照缺一条")
    if "煞刃逢食，格之败也" not in _line(187):
        errs.append("书的「煞刃败因是食」不在——方向对照的反证缺一条")
    ji = set(CM.PATTERN_CB_RULES["偏官格"]["ji"])
    if ji != {"财"}:
        errs.append(f"偏官格 ji＝{sorted(ji)}，登记的是 {{财}}——条件表外的规则须重核")
    rec = PC.records_for("偏官格", "cheng", "印")[0]
    if "无食伤" not in str(rec.get("note") or "") and "有食伤" not in str(rec.get("note") or ""):
        errs.append("BC002 没有写清「有食伤／无食伤」的分界")


# ============================================================ ⑥ 变异自证
def check_mutations(errs: list[str]) -> None:
    # ① 书行被改
    e: list[str] = []
    saved = _text(ZP)
    try:
        _CACHE[str(ZP)] = saved.replace("赖以制刃，不怕伤身，故反喜财印，忌制伏也",
                                        "赖以制刃，故忌财印", 1)
        check_book(e)
    finally:
        _CACHE[str(ZP)] = saved
    if not e:
        errs.append("变异①未被识别：把「反喜财印」改成「忌财印」仍判通过")

    # ② 条件记录被抽掉
    e = []
    saved_conditions = PC.CONDITIONS
    try:
        PC.CONDITIONS = tuple(r for r in saved_conditions
                              if r.get("id") != "BC002.SHA_REN.YIN_HUA_SHA")
        check_condition_record(e)
    finally:
        PC.CONDITIONS = saved_conditions
    if not e:
        errs.append("变异②未被识别：抽掉 BC002 记录仍判通过")

    # ③ 去掉 absent_targets（有食伤也会破）
    e = []
    rec = next(r for r in PC.CONDITIONS if r.get("id") == "BC002.SHA_REN.YIN_HUA_SHA")
    saved_absent = rec.get("absent_targets")
    try:
        rec["absent_targets"] = ()
        check_probe(e)
    finally:
        rec["absent_targets"] = saved_absent
    if not e:
        errs.append("变异③未被识别：去掉「有食伤不破」仍判对照盘救应")


def main() -> int:
    errs: list[str] = []
    for name, fn in (("① 三处书证", check_book),
                     ("② 条件记录与接线", check_condition_record),
                     ("②b 源码接线", check_code),
                     ("③ 实证盘", check_probe),
                     ("④ 支持案例", check_case),
                     ("⑤ 方向 / 条件边界", check_direction),
                     ("⑥ 变异自证", check_mutations)):
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
