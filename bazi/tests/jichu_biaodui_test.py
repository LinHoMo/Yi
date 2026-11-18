# -*- coding: utf-8 -*-
"""内核基础静态表 ↔ 《命理探原》《子平真诠评注》逐格对账（八字科，579 批立）。

本批把内核里此前只靠注释维持的「结构不变量」接回在库古籍的逐字书证：
  · 《命理探原》L603 十二长生名 → `TWELVE_GROWTH_STAGES`
  · 《命理探原》L605 十干长生／阳顺阴逆 → `YIN_STEM_CHANGSHENG` + 火土同宫派
  · 《命理探原》L198 三合取生旺墓 → `TWELVE_GROWTH_TABLES` 四行
  · 《命理探原》L196 三合四局 → `SAN_HE_GROUPS`；L202 六冲 → `CHONG_PAIRS`
  · 《命理探原》L789 六甲空亡 → `XUN_KONG`
  · 《子平真诠评注》L79 阳顺阴逆之理 → 干级长生的方法论书证

**两派并存不变量（内核 `kernel/yishu_core/variants/symbols.bazi.py` 注释）**：
`TWELVE_GROWTH`（火土同宫：土长生寅、墓戌、绝亥）与 `TWELVE_GROWTH_TABLES`
（土从水：土长生申、墓辰、绝巳）**只在土行 12 格不同**，木火金水 48 格逐格一致。
命科 `twelve_growth()` / `twelve_growth_stem()` 整派走火土同宫，`TOMB_MAP`（土墓辰）
本科零消费，故**不构成跨派混用**（与卜科 577 批修掉的手抄表混用是不同件事）。
本测试把这个不变量钉死，防止有人「顺手统一两张表」——那会改结构输出与对齐分。

**只读**：不改内核、不改底本、不改任何 expected；负例自证全在内存。
main() 式，由根 `bridge_test.py` 以独立子进程运行（两科同名 `yishu_core` 包隔离）。
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if str(BAZI / "core") not in sys.path:
    sys.path.insert(0, str(BAZI / "core"))

from yishu_core import symbols as S  # noqa: E402

TANYUAN = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
ZIPING = BAZI / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def line(path: Path, n: int, lines: dict) -> str:
    if path not in lines:
        lines[path] = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return lines[path][n - 1] if n <= len(lines[path]) else ""


def check(L: dict) -> list[str]:
    errs: list[str] = []

    def ly(n: int) -> str:
        return line(TANYUAN, n, L)

    def lz(n: int) -> str:
        return line(ZIPING, n, L)

    # ① 十二名（L603）逐字、顺序与内核一致
    names = re.findall(r"长生|沐浴|冠带|临官|帝旺|衰|病|死|墓|绝|胎|养", ly(603))
    if names != S.TWELVE_GROWTH_STAGES:
        errs.append(f"L603 十二名与内核不符：{names}")
    if "阳干顺行，阴干逆行" not in ly(605):
        errs.append("L605 缺「阳干顺行，阴干逆行」逐字句")
    if "阳主聚，以进为进，故主顺；阴主散，以退为退，故主逆" not in lz(79):
        errs.append("《子平真诠评注》L79 缺阳顺阴逆方法论逐字句")

    # ② 阴干长生 5 组（L605）与内核逐格一致。
    # 逐句解析：「丙火、戊土长生俱在寅」这类并列句里，句内每个干都映射到同一长生支；
    # 底本未列壬水（阳干，内核由水行表派生），属书文省略，登记在 references 篇目。
    book_changsheng: dict[str, str] = {}
    for clause in re.split(r"[，。]", ly(605)):
        m = re.search(r"长生(?:俱)?在([子丑寅卯辰巳午未申酉戌亥])", clause)
        if not m:
            continue
        for st in re.findall(r"[甲乙丙丁戊己庚辛壬癸]", clause.split("长生")[0]):
            book_changsheng[st] = m.group(1)
    got_yin = {k: v for k, v in book_changsheng.items() if k in "乙丁己辛癸"}
    if got_yin != S.YIN_STEM_CHANGSHENG:
        errs.append(f"L605 阴干长生 {got_yin} ≠ 内核 {S.YIN_STEM_CHANGSHENG}")
    # 丙火、戊土长生俱在寅 = 火土同宫派的逐字书证
    if "丙火、戊土长生俱在寅" not in ly(605):
        errs.append("L605 缺「丙火、戊土长生俱在寅」（火土同宫派书证）")
    for elem in ("火", "土"):
        if S.twelve_growth(elem, "寅") != "长生":
            errs.append(f"twelve_growth({elem},寅) ≠ 长生（火土同宫派被改）")

    # ③ 两派不变量：48 格一致、土行 12 格全不同
    stages = S.TWELVE_GROWTH_STAGES
    for el in ("木", "火", "金", "水"):
        derived = dict(zip(S.TWELVE_GROWTH_TABLES[el], stages))
        if S.TWELVE_GROWTH[el] != derived:
            errs.append(f"{el}行两派不一致（应与土行无关）")
    tu_a = S.TWELVE_GROWTH["土"]
    tu_b = dict(zip(S.TWELVE_GROWTH_TABLES["土"], stages))
    diff = [b for b in BRANCHES if tu_a.get(b) != tu_b.get(b)]
    if len(diff) != 12:
        errs.append(f"土行两派差异 {len(diff)} 格（应恰好 12 格全不同）")
    if tu_a.get("寅") != "长生" or tu_a.get("戌") != "墓" or tu_a.get("亥") != "绝":
        errs.append("火土同宫派土行长生/墓/绝被改")
    if S.TWELVE_GROWTH_TABLES["土"][0] != "申" or S.TWELVE_GROWTH_TABLES["土"][9] != "巳":
        errs.append("土从水派土行长生/绝被改")
    if S.TOMB_MAP.get("土") != "辰":
        errs.append("TOMB_MAP 土墓被改（本科零消费，属卜科派登记）")

    # ④ L198 生旺墓 → TWELVE_GROWTH_TABLES 四行 [0]/[4]/[8]
    for el, sheng, wang, mu in re.findall(
            r"([水木火金])生于([子丑寅卯辰巳午未申酉戌亥])，旺于([子丑寅卯辰巳午未申酉戌亥])，墓于([子丑寅卯辰巳午未申酉戌亥])", ly(198)):
        t = S.TWELVE_GROWTH_TABLES[el]
        if (t[0], t[4], t[8]) != (sheng, wang, mu):
            errs.append(f"L198 {el} 生旺墓 {(sheng, wang, mu)} ≠ 内核 {(t[0], t[4], t[8])}")

    # ⑤ L196 三合四局 / L202 六冲六组
    for trio, el in re.findall(r"([申亥寅巳][子卯午酉][辰未戌丑])合([水木火金])局", ly(196)):
        if list(trio) != S.SAN_HE_GROUPS.get(el):
            errs.append(f"L196 {el}局 {trio} ≠ 内核 {S.SAN_HE_GROUPS.get(el)}")
    chong = re.findall(r"([子丑寅卯辰巳][午未申酉戌亥])相冲", ly(202))
    want_chong = {"".join(sorted(p)) for p in S.CHONG_PAIRS}
    if {"".join(sorted(c)) for c in chong} != want_chong or len(chong) != 6:
        errs.append(f"L202 六冲 {chong} ≠ 内核 {S.CHONG_PAIRS}")

    # ⑥ L789 六甲旬空六组
    xun = dict(re.findall(r"([甲][子戌申午辰寅])旬中无([子丑寅卯辰巳午未申酉戌亥]{2})", ly(789)))
    if {k: list(v) for k, v in xun.items()} != S.XUN_KONG or len(xun) != 6:
        errs.append(f"L789 六甲旬空 {xun} ≠ 内核 {S.XUN_KONG}")

    # ⑦ 干级阳顺阴逆（385 批化格判据）
    for stem, br, stage in (("乙", "午", "长生"), ("癸", "亥", "帝旺"), ("壬", "亥", "临官")):
        if S.twelve_growth_stem(stem, br) != stage:
            errs.append(f"twelve_growth_stem({stem},{br}) ≠ {stage}")
    return errs


def main() -> int:
    L: dict = {}
    # 负例自证（全内存，真盘零写入）
    bad_L = {k: list(v) for k, v in L.items()} or {
        TANYUAN: TANYUAN.read_text(encoding="utf-8", errors="replace").splitlines(),
        ZIPING: ZIPING.read_text(encoding="utf-8", errors="replace").splitlines()}
    bad_L = {k: list(v) for k, v in bad_L.items()}
    bad_L[TANYUAN][789 - 1] = bad_L[TANYUAN][789 - 1].replace("无戌亥", "无子丑", 1)
    errs_bad = check(bad_L)
    saved = S.TWELVE_GROWTH["土"]
    S.TWELVE_GROWTH["土"] = dict(zip(S.TWELVE_GROWTH_TABLES["土"], S.TWELVE_GROWTH_STAGES))
    errs_pai = check({TANYUAN: TANYUAN.read_text(encoding="utf-8", errors="replace").splitlines(),
                      ZIPING: ZIPING.read_text(encoding="utf-8", errors="replace").splitlines()})
    S.TWELVE_GROWTH["土"] = saved
    if not errs_bad or not errs_pai:
        print("× 负例自证失效：改底本旬空／跨派统一土行竟未判红")
        return 1

    errs = check(L)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"jichu_biaodui_test: {len(errs)} 项不合")
        return 1
    print("√ 基础表逐格对账：十二名 12／阴干长生 5／两派木火金水 48 格一致＋土行 12 格全异／"
          "生旺墓 4／三合 4／六冲 6／旬空 6／干级 3 全通过"
          "（负例自证 2 类均判红；两派并存为在册异说，不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
