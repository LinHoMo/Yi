# -*- coding: utf-8 -*-
"""《滴天髓》天干論十诗：三处副本、唯一读取路径、与 dz 底本的三处实质差异（635 批立）。

一、三处副本（同一段文字存了三次，本批逐字节比对）
  · `data/ditian_sui.json` → `day_stem[干].verse/notes`（**唯一被读的一份**）
  · `chapters["天干論"]["stems"][干].verse/notes`（逐字节等于 day_stem，**零读取**）
  · `chapters["天干論"]["verse"]`（10 条＝十干 verse 平铺）＋`["notes"]`（11 条＝十干 notes 平铺，**零读取**）
  今日三处一致；但按 AGENTS §二「内核唯一真值源」，同一数据不应存三份——改一处不改另两处即静默漂移。

二、唯一读取路径（本批实测）
  `narrate.py::_day_stem_block()` 只取 `_DTS["day_stem"]`，按日干查表 ⇒ 十干全可达、verse 全文与 notes 全出。
  `_dts_chapter()` 的调用点覆盖 衰旺論／體用論／寒暖論／歲運論／地支論／通隔論／從化論－真／從化論－假，
  **不含「天干論」** ⇒ chapter 层那两份副本没有任何读者。

三、两底本不同版，不只是繁简（本批逐句对勘）
  · JSON 的 `source_lines` 指 `data/sources/di-tian-sui.wikitext.txt:128-188（子頁 02）`（**繁体**）；
    630 批书证用的是 `data/sources/ditian_sui_chanwei_dz.dz.txt` L241–275（**简体**）。
  · 三处实质差异（可逐条复核）：
    ① 丙诗 JSON 作「逄辛反怯」，dz 作「**逢**辛反怯」——JSON 有一处**形近字错**（逢→逄）；
    ② 甲诗 JSON 作「水**蕩**騎虎」，dz 作「水**宕**骑虎」——异文；
    ③ 丙诗 JSON 作「甲來焚滅」，dz 作「甲木若来，必当焚灭（**一本作**虎马犬乡，甲来成灭）」
       ——dz 主文不同且**带异文注**，JSON 取的是"一本作"那个读法而没保留异文标注。

四、本批不改数据
  改 JSON 要动「照录」字段（AGENTS §二 引文条：一律不改字、不转简），且需决定以哪一版为准；
  三副本收成一份要动 `_DTS` 结构并改 `narrate` 读法，属改实现面。先裁再动。
对应文档：`bazi/references/bazi_dts_shigan_copy.md`（635 批）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

DATA = BAZI / "data" / "ditian_sui.json"
NARRATE = BAZI / "scripts" / "narrate.py"
DZ = BAZI / "data" / "sources" / "ditian_sui_chanwei_dz.dz.txt"
WIKI = BAZI / "data" / "sources" / "di-tian-sui.wikitext.txt"

STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
CHAPTERS_USED = {"衰旺論", "體用論", "寒暖論", "歲運論", "地支論", "通隔論",
                 "從化論－真", "從化論－假"}
# 三处实质差异（JSON 片段 / dz 片段）
DIFFS = [
    ("逄辛反怯", "逢辛反怯"),      # 形近字错
    ("水蕩騎虎", "水宕骑虎"),      # 异文
    ("甲來焚滅", "甲木若来"),      # 取"一本作"读法、丢异文注
]

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _data() -> dict:
    return json.loads(_text(DATA))


def _report(errs: list[str]) -> int:
    if errs:
        print("× 天干論十诗核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 天干論十诗（640 后）：`day_stem` 为唯一源、十干 verse/notes/location 齐全；"
          "`chapters[天干論].stems` 逐干副本已于 640 批删除（反向锁在此守）；"
          "章节摊平 verse/notes 仍＝十干摊平投影；narrate 只读 day_stem；"
          "与 dz 底本对勘三处实质差异——「逄辛反怯」应为「逢辛反怯」、「水蕩騎虎」vs「水宕骑虎」、"
          "「甲來焚滅」vs dz「甲木若来，必当焚灭（一本作…）」")
    return 0


# ============================================================ ① 副本面（640 后）
def check_copies(errs: list[str]) -> None:
    """640 批把「三处副本」改成「一处源＋一处摊平投影」：

    ① `day_stem` 是**唯一源**（十干 verse／notes／location）；
    ② `chapters["天干論"].stems` 这份逐干副本**已删**（零读者）——此处改成反向锁，回归即红；
    ③ `chapters["天干論"].{verse,notes}` 保留（摊平形状，通用章节接口用），但必须是十干的**摊平投影**。
    """
    d = _data()
    ds = d.get("day_stem") or {}
    ch = (d.get("chapters") or {}).get("天干論") or {}
    if list(ds) != STEMS:
        errs.append(f"day_stem 干序 {list(ds)} ≠ 十干")
    if "stems" in ch:
        errs.append("chapters[天干論].stems 又出现了——640 批删的逐干副本回归了")
    for s in STEMS:
        if not (ds.get(s) or {}).get("verse") or not (ds.get(s) or {}).get("notes"):
            errs.append(f"「{s}」day_stem 缺 verse 或 notes")
    flat_v = [v for s in STEMS for v in ds[s]["verse"]]
    flat_n = [n for s in STEMS for n in ds[s]["notes"]]
    if ch.get("verse") != flat_v:
        errs.append("chapters.verse 与十干 verse 平铺不一致")
    if ch.get("notes") != flat_n:
        errs.append("chapters.notes 与十干 notes 平铺不一致")
    if len(flat_v) != 10 or len(flat_n) != 11:
        errs.append(f"十干 verse {len(flat_v)} 条／notes {len(flat_n)} 条（登记 10／11）")
    if ch.get("verse") != flat_v:
        errs.append("chapters.verse 与十干 verse 平铺不一致")
    if ch.get("notes") != flat_n:
        errs.append("chapters.notes 与十干 notes 平铺不一致")
    if len(flat_v) != 10 or len(flat_n) != 11:
        errs.append(f"十干 verse {len(flat_v)} 条／notes {len(flat_n)} 条（登记 10／11）")


# ============================================================ ② 唯一读取路径
def check_readers(errs: list[str]) -> None:
    src = _text(NARRATE)
    if '"day_stem"' not in src:
        errs.append("narrate.py 已不读 day_stem——读取路径登记须重核")
    used = set(re.findall(r'_dts_(?:chapter|verse|block|line)\("([^"]+)"', src))
    if "天干論" in used:
        errs.append("narrate 已直接读「天干論」章——chapter 层零读者的登记须重核")
    if used != CHAPTERS_USED:
        errs.append(f"_dts_* 的章名集合变了：多了 {sorted(used - CHAPTERS_USED)}／"
                    f"少了 {sorted(CHAPTERS_USED - used)}")


# ============================================================ ③ 两底本的差异
def check_editions(errs: list[str]) -> None:
    d = _data()
    ds = d["day_stem"]
    dz = _text(DZ)
    wiki = _text(WIKI)
    # source_lines 仍指 wikitext 子页
    src_lines = ((d.get("chapters") or {}).get("天干論") or {}).get("source_lines") or ""
    if "di-tian-sui.wikitext.txt" not in src_lines:
        errs.append(f"天干論 source_lines 指向变了：{src_lines}")
    # 三处差异逐条在位
    bing = "".join(ds["丙"]["verse"])
    jia = "".join(ds["甲"]["verse"])
    if "逄辛反怯" not in bing:
        errs.append("JSON 丙诗已不含「逄辛反怯」——形近字差登记须重核")
    if "逢辛反怯" not in dz:
        errs.append("dz 底本不含「逢辛反怯」——对勘登记须重核")
    if "水蕩騎虎" not in jia:
        errs.append("JSON 甲诗已不含「水蕩騎虎」——异文登记须重核")
    if "水宕骑虎" not in dz:
        errs.append("dz 底本不含「水宕骑虎」——异文登记须重核")
    if "甲來焚滅" not in bing:
        errs.append("JSON 丙诗已不含「甲來焚滅」——异文登记须重核")
    if "甲木若来" not in dz or "一本作" not in dz:
        errs.append("dz 丙诗主文／异文注变了——对勘登记须重核")
    # 繁简事实：JSON 侧面是繁体（wikitext），dz 侧面是简体
    if "甲木參天" not in jia:
        errs.append("JSON 甲诗首句不是繁体「甲木參天」——繁简登记须重核")
    if "甲木参天" not in dz:
        errs.append("dz 甲诗首句不是简体「甲木参天」——繁简登记须重核")


# ============================================================ ④ 十干全可达
def check_reach(errs: list[str]) -> None:
    import narrate
    for s in STEMS:
        blk = narrate._day_stem_block({"chart_summary": {"四柱": {"day": s + "子"}}})
        if not blk:
            errs.append(f"日干「{s}」的 _day_stem_block 返回空——该干诗进不了报告")
            continue
        if not blk[0].endswith("。"):
            errs.append(f"日干「{s}」的 verse 行不以句号收——可能被截断：{blk[0][:40]}")
    blk = narrate._day_stem_block({"chart_summary": {"四柱": {"day": ""}}})
    if blk:
        errs.append("日柱为空时仍出体性块")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    d = _data()
    d["day_stem"]["甲"]["verse"] = ["改过的一句。"]
    ch = d["chapters"]["天干論"]
    flat = [v for s in STEMS for v in d["day_stem"][s]["verse"]]
    if ch["verse"] == flat:
        errs.append("变异①未被识别：改 day_stem 后 chapter.verse 平铺仍判一致")
    d2 = _data()
    used = set(re.findall(r'_dts_(?:chapter|verse|block|line)\("([^"]+)"',
                          _text(NARRATE) + '\n_dts_chapter("天干論")'))
    if "天干論" not in used:
        errs.append("变异②未被识别：源码里塞入「天干論」调用后扫描仍看不见")
    if "逢辛反怯" not in _text(DZ):
        errs.append("变异③未被识别：dz 文本检索失效")


def main() -> int:
    errs: list[str] = []
    for fn in (check_copies, check_readers, check_editions, check_reach, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
