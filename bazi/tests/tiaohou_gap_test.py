# -*- coding: utf-8 -*-
"""调候 120 格空格：651 批取证、772 批补甲类 4 格（八字科）。

**651 批**：120 格里 10 格主辅皆空；按底本逐格分两类——
  · 甲类 4 格书有**逐月句**（卯甲、巳辛、午丁、亥丙），是抽取没落；
  · 乙类 6 格书只有**季段总论**：巳己／午己／未己 靠「三夏己土」；子戊／丑戊 靠
    「十一二月」；子丁 的月头（`'''十一月丁火'''`）下是从杀特例，通用句「三冬丁火，
    甲木为尊」是季段总论，不是月令专属句。补格属「以总论代月」的口径扩张。
**772 批**：只补甲类 4 格（书有逐月句，无解释空间）；乙类 6 格仍空、仍待裁。
  补后内核实有 114/120 格，引文库与内核仍**两侧同步**；落在原 4 格的评分案例
  （ZC006／ZP002／ZP019／QL004）现在有引擎输出，但 expected.tiaohou 仍空 ⇒ 该维仍 N/A，
  **不是靠回填期望把分数点亮**（AGENTS §三.4）。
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

QTBJ = ROOT / "bazi" / "data" / "sources" / "qiong-tong-bao-jian.wikitext.txt"
QUOTES = ROOT / "bazi" / "data" / "tiaohou_quotes.json"

BRANCHES = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
STEMS = "甲乙丙丁戊己庚辛壬癸"

# 772 批后仍空的乙类 6 格
WANT_EMPTY = {("巳", "己"), ("午", "己"), ("未", "己"),
              ("子", "丁"), ("子", "戊"), ("丑", "戊")}

# 772 批补上的甲类 4 格：源行、识别句、主辅（引文由 build_tiaohou.py 生成，含整段）
FILLED = {
    ("卯", "甲"): (60, "庚金得所", "庚", ""),
    ("巳", "辛"): (1607, "喜壬水之洗淘", "壬", ""),
    ("午", "丁"): (717, "得庚壬两透", "庚", "壬"),
    ("亥", "丙"): (554, "得见甲戊庚出干", "甲", "戊"),
}
# 乙类 6 格的季段总论出处（仍空，不补）
SEASON = {
    ("巳", "己"): (1192, "取癸为要，次用丙火"),
    ("午", "己"): (1192, "取癸为要，次用丙火"),
    ("未", "己"): (1192, "取癸为要，次用丙火"),
    ("子", "戊"): (1105, "丙火为专，甲木为佐"),
    ("丑", "戊"): (1105, "丙火为专，甲木为佐"),
    ("子", "丁"): (867, "甲木为尊，庚金佐之"),
}
# 落在已补 4 格上的评分案例（expected.tiaohou 仍空）
WANT_FILLED_CASES = {"ZC006", "ZP002", "ZP019", "QL004"}


def main() -> int:
    errs: list[str] = []
    q = json.loads(io.open(QUOTES, encoding="utf-8").read())
    lines = QTBJ.read_text(encoding="utf-8").splitlines()

    # ------------------------------------------------ ① 120 格：114 实有 / 6 空
    if len(q) != 120:
        errs.append(f"引文库 {len(q)} 格，锁 120")
    empty_q = {(v["branch"], v["stem"]) for v in q.values() if not (v.get("main") or v.get("assist"))}
    if empty_q != WANT_EMPTY:
        errs.append(f"引文库空格集合不符：差 {sorted(WANT_EMPTY - empty_q)} / 多 {sorted(empty_q - WANT_EMPTY)}")
    empty_eng = {(b, s) for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is None}
    if empty_eng != WANT_EMPTY:
        errs.append(f"内核空格集合与引文库不一致：{sorted(empty_eng ^ WANT_EMPTY)}")
    n_ok = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
    if n_ok != 114:
        errs.append(f"内核实有格 {n_ok}，锁 114")

    # ------------------------------------------------ ② 甲类 4 格：数据/内核/书句三面对上
    by_cell = {(v["branch"], v["stem"]): v for v in q.values()}
    for cell, (ln, marker, main, assist) in FILLED.items():
        v = by_cell.get(cell) or {}
        if not v.get("main"):
            errs.append(f"{cell} 仍空——772 批补格未落进引文库")
            continue
        if v.get("main") != main or (v.get("assist") or "") != assist:
            errs.append(f"{cell} 主辅 {v.get('main')}/{v.get('assist')} ≠ 登记 {main}/{assist}")
        if marker not in (v.get("quote") or ""):
            errs.append(f"{cell} 引文未包含识别句：{marker}")
        if v.get("quote") not in "".join(lines[max(0, ln - 2): ln + 1]):
            errs.append(f"{cell}：引文不在 源L{ln} 邻域——底本可能换了")
        got = tiaohou_of(cell[0], cell[1]) or {}
        if got.get("main") != main or (got.get("assist") or "") != assist:
            errs.append(f"{cell} 内核 {got.get('main')}/{got.get('assist')} ≠ 登记 {main}/{assist}")
    if set(FILLED) & WANT_EMPTY:
        errs.append("FILLED 与 WANT_EMPTY 相交——同一格不能既补又空")

    # ------------------------------------------------ ③ 乙类 6 格：仍空，且季段总论在底本
    for cell, (ln, marker) in SEASON.items():
        if marker not in "".join(lines[max(0, ln - 2): ln + 1]):
            errs.append(f"{cell}：季段总论不在 源L{ln} 邻域")
    if set(SEASON) != WANT_EMPTY:
        errs.append("SEASON 表未覆盖全部空格")

    # ------------------------------------------------ ④ 评分侧：原 4 例有引擎输出、期望仍空
    import evaluate  # noqa: E402

    cls = evaluate.load_cases()
    filled_hit, empty_hit, empty_with_exp = set(), set(), set()
    for c in cls:
        pil = c.get("pillars") or {}
        if not (isinstance(pil, dict) and pil.get("month") and pil.get("day")):
            continue
        cell = (pil["month"][1], pil["day"][0])
        if cell in FILLED:
            filled_hit.add(c["id"])
            if (c.get("expected") or {}).get("tiaohou"):
                errs.append(f"{c['id']} 落在已补格却带 expected.tiaohou——补格不能变成回填期望")
            if tiaohou_of(*cell) is None:
                errs.append(f"{c['id']} 落在已补格，引擎仍 None")
        if cell in WANT_EMPTY:
            empty_hit.add(c["id"])
            if (c.get("expected") or {}).get("tiaohou"):
                empty_with_exp.add(c["id"])
    if filled_hit != WANT_FILLED_CASES:
        errs.append(f"落在甲类 4 格的评分案例 {sorted(filled_hit)} ≠ 锁 {sorted(WANT_FILLED_CASES)}")
    if empty_hit:
        errs.append(f"仍有评分案例落在乙类空格：{sorted(empty_hit)}")
    if empty_with_exp:
        errs.append(f"乙类空格案例带 expected.tiaohou：{sorted(empty_with_exp)}——那会成为必错分")

    # ------------------------------------------------ ⑤ 变异：缺格补进内存必须 +1
    import yishu_core.ming_tables as MT  # noqa: E402

    tbl = getattr(MT, "TIAO_HOU", None)
    if not isinstance(tbl, dict) or "巳" not in tbl:
        errs.append("找不到内核调候表 TIAO_HOU 或其中无「巳」，变异无法构造")
    elif tbl["巳"].get("己") is not None:
        errs.append("变异不成立：内核表「巳」下原本就有「己」格")
    else:
        n_before = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
        tbl["巳"]["己"] = {"main": "癸", "assist": "丙"}
        n_after = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
        del tbl["巳"]["己"]
        if n_after != n_before + 1:
            errs.append(f"变异未被识别：插入巳己后实有格 {n_before}→{n_after}，应 +1")

    if errs:
        print("× 调候空格核查：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ 调候 120 格：实有 114／空格 6（乙类：巳己·午己·未己·子戊·丑戊·子丁，仍待裁）；"
          "甲类 4 格（卯甲／巳辛／午丁／亥丙）已按逐月句补入并与内核同步；"
          "原 4 例（ZC006／ZP002／ZP019／QL004）有引擎输出但 expected.tiaohou 仍空 ⇒ 该维 N/A，未回填分数")
    return 0


if __name__ == "__main__":
    sys.exit(main())
