# -*- coding: utf-8 -*-
"""格名判据见证集（646 批立）：5 例书上**明说了该造之格**的带盘实例，只作见证、不进评分。

一、为什么建这个集子
  645 批查明：现案例库 56 例有全四柱的案例里，书明说该造八格名的只有 4 例——撑不起验证。
  本批另建**判据见证集**（不是案例库、不进 `data/cases/`、评测层不读），
  只收「书上明说该造之格」且带盘可排的实例，每题都锁 `source_line` + 逐字 `source_quote`。

二、口径
  · 书上给**确切格名**（如「格成正财」「格成伤官」）→ `expected.pattern`；
  · 书上只给**类别**（如「伤化为财」「仍为印」）→ `expected.pattern_class`（不辨正偏）；
  · 任何一条都不得由引擎输出回填——测试逐条核「书句里有没有这个说法」。

三、读数（646 批实测）
  · 书上给确切格名的 2 例：引擎同格 **1／2**（PBC001 正财格＝；PBC002 伤官格 vs 引擎正官格）；
  · 书上只给类别的 3 例：引擎同类 **1／3**（PBC005 印＝；PBC003／PBC004 书说财、引擎伤官）；
  · 合计：**同名 1／2、同类 2／5**。

四、本批不改评分
  该文件不进 `data/cases/`、`eval/evaluate.py` 不读它，故 tune／holdout 分数与样本量不变。
  若要真计分，须同批声明「新增样本、新旧读数不可比」并改基线——**不在本批**。
"""
from __future__ import annotations

import io
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

WITNESS = BAZI / "data" / "rules" / "pattern_book_cases.json"
DZ = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"

ROLE_OF = {"正官格": "官杀", "偏官格": "官杀", "正印格": "印", "偏印格": "印",
           "食神格": "食伤", "伤官格": "食伤", "正财格": "财", "偏财格": "财",
           "建禄格": "比劫", "月刃格": "比劫"}

# 逐例：书句里必须出现的说法（证明 expected 是书给的，不是引擎给的）
BOOK_WORD = {
    "PBC001": ("pattern", "正财格", "格成正财"),
    "PBC002": ("pattern", "伤官格", "格成伤官"),
    "PBC003": ("pattern_class", "财", "伤化为财"),
    "PBC004": ("pattern_class", "财", "则化为财"),
    "PBC005": ("pattern_class", "印", "仍为印而格不破"),
    "PBC006": ("pattern_class", "食伤", "则劫化为食伤"),
    "PBC007": ("pattern_class", "官杀", "则化为煞"),
}
WANT = {"同名适用": 2, "同名一致": 1, "同类适用": 7, "同类一致": 2}


def _load() -> dict:
    return json.loads(WITNESS.read_text(encoding="utf-8"))


def _engine(pillars: dict, gender: str) -> str:
    from chart import chart_from_pillars
    from bazi_factors.strength import strength_and_pattern
    return strength_and_pattern(chart_from_pillars(dict(pillars), gender=gender))["pattern"]


def _report(errs: list[str]) -> int:
    if errs:
        print("× 格名判据见证集未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 格名判据见证集：7 例（子平真诠 源L152／154／156／157）逐条 `source_quote` 在底本邻域逐字命中、"
          "expected 的每一条都能在书句里找到出处；引擎读数：同名 1／2（PBC001 正财格＝、PBC002 伤官 vs 正官）、"
          "同类 2／7（PBC005 印＝、PBC001 财＝；其余五例都不给："
          "PBC002 书食伤／引擎官杀，PBC003／PBC004／PBC006／PBC007 书说的类别引擎同样不给）；"
          "本集不进案例库、评测层不读，分数未动")
    return 0


# ============================================================ ① 文件形态与来源
def check_shape(errs: list[str]) -> None:
    d = _load()
    if d.get("schema") != "yi-bazi-pattern-book-cases/1":
        errs.append(f"schema 为 {d.get('schema')}，须为 yi-bazi-pattern-book-cases/1")
    cases = d.get("cases") or []
    if len(cases) != 7:
        errs.append(f"例数 {len(cases)} ≠ 7")
    if sorted(c["id"] for c in cases) != [f"PBC00{i}" for i in range(1, 8)]:
        errs.append("id 须为 PBC001…PBC007")
    meta = d.get("_meta") or {}
    if "不参与评分" not in (meta.get("用途") or ""):
        errs.append("_meta.用途 须写明「不参与评分」")
    if "子平真诠" not in (meta.get("所本") or ""):
        errs.append("_meta.所本 须写《子平真诠评注》")


# ============================================================ ② 逐条逐字 + expected 有出处
def check_quotes(errs: list[str]) -> None:
    dz = DZ.read_text(encoding="utf-8").splitlines()
    for c in _load()["cases"]:
        n = c.get("source_line") or 0
        if not (1 <= n <= len(dz)):
            errs.append(f"{c['id']}：source_line {n} 超出底本行数")
            continue
        window = "".join(dz[max(0, n - 2):n + 3])
        if c["source_quote"] not in window:
            errs.append(f"{c['id']}：source_quote 不在 L{n} 邻域（底本可能换了）")
        key, want_val, word = BOOK_WORD[c["id"]]
        got = (c.get("expected") or {}).get(key)
        if got != want_val:
            errs.append(f"{c['id']}：expected.{key} 为 {got}，登记 {want_val}")
        if word not in c["source_quote"]:
            errs.append(f"{c['id']}：书句里没有「{word}」——expected 的出处不成立")
        # 只给类别的例不得偷偷填确切格名（等于替书多说了正偏）
        if key == "pattern_class" and (c.get("expected") or {}).get("pattern"):
            errs.append(f"{c['id']}：书只说类别，却填了确切格名——超出书意")


# ============================================================ ③ 引擎读数锁数
def check_readout(errs: list[str]) -> None:
    got = Counter()
    for c in _load()["cases"]:
        eng = _engine(c["pillars"], c.get("gender") or "男")
        exp = c.get("expected") or {}
        if exp.get("pattern"):
            got["同名适用"] += 1
            if exp["pattern"] == eng:
                got["同名一致"] += 1
        got["同类适用"] += 1
        if exp.get("pattern_class") == ROLE_OF.get(eng, "?"):
            got["同类一致"] += 1
    if dict(got) != WANT:
        errs.append(f"引擎读数 {dict(got)} ≠ 登记 {WANT}")


# ============================================================ ④ 不进案例库、不进评分
def check_not_wired(errs: list[str]) -> None:
    if (BAZI / "data" / "cases" / "pattern_book_cases.json").exists():
        errs.append("见证集被放进了 data/cases/——那是案例库，会改样本量")
    for f in ("eval/evaluate.py", "scripts/narrate.py", "scripts/render.py",
              "scripts/analyze.py"):
        if "pattern_book_cases" in (BAZI / f).read_text(encoding="utf-8"):
            errs.append(f"{f} 读了 pattern_book_cases——见证集不该进评分/报告")
    store = json.loads((BAZI / "data" / "cases" / "bazi_classical_cases.json")
                       .read_text(encoding="utf-8"))
    for c in store.get("cases") or []:
        if c.get("id", "").startswith("PBC"):
            errs.append(f"见证集 {c['id']} 被塞进案例库——样本量会变")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    d = _load()
    saved = json.dumps(d, ensure_ascii=False)
    try:
        d["cases"][0]["expected"]["pattern"] = "伤官格"      # 把正财格改成伤官格
        e: list[str] = []
        check_quotes_variant(e, d)
        if not e:
            errs.append("变异①未被识别：把 PBC001 的期望格改成伤官格后仍通过")
    except Exception:  # pragma: no cover
        errs.append("变异①执行异常")
    # ② 书句里的说法被抹掉，出处核对必须判红
    d2 = json.loads(saved)
    try:
        d2["cases"][1]["source_quote"] = "乙生申月，透壬化印"
        e2: list[str] = []
        check_quotes_variant(e2, d2)
        if not e2:
            errs.append("变异②未被识别：抹掉「格成伤官」后出处核对仍通过")
    except Exception:  # pragma: no cover
        errs.append("变异②执行异常")


def check_quotes_variant(errs: list[str], d: dict) -> None:
    """check_quotes 的可传参版本（变异用，只改内存对象）。"""
    dz = DZ.read_text(encoding="utf-8").splitlines()
    for c in d["cases"]:
        n = c.get("source_line") or 0
        window = "".join(dz[max(0, n - 2):n + 3])
        if c["source_quote"] not in window:
            errs.append(f"{c['id']}：source_quote 不在 L{n} 邻域")
        key, want_val, word = BOOK_WORD[c["id"]]
        if (c.get("expected") or {}).get(key) != want_val:
            errs.append(f"{c['id']}：expected.{key} 不符登记")
        if word not in c["source_quote"]:
            errs.append(f"{c['id']}：书句里没有「{word}」")


def main() -> int:
    errs: list[str] = []
    for fn in (check_shape, check_quotes, check_readout, check_not_wired, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
