# -*- coding: utf-8 -*-
"""656 批：第三族指针——`location` 只写「第NN章 论X」的章节名锚（《子平真诠评注》43 例）。

这一族没有行号，判据只能是「标题真的在这本书里，且章号对得上」。但**底本自带的编号本身就有一处跳号**：
「论伤官」在底本里标成「四十二．」，而它在全书里排**第 41 章**（四十一 这个号在底本缺席，四十二 被用了两次）。
若拿底本自带数字当判据，案例写的「第41章 论伤官」会被**误判红**——而它是对的（通行章序 48 章，论伤官=41）。

因此本测的判据是**标题出现序位**，不是底本自带编号；并把底本的两处瑕疵钉成断言：
  ① 全书 48 章，第 33 章「论财」在底本里用空格分隔（`三十三 论财`），是**唯一**一例不用「．」；
  ② 序位 41 的「论伤官」在底本里自带「四十二」——跳号处**唯一**。

三层：
  ① 覆盖：43 例、章号形态全部可解析；
  ② 命中：标题在该书 48 章序位表里存在，且 `NN == 序位`（0 例外）；
  ③ 反向：拿一例章号 +1，必须判红；同时「底本自带编号与序位不符」的集合必须恰为 {论伤官}。
"""
import glob
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "bazi" / "data" / "sources"
CASES = ROOT / "bazi" / "data" / "cases"
BOOK = "子平真诠评注"
DZ = "ziping_zhenquan_pingzhu_dz.dz.txt"
WANT_N = 43
WANT_CHAPTERS = 48
CN = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def cn2int(s: str) -> int:
    if s.startswith("十"):
        return 10 + CN[s[1]] if len(s) > 1 else 10
    if s.endswith("十"):
        return CN[s[0]] * 10
    if "十" in s:
        a, b = s.split("十")
        return CN[a] * 10 + CN[b]
    return CN[s]


def chapter_seq(lines: list[str]) -> list[tuple[int, str, int, str]]:
    """返回 [(自带编号, 标题, 行号, 分隔符)]，遇到首个重复标题即停（底本在第 62 行另起一份目录）。"""
    out = []
    seen = set()
    for i, l in enumerate(lines):
        s = l.strip()
        m = re.match(r"^([一二三四五六七八九十]{1,3})[．.、]\s*(.+)$", s)
        sep = "点号"
        if not m:
            m = re.match(r"^([一二三四五六七八九十]{1,3})\s{1,}(.+)$", s)
            sep = "空格"
        if not m:
            continue
        title = m.group(2).strip()
        if title in seen:
            break
        seen.add(title)
        out.append((cn2int(m.group(1)), title, i + 1, sep))
    return out


def main() -> int:
    errs = []
    p = SRC / DZ
    if not p.is_file():
        print(f"× 底本不在盘：{DZ}")
        return 1
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    seq = chapter_seq(lines)
    if len(seq) != WANT_CHAPTERS:
        errs.append(f"章序识别数 {len(seq)} ≠ {WANT_CHAPTERS}")
    order = {t: (idx, num) for idx, (num, t, _, _) in enumerate(seq, 1)}
    weird_sep = [t for _, t, _, sep in seq if sep != "点号"]
    if weird_sep != ["论财"]:
        errs.append(f"用空格分隔的章标题应恰为 ['论财']，实测 {weird_sep}")
    num_mismatch = sorted(t for t, (idx, num) in order.items() if num != idx)
    if num_mismatch != ["论伤官"]:
        errs.append(f"「底本自带编号≠序位」的章应恰为 ['论伤官']，实测 {num_mismatch}")

    labels, bad = Counter(), []
    for f in sorted(glob.glob(str(CASES / "*.json"))):
        raw = json.loads(Path(f).read_text(encoding="utf-8"))
        for c in (raw.get("cases") if isinstance(raw, dict) else raw) or []:
            if not isinstance(c, dict) or c.get("book") != BOOK:
                continue
            loc = (c.get("location") or "").split("（")[0].strip()
            m = re.match(r"第\s*(\d+)\s*章\s*(.*)", loc)
            if not m:
                bad.append((c.get("id"), loc, "形态不可解析"))
                continue
            labels[loc] += 1
            claim, title = int(m.group(1)), m.group(2).strip()
            hit = order.get(title)
            if hit is None:
                bad.append((c.get("id"), loc, "标题不在 48 章序"))
            elif hit[0] != claim:
                bad.append((c.get("id"), loc, f"章号 {claim} ≠ 序位 {hit[0]}"))

    total = sum(labels.values())
    if total != WANT_N:
        errs.append(f"章节名锚案例数 {total} ≠ {WANT_N}")
    if bad:
        errs.append(f"锚落不住：{len(bad)} 例 {bad[:5]}")

    # 反向：首例章号 +1 后，同一判据必须判红（即序位≠章号）
    probe = sorted(labels)[0]
    pm = re.match(r"第\s*(\d+)\s*章\s*(.*)", probe)
    bumped_claim, bumped_title = int(pm.group(1)) + 1, pm.group(2).strip()
    hit = order.get(bumped_title)
    still_ok = hit is None or hit[0] == bumped_claim
    if still_ok:
        errs.append(f"变异不成立：{probe} 章号改成 {bumped_claim} 后判据仍通过")

    if errs:
        print("× 案例库章节名锚：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print(f"√ 案例库章节名锚：{total} 例「第NN章 论X」全部落在《{BOOK}》48 章序的对应位次；"
          f"底本两处自带瑕疵已钉成断言（「论财」用空格分隔、「论伤官」自带编号跳号），故判据只用序位")
    return 0


if __name__ == "__main__":
    sys.exit(main())
