# -*- coding: utf-8 -*-
"""《兰台妙选》十干官星四组 → 内核 `relations.ten_god` 逐格对账（578 批立）。

底本 `data/sources/lantai_miaoxuan_dz.dz.txt` L101：
「十干，乃甲乙丙丁戊己庚辛壬癸是也。…是甲官辛，丙官癸，丁官壬，癸官戊。
  则十干皆带官星也。更见天乙贵人，岂不谓之美哉」

该书主体是**纳音地支取象的奇格异局**（上篇原出琴堂），本科按体例明确不实现奇格；
但 L101 这四组「日干 → 正官天干」是**定义式、唯一解**，可与内核十神表逐格核对。
本测试从底本现场读 L101 正则抽出四组，断言 `ten_god(日干, 官干) == "正官"`。

**边界**：4/4 只证明这四组定义同源，**不构成**《兰台妙选》奇格已实现，
也不构成任何格局/吉凶判定能力（该书同句里的「天乙贵人…美哉」是吉凶断语，
引擎不产吉凶，不进任何评分）。

负例自证：改底本一组、改期望标签，对账必须判红。夹具只走内存。

main() 式，由根 `bridge_test.py` 以独立子进程运行（两科同名 `yishu_core` 包隔离）。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
if str(HERE.parent / "core") not in sys.path:
    sys.path.insert(0, str(HERE.parent / "core"))

from yishu_core.relations import ten_god  # noqa: E402

SRC = HERE.parent / "data" / "sources" / "lantai_miaoxuan_dz.dz.txt"
LINE = 101
GAN = "甲乙丙丁戊己庚辛壬癸"


def extract(line: str) -> list[tuple[str, str]]:
    return re.findall(rf"([{GAN}])官([{GAN}])", line)


def reconcile(pairs: list[tuple[str, str]], want: str = "正官") -> list[str]:
    errs = []
    if len(pairs) != 4:
        errs.append(f"底本抽到 {len(pairs)} 组官星（应 4 组），先排除正则/行号失效")
    for day, official in pairs:
        got = ten_god(day, official)
        if got != want:
            errs.append(f"{day}官{official}：引擎算得 {got!r} ≠ {want}")
    return errs


def main() -> int:
    L = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(L) < LINE or "十干" not in L[LINE - 1]:
        print("× L101 不是预期的十干官星段（0 结果不冒充通过）")
        return 1
    pairs = extract(L[LINE - 1])

    # 负例自证：改底本一组 / 改期望标签
    bad_line = L[LINE - 1].replace("甲官辛", "甲官庚", 1)
    if not reconcile(extract(bad_line)) or not reconcile(pairs, want="七杀"):
        print("× 负例自证失效：改底本／改期望竟未判红，本测试无牙")
        return 1

    errs = reconcile(pairs)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"lantai_guan_test: {len(errs)} 项不合")
        return 1
    print("√ 兰台妙选对账：甲官辛／丙官癸／丁官壬／癸官戊 4/4 与内核 ten_god 一致"
          "（负例自证 2 类均判红；仅证定义同源，奇格异局仍不实现）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
