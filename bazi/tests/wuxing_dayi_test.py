# -*- coding: utf-8 -*-
"""《五行大义》三组定义 → 内核 `SHENG_CYCLE`／`KE_CYCLE`／`STEM_WUHE` 逐格对账（578 批立）。

底本 `data/sources/wuxing_dayi_dz.dz.txt`（隋·萧吉，270 行、135 非空行，
单行为整卷长段）此前**指针被引 0 行**。578 批实测它给出三组可与引擎逐格核对的定义：

  · L100 五行相生链：「命曰水生木…命曰木生火…火生土…土生金…金生水」
  · L150 天干五合：「干合者。己为甲妻。故甲与己合…丙与辛合…癸与戊合…乙与庚合…壬与丁合」
  · L158 五行相克链：「故木克土。土克水。水克火。火克金。金克木。」

内核真值：`yishu_core.symbols.SHENG_CYCLE` / `KE_CYCLE`、`yishu_core.relations.STEM_WUHE`。
本测试**从底本现场读三行**用正则提取（零手抄），逐格比对 15 组；
干合按无序对比较（书「癸与戊合」、引擎双向表均收）。

**边界**：这只是「定义表同源」的机验断言，**不是**引擎的预测能力证据；
《五行大义》其余篇章（四时休王、纳音数、九宫数）引擎无对应结构层，见
`references/bazi_lingdian_buyi.md`，不得据本测试声称已实现。

负例自证：改底本一字、改内核表一字，对账必须判红；夹具只走内存。

main() 式，理由与 `ganzhi_song_test.py` 同（两科同名 `yishu_core` 包），由根
`bridge_test.py` 以独立子进程运行。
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

from yishu_core.relations import STEM_WUHE  # noqa: E402
from yishu_core.symbols import KE_CYCLE, SHENG_CYCLE  # noqa: E402

SRC = HERE.parent / "data" / "sources" / "wuxing_dayi_dz.dz.txt"
WX = "木火土金水"
GAN = "甲乙丙丁戊己庚辛壬癸"
LINES = {"sheng": 100, "he": 150, "ke": 158}


def extract(text_by_line: dict[int, str]) -> dict[str, set]:
    """→ {sheng/ke/he: 关系集合}，全部由底本现场正则抽出。"""
    sheng = set(re.findall(rf"命曰([{WX}])生([{WX}])", text_by_line["sheng"]))
    ke = set(re.findall(rf"([{WX}])克([{WX}])", text_by_line["ke"]))
    he = {frozenset(p) for p in re.findall(rf"故([{GAN}])与([{GAN}])合", text_by_line["he"])}
    return {"sheng": sheng, "ke": ke, "he": he}


def reconcile(got: dict[str, set]) -> list[str]:
    errs = []
    for name, table, label in (("sheng", SHENG_CYCLE, "相生"),
                               ("ke", KE_CYCLE, "相克")):
        want = set(table.items())
        if len(got[name]) != 5:
            errs.append(f"{label}：底本抽到 {len(got[name])} 组（应 5 组），先排除正则失效")
        elif got[name] != want:
            errs.append(f"{label}：底本 {sorted(got[name])} ≠ 内核 {sorted(want)}")
    want_he = {frozenset((a, b)) for a, b in STEM_WUHE.items()}
    if len(got["he"]) != 5:
        errs.append(f"干合：底本抽到 {len(got['he'])} 组（应 5 组）")
    elif got["he"] != want_he:
        errs.append(f"干合：底本 {sorted(map(sorted, got['he']))} ≠ 内核 "
                    f"{sorted(map(sorted, want_he))}")
    return errs


def main() -> int:
    L = SRC.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(L) < max(LINES.values()):
        print("× 底本行数不足，无法回验（0 结果不冒充通过）")
        return 1
    by = {k: L[n - 1] for k, n in LINES.items()}
    # 逐行守底本身份，防行号漂移后静默抽到别的卷
    for key, must in (("sheng", "命曰木生火"), ("he", "甲与己合"), ("ke", "木克土")):
        if must not in by[key]:
            print(f"× L{LINES[key]} 未出现预期字串「{must}」——先排除行号漂移")
            return 1
    got = extract(by)

    # 负例自证：改底本一字 / 改内核表一字
    bad_src = copy.deepcopy(by)
    bad_src["ke"] = bad_src["ke"].replace("木克土", "木克木", 1)
    bad_got = copy.deepcopy(got)
    bad_got["sheng"] = {("木", "金")} | got["sheng"]
    if not reconcile(extract(bad_src)) or not reconcile(bad_got):
        print("× 负例自证失效：改底本／改抽取结果竟未判红，本测试无牙")
        return 1

    errs = reconcile(got)
    if errs:
        for e in errs:
            print("× " + e)
        print(f"wuxing_dayi_test: {len(errs)} 项不合")
        return 1
    print("√ 五行大义对账：相生 5/5、相克 5/5、干合 5/5 与内核逐格一致"
          "（负例自证 2 类均判红；仅证定义表同源，不证预测能力）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
