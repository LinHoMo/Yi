# -*- coding: utf-8 -*-
"""案例库 `location` 的行号锚——657 批更正后的判据。

**657 批的更正（重要）**：654 批立这条门时，判据是「引文必须落在 `location` 行 ±2 行内」，
据此把 19 例（CE001–CE009、HU001–HU010）的行号从案例块起点挪到了断语行。657 批查明那个前提是错的：
53 例带 `provenance.line` 的案例里 **34 例 `location` 与 `provenance.line` 逐字相同**，
CE/HU 的 `provenance.note` 也写「四柱起于源L5268 的丁卯」——即 `location` 的原义是**案例块起点（四柱行）**；
断语在四柱之后，中间隔着一串大运（9–10 行）。654 的 ±2 窗口撑不住这种「块起点→断语」的正常间距，
把**对的锚判成了错的**，于是改了 19 个本来正确的号。657 已把那 19 个号恢复（净改动归零）。

现行判据（本文件）：
  ① 覆盖：57 例带「底本名 + 源L」，底本分布锁死；
  ② 单一真源：带 `provenance.line` 的 53 例，`location` 行号必须与之**完全相同**（同一事实不许两份不一致的副本）；
  ③ 可达性：引文必须出现在 `location` 行**之后** 0–12 行内（不早于该行）；
  ④ 反向：把某例 `location` 推后 13 行，③ 必须判红。
"""
import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "data" / "sources"
CASES = ROOT / "bazi" / "data" / "cases"

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

LOC = re.compile(r"([A-Za-z0-9_\-\.]+\.dz\.txt)\s*源L(\d+)")
WANT_ANCHORED = 57
WANT_BY_BOOK = {"ditian_sui_chanwei_dz.dz.txt": 19, "qianli_minggao_dz.dz.txt": 26,
                "shenfeng_tongkao_dz.dz.txt": 9, "yuanhai_ziping_dz.dz.txt": 3}
WANT_PROV = 53
MAX_GAP = 12
_cache: dict[str, list[str] | None] = {}


def lines_of(name: str) -> list[str] | None:
    if name not in _cache:
        p = SRC / name
        _cache[name] = p.read_text(encoding="utf-8", errors="replace").splitlines() if p.is_file() else None
    return _cache[name]


def load_anchored() -> list[dict]:
    out = []
    for f in sorted(glob.glob(str(CASES / "*.json"))):
        raw = json.loads(Path(f).read_text(encoding="utf-8"))
        items = raw.get("cases") if isinstance(raw, dict) else raw
        for c in items or []:
            if not isinstance(c, dict):
                continue
            m = LOC.search(c.get("location") or "")
            if not m:
                continue
            prov = c.get("provenance") if isinstance(c.get("provenance"), dict) else {}
            out.append({"file": Path(f).name, "id": c.get("id"), "src": m.group(1),
                        "ln": int(m.group(2)), "prov_line": prov.get("line"),
                        "quote": (c.get("source_quote") or "").strip()})
    return out


def quote_gap(src: str, ln: int, quote: str) -> int | None:
    """引文所在行距 location 行的行数（负值＝在 location 之前），找不到返回 None。"""
    ls = lines_of(src)
    if ls is None or not quote:
        return None
    lo = max(0, ln - 3)
    for i in range(lo, min(len(ls), ln + MAX_GAP + 3)):
        if quote in ls[i]:
            return (i + 1) - ln
    return None


def main() -> int:
    errs = []
    anchored = load_anchored()
    if len(anchored) != WANT_ANCHORED:
        errs.append(f"带行号锚的案例数 {len(anchored)} ≠ {WANT_ANCHORED}")
    by_book: dict[str, int] = {}
    for r in anchored:
        by_book[r["src"]] = by_book.get(r["src"], 0) + 1
    if by_book != WANT_BY_BOOK:
        errs.append(f"底本分布变了：{by_book} ≠ {WANT_BY_BOOK}")
    for name in WANT_BY_BOOK:
        if lines_of(name) is None:
            errs.append(f"底本不在盘上：{name}")

    with_prov = [r for r in anchored if r["prov_line"]]
    if len(with_prov) != WANT_PROV:
        errs.append(f"带 provenance.line 的案例数 {len(with_prov)} ≠ {WANT_PROV}")

    drift = [(r["id"], r["ln"], r["prov_line"]) for r in with_prov if int(r["ln"]) != int(r["prov_line"])]
    if drift:
        errs.append(f"location 与 provenance.line 不一致：{len(drift)} 例 {drift[:6]}")

    unreach = []
    for r in anchored:
        g = quote_gap(r["src"], r["ln"], r["quote"])
        if g is None or g < 0 or g > MAX_GAP:
            unreach.append((r["id"], r["ln"], g))
    if unreach:
        errs.append(f"引文不在 location 行之后 0–{MAX_GAP} 行内：{len(unreach)} 例 {unreach[:6]}")

    # 反向：CE001 行号推后 13 行，必须够不到引文
    probe = next(r for r in anchored if r["id"] == "CE001")
    g = quote_gap(probe["src"], probe["ln"] + 13, probe["quote"])
    if g is not None and 0 <= g <= MAX_GAP:
        errs.append(f"变异不成立：CE001 行号 +13 后仍落在 0–{MAX_GAP} 行窗口内（gap={g}）")

    if errs:
        print("× 案例库行号锚：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print(f"√ 案例库行号锚：{len(anchored)} 例带「底本名 + 源L」；其中 {len(with_prov)} 例与 provenance.line 逐字一致"
          f"（同一事实单一真源）；逐例引文落在该行之后 0–{MAX_GAP} 行内（块起点后隔大运，最大间距 10 行）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
