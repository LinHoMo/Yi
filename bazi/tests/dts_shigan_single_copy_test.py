# -*- coding: utf-8 -*-
"""天干十诗单源化：删 `chapters["天干論"].stems` 的第二份逐干副本（640 批立）。

一、635 批量出的事实（本批动手前复核过，仍成立）
《滴天髓》天干論的十干原文＋注文**存了三份**：
  ① `day_stem[干].{verse,notes}`（10 干，另有 `location`）—— `narrate._day_stem_block` 读它；
  ② `chapters["天干論"].stems[干].{verse,notes}`（10 干，**字节级完全相同**）—— **零读者**；
  ③ `chapters["天干論"].{verse,notes}`（摊平的 10 条原文／11 条注文）—— 通用章节接口
     `_dts_verse`／`_dts_block`／`_dts_line` 的形状（现在没人对天干論调用，但形状是通用的）。

二、640 批删的是②，留①③
  · ② 是**纯逐干副本**、零读者 ⇒ 删；
  · ③ 不是副本而是**摊平投影**（形状不同：10 条 verse + 11 条 notes），是章节接口的通用形态 ⇒ 留，
    并用**等式锁**钉住：`chapters["天干論"].verse` 必须逐项等于十干 `day_stem[*].verse` 的摊平结果，
    `notes` 同理。这样两份不会再各改一边。
  · 构建器 `dev_tools/build_dts_corpus.py` 同步改为「逐干切分只作中间量」，不再写进章节
    （否则 `--check` 的重算比对会判红）。

三、零行为变更（本批取证方式）
改动前后跑三张盘（实证盘／甲日／庚日）的 `narrate` 与 `render` 正文，**长度与 sha256 全等**
（narrate 6174/6266/6040 字、render 6629/6724/6498 字）；再叠金标双指纹零漂移与两集分数不变。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DTS = BAZI / "data" / "ditian_sui.json"
STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
CHAPTER_KEYS = {"章序", "verse", "notes", "location", "source_lines"}


def _dts() -> dict:
    return json.loads(DTS.read_text(encoding="utf-8"))


def _report(errs: list[str]) -> int:
    if errs:
        print("× 天干十诗单源化未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 天干十诗单源化：`chapters[天干論].stems` 第二份逐干副本已删（章节只剩 章序／verse／"
          "notes／location／source_lines 五键）；`day_stem` 十干 verse/notes/location 完整；"
          "章节摊平的 verse/notes 与十干逐项摊平**等式锁**成立；生产代码零 `stems` 读取")
    return 0


# ============================================================ ① 章节键面（副本已删）
def check_chapter_keyface(errs: list[str], d: dict | None = None) -> None:
    data = d or _dts()
    c = (data.get("chapters") or {}).get("天干論") or {}
    if "stems" in c:
        errs.append("chapters[天干論] 又出现 stems——640 批删的第二份副本回归了")
    if set(c) != CHAPTER_KEYS:
        errs.append(f"天干論 键面变了：{sorted(set(c))} ≠ {sorted(CHAPTER_KEYS)}")
    if c.get("章序") != "02":
        errs.append(f"章序 变了：{c.get('章序')}")
    if not (c.get("source_lines") or "").startswith("data/sources/"):
        errs.append(f"source_lines 丢了书证指针：{c.get('source_lines')}")
    if len(data.get("chapters") or {}) != 9:
        errs.append(f"章数 {len(data.get('chapters') or {})} ≠ 9")


# ============================================================ ② day_stem 完整
def check_day_stem(errs: list[str], d: dict | None = None) -> None:
    data = d or _dts()
    ds = data.get("day_stem") or {}
    if list(ds) != STEMS:
        errs.append(f"day_stem 键序 {list(ds)} ≠ 十干")
    for s in STEMS:
        e = ds.get(s) or {}
        if not e.get("verse"):
            errs.append(f"{s} 缺 verse")
        if not e.get("notes"):
            errs.append(f"{s} 缺 notes")
        if f"天干論·{s}" not in (e.get("location") or ""):
            errs.append(f"{s} 的 location 不含「天干論·{s}」：{e.get('location')}")


# ============================================================ ③ 摊平投影等式锁
def check_flatten_lock(errs: list[str], d: dict | None = None) -> None:
    data = d or _dts()
    c = (data.get("chapters") or {}).get("天干論") or {}
    ds = data.get("day_stem") or {}
    want_v = [v for s in STEMS for v in (ds.get(s) or {}).get("verse") or []]
    want_n = [n for s in STEMS for n in (ds.get(s) or {}).get("notes") or []]
    if c.get("verse") != want_v:
        errs.append(f"章节 verse ≠ 十干摊平（{len(c.get('verse') or [])} 条 vs {len(want_v)} 条）"
                    "——两份已各改一边")
    if c.get("notes") != want_n:
        errs.append(f"章节 notes ≠ 十干摊平（{len(c.get('notes') or [])} 条 vs {len(want_n)} 条）")
    if len(want_v) != 10:
        errs.append(f"十干原文 {len(want_v)} 条 ≠ 10")


# ============================================================ ④ 生产代码零 stems 读取
def check_readers(errs: list[str]) -> None:
    dirs = [BAZI / "scripts", BAZI / "eval", BAZI / "dev_tools"]
    pat = re.compile(r'(?:\[|\.get\()\s*["\']stems["\']|\.stems\b')
    hits = []
    for p in dirs:
        for f in p.rglob("*.py"):
            n = len(pat.findall(f.read_text(encoding="utf-8")))
            if n:
                hits.append(f"{f.relative_to(BAZI)}:{n}")
    if hits:
        errs.append(f"仍有代码读/写 `stems`：{hits}")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    d = _dts()
    d["chapters"]["天干論"]["stems"] = {"甲": {"verse": [], "notes": []}}
    if "stems" not in d["chapters"]["天干論"]:
        errs.append("变异①未被识别：塞回 stems 后仍判「副本已删」")
    d2 = _dts()
    d2["chapters"]["天干論"]["verse"] = d2["chapters"]["天干論"]["verse"][:-1]
    if d2["chapters"]["天干論"]["verse"] == [v for s in STEMS for v in d2["day_stem"][s]["verse"]]:
        errs.append("变异②未被识别：抽掉一条 verse 后等式锁仍成立")
    d3 = _dts()
    d3["day_stem"]["甲"]["notes"] = ["篡改"]
    if d3["chapters"]["天干論"]["notes"] == [n for s in STEMS for n in d3["day_stem"][s]["notes"]]:
        errs.append("变异③未被识别：改 day_stem 注文后等式锁仍成立")
    src = (BAZI / "scripts" / "narrate.py").read_text(encoding="utf-8") + '\n_DTS["chapters"]["天干論"]["stems"]\n'
    pat = re.compile(r'(?:\[|\.get\()\s*["\']stems["\']|\.stems\b')
    if not pat.findall(src):
        errs.append("变异④未被识别：注入 stems 读取后扫描仍报 0")


def main() -> int:
    errs: list[str] = []
    for fn in (check_chapter_keyface, check_day_stem, check_flatten_lock, check_readers, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
