# -*- coding: utf-8 -*-
"""八字黑箱回归（A2-A·第三百三十五批）：固定样本 → 固定四柱与 conclusion 指纹。

为什么保留这层（而不是只靠 `dev_tools/golden.py`）：golden 是**看门狗**（漂移就红），
本器是**可读的定点断言**——它直接告诉后来者"哪一格的期望是什么值"，一眼能看出
是日历层、十神层还是格局层变了。两者样例刻意不同：本器只用 3 例手写日期，
golden 用 40 例语料分层（改语料不应挪动本器的覆盖面）。

期望值的来源：**定义式机械层**（年界立春、月界节气、日柱儒略日、十神表）。
它们不是"由引擎反推基准"（AGENTS.md §三.4 禁止的是把判读回填 expected）：
四柱由干支历换算**唯一确定**，conclusion 指纹只作回归哨兵，不代表正确率。

    python bazi/tests/regression_test.py
    python bazi/tests/regression_test.py -v
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
for _p in (str(DISC / "scripts"), str(DISC / "core")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from chart import chart  # noqa: E402
from analyze import analyze  # noqa: E402

# (公历时刻, 性别, 期望四柱, conclusion 规范化哈希前 16 位)
# 第三条的哈希于 368 批更新：从格真/假新增「天干层有气印比」判据后，本命（甲子 丙子 丙子 壬辰，
# 甲偏印相于子月、坐子得水生）由「从官杀·真从」改判「从官杀·假从」。A/B 逐字段实测（临时回退
# 判据后对拍 conclusion 全字段）：**只有 verdicts[2] 的 label 与 basis 两处变化**，
# pattern／strength／strength_score／useful_gods／dayun 全同——不是别的层动了。
# 373 批：`conclusion.dayun_liunian` 新增《滴天髓·歲運論》五式结构名
# （運伐歲／歲伐運／和〔干五合〕／好〔干同类〕），并修掉「运支=岁支仍标三合木局」的误标。
# 374 批：五式定义例门抓出「合先于克」的次序错（乙庚既合又克），改为合判定优先——
# 三条定点的 conclusion 因此再变一次。四柱与 pattern/strength 一律未变。
# 600 批：basis 引注收口（13 条盲区补源L／纠误引／拆「同引一句」），**只改措辞不改读数**。
# 取证：把五个被改文件临时还原到 HEAD 后重算，三例「遮蔽全部 basis 字段」后的哈希与改后**逐例相同**
# （07febb37c61afbd5／5e61ef931d607206／6d41d3411ffe0f82），只有含 basis 的全文哈希变——
# 故三个期望值按实测更新，四柱、pattern、strength、useful_gods、dayun 一律未动。
# 601 批：从格／化格引文补源L（`《假从》『中有比劫暗生，从之不真』` → `《滴天髓阐微·假从》源L5123「…」`）。
# 取证（单例反向替换，比 600 的四文件回退更硬）：把第三条 conclusion 里那**一个新串反向换回旧串**再算哈希，
# 得 `d9a7098dc1506664`（＝600 批登记的期望值）**逐位相同**，即漂移只有 verdicts[2].basis 这一个字符串，
# 其余字段一字未动。故只改第三条期望值；前两例不含从格判据，哈希原样未变（df04…／2b69…）。
# 603 批：病药引文收口（note 概括→逐字＋源L；bingyao.basis 引号内回到底本逐字）。
# 取证（与 600/601 同口径，且更全）：**40 个金标用例**（含下面三条）把 conclusion 里
# **所有 basis 字段递归剥掉**后重算哈希，改前改后**逐例相同**（合并 `d295efc178f45aab`；
# 本三例逐例为 `338f9cb2dc941400`／`d979f7919189edda`／`c76699a9b5638185`），
# 而含 basis 的全量哈希 40 例全变 ⇒ 漂移**全部**来自 basis 文本，判据与读数一字未动。
# 病药 basis 在每例的 `verdicts[]` 里，故三例期望值都变；四柱、pattern、strength、
# useful_gods、dayun 一律未动。
# 604 批：格局成败救应 15 条引文落进数据层（8 条补源L、7 条标概述、cai_po_bi 取全句）。
# 取证（**反向替换法**，比遮蔽法更硬）：把 15 条值**换回 603 改前的旧值**，重算 40 个金标
# 用例的 conclusion 哈希，与 603 落盘时留存的逐例行（scratch/golden_ming_before.json）
# 对拍——**逐例相同 40／不同 0**⇒ 漂移全部落在那 15 个引文串上，判据与读数一字未动。
# 格局成败 basis 在 `conclusion.pattern_cheng_bai_basis` 字段里，故三例期望值再次变。
# 780 批：仲裁层改名实（tiaohou_pattern_conflict → tiaohou_fuyi_conflict、
# pattern_perspective → fuyi_perspective），并补佐神参比。**只改键名与文案**，
# 四柱、pattern、strength、useful_gods、dayun 一律未动；三例 conclusion 指纹按实测更新。
# 781 批：BC005 救应路径解结（忌神透且救应透先判「救应成格」），第二例建禄格
# 由「成格」改「救应成格」——评分二分类不变（成子类），四柱/pattern/strength 未动。
# 时间边界正确性批（2026-11-24）：默认交节口径由 day 改 instant；起运岁按交节瞬间取值；
# dayun.approximate 仅在节气时刻回退 Meeus（approx_meeus）时为真，表内 table 实例为 false。
# 取证：三例四柱、pattern、strength、useful_gods 逐格未变（-v 实跑标签与四柱对照）；
# conclusion 指纹漂移来自 dayun 行的 approximate 标记与起运岁瞬间口径，非判读层改动。
# day／instant 两组新旧读数不可比；本指纹为 instant 口径哨兵。
# 规则链修复批（2026-11-25）：B3 dayun 记录新增 start_age_years_decimal／
# start_age_months／start_age_days／start_datetime 四键（旧键值逐项未变）；三例四柱、
# pattern、strength、useful_gods 逐格未变（-v 标签对照），指纹漂移全部来自 dayun 加键。
# 第八百四十六批：与 HEAD 的三盘逐字段核对。仅 dayun 的折算余日、交运时刻
# 及 dayun_liunian 的同期间配对变化。四柱、强弱、格局、喜用保持原值。
CASES = [
    ("1984-02-10 10:00", "男", "甲子 丙寅 甲戌 己巳", "23fd7c440cfc9615"),
    ("1996-11-11 22:00", "男", "丙子 己亥 壬子 辛亥", "63b2094a3e5c58ce"),
    ("1984-12-08 08:00", "女", "甲子 丙子 丙子 壬辰", "ca839b242b4e7a6b"),
]


def _sha(con: dict) -> str:
    return hashlib.sha256(json.dumps(con, ensure_ascii=False, sort_keys=True,
                                     default=str).encode("utf-8")).hexdigest()[:16]


def main() -> int:
    force_utf8_stdio()
    ap = argparse.ArgumentParser(description="八字固定样本回归（四柱 + conclusion 指纹）")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args()
    errs: list[str] = []
    for dt, gender, want_pillars, want_sha in CASES:
        a = analyze(chart("回归", datetime_str=dt, gender=gender))
        got = " ".join((a.get("pillars") or {})[k]["ganzhi"] for k in ("year", "month", "day", "hour"))
        con = a.get("conclusion") or {}
        sha = _sha(con)
        if got != want_pillars:
            errs.append(f"{dt}：四柱 {got} ≠ 期望 {want_pillars}")
        if sha != want_sha:
            errs.append(f"{dt}：conclusion 指纹 {sha} ≠ 期望 {want_sha}")
        if args.verbose:
            print(f"  · {dt} {gender}：{got}｜{con.get('strength')}／{con.get('pattern')}｜{sha}")
    if errs:
        for e in errs:
            print(f"  × {e}")
        print("  → 先判责任方：四柱错查历法/时区；指纹错查哪一格行为变了（golden.py 可给逐字段 diff）")
        return 1
    print(f"  √ 回归：{len(CASES)} 例四柱与 conclusion 指纹全部与登记一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
