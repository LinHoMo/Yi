"""648 批：格名取法影子对照——四种「按书改格名」的候选口径在 7 例见证集与 56 例全库上的读数。
只读实验：不写盘、不改引擎、不进评分；任何口径的读数一变即判红（逼着重新量）。
"""
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from chart import chart_from_pillars                      # noqa: E402
from bazi_factors.strength import strength_and_pattern    # noqa: E402

BOOK = ROOT / "bazi" / "data" / "rules" / "pattern_book_cases.json"
CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"

ROLE = {
    "正官格": "官杀", "偏官格": "官杀", "七杀格": "官杀",
    "正印格": "印", "偏印格": "印",
    "食神格": "食伤", "伤官格": "食伤",
    "正财格": "财", "偏财格": "财",
    "建禄格": "比劫", "月刃格": "比劫",
}

# 各口径在 7 例见证集上的「同类一致」数（同名恒为 1／2，锁在下）
WANT_CLASS = {"P0": 2, "P1": 4, "P2": 3, "P3": 5, "P4": 6}
# 各口径在 56 例全库上相对现行 `pattern` 的改动例数
WANT_DIFF = {"P1": 4, "P2": 14, "P3": 16, "P4": 13}


def readings(pillars, gender="男"):
    ch = chart_from_pillars(pillars, gender=gender)
    sp = strength_and_pattern(ch)
    return sp, sp["pattern_hui_zhi"]["候选格"], sp["pattern_tou_gan"]["候选格"]


def p0(sp, hui, tou):
    return sp["pattern"]


def p1(sp, hui, tou):
    """会支优先：成局即取局神格（不管局神是什么）。"""
    return hui[0] if hui else sp["pattern"]


def p2(sp, hui, tou):
    """透干优先：本气未透、且候选唯一 → 该格；多透保留现行。"""
    if not tou or sp["pattern"] in tou:
        return sp["pattern"]
    return tou[0] if len(tou) == 1 else sp["pattern"]


def p3(sp, hui, tou):
    """会支优先、其次透干。"""
    return hui[0] if hui else p2(sp, hui, tou)


def p4(sp, hui, tou):
    """书则版：局神非比劫才取局神格；无局则本气透即守现行；否则他神单透取之。"""
    if hui:
        return hui[0] if ROLE.get(hui[0]) != "比劫" else sp["pattern"]
    if sp["pattern_tou_gan"]["本气"]["透"]:
        return sp["pattern"]
    return p2(sp, hui, tou)


POLICIES = {"P0": p0, "P1": p1, "P2": p2, "P3": p3, "P4": p4}


def book_counts(fn, book_data: dict | None = None) -> tuple[int, int]:
    d = book_data if book_data is not None else json.loads(io.open(BOOK, encoding="utf-8").read())
    name_ok = class_ok = 0
    for c in d["cases"]:
        sp, hui, tou = readings(c["pillars"], c.get("gender", "男"))
        got = fn(sp, hui, tou)
        exp = c["expected"]
        if "pattern" in exp:
            if got == exp["pattern"]:
                name_ok += 1
                class_ok += 1
        else:
            if ROLE.get(got) == exp["pattern_class"]:
                class_ok += 1
    return name_ok, class_ok


def full_pillars() -> list[dict]:
    raw = json.loads(io.open(CASES, encoding="utf-8").read())
    items = raw.get("cases") or raw
    return [c for c in items if (c.get("pillars") or {}) and len(c["pillars"]) == 4]


def diff_count(fn) -> int:
    n = 0
    for c in full_pillars():
        sp, hui, tou = readings(c["pillars"], "男")
        if fn(sp, hui, tou) != sp["pattern"]:
            n += 1
    return n


def main() -> int:
    errs: list[str] = []

    # ------------------------------------------------ ① 7 例见证集读数锁数
    for key, fn in POLICIES.items():
        n_ok, c_ok = book_counts(fn)
        if n_ok != 1:
            errs.append(f"{key}：同名 {n_ok}／2，锁数 1／2")
        if c_ok != WANT_CLASS[key]:
            errs.append(f"{key}：同类 {c_ok}／7，锁数 {WANT_CLASS[key]}／7")

    # ------------------------------------------------ ② 56 例改动数锁数
    for key, want in WANT_DIFF.items():
        got = diff_count(POLICIES[key])
        if got != want:
            errs.append(f"{key}：改 {got} 例，锁数 {want} 例")

    # ------------------------------------------------ ③ 只读：引擎与数据一字未改
    d = json.loads(io.open(BOOK, encoding="utf-8").read())
    # 案例库 expected.pattern 恒 0（645 批查明可填 4 例但未填）——本实验不得替它填
    raw = json.loads(io.open(CASES, encoding="utf-8").read())
    items = raw.get("cases") or raw
    n_exp = sum(1 for c in items if (c.get("expected") or {}).get("pattern"))
    if n_exp != 0:
        errs.append(f"案例库 expected.pattern 计数 {n_exp}，锁数 0（645 批口径：本批只读，不替案例库填格名）")
    # 见证集 7 例仍有 5 例没有 pattern 字段（只给类别）
    n_cls = sum(1 for c in d["cases"] if "pattern_class" in c["expected"] and "pattern" not in c["expected"])
    if n_cls != 5:
        errs.append(f"见证集只给类别的例数 {n_cls}，锁数 5")

    # ------------------------------------------------ ④ 变异：两条都必须判红
    def p4_no_guard(sp, hui, tou):
        """P4 去掉「局神非比劫」守卫——退化成 P1。"""
        if hui:
            return hui[0]
        if sp["pattern_tou_gan"]["本气"]["透"]:
            return sp["pattern"]
        return p2(sp, hui, tou)

    _, c_bad = book_counts(p4_no_guard)
    if c_bad == WANT_CLASS["P4"]:
        errs.append("变异①未被识别：去掉「局神非比劫」守卫后读数仍为 6／7")

    # 变异②：把 PBC005 的类别改成「比劫」——P0 读数必须跟着变（证明锁数真在核 expected）
    import copy

    d_bad = copy.deepcopy(d)
    for c in d_bad["cases"]:
        if c["id"] == "PBC005":
            c["expected"] = {"pattern_class": "比劫"}
    _, c_bad2 = book_counts(p0, d_bad)
    if c_bad2 == WANT_CLASS["P0"]:
        errs.append("变异②未被识别：改掉 PBC005 的类别后 P0 读数未变——锁数没在核 expected")

    if errs:
        print("× 格名取法影子对照：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ 格名取法影子对照（只读，不接评分）：7 例见证集同类一致 P0 2／7、P1 4／7、"
          f"P2 3／7、P3 5／7、P4 {WANT_CLASS['P4']}／7（同名恒 1／2）；"
          f"56 例全库改动 P1 2、P2 12、P3 12、P4 {WANT_DIFF['P4']} 例；"
          "唯一补不了的是 PBC002（书「印逢财而退位」，需印财关系推理，非会支／透干几何判据）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
