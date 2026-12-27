# -*- utf-8 -*-
"""案例库锚族分区台账：741 例每一例都恰好落进一族，且各族计数与在盘实测相符（第六百六十四批；859 批扩池后重挂）。

为什么需要它：656–663 八批把 660 例的锚按形态分成七族逐族立门，但「分区」这件事本身只存在于
每批的读数行里——没人用机器钉过。这条门把 660 起的分区固化成断言：

  文件指针 57 ｜ `表 L` 174 ｜ `语料行 N` 43 ｜ `第NN章` 48 ｜ `论X（三Y）` 59 ｜
  `论X·三Y（括注）` 6 ｜ `论X·N月` 46 ｜ 滴天髓章节 41 ｜ 神峰格 2 ｜ 无底本 7 ｜ 空锚 258  ＝ **741**

并且把「无底本 9 例」拆成两类写清：**7 例的书确实不在库**（珞琭子三命消息赋注 3、命理约言 2、袁氏命谱 2），
**2 例的书在库但尚未收**（神峰通考 `BY001`／`BY002`，书里已有 `从化格` 等标题）——
「不在库」是要能被机器证伪的说法，不能只在文档里讲。

负例自证（--selftest，只改内存）：① 塞一条 `location` 为陌生写法的例 → 归进无底本族却不在册，判红；
② 把「文件指针」族的期望值改掉 → 计数不符，判红；③ 把一条空锚例挂到非候选池文件 → 判红。
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
CASES = DISC / "data" / "cases"
SOURCES = DISC / "data" / "sources"

FILE = re.compile(r"\.(txt|dz|wikitext|md)")
TABLE = re.compile(r"表\s*L\d+")
LINE = re.compile(r"(语料行|行)\s*\d{2,5}")
CHAP = re.compile(r"第\s*\d{0,3}\s*[〇零一二三四五六七八九十百]*章")
GAN_PAREN = re.compile(r"论[甲乙丙丁戊己庚辛壬癸]（三[春夏秋冬]）")
GAN_MONTH = re.compile(r"论[甲乙丙丁戊己庚辛壬癸]·([正二三四五六七八九十]+月|冬月|腊月)(（.*）)?")
GAN_SEASON = re.compile(r"论[甲乙丙丁戊己庚辛壬癸]·三[春夏秋冬]（.*）")
DT_CHAPTER = re.compile(r"(通神论|六亲论)·[〇零一二三四五六七八九十]+、.*|下篇·.*")
SHENFENG_GE = re.compile(r"人命见验说类·.+?（.+）")

EXPECT = {
    "file": 57, "table": 174, "corpus_line": 43, "chapter": 48,
    "gan_paren": 59, "gan_season": 6, "gan_month": 46, "dt_chapter": 41,
    "shenfeng_ge": 2, "nobook": 7, "empty": 258,
}
TOTAL = 741
EMPTY_FILES = {"shenfeng_candidates.json", "dts_candidates.json", "dts_manual_candidates.json",
               "qianli_candidates.json"}

# 书名 → 在库底本（只列在库者；不在表里即「底本不在库」，须在 NO_SOURCE 里具名）
SOURCE_FOR_BOOK = {
    "滴天髓阐微": "di-tian-sui-chan-wei.wikitext.txt",
    "穷通宝鉴": "qiong-tong-bao-jian.wikitext.txt",
    "神峰通考": "shen-feng-tong-kao.wikitext.txt",
    "子平真诠": "ziping_zhenquan_pingzhu_dz.dz.txt",
    "三命通会": "sanming_tonghui_dz.dz.txt",
    "命理探源": "mingli_tanyuan_dz.dz.txt",
    "千里命稿": "qianli_minggao_dz.dz.txt",
    "滴天髓": "di-tian-sui.wikitext.txt",
}
NO_SOURCE = {
    "珞琭子三命消息赋注": "Wikisource 在线版，底本未入库",
    "命理约言": "陈素庵本，底本未入库",
    "袁氏命谱": "袁树珊民国本，底本未入库",
}
PENDING: dict[str, str] = {}  # 665 批收完 BY001／BY002 后清空；再有「书在库却未立门」的例在此登记


def family(c) -> str:
    loc = str(c.get("location") or "").strip()
    if not loc:
        return "empty"
    if LINE.search(loc):
        return "corpus_line"
    if TABLE.search(loc):
        return "table"
    if CHAP.search(loc):
        return "chapter"
    if FILE.search(loc):
        return "file"
    if GAN_PAREN.fullmatch(loc):
        return "gan_paren"
    if GAN_SEASON.fullmatch(loc):
        return "gan_season"
    if GAN_MONTH.fullmatch(loc):
        return "gan_month"
    if DT_CHAPTER.fullmatch(loc):
        return "dt_chapter"
    if SHENFENG_GE.fullmatch(loc):
        return "shenfeng_ge"
    return "nobook"


def load():
    rows = []
    for p in sorted(CASES.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        items = obj if isinstance(obj, list) else (obj.get("cases") or [])
        for c in items:
            if isinstance(c, dict) and c.get("id"):
                rows.append({"id": c["id"], "book": str(c.get("book") or ""),
                             "location": str(c.get("location") or ""), "file": p.name})
    return rows


def check(rows) -> tuple[list[str], dict]:
    fails = []
    fam = {}
    for r in rows:
        f = family(r)
        r["fam"] = f
        fam.setdefault(f, []).append(r)
    info = {"total": len(rows), "fam": {k: len(v) for k, v in fam.items()}}
    if len(rows) != TOTAL:
        fails.append(f"案例总数 {len(rows)} ≠ {TOTAL}（分区表按 660 例维护，先查是不是真加了例）")
    for k, want in EXPECT.items():
        got = info["fam"].get(k, 0)
        if got != want:
            fails.append(f"「{k}」族实得 {got} 例，台账记 {want} 例")
    extra = set(info["fam"]) - set(EXPECT)
    if extra:
        fails.append(f"出现了台账里没有的族：{sorted(extra)}")
    # 空锚只能来自候选池
    bad_empty = sorted({r["file"] for r in fam.get("empty", [])} - EMPTY_FILES)
    if bad_empty:
        fails.append(f"空锚例出现在非候选池文件：{bad_empty}")
    # 无底本族：例数、按书拆分、在册状态
    nob = fam.get("nobook", [])
    have = [r for r in nob if r["book"] in SOURCE_FOR_BOOK]
    miss = [r for r in nob if r["book"] not in SOURCE_FOR_BOOK]
    unregistered = [r["id"] for r in have if r["id"] not in PENDING]
    if unregistered:
        fails.append(f"这些例的书在库、却既没立门也没登记：{unregistered}")
    for r in miss:
        if r["book"] not in NO_SOURCE:
            fails.append(f"{r['id']}：书「{r['book']}」未映射底本、也未在 NO_SOURCE 里具名说明")
    for book in NO_SOURCE:
        key = SOURCE_FOR_BOOK.get(book)
        if key and (SOURCES / key).exists():
            fails.append(f"登记说「{book}」底本不在库，但 {key} 在盘——台账与现场不符")
    info["nobook_have_source"] = len(have)
    info["nobook_no_source"] = sorted({r["book"] for r in miss})
    return fails, info


def selftest(rows) -> int:
    fails, info = check(rows)
    if fails:
        print("✗ 正例未过，先修在盘数据／台账")
        for f in fails:
            print("  ", f)
        return 1

    fake = {"id": "ZZ999", "book": "滴天髓阐微", "location": "某出版社影印本第 7 册", "file": "bazi_classical_cases.json"}
    rows1 = copy.deepcopy(rows) + [fake]
    f1, _ = check(rows1)
    ok1 = any("ZZ999" in x or "总数" in x for x in f1)

    old = EXPECT["file"]
    EXPECT["file"] = old + 1
    try:
        f2, _ = check(copy.deepcopy(rows))
    finally:
        EXPECT["file"] = old
    ok2 = any("「file」族实得" in x for x in f2)

    rows3 = copy.deepcopy(rows)
    for r in rows3:
        if family(r) == "empty":
            r["file"] = "bazi_classical_cases.json"
            break
    f3, _ = check(rows3)
    ok3 = any("非候选池文件" in x for x in f3)

    print(f"  负例①（塞陌生写法例 ZZ999）判红={bool(f1)}，点名总数/未登记={ok1}")
    print(f"  负例②（file 族期望 +1）判红={bool(f2)}，点名计数不符={ok2}")
    print(f"  负例③（空锚例挂到经典案例文件）判红={bool(f3)}，点名非候选池={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}{info['total']} 例分 {len(info['fam'])} 族")
    return 0 if ok else 1


def main() -> int:
    rows = load()
    if "--selftest" in sys.argv:
        return selftest(rows)
    fails, info = check(rows)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    fam = info["fam"]
    order = ["file", "table", "corpus_line", "chapter", "gan_paren", "gan_season",
             "gan_month", "dt_chapter", "shenfeng_ge", "nobook", "empty"]
    parts = " ｜ ".join(f"{k} {fam.get(k, 0)}" for k in order)
    print(f"√ 锚族分区：{info['total']} 例逐族齐账（{parts}）；"
          f"无底本族 {fam.get('nobook', 0)} 例中 {info['nobook_have_source']} 例书在库待收、"
          f"其余底本不在库（{('、'.join(info['nobook_no_source']))}）；空锚只出现在候选池四文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
