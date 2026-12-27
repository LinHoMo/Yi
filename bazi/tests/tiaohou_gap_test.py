# -*- coding: utf-8 -*-
"""调候 120 格：651 批取证、772 批补甲类 4 格、776 批补乙类 6 格（八字科）。

**651 批**：120 格里 10 格主辅皆空；按底本逐格分两类——
  · 甲类 4 格书有**逐月句**（卯甲、巳辛、午丁、亥丙），是抽取没落；
  · 乙类 6 格书只有**季段总论**：巳己／午己／未己 靠「三夏己土」；子戊／丑戊 靠
    「十一二月」；子丁 的月头（`'''十一月丁火'''`）下是从杀特例，通用句「三冬丁火，
    甲木为尊」是季段总论，不是月令专属句。补格属「以总论代月」的口径扩张。
**772 批**：补甲类 4 格（书有逐月句，无解释空间），内核实有 114/120。
**776 批**：按建议 A 补乙类 6 格，全部标 `season`，120/120。
  子丁取「三冬丁火微寒，耑用庚甲」（庚/甲），与既有 10丁／12丁 两格及 MT537
  的既有期望一致；同段后文「甲木为尊，庚金佐之」是另一种表述，不另立主从，
  避免同季三格自相矛盾。
  落在这些格的评分案例 expected.tiaohou 仍为空 ⇒ 该维仍 N/A，**不是靠回填期望
  把分数点亮**（AGENTS §三.4）。
"""
import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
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

# 868 批两本均无十二月乙木的直接月条，十月有条件的用戊不能移作通则。
WANT_EMPTY = {("丑", "乙")}

# 772 批补上的甲类 4 格：源行、识别句、主辅（引文由 build_tiaohou.py 生成，含整段）
FILLED = {
    ("卯", "甲"): (60, "庚金得所", "庚", ""),
    ("巳", "辛"): (1607, "喜壬水之洗淘", "壬", ""),
    ("午", "丁"): (717, "得庚壬两透", "庚", "壬"),
    ("亥", "丙"): (554, "得见甲戊庚出干", "甲", "戊"),
}
# 776 批补上的乙类 6 格：源行、识别句、主辅、via（必须标 season）
SEASON = {
    ("巳", "己"): (1192, "取癸为要，次用丙火", "癸", "丙", "取X为要次Y(season)"),
    ("午", "己"): (1192, "取癸为要，次用丙火", "癸", "丙", "取X为要次Y(season)"),
    ("未", "己"): (1192, "取癸为要，次用丙火", "癸", "丙", "取X为要次Y(season)"),
    ("子", "戊"): (1105, "丙火为专，甲木为佐", "丙", "甲", "X为专Y为佐(season)"),
    ("丑", "戊"): (1105, "丙火为专，甲木为佐", "丙", "甲", "X为专Y为佐(season)"),
    ("子", "丁"): (836, "耑用庚甲", "庚", "甲", "耑用XY(season)"),
}
# 776 批后季段兜底总数（含 651 批以来已有的 11 格）；数字变了必须同步改这里。
WANT_SEASON_COUNT = 15
# 落在已补甲类 4 格上的评分案例（expected.tiaohou 仍空）
WANT_FILLED_CASES = {"ZC006", "ZP002", "ZP019", "QL004"}


def main() -> int:
    errs: list[str] = []
    q = json.loads(io.open(QUOTES, encoding="utf-8").read())
    lines = QTBJ.read_text(encoding="utf-8").splitlines()

    # ------------------------------------------------ ① 120 格逐格核对
    if len(q) != 120:
        errs.append(f"引文库 {len(q)} 格，锁 120")
    empty_q = {(v["branch"], v["stem"]) for v in q.values()
               if not (v.get("main") or v.get("assist"))}
    if empty_q != WANT_EMPTY:
        errs.append(f"引文库空格集合不符：多 {sorted(empty_q - WANT_EMPTY)}")
    empty_eng = {(b, s) for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is None}
    if empty_eng != WANT_EMPTY:
        errs.append(f"内核空格集合与引文库不一致：{sorted(empty_eng ^ WANT_EMPTY)}")
    n_ok = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
    if n_ok != 120 - len(WANT_EMPTY):
        errs.append(f"内核实有格 {n_ok}，空格应为 {WANT_EMPTY}")
    for key, line, expected in (("1戊", 915, ("丙", "甲")), ("9乙", 245, ("癸", ""))):
        row = q[key]
        got = tiaohou_of(row["branch"], row["stem"]) or {}
        if not row["quote"] or row["quote"] not in lines[line - 1] or (got.get("main"), got.get("assist")) != expected:
            errs.append(f"{key} 并称月份或单月例外与源行 {line} 不符")
    n_season = sum(1 for v in q.values()
                   if (v.get("via") or "").endswith("(season)"))
    if n_season != WANT_SEASON_COUNT:
        errs.append(f"季段兜底 {n_season} 格，锁 {WANT_SEASON_COUNT}")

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

    # ------------------------------------------------ ③ 乙类 6 格：已按季段总论补入，且标 season
    for cell, (ln, marker, main, assist, via) in SEASON.items():
        v = by_cell.get(cell) or {}
        if not v.get("main"):
            errs.append(f"{cell} 仍空——776 批季段兜底未落进引文库")
            continue
        if v.get("main") != main or (v.get("assist") or "") != assist:
            errs.append(f"{cell} 主辅 {v.get('main')}/{v.get('assist')} ≠ 登记 {main}/{assist}")
        if v.get("via") != via:
            errs.append(f"{cell} via {v.get('via')} ≠ 登记 {via}")
        if not (v.get("section") or "").endswith("（季节总论，过泛慎用）"):
            errs.append(f"{cell} section 未标季节总论：{v.get('section')}")
        if v.get("exact_paragraph") is not False:
            errs.append(f"{cell} exact_paragraph 应 false，实为 {v.get('exact_paragraph')}")
        if marker not in (v.get("quote") or ""):
            errs.append(f"{cell} 引文未包含识别句：{marker}")
        if v.get("quote") not in "".join(lines[max(0, ln - 2): ln + 1]):
            errs.append(f"{cell}：季段总论不在 源L{ln} 邻域")
        got = tiaohou_of(cell[0], cell[1]) or {}
        if got.get("main") != main or (got.get("assist") or "") != assist:
            errs.append(f"{cell} 内核 {got.get('main')}/{got.get('assist')} ≠ 登记 {main}/{assist}")
    if set(FILLED) & set(SEASON):
        errs.append("FILLED 与 SEASON 相交——同一格不能既补逐月句又补季段总论")
    if len(SEASON) != 6:
        errs.append(f"SEASON 登记 {len(SEASON)} 格，应 6 格")

    # ------------------------------------------------ ④ 评分侧：补格有引擎输出、期望仍空
    import evaluate  # noqa: E402

    cls = evaluate.load_cases()
    by_id = {c["id"]: c for c in cls}
    filled_hit = set()
    for c in cls:
        pil = c.get("pillars") or {}
        if not (isinstance(pil, dict) and pil.get("month") and pil.get("day")):
            continue
        cell = (pil["month"][1], pil["day"][0])
        if cell in FILLED:
            filled_hit.add(c["id"])
            if (c.get("expected") or {}).get("tiaohou"):
                errs.append(f"{c['id']} 落在已补甲类格却带 expected.tiaohou——补格不能变成回填期望")
            if tiaohou_of(*cell) is None:
                errs.append(f"{c['id']} 落在已补甲类格，引擎仍 None")
        if cell in SEASON:
            if (c.get("expected") or {}).get("tiaohou"):
                errs.append(f"{c['id']} 落在已补乙类格却带 expected.tiaohou——补格不能变成回填期望")
            if tiaohou_of(*cell) is None:
                errs.append(f"{c['id']} 落在已补乙类格，引擎仍 None")
    if filled_hit != WANT_FILLED_CASES:
        errs.append(f"落在甲类 4 格的评分案例 {sorted(filled_hit)} ≠ 锁 {sorted(WANT_FILLED_CASES)}")
    # 公历样本 MP230／MP212 是乙类格的两个已知落点：expected 必须仍为空。
    for cid, cell in (("MP230", ("巳", "己")), ("MP212", ("子", "戊"))):
        c = by_id.get(cid)
        if c is None:
            errs.append(f"案例集缺 {cid}，无法核乙类格 expected 仍空")
            continue
        if (c.get("expected") or {}).get("tiaohou"):
            errs.append(f"{cid} 落在乙类格却带 expected.tiaohou——补格不能变成回填期望")
        if tiaohou_of(*cell) is None:
            errs.append(f"{cid} 落在乙类格，引擎仍 None")

    # ------------------------------------------------ ⑤ 变异：删一格再补回，计数必须 +1
    import yishu_core.ming_tables as MT  # noqa: E402

    tbl = getattr(MT, "TIAO_HOU", None)
    if not isinstance(tbl, dict) or "巳" not in tbl or "己" not in tbl["巳"]:
        errs.append("找不到内核调候表 TIAO_HOU 或其中无「巳／己」，变异无法构造")
    else:
        saved = tbl["巳"].pop("己")
        try:
            n_before = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
            tbl["巳"]["己"] = {"main": "癸", "assist": "丙"}
            n_after = sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None)
        finally:
            tbl["巳"]["己"] = saved
        if n_after != n_before + 1:
            errs.append(f"变异未被识别：插入巳己后实有格 {n_before}→{n_after}，应 +1")
        if sum(1 for b in BRANCHES for s in STEMS if tiaohou_of(b, s) is not None) != n_ok:
            errs.append("变异恢复后实有格改变——测试污染了内核表")

    if errs:
        print("× 调候空格核查：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print(f"√ 调候 120 格：实有 {n_ok}／空格 {len(empty_eng)}；季段兜底 {n_season} 格（含 776 批乙类 6 格："
          "巳己·午己·未己·子戊·丑戊·子丁，均标 season）；"
          "甲类 4 格（卯甲／巳辛／午丁／亥丙）按逐月句、乙类 6 格按季段总论，"
          "均已与内核同步；补格上的评分案例 expected.tiaohou 仍空 ⇒ 该维 N/A，未回填分数")
    return 0


if __name__ == "__main__":
    sys.exit(main())
