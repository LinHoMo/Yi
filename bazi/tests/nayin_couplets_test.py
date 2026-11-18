# -*- coding: utf-8 -*-
"""《五行精纪》六十甲子纳音 30 组 → 内核 `NAYIN` 逐格对账（八字科，579 批立）。

底本 `data/sources/wuxing_jingji_dz.dz.txt` L181–L210 是一行一组的
「干支对＋纳音名」全表（如「甲子乙丑海中金」）。本测试**从底本现场读 30 行**解析
（零手抄），与 `yishu_core.symbols.NAYIN_COUPLETS` / `NAYIN` 逐格比对：

  · 干支对 **30/30** 逐格一致；
  · 纳音名 26/30 逐字一致，余 4 格是**底本异体/讹字**（白腊→白蜡、砂中→沙中、
    金萡→金箔、桑拓→桑柘），由 `BOOK_NAME_FIX` 显式登记后归一；
  · 底本另有 6 处把「己」记作「已」（L183/188/193/198/203/208），提取时归一并登记。

**纪律**：这是「数据缺陷 vs 引擎缺陷」里的**底本用字差异**，按 AGENTS.md §二
「禁止按读数改数据」**不改内核表**；出现第 5 处差异而未登记即判红，逼人逐条定性。
归一表本身也是本测试守的对象（删一条映射即判红）。

**边界**：只证定义表同源，不证预测能力；纳音吉凶断语不在本测试范围。
负例自证全在内存，真盘零写入。main() 式，由根 `bridge_test.py` 隔离子进程运行。
"""
from __future__ import annotations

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

SRC = BAZI / "data" / "sources" / "wuxing_jingji_dz.dz.txt"
FIRST, LAST = 181, 210
GZ = r"[甲乙丙丁戊己庚辛壬癸已][子丑寅卯辰巳午未申酉戌亥]"
ROW = re.compile(rf"^({GZ})({GZ})(.{{2,4}})$")

# 底本用字 → 内核用字（逐格登记，见 references/bazi_neihe_biaodui.md §二）
BOOK_NAME_FIX = {
    "白腊金": "白蜡金",   # L189 腊/蜡异体
    "砂中金": "沙中金",   # L196 砂/沙异体（L207「沙中土」本就一致）
    "金萡金": "金箔金",   # L200 萡/箔讹字
    "桑拓木": "桑柘木",   # L205 拓/柘讹字
}
EXPECTED_JI_LINES = (183, 188, 193, 198, 203, 208)   # 底本作「已」的 6 行


def parse(lines: list[str]) -> list[tuple[int, str, str, str, bool]]:
    """→ [(行号, 干1, 干2, 纳音名, 是否发生已→己归一)]"""
    out = []
    for n in range(FIRST, LAST + 1):
        s = lines[n - 1].strip()
        m = ROW.match(s)
        if not m:
            raise ValueError(f"L{n} 不是预期体例：{s!r}")
        g1, g2, name = m.groups()
        ji = "已" in (g1 + g2)
        out.append((n, g1.replace("已", "己"), g2.replace("已", "己"), name, ji))
    return out


def check(rows, couplets, nayin, fixes) -> list[str]:
    errs: list[str] = []
    if len(rows) != 30 or len(couplets) != 30:
        errs.append(f"组数不符：底本 {len(rows)}／内核 {len(couplets)}（应各 30）")
        return errs
    ji_lines = tuple(n for n, *_r, ji in rows if ji)
    if ji_lines != EXPECTED_JI_LINES:
        errs.append(f"「已→己」归一的行号变了：{ji_lines} ≠ 登记 {EXPECTED_JI_LINES}")
    for i, (n, g1, g2, name, _ji) in enumerate(rows):
        kname, kg1, kg2 = couplets[i]
        if (g1, g2) != (kg1, kg2):
            errs.append(f"L{n} 干支对 {g1}{g2} ≠ 内核 {kg1}{kg2}")
        folded = fixes.get(name, name)
        if folded != kname:
            errs.append(f"L{n} 纳音名「{name}」归一后「{folded}」≠ 内核「{kname}」"
                        "（新差异须逐条登记，不得按读数改数据）")
        for gz in (g1, g2):
            if nayin.get(gz) != kname:
                errs.append(f"L{n} NAYIN[{gz}] = {nayin.get(gz)!r} ≠ {kname}")
    # 归一表不得悄悄扩面/缩水：每个键都必须是真实出现的差异
    book_names = {r[3] for r in rows}
    if set(fixes) - book_names:
        errs.append(f"归一表含底本未出现的键：{sorted(set(fixes)-book_names)}")
    unused = {k for k in fixes if all(r[3] != k for r in rows)}
    if unused:
        errs.append(f"归一表有未生效条目（豁免过期）：{sorted(unused)}")
    for k, v in fixes.items():
        if v not in {c[0] for c in couplets}:
            errs.append(f"归一目标「{v}」不在内核纳音名表中")
    # 纳音名 → 五行（末字）与 NAYIN_TO_ELEMENT 自洽
    for name, el in S.NAYIN_TO_ELEMENT.items():
        if not name.endswith(el):
            errs.append(f"NAYIN_TO_ELEMENT[{name}]={el} 与纳音名末字不符")
    return errs


def main() -> int:
    lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < LAST:
        print("× 底本行数不足（0 结果不冒充通过）")
        return 1
    rows = parse(lines)

    # 负例自证 1：改底本一格 → 判红
    bad_lines = list(lines)
    bad_lines[FIRST - 1] = bad_lines[FIRST - 1].replace("海中金", "海中木", 1)
    errs_src = check(parse(bad_lines), S.NAYIN_COUPLETS, S.NAYIN, BOOK_NAME_FIX)
    # 负例自证 2：删一条归一映射 → 判红
    bad_fixes = dict(BOOK_NAME_FIX)
    bad_fixes.pop("白腊金")
    errs_fix = check(rows, S.NAYIN_COUPLETS, S.NAYIN, bad_fixes)
    # 负例自证 3：改内核一格 → 判红
    bad_couplets = list(S.NAYIN_COUPLETS)
    bad_couplets[3] = ("路旁木",) + tuple(bad_couplets[3][1:])
    errs_kernel = check(rows, bad_couplets, S.NAYIN, BOOK_NAME_FIX)
    if not (errs_src and errs_fix and errs_kernel):
        print("× 负例自证失效：改底本／删归一／改内核竟有未判红者")
        return 1

    errs = check(rows, S.NAYIN_COUPLETS, S.NAYIN, BOOK_NAME_FIX)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"nayin_couplets_test: {len(errs)} 项不合")
        return 1
    n_fix = sum(1 for r in rows if r[3] in BOOK_NAME_FIX)
    print(f"√ 六十甲子纳音对账：30/30 组干支对一致、纳音名 {30-n_fix} 逐字＋"
          f"{n_fix} 格异体归一后一致、NAYIN 60 格自洽、已→己 6 处已登记"
          "（负例自证 3 类均判红；底本讹字不改内核）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
