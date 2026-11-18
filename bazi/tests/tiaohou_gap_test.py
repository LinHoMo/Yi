# -*- coding: utf-8 -*-
"""651 批：调候 120 格的 10 处空格——书其实写了，是抽取没落（只读取证，不补表）。

一、现象
  `data/tiaohou_quotes.json` 120 格（12 月支 × 10 日干）里有 **10 格主辅皆空、引文也空**：
  卯甲、巳己、巳辛、午丁、午己、未己、亥丙、子丁、子戊、丑戊。
  内核 `ming_tables.tiaohou_of()` 对这 10 格同样返回 `None`（δ 两侧同步空格，不是文档单边缺）。

二、本批查清的是「书到底写没写」
  按《穷通宝鉴》dz 底本逐格找原文，10 格分两类：
    · **书有逐月句**（5 格）：卯甲、巳辛、午丁、亥丙、子丁——抽取该落而没落；
    · **书只有季段总论**（5 格）：巳己／午己／未己 靠「三夏己土」；子戊／丑戊 靠「十一二月」——
      书体例里本就没有逐月句，补格要用总论代月，属**口径扩张**。

三、评分侧的实况
  评分集 340 例里落在这 10 格的只有 4 例（ZC006／ZP002／ZP019／QL004），
  且这 4 例的 `expected.tiaohou` 也都是空 —— 双端皆空 ⇒ 该维对这 4 例**既不评分也不计错**，
  但也意味着这 4 例在调候维度上**零覆盖**。
"""
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))
sys.path.insert(0, str(ROOT / "bazi" / "eval"))

from yishu_core.ming_tables import tiaohou_of   # noqa: E402

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

QTBJ = ROOT / "bazi" / "data" / "sources" / "qiong_tong_bao_jian_dz.dz.txt"
QUOTES = ROOT / "bazi" / "data" / "tiaohou_quotes.json"

BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
STEMS = "甲乙丙丁戊己庚辛壬癸"

# 10 处空格（月支, 日干）
WANT_EMPTY = {("卯", "甲"), ("巳", "己"), ("巳", "辛"), ("午", "丁"), ("午", "己"),
              ("未", "己"), ("亥", "丙"), ("子", "丁"), ("子", "戊"), ("丑", "戊")}

# 每处空格的书句出处（源L, 引文）；同一条书句可覆盖多格（季段总论代月）
COVER = {
    ("卯", "甲"): (30, "二月甲木，庚金得所，名阳刃驾杀"),
    ("巳", "辛"): (971, "四月辛金，时道首夏，忌丙火之燥烈，喜壬水之洗淘"),
    ("午", "丁"): (420, "五月丁火，时归建禄，不宜乱用甲木"),
    ("亥", "丙"): (312, "十月丙火，太阳失令，得见甲戊庚出干，可云科甲"),
    ("子", "丁"): (511, "三冬丁火，甲木为尊，庚金佐之，戊癸权宜酌用可也"),
    ("巳", "己"): (715, "三夏己土，杂气才官，禾稼在田，最喜甘沛，取癸为要，次用丙火"),
    ("午", "己"): (715, "三夏己土，杂气才官，禾稼在田，最喜甘沛，取癸为要，次用丙火"),
    ("未", "己"): (715, "三夏己土，杂气才官，禾稼在田，最喜甘沛，取癸为要，次用丙火"),
    ("子", "戊"): (661, "十一二月严寒冰冻，丙火为尊，甲木为佐"),
    ("丑", "戊"): (661, "十一二月严寒冰冻，丙火为尊，甲木为佐"),
}
# 书有逐月句的 5 格（其余 5 格只能靠季段总论）
WANT_MONTHLY = {("卯", "甲"), ("巳", "辛"), ("午", "丁"), ("亥", "丙"), ("子", "丁")}
# 落在空格上的评分案例（expected.tiaohou 亦空）
WANT_HIT = {"ZC006", "ZP002", "ZP019", "QL004"}


def main() -> int:
    errs: list[str] = []
    q = json.loads(io.open(QUOTES, encoding="utf-8").read())
    lines = QTBJ.read_text(encoding="utf-8").splitlines()

    # ------------------------------------------------ ① 120 格与 10 空格
    if len(q) != 120:
        errs.append(f"引文库 {len(q)} 格，锁 120")
    empty_q = {(v["branch"], v["stem"]) for v in q.values() if not (v.get("main") or v.get("assist"))}
    if empty_q != WANT_EMPTY:
        errs.append(f"引文库空格集合不符：差 {sorted(WANT_EMPTY - empty_q)} / 多 {sorted(empty_q - WANT_EMPTY)}")
    empty_eng = {(b, s) for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is None}
    if empty_eng != WANT_EMPTY:
        errs.append(f"内核空格集合与引文库不一致：{sorted(empty_eng ^ WANT_EMPTY)}")
    if len(empty_eng) != 10:
        errs.append(f"内核空格 {len(empty_eng)}，锁 10")
    n_ok = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
    if n_ok != 110:
        errs.append(f"内核实有格 {n_ok}，锁 110")

    # ------------------------------------------------ ② 每处空格的书句确实在底本邻域
    for cell, (ln, quote) in COVER.items():
        win = "".join(lines[max(0, ln - 2): ln + 1])
        if quote not in win:
            errs.append(f"{cell}：引文不在 源L{ln} 邻域——底本可能换了")
    if set(COVER) != WANT_EMPTY:
        errs.append("COVER 表未覆盖全部空格")
    if not WANT_MONTHLY <= WANT_EMPTY:
        errs.append("逐月句子集必是空格子集")

    # ------------------------------------------------ ③ 评分侧：落在空格上的案例双端皆空
    import evaluate  # noqa: E402

    cls = evaluate.load_cases()
    hit, hit_with_exp = set(), set()
    for c in cls:
        pil = c.get("pillars") or {}
        if not (isinstance(pil, dict) and pil.get("month") and pil.get("day")):
            continue
        if (pil["month"][1], pil["day"][0]) in WANT_EMPTY:
            hit.add(c["id"])
            if (c.get("expected") or {}).get("tiaohou"):
                hit_with_exp.add(c["id"])
    if hit != WANT_HIT:
        errs.append(f"落在空格的评分案例 {sorted(hit)} ≠ 锁 {sorted(WANT_HIT)}")
    if hit_with_exp:
        errs.append(f"落空格的案例却带 expected.tiaohou：{sorted(hit_with_exp)}——那会成为必错分")

    # ------------------------------------------------ ④ 变异：两条都必须判红
    # ① 内核表里「卯」缺「甲」格——这正是空格在内核侧的形态；往内存里插一个值，实有格必须 +1
    import yishu_core.ming_tables as MT  # noqa: E402

    tbl = getattr(MT, "TIAO_HOU", None)
    if not isinstance(tbl, dict) or "卯" not in tbl:
        errs.append("找不到内核调候表 TIAO_HOU 或其中无「卯」，变异①无法构造")
    elif tbl["卯"].get("甲") is not None:
        errs.append("变异①不成立：内核表「卯」下原本就有「甲」格")
    else:
        n_before = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
        tbl["卯"]["甲"] = {"main": "庚", "assist": ""}
        n_after = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
        del tbl["卯"]["甲"]
        if n_after != n_before + 1:
            errs.append(f"变异①未被识别：插入卯甲后实有格 {n_before}→{n_after}，应 +1")
    # ② 引文库空格数一旦变化（有人补格却没同批声明），本条必须判红
    n_empty_q = sum(1 for v in q.values() if not (v.get("main") or v.get("assist")))
    if n_empty_q != 10:
        errs.append(f"引文库空格数 {n_empty_q} ≠ 10")

    if errs:
        print("× 调候 10 处空格取证：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ 调候 120 格：内核 110 实有 / 10 空格（卯甲·巳己·巳辛·午丁·午己·未己·亥丙·子丁·子戊·丑戊），"
          "引文库与内核**两侧同空**；其中 5 格书有逐月句（卯甲／巳辛／午丁／亥丙／子丁）、"
          "5 格只能靠季段总论代月（己巳午未 靠三夏己土、戊子丑 靠十一二月）——后者属口径扩张；"
          f"评分集落在这 10 格的仅 {len(hit)} 例（{'／'.join(sorted(hit))}）且 expected.tiaohou 亦空，"
          "该维对这 4 例零覆盖但不算错分；本批不补表")
    return 0


if __name__ == "__main__":
    sys.exit(main())
