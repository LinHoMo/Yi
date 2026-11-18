# -*- coding: utf-8 -*-
"""《渊海子平·又地支藏遁歌》→ 引擎 `CANG_GAN` 逐格对账（八字科，578 批立）。

底本 `data/sources/yuanhai_ziping_dz.dz.txt` L42 以七言歌诀给出**十二支藏干全表**：
  「子宫癸水在其中，丑癸辛金己土同；寅宫甲木兼丙戊，卯宫乙木独相逢。
    辰藏乙戊三分癸，巳中庚金丙戊丛；午宫丁火并己土，未宫乙己丁共宗。
    申位庚金壬水戊，酉宫辛金独丰隆；戌宫辛金及丁戊，亥藏壬甲是真踪。」
本测试**从底本现场读该行**解析（零手抄），把每句里的天干集合与
`yishu_core.ming_tables.CANG_GAN` 逐格比对；12/12 集合一致即绿。

**已知差异（登记，不改引擎）**：歌诀按叙述顺序（如丑作「癸辛己」、辰作「乙戊癸」），
引擎按「本气／中气／余气」权重序（丑作「己癸辛」、辰作「戊乙癸」）。
`hidden_stems` 的输出顺序与打分权重依赖后者，按歌诀改序会改结构输出与对齐分读数，
属量纲差异、**不是引擎错**，故只比集合并把顺序差异打印出来（563 批逐格对账同款口径）。

**负例自证**：每次运行都在内存里改歌文一字、改引擎表一字，断言对账必判红。
夹具只走内存，真盘零写入（AGENTS.md §四.8）。

**为什么是 main() 式**：两科 `core` 同名 `yishu_core` 包会被根 `pythonpath` 抢先解析，
原生 pytest 取不到命科表；按本仓惯例由根 `bridge_test.py` 以独立子进程运行。
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
if str(HERE.parent / "core") not in sys.path:
    sys.path.insert(0, str(HERE.parent / "core"))

from yishu_core.ming_tables import CANG_GAN  # noqa: E402

STEMS = set("甲乙丙丁戊己庚辛壬癸")
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
SRC = HERE.parent / "data" / "sources" / "yuanhai_ziping_dz.dz.txt"
SONG_LINE = 42          # 底本物理行号（1-based）


def parse_song(line: str) -> dict[str, set[str]]:
    """歌文 → {地支: 藏干集合}；句首必须是按序的地支，防串行。"""
    parts = [p.strip() for p in re.split(r"[，；。]", line) if p.strip()]
    if len(parts) != 12:
        raise ValueError(f"歌文应为 12 句，实得 {len(parts)} 句：{parts}")
    out = {}
    for i, p in enumerate(parts):
        if p[0] != BRANCHES[i]:
            raise ValueError(f"第 {i+1} 句句首「{p[0]}」≠ 应有地支「{BRANCHES[i]}」")
        out[BRANCHES[i]] = {c for c in p if c in STEMS}
    return out


def reconcile(song: dict[str, set[str]], table: dict) -> list[str]:
    """逐格比对集合，返回不合明细；顺序差异另记，不判红。"""
    errs = []
    for b in BRANCHES:
        want, got = song[b], set(table.get(b) or [])
        if want != got:
            errs.append(f"{b}支：歌诀 {''.join(sorted(want))} ≠ 引擎 {''.join(sorted(got))}")
    return errs


def order_diffs(song_line: str, table: dict) -> list[str]:
    parts = [p.strip() for p in re.split(r"[，；。]", song_line) if p.strip()]
    out = []
    for i, p in enumerate(parts):
        b = BRANCHES[i]
        in_song = [c for c in p if c in STEMS]
        in_engine = list(table.get(b) or [])
        if in_song != in_engine:
            out.append(f"{b}：歌诀 {''.join(in_song)} ／ 引擎 {''.join(in_engine)}")
    return out


def main() -> int:
    lines = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < SONG_LINE:
        print(f"× 底本不足 {SONG_LINE} 行，无法回验（0 结果不冒充通过）")
        return 1
    song_line = lines[SONG_LINE - 1]
    if "子宫癸水在其中" not in song_line or "亥藏壬甲是真踪" not in song_line:
        print("× L42 不是预期的《又地支藏遁歌》全文——先排除行号漂移")
        return 1
    song = parse_song(song_line)

    # 负例自证：改歌文一字 / 改引擎表一字，对账必须判红
    bad_song = copy.deepcopy(song)
    bad_song["子"] = {"甲"}
    bad_table = copy.deepcopy(dict(CANG_GAN))
    bad_table["亥"] = ["壬", "乙"]
    if not reconcile(bad_song, dict(CANG_GAN)) or not reconcile(song, bad_table):
        print("× 负例自证失效：改歌文／改引擎表竟未判红，本测试无牙")
        return 1

    errs = reconcile(song, dict(CANG_GAN))
    if errs:
        for e in errs:
            print("× " + e)
        print(f"canggan_song_test: {len(errs)} 格不合")
        return 1
    diffs = order_diffs(song_line, dict(CANG_GAN))
    print(f"√ 藏遁歌对账：12/12 支藏干**集合**与引擎一致"
          f"（负例自证 2 类均判红；顺序差异 {len(diffs)} 支，属本气权重序，已登记不改表）")
    for d in diffs:
        print("  · 顺序差异", d)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
