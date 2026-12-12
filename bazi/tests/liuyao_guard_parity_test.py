# -*- utf-8 -*-
"""两科崩栈兜底的现状差异（第七百二十九批）。

728 批只在**八字侧**给导入期崩点加了处方。六爻侧 `liuyao/dev_tools/check.py` 到底什么状况，
此前**没有测量过**——不能凭"两科同款门"的印象就说"一致"。

本批只读核对，**不改六爻**（跨科改动要 owner 拍板）。实测结论：

| 项 | 八字 `bazi/dev_tools/check.py` | 六爻 `liuyao/dev_tools/check.py` |
|---|---|---|
| `_Tee`（输出旁路落 `scratch/_check_run.log`） | 有 | **无** |
| `_crash_dump`（三处留存 ＋ 缺口病历） | 有 | **无** |
| `_last_section`（末小节） | 有 | **无** |
| 导入期 `yishu_core` import 带处方 | 有（728 批） | **无**（裸 import） |
| `__main__` 崩栈兜底 | `try/except BaseException → _crash_dump()` | **裸** `raise SystemExit(main())` |

也就是说：六爻门一旦崩（含导入期与运行期），**控制台一段裸 traceback、盘上零痕迹**。
这不是"知道的缺陷"，是"没量过的差异"——本批把它量清楚并登记，是否补齐归 owner。

判据是**现状棘轮**：六爻那边哪天补上了（或又退回去），本门判红，逼同批改登记与文档；
同时核对八字侧的四件仍在（防本批文档说"八字有"而实际被删）。

负例自证（`--selftest`，只改内存）：① 六爻被"补上" `_crash_dump`；② 八字侧 `_Tee` 被删；
③ 六爻文件不在盘；④ 六爻行数漂移出登记区间。

【跨科只读】本门读 `liuyao/dev_tools/check.py` 的源码文本（只读、不写、不执行），产物留内存。
"""
from __future__ import annotations

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
BAZI = ROOT / "bazi" / "dev_tools" / "check.py"
LIUYAO = ROOT / "liuyao" / "dev_tools" / "check.py"

# 729 实测：六爻门无崩栈兜底全套（行数登记初值 1171，容许 ±20 行内的小改）。
# 805 批：行数变化原因＝新增 [52] expected_transcription 门注册（check.py 门表 +7/-1，净 +6 行）；
# 808 批并发在树：再增 [53] warnings_lineage 门注册（+5 行）。非崩栈兜底补齐；
# 729 登记的现状差异（无 _Tee/_crash_dump/_last_section/裸 __main__）未变。
# 2026-11-24 登记滞后收口：实测 1205，较 1171 净 +34 行，逐块可指（现行 check.py 行号），
# 门脚本字符串逐一比对无重复成对登记；五块归因：
#   A. 817 步级超时兜底：L29 `import subprocess`；L149–152 `STEP_TIMEOUTS` 表＋三行注释；
#      L155–170 `run()` 签名/文档串/查表/`TimeoutExpired` 兜底改写；
#   B. [52] `check_expected_transcription.py` 挂载 L1077–1082（3 行注释＋3 行元组）；
#   C. [53] `check_warnings_lineage.py` 挂载 L1083–1087（2 行注释＋3 行元组）；
#   D. [54] `check_certainty_language.py` 挂载 L1088–1092（2 行注释＋3 行元组）；
#   E. 5cc4aa8 铜钱起卦门负例自证改写 L328–343：`try/except` 包造盘＋dict 级人造坏盘自证。
# `sync_najia_reference.py` 为 ondemand 同步器，经 `liuyao/tests/najia_reference_test.py` 进门，
# 不在本门表内，不贡献 check.py 行数。
# 2026-12-12：六爻 check.py 门控并行化改造（线程池 + 注册组并行 + 写盘门串行）后
# 实测 1298 行，较 1205 净 +93（把原 34 个顺序 if 块封装为闭包、增调度代码）；
# 崩栈兜底现状差异（无 _Tee/_crash_dump）未变，本门逐项仍成立。
LIUYAO_LINES = 1298
LINE_TOL = 20
# 八字侧必须四件齐（"八字有"不是口号，要被核）
BAZI_REQUIRED = ("class _Tee", "def _crash_dump", "def _last_section",
                 "门禁自身起不来")
# 六爻侧现状：不许出现这些（出现即"被补上了"，须同批改登记）
LIUYAO_ABSENT = ("def _crash_dump", "def _Tee", "def _last_section", "门禁自身起不来")


def judge(bazi_src: str, other_disc_src: str | None, n_lines: int | None) -> list[str]:
    fails: list[str] = []
    for tag in BAZI_REQUIRED:
        if tag not in bazi_src:
            fails.append(f"八字门缺 `{tag}`——728 的处置被撤了，或文档在说假话")
    if other_disc_src is None:
        fails.append("六爻门不在盘——本门无从对照")
        return fails
    for tag in LIUYAO_ABSENT:
        if tag in other_disc_src:
            fails.append(f"六爻门出现了 `{tag}`——现状变了，须同批改 `references/bazi_premain_guard.md` 与 CHANGELOG")
    if "if __name__ == \"__main__\":\n    raise SystemExit(main())" not in other_disc_src:
        fails.append("六爻 `__main__` 不再是裸调用——现状变了，须同批改登记")
    if n_lines is not None and abs(n_lines - LIUYAO_LINES) > LINE_TOL:
        fails.append(f"六爻门行数 {n_lines} 漂出登记 {LIUYAO_LINES}±{LINE_TOL}——同批改登记")
    return fails


def main() -> int:
    bazi_src = io.open(BAZI, encoding="utf-8", errors="replace").read()
    other_disc_src = io.open(LIUYAO, encoding="utf-8", errors="replace").read() if LIUYAO.is_file() else None
    n = len(other_disc_src.splitlines()) if other_disc_src else None

    if "--selftest" in sys.argv:
        base = judge(bazi_src, other_disc_src, n)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：八字四件齐｜六爻 {n} 行、无崩栈兜底（与登记一致）")
        v1 = other_disc_src + "\ndef _crash_dump():\n    pass\n"
        v2 = bazi_src.replace("class _Tee", "class _NotTee", 1)
        v3 = None
        v4 = other_disc_src + "\n" * (LINE_TOL + 10)
        f1 = judge(bazi_src, v1, len(v1.splitlines()))
        f2 = judge(v2, other_disc_src, n)
        f3 = judge(bazi_src, v3, None)
        f4 = judge(bazi_src, v4, len(v4.splitlines()))
        ok1 = any("现状变了" in x for x in f1)
        ok2 = any("class _Tee" in x for x in f2)
        ok3 = any("不在盘" in x for x in f3)
        ok4 = any("漂出登记" in x for x in f4)
        for label, v in (("①（六爻被补上崩栈）", ok1), ("②（八字 _Tee 被删）", ok2),
                          ("③（六爻文件缺失）", ok3), ("④（六爻行数漂移）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(bazi_src, other_disc_src, n)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 两科现状已量：八字四件齐（`_Tee`／`_crash_dump`／`_last_section`／导入期处方）｜"
          f"六爻 {n} 行，**无**崩栈兜底（裸 `raise SystemExit(main())`）——差异已登记，未跨科修改")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
