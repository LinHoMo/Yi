# -*- coding: utf-8 -*-
"""命·质量门：契约完整性 + 四段冒烟 + 金标准 + **对齐分下限** + **表同步门**。

    python dev_tools/check.py            # 全部检查（含 [7] 分数下限门）
    python dev_tools/check.py --raise    # 把本次实测对齐分登记为新基线（确认改进后才用）
    python dev_tools/check.py --fast     # 跳过 [7] 案例评测（省时；**不作为合入依据**）

⚠ `--fast` 下 **[7] 分数下限门不生效**（照六爻同参数口径）。合入前必须跑一次**不带 --fast**
  的本门，否则 tune/holdout 回退无人拦（SKILL.md）。跳过时本门会在输出里显式写明
  「未生效」，不假装通过。
  （2026-10-13 更正：此处原写「根门 `dev_tools/check.py --full` 才会不带 --fast 跑一遍」，
   而根 `tools/check.py` 已随扁平化删除、本器也从未接受过 `--full`——推荐的是一个不存在
   的命令。同一错误提示还在两处注释里，已一并按实改掉，见 docs/CHANGELOG.md 第一百六十八批。）

分数口径（SKILL.md 铁律三，务必连同分数一起读）：
  [7] 的分数是**古籍案例对齐分**——引擎输出与《穷通宝鉴》《子平真诠》《滴天髓》等
  案例要点的加权一致性（strict 计分模型），用于回归审计，**衡量不了现实命中率**。
  tune **n=61**、holdout **n=298**（769 批扩 5 例后实测；395 批《千里命稿》4 例入册时 276→279，
  其后继续扩样到 298；368 批清例把 278→276 是此前一步；原记「tune n=138、holdout n=532」系 #39
  清出 342 例冗余**前**的口径，新旧不可比——见 docs/EVAL-PLAN.md §1.1 与 §四.4）。
  holdout 集合未参与判据调参。

门槛设计（SKILL.md）：
  · 基线取**实测值**，只准前进不准后退：低于 BASELINE 即判红（范式照六爻
    `liuyao/dev_tools/check.py`）。抬基线走 `--raise`，且必须在
    `docs/CHANGELOG.md` 登记理由；**下调**基线只能改本文件里的字面量（进 git diff、
    进评审），本地覆盖文件一律**不得放宽**（见 `_effective_baseline`）。
  · §四.2「tune 均分无故跌破 95 即视为回归」落在**加权均分**口径上（现行 instant 口径
    tune 100.0 / holdout 100.0（一位小数；864 批实测，n=61/298，holdout 满分 297/298，
    ZC014 98.1）；均 ≥95，AGENTS_TUNE_FLOOR 有机械断言兜着；旧 day 口径 100.0/100.0 见
    BASELINE_DAY_LEGACY；863/864 批把调候与穷通宝鉴案例的 datetime 由 day 反查改为 instant
    反查，此前 instant 读数 95.1/98.9→100.0/99.5 与之后不可比）。
  · **均分只在分母不变时可比（369 批 `BASELINE_N`）**：`BASELINE_N` 锁住登记时的 n，
    n 变小判红（删例凑绿）、n 变大则均分不作门槛（扩样按 §四.2 走绝对量）。
    不绑 n 的后果是**结构性禁止扩样**——均分顶到 100 之后，任何一例不过都会被当回归。
  · tune 旧 day 口径曾 **100.0% 满分饱和**（61/61；395 批入 QL001 后 60→61）；instant
    口径经 863 批反查口径修正后同为 100.0%（61/61）；holdout 经 864 批命例反查修正后
    均分一位小数为 100.0，但**并非满分饱和**（满分 297/298，ZC014 为 98.1）。按
    AGENTS.md §三.4 自引口径，对齐分只作回归哨兵，不得作为现实预测能力证据引用（308 批标注）。
  · 维度层不用百分比当门槛，改用**绝对命中数**（`DIM_HITS` 与 368 批新增的 `FULL_CASES`）：
    当前 holdout 的 pattern 100.0%（53/53；187 批登记时 36/36）／cong_ge **95.0%**（19/20，
    368 批由 13→14、395 批 14→17、其后扩样到 19/20）
    是「满分例数/适用例数」的维度内比值（其余维 N/A 例数按维各异；适用+NA 必须等于 298），
    不是 §四.2 说的「均分」；把它当 95 分线是口径错配。
    `FULL_CASES` 数的是「pct==100 的例数」，专堵**均分四舍五入掩盖余量**：均分打印 100.0 时，
    唯一还看得见余量的就是这一项（当前 holdout 297/298 满分，仅 ZC014 未满分：从格真假）。
    而百分比本身不能当回归门槛——新增案例只涨分母、必然压低百分比，拿它设线等于
    逼人调阈值或拒绝扩样。命中数则单调：引擎回归必压低它，扩案例不会。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import queue
import re
import subprocess
import sys
import threading
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
CORE = Path(__file__).resolve().parents[1] / "core"
for _p in (str(DISC / "scripts"), str(CORE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

# 728 批：`__main__` 的兜底 try 挂在这里**之后**——import 若失败（`core/` 被清、内核没同步、
# 依赖缺），崩在兜底入口之前，`_crash_dump` 根本接不住，控制台只剩一段没人接的 traceback。
# 所以先给一句能照着做的处方，再把异常原样抛出（不吞、不改退出码语义）。
try:
    from yishu_core.gate_kit import eval_metrics, run_step  # noqa: E402
    from yishu_core.runtime import force_utf8_stdio  # noqa: E402
except Exception as _import_e:  # noqa: BLE001 —— 起不来就是起不来，任何异常都要出处方
    print(
        "**门禁自身起不来**：`bazi/core/yishu_core/` 不可用（"
        f"{type(_import_e).__name__}: {_import_e}）\n"
        "  处方：跑 `python kernel/sync_kernel.py --write` 重新分发内核；"
        "若仍失败，看 `kernel/MANIFEST.json` 登记的模块是否在盘。\n"
        "  注意：这次的退出码**不代表**八字科校验结果——门根本没跑起来。",
        file=sys.stderr,
    )
    raise

BASELINE_FILE = DISC / "dev_tools" / "check_baseline.json"   # 本地覆盖（gitignore）
CASES_FILE = DISC / "data" / "cases" / "bazi_classical_cases.json"

# 古籍案例对齐分（加权均分 %，strict）——非预测命中率。
# 时间边界正确性批（2026-11-24）：默认口径由 day（交节日整日切换）改为 instant（交节瞬间
# 分柱）。两套口径读数**新旧不可比**；下表 BASELINE 是现行 instant 口径实测值，
# BASELINE_DAY_LEGACY 保留旧 day 口径历史读数仅作归档，不参与现行判分。
BASELINE = {
    "tune": 100.0,        # n=61  instant 口径实测（2026-12-27 第八百六十三批调候反查修正后）
    "holdout": 100.0,     # n=298 instant 口径实测（2026-12-27 第八百六十四批命例反查修正后；
                          #   一位小数 100.0，实际满分 297/298、ZC014 98.1，见 FULL_CASES）
}
# 旧 day 口径历史读数（整日切换，无古籍明文；§四.4 与 instant 不可比，仅归档不判分）。
BASELINE_DAY_LEGACY = {"tune": 100.0, "holdout": 100.0}
AGENTS_TUNE_FLOOR = 95.0  # SKILL.md 的均分硬下限；BASELINE 必须严于它

# 均分基线的**分母锁定**（369 批）：AVG 只在「分母没变」时可比。
# 为什么必须绑 n：均分是「满分例数／适用例数」的加权平均，一旦扩样（n 变大），
# 新例哪怕全错也会压低均分——此时拿旧基线判红，等于**结构性禁止扩样**，
# 与 AGENTS.md §四.2「扩样按绝对命中数当门槛」正相反。367 批把基线抬到 100.0 后
# 这个洞变成硬阻塞：任何一例不过就红，扩样永远合不进来。
# 口径：n < 登记值 → 判红（分母缩水＝删案例凑绿，最省力的作弊路）；
#       n > 登记值 → 均分**不可比**，只报 NOTE，门槛交给 DIM_HITS 与 FULL_CASES
#                    （两者都是绝对量，扩样不会压低它们）；
#       n = 登记值 → 照旧按均分判。改本表须与 BASELINE 同批改并登记 CHANGELOG。
BASELINE_N = {"tune": 61, "holdout": 298}

# 维度绝对命中数下限（= evaluate.py 明细里的「满分例数」；n/a 例不进分母故不影响本数）
DIM_HITS = {
    # 733 批：tune 侧 `pillars` 有适用例（满分 1/1）却一直没下限——`set(want) | seen` 会把它列出来
    # 但只打印「本次未设下限」，回落不判红。补下限＝实测值（§四.2 只准前进）。
    # `pattern`／`shensha`／`dayun` 在 tune 的适用例是 0，故不设（一有适用例，新门会抓）。
    # instant 口径实测（2026-11-24；864 批命例反查修正后 holdout 的 pillars/ten_gods/
    # hidden_stems 回到满 232/213/213）；旧 day 口径命中数见 CHANGELOG，两套不可比。
    "tune": {"tiaohou": 60, "ten_gods": 1, "hidden_stems": 1, "cong_ge": 1, "pillars": 1},
    "holdout": {"pillars": 232, "tiaohou": 51, "pattern": 53, "cong_ge": 19,
                "ten_gods": 213, "hidden_stems": 213, "shensha": 5},
}
# 旧 day 口径（交节日整日切换）历史归档值——`metric_semantics=day/legacy`，取自 679fe07:
# bazi/dev_tools/check.py 逐字抄录。**仅供历史对照，不参与现行判分**：与上表 instant 口径
# （交节瞬间分柱）边界不同，两套命中数新旧不可比；下调部分是 instant 口径下交节窗附近案例
# 落入「不可判定/冲突子集」所致，**不是性能提升或保持**。本字面量无任何门读取，仅作沿革留痕。
DIM_HITS_DAY_LEGACY = {
    "tune": {"tiaohou": 60, "ten_gods": 1, "hidden_stems": 1, "cong_ge": 1, "pillars": 1},
    "holdout": {"pillars": 232, "tiaohou": 51, "pattern": 53, "cong_ge": 19,
                "ten_gods": 213, "hidden_stems": 213, "shensha": 5},
}
# 满分例数下限（368 批新增）：**专门堵「均分四舍五入掩盖余量」这个洞**。
# 为什么需要它：holdout 现在打印 100.0%（=99.99x），可仍有例不满分——一个回落只要不足以
# 把均分压过 99.95，就会**完全静默**。本仓已有两次同型事故（第一百六十八批丢 214 例、
# 365 批一个恒真新维度静默长出，均分都是一位未动），故把「满分例数」也写成绝对量下限。
# 只数 pct==100 的例：新增案例只涨分母、不会压低它（§四.2 同口径）。
FULL_CASES = {
    "tune": 61,
    "holdout": 297,
}
# 旧 day 口径（交节日整日切换）历史归档值——`metric_semantics=day/legacy`，取自 679fe07:
# bazi/dev_tools/check.py 逐字抄录。**仅供历史对照，不参与现行判分**：与上表 instant 口径
# （交节瞬间分柱）边界不同，两组读数新旧不可比，不得据此判升降或回填现行门槛。
# 现行 instant 实测见上；本字面量无任何门读取，仅作沿革留痕。
FULL_CASES_DAY_LEGACY = {"tune": 61, "holdout": 297}
# 737 批：每个维度的**适用例数**也只准增。`full` 是绝对命中数，`applicable` 是这只尺子
# 实际量了多少例——尺子悄悄变短（比如某维从 60 适用掉到 30），命中数照样够，但结论的
# 底变薄了，`rate` 也会因为适用例变多而被稀释。登记时逐维记下，改小即红、改大要同批改。
DIM_APPLICABLE = {
    "tune": {"tiaohou": 60, "ten_gods": 1, "hidden_stems": 1, "cong_ge": 1, "pillars": 1},
    "holdout": {"pillars": 232, "tiaohou": 51, "pattern": 53, "cong_ge": 20,
                "ten_gods": 213, "hidden_stems": 213, "shensha": 5},
}

# [44] 覆盖水位（第六百九十四批）：干净克隆（`HEAD`）上的本门是**绿的**——它只跑 2 个老测试，
# 而 `references/` 与 `tests/` 的 100+ 份新件没进版本库时，一个门都不报。694 批实测那份克隆：
# 检视面从 120 份文档／775 条可验（本机）掉到 11 份／170 条，`check.py` 仍 EXIT=0。
# 故把"检视面"钉成下限：份数跌破登记值即红，让缺口显形，而不是静默变绿。
# 下限留 2 份头寸（新增只涨不跌，删减/缺件才触线）；只准前进（§四.2）。
FLOOR_REFS = 173  # 753 批：补「已封死台账」与「待裁清单」两份（棘轮只准前进）
# 814 批：变更原因 = 804/809 新增原生测试入库；按磁盘实算 tests 171 个上调（棘轮只准前进，§四.2）。
FLOOR_TESTS = 181  # 含从格书证、正官先后、千里建禄三份原生回归
# tiaohou 下限沿革：30／19（扁平化带入的陈旧字面量）→ 60／51（按实测上调）→ 60／**53**
# （367 批：校正 MT042/MT046 两份写错的期望后，该维 holdout 满分数 51→53，下限随实测同升，
# 依 §四.2「只准前进」）→ 60／**51**（368 批：清例删掉 MT529／MT540 两份重复考点，
# 该维适用数 53→51，**分母同步缩小**故下限随之下调 2——删掉的两例原本就是满分例，
# 这不是放宽：同批 cong_ge 下限由 13 抬到 14，满分例数下限新立为 275/276）。
# 注意 51/51 是**该维命中数**，不等于"引擎在调候上全对"：全库 120 格里仍有未引满的格
# （覆盖率读数见 EVAL-PLAN 步 6），此处只数带书证的 51 例。
# tiaohou 下限原为 tune 30／holdout 19（扁平化提交 e2c77ad 带入，此后语料扩样但
# 该两格从未回头改）——实测满分数已是 60／51，即**下限只压着实测的 50%／37%**：
# 该维静默丢掉一半（holdout 丢 32/53）也不会判红，正是本门要防的静默盲区。
# 其余各维下限均与实测齐平（pillars 232/232、pattern 53/53（308 批由 29 抬上，扩样后到 53）、
# cong_ge 19/20（下限按命中数 19）、ten_gods 213/213、hidden_stems 213/213），唯 tiaohou 松弛，故判定为陈旧字面量而非有意留量。
# 按 AGENTS.md §四.2「基线只准前进」上调至实测值，与其余各维同口径（下限=实测满分数）。
# ten_gods／hidden_stems 的下限是**回填存活线**（2026-10-13 第一百六十八批补）：
# 这两维由书载四柱机械派生回填（AGENTS.md §三.4 定义式例外），214 例带键。曾经
# 语料被回填**后**的版本在一次 git 还原中静默丢失、回到回填前版本，而本门全程绿——
# 因为均分 97.578（无此两维）与 97.638（有）都四舍五入成 97.6，两维的 N/A 不进分母，
# 于是一次「少 214 例 × 24 权重」的静默盲区在分数上完全不可见。命中数是绝对量：
# 键丢了 → applicable=0 → full=0 < 下限 → 判红。这才是「回填有没有活着」的机械证据。
# shensha／dayun 的空档原先只有「不设假下限」一句注（第一百六十九批前的原话），
# 该批起改为：shensha 由**书证回填 5 例**（全库 338 例以引擎神煞基名 19 项机械抽自
# core/yishu_core/shensha.py、扫 source_quote+note，命中者全部回填：MT521 书作「羊刃」
# 《穷通宝鉴》论庚·八月「且见羊刃…名为羊刃驾杀」；ZP006/ZP007/ZP031/MT550 书作异名
# 「阳刃」＝阳干之刃，按同义存引擎名「羊刃」，逐例书证见 scratch/_inject_shensha.py
# 与本批 CHANGELOG；其余 333 例书文 0 处提及神煞名 ⇒ 维持空档）。
# 故 holdout 加 `shensha: 5` 作**回填存活线**——键在 git 还原里静默丢失
# ⇒ applicable 归 0、full 归 0 < 下限 5 → 判红。dayun 仍无可回填（书文明写顺逆／起运
# 实测 0/338），不设假下限；两维的**带期望例数**由 [25] 维度适用数锁双向锁死
# （多了＝未登记回填判红，少了＝回填丢失判红）。
# ⚠ 365 批把 dayun 的「0」升级为三条可重跑读数（[18]⑥ `corpus_gap_check`）：决定性语汇
# 0/338／广义「运」9 例登记／四柱-only 起运仅有空值。故此处**不设下限是对的，不是漏设**：
# 设下限只会逼人拿定义式或占位常数凑 expected（§三.4 禁止），把 12 分变成自证。

# 接线门比对的最小叶子长度。原取 12（只想比整句引文），代价是 nayin_quxiang.json
# 这类「性质名短语库」（227 条叶子全 <12 字、最长 8 字）被 `if not leaves: continue`
# 整份跳过——死语料反而看不见。取 4：四字名相（「从革之金」）已足够特异，不会撞进干支串里；
# 真出现「短串偶合」的假绿，宁可显式登记在 UNWIRED_CORPORA 也不靠拉长阈值来遮。
MIN_LEAF_LEN = 4


ENC_WITNESS: list[str] = []

# 817 批：步级超时查表（秒）。默认帽仍是 `run()` 形参 `timeout=60`（AST 测试在读，
# 不得改成变量或别的数）；本表只覆盖实测需要放宽的步，帽 = standalone 三次实测
# max×1.6~2.0 向上取整，依据见 scratch/batch-entry-817.md 步帽表。调用点显式传入的
# timeout 优先于本表。
STEP_TIMEOUTS: dict[str, int] = {
    # 第九百八十七批：文档活引用自测 standalone 33s，并发编排争用下曾超 60s 判假红；
    # 按 817 批同款口径放宽到 120s，不放宽任何门判据，只让结果不被超时误判。
    "dev_tools/check_doc_refs.py": 120,
    # 805 批上调；817 安静机三次实测 max 23.28s（历史争用时曾 70~95.6s），维持 120s。
    "dev_tools/check_cli_encoding.py": 120,
    # --full 全测面 run_all_tests.py（直接调 run_step，帽在调用点；本表镜像登记备查）；
    # 817 standalone 实测 97.46s，维持 300s。
    "dev_tools/run_all_tests.py": 300,
    # 第八百九十二批：GitHub `checks` 的 2 核 runner 上并发预跑把这步撞穿 60s 帽
    # （3.12/3.13 判红、3.14 恰好过；那次 bz_fast 总耗时 96.0s，平时约 52s）。
    # 本机 16 核 standalone 实测 8.4s，慢机加 12 路预跑争用可达数倍。
    # 仍按 817 批口径只放宽超时、不放宽任何门判据。
    "dev_tools/check_regex_lists.py": 180,
}


def _exec(cmd: list[str], timeout: float = 60) -> tuple[int, str]:
    """纯粹跑一次子进程（不含编码证人）；预计算与正常调用共用。"""
    _gate = next((a for a in cmd if str(a).endswith(".py")), None)
    if _gate in STEP_TIMEOUTS and timeout == 60:
        timeout = STEP_TIMEOUTS[_gate]
    try:
        return run_step(cmd, cwd=DISC, timeout=timeout, python=True)
    except subprocess.TimeoutExpired as _exc:
        return 1, (f"× 步超时（TimeoutExpired）：`{_gate or ' '.join(cmd)}` "
                   f"超过 {timeout}s 未返回；{type(_exc).__name__}: {_exc}")


# 预计算结果：`{argv元组: (rc, out)}`。`_precompute_start()` 用守护线程并发跑只读
# `--selftest` 门并填这里，`run()` 命中即直接取——**纯优化缓存**：未命中就照常起子进程，
# 行为与串行逐字等价。编码证人（ENC_WITNESS）仍在 `run()` 里按主线程原序计算，口径不变。
# 守护线程：即便某次运行早退（fails 非空 return），未消费的预跑线程随进程退出，不阻塞退出。
_PRECOMPUTED: dict[tuple[str, ...], tuple[int, str]] = {}
_PRECOMP_EVENTS: dict[tuple[str, ...], "threading.Event"] = {}


def run(cmd: list[str], timeout: float = 60) -> tuple[int, str]:
    """本门口径：cwd=学科根、默认 60s 超时、argv 前补解释器（实现在内核 gate_kit）。

    805 批：[24] 编码红线逐个冷起子进程跑 `--help`，该步单独上调到 120s，其余步 60s。
    817 批：步帽改由 `STEP_TIMEOUTS` 查表覆盖；`TimeoutExpired` 在本包装器兜底——
    该步判红（rc=1）并在输出里点名门名，不把整条门崩成裸 traceback。捕获只在本包装器；
    `gate_kit.run_step` 仍不捕（706 批登记触发线，见 tests/timeout_margin_test.py）。

    并行批：命中 `_PRECOMPUTED`（只读门已并发跑毕）则跳过子进程直接取 (rc, out)；
    否则照常 `_exec`。编码证人恒在此按原序处理，语义与串行版一致。
    """
    key = tuple(str(c) for c in cmd)
    _prefetched = None
    if key in _PRECOMPUTED:
        _prefetched = _PRECOMPUTED[key]
    elif key in _PRECOMP_EVENTS:
        # 预跑线程仍在算这一门：等它完成（守护线程异常时回退现场重跑）。
        _PRECOMP_EVENTS[key].wait()
        _prefetched = _PRECOMPUTED.get(key)
    if _prefetched is not None:
        _rc, _out = _prefetched
    else:
        _gate = next((a for a in cmd if str(a).endswith(".py")), None)
        if _gate in STEP_TIMEOUTS and timeout == 60:
            timeout = STEP_TIMEOUTS[_gate]
        try:
            _rc, _out = run_step(cmd, cwd=DISC, timeout=timeout, python=True)
        except subprocess.TimeoutExpired as _exc:
            _rc, _out = 1, (f"× 步超时（TimeoutExpired）：`{_gate or ' '.join(cmd)}` "
                            f"超过 {timeout}s 未返回；{type(_exc).__name__}: {_exc}")
    witness = None
    try:
        import importlib.util as _iu
        _path = str(DISC / "dev_tools" / "check_cli_encoding.py")
        _sp = _iu.spec_from_file_location("enc_witness", _path)
        if _sp is None or _sp.loader is None:
            raise RuntimeError("载不进门：『" + _path + "』")
        _mod = _iu.module_from_spec(_sp)
        _sp.loader.exec_module(_mod)
        witness = _mod.witness
    except Exception as _e:
        ENC_WITNESS.append("编码证人自身没跑成：" + type(_e).__name__ + ": " + str(_e)[:90])
    if witness is not None:
        _nm = next((a for a in cmd if str(a).endswith(".py")), str(cmd[-1]))
        _w = witness(_nm, _out or "")
        if _w:
            ENC_WITNESS.append(_w)
    return _rc, _out


def _precompute_start(cmds: list[list[str]], max_workers: int = 12) -> None:
    """启动守护线程并发预跑只读门子进程（非阻塞），结果写入 `_PRECOMPUTED`。

    与主流程重叠执行：`run()` 遇某一门时若其预跑未完成，`_PRECOMP_EVENTS[key].wait()`
    等它即可。守护线程失败不阻塞退出，由 `run()` 现场重跑兜底。
    """
    if os.environ.get("YI_NO_PRECOMPUTE"):
        return  # 逃生阀/对照基准：完全不预跑，退化为原串行行为
    task_q: "queue.Queue" = queue.Queue()
    for c in cmds:
        key = tuple(str(x) for x in c)
        if key in _PRECOMPUTED or key in _PRECOMP_EVENTS:
            continue
        _PRECOMP_EVENTS[key] = threading.Event()
        task_q.put((key, list(c)))
    n = task_q.qsize()

    def _worker():
        while True:
            try:
                key, c = task_q.get_nowait()
            except queue.Empty:
                return
            res = None
            try:
                res = _exec(c, 60)
            except Exception:  # noqa: BLE001
                res = None
            _PRECOMPUTED[key] = res  # dict 赋值在 CPython 下原子，无需锁
            _PRECOMP_EVENTS[key].set()

    for _ in range(max(1, min(max_workers, n))):
        threading.Thread(target=_worker, daemon=True).start()


def _precompute_join() -> None:
    """等待全部已登记的预跑线程完成（供需要「全树静止」的全树扫描门之前调用）。"""
    for _ev in list(_PRECOMP_EVENTS.values()):
        _ev.wait()


def _effective_baseline() -> dict:
    """BASELINE 与本地覆盖文件合并——**覆盖文件只准抬，不准降**（防"调绿"）。"""
    merged = dict(BASELINE)
    if not BASELINE_FILE.exists():
        return merged
    local = json.loads(BASELINE_FILE.read_text(encoding="utf-8"))
    for key, value in local.items():
        floor = BASELINE.get(key)
        if floor is None:
            # 735 批：覆盖文件只认 `BASELINE` 里登记过的键。`--raise` 曾把 `measured` 里的
            # `_note`（"n≠登记，均分未登记"）一并写进覆盖文件，`merged` 里就多出一个
            # 无下限的键——它不影响判据，但让"这份覆盖到底改了什么"变得说不清。
            raise SystemExit(
                f"× {BASELINE_FILE.name} 里出现 `{key}`——`BASELINE` 没有这个键。"
                f"覆盖文件只许覆盖已登记基线键，别夹带元信息。")
        if isinstance(floor, (int, float)) and isinstance(value, (int, float)) \
                and value < floor:
            raise SystemExit(
                f"× {BASELINE_FILE.name} 把 {key} 基线从登记值 {floor} 降到 {value}——"
                f"本地覆盖文件不得放宽门槛。要下调基线：改本文件字面量（进 git diff）"
                f"并在 docs/CHANGELOG.md 登记理由。")
        merged[key] = value
    return merged


def _leaf_strings(obj) -> list[str]:
    """语料 JSON → 全部叶子字符串（跳过 _meta：元信息本就不进报告）。"""
    if isinstance(obj, dict):
        return [s for k, v in obj.items() if k != "_meta" for s in _leaf_strings(v)]
    if isinstance(obj, list):
        return [s for v in obj for s in _leaf_strings(v)]
    return [obj] if isinstance(obj, str) else []


# 已知「数据已入库、叙述层未接线」的语料：如实登记而不是静默跳过（SKILL.md
# 「任何 0 结果都要先确认不是路径解析错了」的反面——0 命中必须有名有姓地说出来）。
# 列在这里的文件一旦真的接上（命中 >0），本门**反而判红**并要求把它从表里摘掉，
# 于是这张表不会烂成「永久豁免清单」。
# ⚠️ 2026-10-09f 更新：nayin_quxiang.json 已在 narrate.py 接线（只作旁证展示、不计格不评分），
# 从 UNWIRED_CORPORA 摘除——若本门 [8] 再报它 0 命中，说明接线回归，必须立刻修。
UNWIRED_CORPORA = {
    # 当前无未接线语料（nayin_quxiang.json 已落地 2026-10-09f）。
    # 新缺口登记格式："文件名": "接线方案出处 / 待办事项",
}


def _valid_percentage(value) -> bool:
    """只有闭区间内的 JSON 数值有效，排除布尔值、NaN 和无穷大。"""
    return type(value) in (int, float) and 0 <= value <= 100


def _alignment_floor(baseline: dict, fails: list[str], measured: dict,
                     fast: bool = False) -> None:
    """[7] 对齐分下限：加权均分 + 维度绝对命中数，两条各判一次（口径见模块 docstring）。"""
    print("\n[7] 古籍案例对齐分下限（strict 加权均分 + 维度命中数；非现实预测命中率）")
    if fast:
        # 不静默跳过：跳过必须写成「未生效」，否则 --fast 的门长得像全绿的门。
        print("  × 本次带 --fast：**分数下限未跑**，[7] 未生效——"
              "合入前请重跑不带 --fast 的 python dev_tools/check.py")
        return
    splits_ids: dict = {}
    if CASES_FILE.is_file():
        splits_ids = json.loads(CASES_FILE.read_text(encoding="utf-8")).get("splits") or {}
    for split in ("tune", "holdout"):
        ids = splits_ids.get(split) or []
        if not ids:
            # 空集合没有分数，也就无从证明「不低于基线」——如实判红而不是跳过：
            # 否则「删案例来凑绿」这条最省力的路永远是绿的。
            fails.append(f"{split} 分集合为空（n=0）：无分数可与基线比对，"
                         f"禁止用清空案例集的方式过门")
            print(f"  × {split} n=0 → 无法比对基线")
            continue
        m = eval_metrics(split, eval_file=f"eval_{split}.json", cwd=DISC, model_key=None)
        if m.get("error"):
            fails.append(f"{split} 评测未跑成：{str(m['error'])[:200]}")
            print(f"  × {split} 评测失败：{str(m['error'])[:120]}")
            continue
        avg, n = m.get("avg"), m.get("n")
        floor = baseline[split]
        base_n = BASELINE_N.get(split)
        # 736 批：分母要三方对账（splits 登记例数 = 实评 n = BASELINE_N）。
        # `eval_metrics` 只读本次私有报告，n 不会拿旧值冒充；但 `splits` 里若有指向
        # 不存在案例的孤儿 id，评测会静默跳过它——n 比登记少，而 `n < BASELINE_N`
        # 的判红文案会把它说成"删例"。差在这里，责任方就分得清。
        n_ids = len(ids)
        if type(n) is not int:
            fails.append(f"{split} 本次报告缺少有效实评分母")
            continue
        if n is not None and n != n_ids:
            fails.append(f"{split} 分母对不上：splits 登记 {n_ids} 例、实评 {n} 例——"
                         f"splits 与 cases 不同步（孤儿 id 会被静默丢弃），先跑台账核对"
                         f"（`--reconcile`）或核 examples")
            print(f"  × {split} 分母对不上：splits {n_ids} vs 实评 {n}")
            continue
        if base_n is not None and n is not None and n < base_n:
            print(f"  × {split} 分母缩水 n={n}（登记 {base_n}）——不得用删案例的方式过门")
            fails.append(f"{split} 分母由登记的 {base_n} 缩到 {n}：删例属口径变更，"
                         f"须同批改 BASELINE_N 并登记 CHANGELOG，不得静默缩水")
            continue
        if not _valid_percentage(avg):
            fails.append(f"{split} 均分 avg 必须是 [0, 100] 内的有限数值")
            continue
        rows = m.get("rows")
        if not isinstance(rows, list) or len(rows) != n:
            fails.append(f"{split} 本次报告缺少逐例明细或条数与实评 n={n} 不符")
            continue
        if any(not isinstance(r, dict) or not _valid_percentage(r.get("pct")) for r in rows):
            fails.append(f"{split} 逐例 pct 必须是 [0, 100] 内的有限数值")
            continue
        grew = base_n is not None and n is not None and n > base_n
        if grew:
            # 扩样：均分与登记值不可比，不作门槛（§四.2）。绝对量门槛照跑。
            print(f"  √ {split} 加权均分 {avg}%（n={n} > 登记 {base_n}：**扩样，均分不可比**，"
                  f"本项不作门槛；门槛见 DIM_HITS／满分例数）")
            measured.setdefault("_note", {})[split] = f"n={n}≠{base_n}，均分未登记"
        else:
            measured[split] = avg
            ok = avg >= floor - 1e-9
            print(f"  {'√' if ok else '×'} {split} 加权均分 {avg}%（n={n}，基线 ≥{floor:g}）")
            if not ok:
                fails.append(f"{split} 对齐分均分 {avg} 低于基线 {floor}（n={n}；"
                             f"分数是古籍案例对齐分，非预测率——铁律三）")
                continue
        dims = m.get("dims")
        if not isinstance(dims, dict) or not dims:
            fails.append(f"{split} 本次报告缺少维度明细")
            continue
        want = DIM_HITS.get(split) or {}
        registered = DIM_APPLICABLE.get(split) or {}
        seen = set(registered) | set(dims)
        for dim in sorted(set(want) | seen):
            cell = dims.get(dim)
            if not isinstance(cell, dict):
                cell = {}
            full, applicable, rate = cell.get("full"), cell.get("applicable"), cell.get("rate")
            if type(applicable) is not int:
                fails.append(f"{split}/{dim} 本次报告缺少维度或适用例数")
            elif not 0 <= applicable <= n or type(full) is not int or not 0 <= full <= applicable:
                fails.append(f"{split}/{dim} 满分或适用例数无效 {full}/{applicable}（n={n}）")
            elif dim in want and applicable == 0:
                fails.append(f"{split}/{dim} 有 DIM_HITS 下限但适用例数为 0（幽灵下限）")
            elif dim in want:
                need = want[dim]
                reg_app = registered.get(dim)
                if reg_app is None:
                    fails.append(f"{split}/{dim} 未登记 DIM_APPLICABLE 适用例数")
                if reg_app is not None and applicable != reg_app:
                    if applicable < reg_app:
                        fails.append(f"{split}/{dim} 适用例数缩水 {applicable} < 登记 {reg_app}——"
                                     f"尺子变短，命中数够也不能算过门")
                    else:
                        fails.append(f"{split}/{dim} 适用例数 {applicable} > 登记 {reg_app}——"
                                     f"扩样稀释 `rate`，要同批改 DIM_APPLICABLE 并登记 CHANGELOG")
                hit_ok = full is not None and full >= need
                print(f"      · {dim:<13s} 满分 {full}/{applicable}（{rate}%）"
                      f"下限 ≥{need} {'√' if hit_ok else '×'}")
                if not hit_ok:
                    fails.append(f"{split}/{dim} 绝对命中数 {full} 低于下限 {need}"
                                 f"（适用 {applicable} 例）")
            elif applicable or dim in registered:
                fails.append(f"{split}/{dim} 适用 {applicable} 例却没有 DIM_HITS 下限")

        # 满分例数（368 批）：均分四舍五入到 100.0 时，唯一还能看见余量的读数是这个。
        if rows:
            perfect = sum(1 for r in rows if r["pct"] >= 100.0 - 1e-9)
            need_full = FULL_CASES.get(split)
            if need_full is None:
                print(f"      · 满分例数 {perfect}/{len(rows)} —— 本次未设下限")
            else:
                ok_full = perfect >= need_full
                print(f"      · 满分例数 {perfect}/{len(rows)}（下限 ≥{need_full}）"
                      f"{'√' if ok_full else '×'}")
                if not ok_full:
                    fails.append(f"{split} 满分例数 {perfect} 低于下限 {need_full}"
                                 f"（n={len(rows)}）：有案例回落但均分被四舍五入掩盖")
            below = sorted((r for r in rows if r["pct"] < 100.0 - 1e-9), key=lambda r: r["pct"])
            for r in below[:5]:
                lost = [f"{k}:{v[0]}/{v[1]}" for k, v in (r.get("dims") or {}).items()
                        if v[1] and v[0] < v[1]]
                print(f"      · 未满分 {r.get('id')} {r.get('pct')}%"
                      f"（{'；'.join(lost) if lost else '—'}）")
            if len(below) > 5:
                print(f"      · …另有 {len(below) - 5} 例未满分（合计 {len(below)} 例）")

def coverage_floor_fails(refs_n: int, tests_n: int, floor_refs: int,
                          floor_tests: int) -> list[str]:
    """[44] 覆盖水位的判据本体（拆出来是为了让新门能拿负例自证，见 694 批）。"""
    fails: list[str] = []
    if refs_n < floor_refs:
        fails.append(f"references/ 只剩 {refs_n} 份，低于登记下限 {floor_refs}"
                     f"——检视面被静默削薄（书证/死链/索引门都会随之变松）")
    if tests_n < floor_tests:
        fails.append(f"tests/ 只剩 {tests_n} 个测试，低于登记下限 {floor_tests}"
                     f"——门只看几个老测试就报绿（克隆态正是这种绿）")
    return fails


class _Tee:
    """707 批：stdout 同时落 `scratch/` 下的运行日志。

    706 批证明了一个真问题：任何一步超时（或任何异常）会让 `check.py` 以 traceback 崩掉，
    而**前面所有小节的 √ 与读数随崩栈一起消失**，读的人只能全文重跑。这里把输出旁路落盘，
    崩了也看得见"崩在第几步、前面哪几节已经过了"。
    """

    def __init__(self, stream, path):
        self._stream = stream
        self._path = path
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._fh = open(path, "w", encoding="utf-8", errors="replace")
            # 713 批：日志第一行写明"哪一次运行"。没有这行时，断掉/被并发截断的旧日志
            # 与本次运行**长得一样**，读的人分不出"这是刚跑的还是上次剩下的"。
            import datetime as _dt
            import os as _os
            _now = _dt.datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")
            self._fh.write(f"# run pid={_os.getpid()} start={_now} log=_check_run.log\n")
            # 769 批：运行头立刻落盘。此前要等第一次 `write()` 才 flush，`[46]` 全测面
            # 并发读日志的测试会撞进「文件已截断、头还在缓冲区」的窗口（实测偶发红一次）。
            self._fh.flush()
        except OSError:
            self._fh = None

    def write(self, s):
        try:
            self._stream.write(s)
        finally:
            if self._fh is not None:
                try:
                    self._fh.write(s)
                    self._fh.flush()
                except (OSError, ValueError):
                    self._fh = None
        return len(s)

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _crash_dump() -> None:
    """707 批：崩栈落 `scratch/`，别让它只活在控制台里；709 批补一句「末小节」。

    753 批：`YI_CRASH_DISC` 可把三处留存整体改指别处——**只为测试自证**用。判据
    `crash_survival_test` 原先读盘上三份真实产物，于是它只在「刚崩过一次」时成立，
    之后任何一处被别的进程重写就假红（实测：克隆崩溃与主仓崩溃交替污染）。给了
    这个开关，测试就自己制造一次崩溃、三份都落临时目录，与盘上状态彻底解耦。
    """
    import traceback
    import os as _os
    try:
        disc = Path(_os.environ["YI_CRASH_DISC"]) if _os.environ.get("YI_CRASH_DISC") else DISC
        last = _last_section()
        path = disc / "scratch/_check_crash.txt"
        # 718 批：三处留存"写失败"以前是 `except OSError: pass`——只剩一句猜（磁盘满／权限／
        # 路径被占用）。改成把失败**记成病历**：落进 stderr，并写进那些**写成了的**副本末尾
        # （`# 留存缺口：<处>=<异常类型>`），这样哪怕只有一处落地也看得见哪几处没写成。
        gaps: list[str] = []
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as _e:
            gaps.append(f"scratch={type(_e).__name__}")
        # 714 批：崩栈也写运行身份，与日志首行的 `# run pid=` 对上——两次崩溃前后脚发生时，
        # 读的人能一眼看出"这份崩栈是哪一次跑的"，而不是猜。
        import datetime as _dt
        _now = _dt.datetime.now().astimezone().strftime("%Y-%m-%dT%H:%M:%S%z")
        head = f"# crash pid={_os.getpid()} start={_now}\n"
        body = head + f"末小节：{last}\n\n" + traceback.format_exc()
        try:
            path.write_text(body, encoding="utf-8")
        except OSError as _e:
            gaps.append(f"scratch={type(_e).__name__}")
        # 715 批：`scratch/` 按 710 批的结论"能随手清"，清了崩栈现场就一起消失。
        # 再往系统临时目录留一份（AGENTS §二.1 允许跨科只读探针把产物落临时目录；
        # 落仓库外的临时目录也不进 write_sites 的登记面）。
        import tempfile as _tf
        try:
            # 753 批：镜像名加**本检出的指纹**。原先是全局固定名（同机所有检出共用一个），
            # 于是同一台机器上任何一份克隆崩一次，都会覆盖别的检出的那份——
            # 实测后果：干净克隆里跑 pytest 崩在 [35]，主仓库的 `crash_survival_test`
            # 读到别人的 pid，判「三处不同源」假红。指纹只取 `DISC` 路径的 sha1 前 8 位，
            # `DISC` 不进镜像名本身，故不会把镜像落回学科目录（715 批的口径不变）。
            import hashlib as _hl
            tag = _hl.sha1(str(disc).encode("utf-8")).hexdigest()[:8]
            mirror = Path(_tf.gettempdir()) / f"bazi_last_crash_{tag}.txt"
            mirror.write_text(body, encoding="utf-8")
        except OSError as _e:
            mirror = None
            gaps.append(f"temp={type(_e).__name__}")
        if mirror is not None:
            print(f"崩栈副本：{mirror}", file=sys.stderr)
        # 716 批：再往 `logs/` 留一份**跨次累积**的账（`logs/` 整目录 gitignore、且是死链门
        # RUNTIME_DIRS 的既有豁免目录）。`scratch/` 与系统临时目录都可能被清，`logs/` 是仓库里
        # 唯一"允许留产物又不脏树"的地方。崩栈很少发生，所以这里是**追加**——但追加必须有界，
        # 超过 KEEP_BYTES 就只留最后 KEEP_ENTRIES 条。
        # 719 批：缺口行必须落在**自己那一块里面**（`# ---` 之前）。718 版把它们追加在分隔符之后，
        # 于是下一块的头就变成缺口行——⑥「每块以 `# crash pid=` 开头」会因此判红。这里先把
        # 已发生的缺口（scratch／temp）拼进块内，再写留档。
        try:
            ledger = disc / "logs" / "check_crash.log"
            ledger.parent.mkdir(parents=True, exist_ok=True)
            inner = ("# 留存缺口：" + "、".join(gaps) + "\n") if gaps else ""
            entry = body.rstrip() + "\n" + inner + "# ---\n"
            prev = ledger.read_text(encoding="utf-8", errors="replace") if ledger.is_file() else ""
            merged = prev + entry
            if len(merged.encode("utf-8")) > 64 * 1024:
                blocks = [b.strip() for b in merged.split("# ---") if b.strip()]
                merged = "\n# ---\n".join(blocks[-3:]) + "\n# ---\n"
            ledger.write_text(merged, encoding="utf-8")
        except OSError as _e:
            gaps.append(f"logs={type(_e).__name__}")
        if gaps:
            note = "# 留存缺口：" + "、".join(gaps) + "\n"
            print(f"崩栈留存失败：{'、'.join(gaps)}", file=sys.stderr)
            # 719 批：留档自己已经用 `inner` 把缺口写进块内了，这里**不再**往它末尾追加——
            # 追加会落在 `# ---` 之后，变成一块"只有缺口行"的假块（实测末块首行就是缺口行）。
            for carrier in (path, mirror):
                try:
                    if carrier is not None and Path(carrier).is_file():
                        with open(carrier, "a", encoding="utf-8", errors="replace") as _fh:
                            _fh.write(note)
                except OSError as _e:
                    # 缺口行没投递出去，也必须有人知道——别让"看得见的缺口"只剩文件里那份。
                    gaps.append(f"carrier={type(_e).__name__}")
                    print(f"崩栈缺口未投递：{carrier}（{type(_e).__name__}）", file=sys.stderr)
    except OSError as _e:
        # 727 批：链头自己崩了也不许静默——`except OSError: pass` 会让"崩栈一个字都没写出来"
        # 这件事没有任何痕迹（喊"崩了"的只有 traceback，而 traceback 正在打给控制台）。
        print(f"崩栈链断：{type(_e).__name__}", file=sys.stderr)


def _last_section() -> str:
    """709 批：从旁路日志里取最后一个 `[N] …` 小节标题。

    崩栈只写 traceback 的话，读的人还得自己去翻日志对时序；抄一行过来，一眼就看出断在哪儿。
    """
    try:
        log = DISC / "scratch/_check_run.log"
        if not log.is_file():
            return "（尚未进入任何小节）"
        for line in reversed(log.read_text(encoding="utf-8", errors="replace").splitlines()):
            s = line.strip()
            if s.startswith("[") and "]" in s and s[1].isdigit():
                return s[:120]
    except Exception:  # 727 批：取末小节只是"附注"，任何异常都不许把崩栈本身顶掉
        pass
    return "（尚未进入任何小节）"


def main() -> int:
    force_utf8_stdio()
    sys.stdout = _Tee(sys.stdout, DISC / "scratch" / "_check_run.log")
    # 708 批：复位。上次崩过留下的崩栈文件（`scratch/` 下）不许跨到这一次——否则跑通之后它还在，
    # 读的人一看就以为"又崩了"（陈旧崩栈＝假事实）。
    _stale_crash = DISC / "scratch/_check_crash.txt"
    try:
        if _stale_crash.exists():
            _stale_crash.unlink()
    except OSError:
        pass
    ap = argparse.ArgumentParser(description="八字科质量门")
    ap.add_argument("--raise", dest="raise_baseline", action="store_true",
                    help="把本次实测 tune/holdout 均分写入本地基线文件（仅在确认改进后使用；"
                         "维度命中数下限 DIM_HITS 不在 --raise 范围内，改它要走代码字面量 + CHANGELOG 登记）")
    ap.add_argument("--fast", action="store_true",
                    help="跳过 [7] 案例评测——**跳过即分数下限不生效**，"
                         "输出里会显式写明「未生效」，不假装通过")
    ap.add_argument("--full", action="store_true",
                    help=f"含 [46] 全测面（tests 下限 {FLOOR_TESTS} 个 *_test.py 并发跑）；CI 与发版必开")
    args = ap.parse_args()
    fails: list[str] = []
    measured: dict[str, float] = {}

    # SKILL.md 的均分硬下限是「登记基线不得被调到 95 以下」的机械兜底：
    # 有人把 BASELINE["tune"] 改小凑绿时，这里先红，不用等分数跑出来。
    if BASELINE["tune"] < AGENTS_TUNE_FLOOR:
        fails.append(f"BASELINE['tune']={BASELINE['tune']} 低于 SKILL.md "
                     f"的 tune 均分硬下限 {AGENTS_TUNE_FLOOR}")

    required = [
        "SKILL.md",
        "scripts/chart.py",
        "scripts/analyze.py",
        "scripts/narrate.py",
        "scripts/render.py",
        "data/verdicts.json",
        "data/tiaohou_quotes.json",
        "data/ditian_sui.json",
        "dev_tools/check.py",
        "dev_tools/golden.py",
        "dev_tools/sync_tiaohou_engine.py",
        "dev_tools/diff_tiaohou_vs_head.py",
        "data/rules/rule_registry.json",
    ]
    for rel in required:
        if not (DISC / rel).exists():
            fails.append(f"缺 {rel}")
    print("[0] 契约文件", "√" if not fails else "×")

    # 并行批：先把只读 `--selftest`／`--check` 门并发跑毕（结果由 run() 记忆化命中）。
    # 有依赖的 prelude（chart→analyze→narrate）、写盘门（[50] --recompute 写 data/sources）、
    # [8] 语料接线、[43] 四库重算、[46] 全测面保持原序，不进预计算。
    _precompute_start([
        ["dev_tools/golden.py", "verify"],
        ["dev_tools/regression.py"],
        ["dev_tools/eval_selftest.py"],
        ["dev_tools/sync_tiaohou_engine.py", "--check"],
        ["dev_tools/build_tiaohou.py", "--check"],
        ["dev_tools/build_dts_corpus.py", "--check"],
        ["dev_tools/check_source_readings.py", "--selftest"],
        ["dev_tools/check_doc_refs.py", "--selftest"],
        ["dev_tools/check_rule_registry.py", "--selftest"],
        ["dev_tools/check_case_isolation.py", "--selftest"],
        ["dev_tools/sync_nayin_engine.py", "--check", "--selftest"],
        ["dev_tools/check_dim_surface.py", "--selftest"],
        ["dev_tools/verdict_audit.py", "--selftest"],
        ["dev_tools/check_case_pillars.py", "--selftest"],
        ["dev_tools/check_dayun_cases.py", "--selftest"],
        ["dev_tools/check_hidden_stems.py", "--selftest"],
        ["dev_tools/check_pillar_laws.py", "--selftest"],
        ["dev_tools/check_feedback.py"],
        ["dev_tools/check_case_dupes.py", "--selftest"],
        ["dev_tools/check_determinism.py", "--selftest"],
        ["dev_tools/check_cli_encoding.py", "--selftest"],
        ["dev_tools/check_dim_lock.py", "--selftest"],
        ["dev_tools/check_regex_lists.py", "--selftest"],
        ["dev_tools/check_layer_contract.py", "--selftest"],
        ["../kernel/sync_kernel.py", "--selftest"],
        ["../kernel/sync_solar_terms.py", "--selftest"],
        ["../devkit/sync_devkit.py", "--selftest"],
        ["dev_tools/check_xiang.py", "--selftest"],
        ["dev_tools/check_expected_coverage.py", "--selftest"],
        ["dev_tools/check_case_quotes.py", "--selftest"],
        ["dev_tools/check_expected_transcription.py", "--selftest"],
        ["dev_tools/check_warnings_lineage.py", "--selftest"],
        ["dev_tools/check_time_input.py", "--selftest"],
        ["dev_tools/check_source_provenance.py", "--selftest"],
        ["dev_tools/check_level_boundary.py", "--selftest"],
    ])

    code, out = run(["scripts/chart.py", "--datetime", "1990-05-20 10:30", "--gender", "男", "-o", "scratch/chart.json"])
    if code != 0:
        fails.append("chart 冒烟失败")
        print(out)
    else:
        print("[1] chart 冒烟 √")

    code, out = run(["scripts/analyze.py", "scratch/chart.json", "-o", "scratch/analyze.json"])
    if code != 0:
        fails.append("analyze 冒烟失败")
        print(out)
    else:
        a = json.loads((DISC / "scratch" / "analyze.json").read_text(encoding="utf-8"))
        con = a.get("conclusion") or {}
        # 机械标签允许；禁止「命运吉凶」总断
        if con.get("方向"):
            fails.append("analyze 不应给出命运方向总断")
        for v in con.get("verdicts") or []:
            if not isinstance(v, dict) or not v.get("basis"):
                fails.append("verdicts 须带 basis")
                break
        if not con.get("strength") or not con.get("pattern"):
            fails.append("缺 strength/pattern 机械推演")
        if not con.get("dayun"):
            fails.append("缺 dayun 大运表")
        print("[2] analyze 机械推演 √" if not any("analyze" in f or "verdicts" in f or "strength" in f or "dayun" in f or "方向" in f for f in fails) else "[2] analyze ×")

    code, out = run(["scripts/narrate.py", "scratch/analyze.json"])
    if code != 0 or "不是命运断言" not in out:
        fails.append("narrate 应声明非命运断言")
        print(out)
    else:
        print("[3] narrate 口径声明 √")

    code, out = run(["dev_tools/golden.py", "verify"])
    if code != 0:
        fails.append("金标准指纹漂移")
        print(out)
    else:
        # 空跑必须判红：壳退 0 但没交出「用例 N 条／机械 <16hex>／措辞 <16hex>」三件，
        # 或 N=0，都不算通过——否则"看门狗没跑到"与"跑过且一致"在报表上长得一模一样。
        m_n = re.search(r"用例 (\d+) 条", out)
        m_mech = re.search(r"机械 ([0-9a-f]{16})", out)
        m_word = re.search(r"措辞 ([0-9a-f]{16})", out)
        if not (m_n and m_mech and m_word):
            fails.append("金标准壳输出形状不完整（rc=0 但缺 用例/机械/措辞 行）＝不当作通过")
            print(out)
        elif int(m_n.group(1)) == 0:
            fails.append("金标准跑了 0 例＝空跑，不判通过")
            print(out)
        else:
            print(f"[4] 金标准 √ 用例 {m_n.group(1)} 条／机械 {m_mech.group(1)}／措辞 {m_word.group(1)}")

    code, out = run(["dev_tools/regression.py"])
    if code != 0:
        fails.append("机械因子回归失败")
        print(out)
    else:
        print("[5] 机械回归 √", out.strip().splitlines()[-1] if out.strip() else "")

    # 评测器存在性 + 框架自检（八字科评测是新立的尺子，必须校准）；分数下限见 [7]
    if not (DISC / "eval" / "evaluate.py").is_file():
        fails.append("缺 eval/evaluate.py（八字科评测器实现；521 批已删除 scripts/ 下的兼容 shim，这里必须是 eval/ 的实现）")
        print("[6] 评测器 ×")
    else:
        code, out = run(["dev_tools/eval_selftest.py"])
        if code != 0:
            fails.append("评测框架自检失败")
            print(out)
        else:
            print("[6] 评测框架自检 √", out.strip().splitlines()[-2]
                  if len(out.strip().splitlines()) > 1 else "")
        # tune / holdout：分数下限门（只准前进不准后退；口径见模块 docstring）
        _alignment_floor(_effective_baseline(), fails, measured, fast=args.fast)

    # [8] 语料接线：data/*.json 每个语料文件都必须真的被报告消费（否则是死语料）。
    # 叶子长度阈值曾取 12——nayin_quxiang.json 全库叶子 <12 字，整份文件被
    # `if not leaves: continue` 静默跳过，「死语料必判红」的门对它完全无感（2026-10-09 修）。
    # 现在：非空即判、0 命中即红，唯一例外是 UNWIRED_CORPORA 里**点名登记**的缺口，
    # 且登记表里的文件一旦接上反而判红（防豁免清单烂掉）。
    # 第一百一十七批口径变更（§四.4 已登记）：接线判定的比对面从「一盘 narrate 输出」
    # 改为「eval_all 全部盘的 narrate 并集」。旧口径读数（单盘）：ditian_sui 17/136、
    # liushen_image 7/35、nayin_quxiang 12/182、shi_shen_actions 14/29、tiaohou_quotes 2/302、
    # verdicts 13/90 —— 这些数的分母接近单盘天花板，**与新读数不可比**，历史条目里的旧数不改写。
    code, out = run(["dev_tools/corpus_reports.py"])
    cpath = DISC / "scratch" / "corpus_reports.txt"
    corpus = cpath.read_text(encoding="utf-8") if (code == 0 and cpath.exists()) else ""
    if not corpus:
        fails.append("多盘并集未生成（dev_tools/corpus_reports.py 跑不通）——接线门不许退回单盘口径")
        print("[8] 语料接线 ×")
        out = ""
    else:
        out = corpus
    if code != 0 or not corpus:
        pass
    else:
        bad = []
        for path in sorted((DISC / "data").glob("*.json")):
            obj = json.loads(path.read_text(encoding="utf-8"))
            leaves = [s for s in _leaf_strings(obj) if len(s) >= MIN_LEAF_LEN]
            if not leaves:
                fails.append(f"{path.name}：过滤后 0 条叶子串（MIN_LEAF_LEN={MIN_LEAF_LEN} "
                             f"或整份是非文本表）——接线门看不见它，必须显式处理")
                print(f"[8] 语料接线 × {path.name}：无可比对叶子串")
                continue
            # 接线判定看「这条语料的内容有没有进报告」，不是看字节是否完全相同：
            # tiaohou_quotes 的引文是按句切下来的片段，741 条里 82 条以「，」起头，
            # narrate 表示层会 lstrip 掉切片残留（语料本身逐字不动，生成器有重算比对）。
            # 早先只比字节，于是那次纯粹的显示修复把读数从 2/302 报成 1/302——
            # 量的是"没接线"，实际是"接了但首字标点被规范化"。
            hit = sum(1 for s in leaves
                      if s in out or s.lstrip("，、。；：") in out)
            declared = UNWIRED_CORPORA.get(path.name)
            if declared:
                if hit:
                    fails.append(f"{path.name}：已进报告 {hit}/{len(leaves)} 条，"
                                 f"却仍挂在 UNWIRED_CORPORA 豁免表里——请摘掉（登记理由：{declared}）")
                    print(f"[8] 语料接线 × {path.name}：豁免表条目已过期")
                else:
                    print(f"[8] 语料接线 · {path.name}：0/{len(leaves)} 条进报告"
                          f"——已登记缺口，不判红（{declared}）")
                continue
            if hit == 0:
                bad.append(f"{path.name}：{len(leaves)} 条语料一条未进 276 盘报告并集（接线缺失）")
            else:
                print(f"[8] 语料接线 √ {path.name}：{hit}/{len(leaves)} 条进入多盘报告并集")
        code2, out2 = run(["dev_tools/corpus_wiring_report.py"])
        for line in out2.splitlines():          # 明细照印；D 类现在也入门（390 批）
            if line.strip():
                print("  " + line.strip())
        if code2 != 0:
            bad.append(f"corpus_wiring_report.py rc={code2}：残差 D 类未清零——"
                       "每条 D 必须逐条点名定性（B/F/G），D>0 不再只给提示")
        if bad:
            fails.extend(bad)
            for b in bad:
                print(f"[8] 语料接线 × {b}")

    # [9] 静态表 ↔ data 层同步（SKILL.md：不同源就必须有挂线的同步门，不靠自觉）
    # 463 批：`tiaohou_quotes.json` 自称「引文逐字保留」，其构建器 `build_tiaohou.py`
    # 自带两道自校验——build_table 把「原文找不到的 quote」强制置空（宁缺勿滥）、
    # `--check` 与重算逐格比对——但从未接进本门（声明有校验、实际没跑）。
    code, out = run(["dev_tools/sync_tiaohou_engine.py", "--check"])
    if code != 0:
        fails.append("TIAO_HOU 引擎表与 data/tiaohou_quotes.json 不同源"
                     f"（跑 dev_tools/sync_tiaohou_engine.py 同步，不要手改表）：{out.strip()[:200]}")
        print("[9] 调候表同步 ×")
        print(out.strip()[-800:])
    else:
        print("[9] 调候表同步 √", out.strip())
    code_q, out_q = run(["dev_tools/build_tiaohou.py", "--check"])
    if code_q != 0:
        fails.append("tiaohou_quotes.json 与底本重算不一致（引文逐字/构建漂移）"
                     f"（跑 dev_tools/build_tiaohou.py 重建，不要手改数据）：{out_q.strip()[:200]}")
        print("[9] 调候引文重算 ×")
        print(out_q.strip()[-800:])
    else:
        print("[9] 调候引文重算 √", out_q.strip())
    # 464 批：`ditian_sui.json` 的构建器同样自带「与重算一致」自校验，此前从未接线。
    code_d, out_d = run(["dev_tools/build_dts_corpus.py", "--check"])
    if code_d != 0:
        fails.append("ditian_sui.json 与底本重算不一致（引文层/章节提取漂移）"
                     f"（跑 dev_tools/build_dts_corpus.py 重建，不要手改数据）：{out_d.strip()[:200]}")
        print("[9] 滴天髓引文层重算 ×")
        print(out_d.strip()[-800:])
    else:
        print("[9] 滴天髓引文层重算 √", (out_d.strip().splitlines() or [""])[-1])

    # [10] 参考文档「源L 行号 + 逐字引文」回验。
    # 此前 references/*.md 写着「可经 python tools/check_source_readings.py 回验」，
    # 而 tools/ 与 docs/source-readings/ 已随扁平化删除——声明指向不存在的能力，
    # 且这些行号引文此后再没有任何东西校验过。首轮实跑抓出两处真错并已修：
    #   · bazi_yue_shi_ge.md 标「源L263 逐字」却把底本第二、三从句调换顺序；
    #   · 同文标「源L307」的《考原》段实际在 L305（L307 是另一个算例）。
    print("\n[10] 书证行号逐字回验")
    code, out = run(["dev_tools/check_source_readings.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("参考文档的「源L 逐字」声明与底本不符（或回验器负例失效）")

    # [11]-[13] 引用完整性 / 书源指针 / 案例库隔离（本轮清出的活断链全靠人读出来，
    # 写进散文的门等于没跑，故一律接进本门）。
    for title, script in (
            ("[11] 文档活引用可达性（指向不存在文件的指针）", "dev_tools/check_doc_refs.py"),
            ("[12] 规则注册表书源指针回验（verified 不许自说自话；大运起例引文行锚；裁决引文 locator/分支总则；裁决内联书证；六神取象/十神作用行号出处；纳音取象 60 格性质行/引文/性质名＋_meta 内联；注册表散文内联书证；注册表书目 provenance；core/scripts/dev_tools/eval 代码书证；用神词典注记（本科无该册，跳过）；引文库 quote_kind（本科同名文件结构不同，跳过）；六亲持世括注（本科无册，跳过）；文王持世行锚（本科无册，跳过）；叙述层引文（本科无册，跳过）；裁决文案文件+L 行锚（本科无此形态，跳过）；火珠林财官伏藏行锚（本科无册，跳过）；易林补遗门类映射行锚（本科无册，跳过）；裸 locator 行锚（本科无此形态，跳过）；分占域判据引文库章界（本科无该册，跳过）；叙述层自由文本（歌源摘要/口径散文，本科无册跳过）；问题题类注记书源（本科无该册，跳过）；裁决散文裸行号（路径/书名/同条 locator→底本）；代码注释《书名》源L「…」；用神词典族注（本科无该册，跳过）；注册表「语料行 NNNN」声明；用神词典 _meta 声明数（本科无该册，跳过）；书目异名归一（命理探原→命理探源，L605 锚归入可解析）；462/465–495 批扩）", "dev_tools/check_rule_registry.py"),
            ("[13] 案例库隔离（解读路径不得触达 data/cases）", "dev_tools/check_case_isolation.py")):
        print(f"\n{title}")
        code, out = run([script, "--selftest"])
        for line in out.splitlines():
            if line.strip():
                print("  " + line.strip())
        if code != 0:
            fails.append(f"{title} 未通过")

    print("\n[14] 纳音取象表 data↔内核同步")
    code, out = run(["dev_tools/sync_nayin_engine.py", "--check", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("NAYIN_XIANGGE 与 data/nayin_quxiang.json 不同源"
                     "（同步方向 data→代码：跑 dev_tools/sync_nayin_engine.py --emit 取字面量，"
                     "不要手改 data 迁就读数）")

    print("\n[15] 评测维度 ↔ 报告面同名同义（EVAL-PLAN §六 / 步 7）")
    code, out = run(["dev_tools/check_dim_surface.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("计分维度与报告章节两侧不一致（维度没落点，或小节既没评又没登记理由）")

    # [16] 断语外置（重建历史上 tools/verdict_audit.py 的等价物；登记于 docs/CHANGELOG.md 第三/五批）
    code, out = run(["dev_tools/verdict_audit.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("报告出现无外置出处的判断措辞（或本器负例失效／一行都没检视）")
    else:
        print("[16] 断语外置 √")

    # [17] 命例基准自洽：书载四柱（note/pillars_raw）必须等于内核按 datetime 反算的四柱
    code, out = run(["dev_tools/check_case_pillars.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("命例基准不自洽（书载四柱与内核反算不符，或本器负例失效／一例都没对账）")
    else:
        print("[17] 命例基准自洽 √")

    # [18] 行运见证集回验：逐字回底本＋五虎遁自洽＋运序连续＋方向唯一（#31③ 的书据材料）
    code, out = run(["dev_tools/check_dayun_cases.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("行运见证集不自洽（引文不在源行／月柱不符五虎遁／运序不连续／顺逆不唯一，"
                     "或本器负例失效、一例都没检视）")
    else:
        print("[18] 行运见证集回验 √")

    # [19] 藏干独立出处（#14(1)）：书中所写藏干须逐条见于内核表，可核支数 <4 即判红（防空跑）
    code, out = run(["dev_tools/check_hidden_stems.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("藏干出处不自洽（书有而表无＝按书改表或登记分歧；或可核支数不足、负例失效）")
    else:
        print("[19] 藏干独立出处回验 √")

    # [20] 排盘入参历法自洽（#14(3)）：五虎遁·五鼠遁**不看日期**，只给结构化四柱的 116 例从此有账
    code, out = run(["dev_tools/check_pillar_laws.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("排盘入参历法不自洽（新违律未登记／可检 0 例＝空跑／负例失效／豁免条目失效未删）")
    else:
        print("[20] 排盘入参历法自洽 √")

    # [21] 现实反馈通道（#32）：内核登记与孪生副本一致／负例有牙齿／在册记录合 canonical／空库须说空话
    code, out = run(["dev_tools/check_feedback.py"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("现实反馈通道回验未过（内核未登记／两副本漂移／负例失效／在册记录不合 schema）")
    else:
        print("[21] 现实反馈通道回验 √")

    # [22] 案例考点查重（#39）：台账在册的历史重复不判红，台账之外点名到 id 判红——
    # 同一考点被计两次以上时，考卷分母与权重都不再是"多少条规则"。
    code, out = run(["dev_tools/check_case_dupes.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("案例考点查重未过（台账之外有重复／台账缺失＝无从分辨新旧／负例失效／空跑）")
    else:
        print("[22] 案例考点查重 √")

    # [23] 输出确定性（#40）：三个 hash seed 下金标准 digest 必须全同＋静态层无集合直接 join
    # ——这类缺陷的特征是单次运行永远自洽，只在换进程时才变。
    code, out = run(["dev_tools/check_determinism.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("输出确定性未过（跨进程 digest 分歧／静态层命中／夹具 0 文件＝没扫／金标准没交形状）")
    else:
        print("[23] 输出确定性 √")

    # [24] CLI 编码红线：以 cp936 起子进程跑各 argparse 中文入口的 --help，
    # 产物字节必须可按 UTF-8 读出中文——守卫写了但位置不对（早于 import sys）也照样被抓。
    code, out = run(["dev_tools/check_cli_encoding.py", "--selftest"], timeout=120)
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("CLI 编码红线未过（产物出现 GBK 字节／入口跑挂／零入口可扫＝没跑）")
    else:
        print("[24] CLI 编码红线 √")

    # [25] 维度适用数锁：受控空档维度（shensha/dayun）的「带期望例数」必须与登记逐格相等。
    # 双向判红：多了＝§三.4 禁止的引擎反推回填（读数当场自证），少了＝回填静默丢失
    # （第一百六十八批：214 例回填丢失而均分四舍五入后不动）。解锁唯一通道 =
    # 改 check_dim_lock.py 的 LOCK 字面量（进 git diff）+ docs/CHANGELOG.md 登记书证。
    code, out = run(["dev_tools/check_dim_lock.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("维度适用数锁未过（登记外回填／回填静默丢失／LOCK 维度名拼错）")
    else:
        print("[25] 维度适用数锁 √")

    # [26] 正则字符类 list 展平审计（AGENTS §二 硬规矩核对版，第两百零九批）：
    # 内核 HEAVENLY_STEMS/EARTHLY_BRANCHES 是 list，`[%s] % 列表` 静默全盲无报错。
    # 并行批：本门全树扫描，已将其与 [27] 移出预计算、串行跑（避免与注入式 selftest 撞车）。
    code, out = run(["dev_tools/check_regex_lists.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("正则字符类 list 展平审计未过（负例无牙／本科存在直插违规）")
    else:
        print("[26] 正则字符类 list 展平审计 √")

    # [27] §三 house 规矩核对版（第两百一十一批）：版本号文件名/绝对用户路径/scratch/产物四判据，
    # tracked 口径；selftest 含注入负例与门不自咬（本器反例串豁免自身）。
    code, out = run(["dev_tools/check_house_conventions.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("§三 house 规矩核对未过")
    else:
        print("[27] §三 house 规矩核对 √")

    # [28] 分层契约（第三百一十批）：四段输出键白名单 + 层间禁边表。
    # 判据是 schema，不是措辞黑名单（旧 [21] 式（原 [2.2]）只查五个字，成句评价照样漏）；
    # 真值源 data/rules/layer_contract.json，驱动与六爻逐字节同源。
    code, out = run(["dev_tools/check_layer_contract.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("分层契约未过（键面越界／新增禁边／契约与文档不同步）")
    else:
        print("[28] 分层契约 √")

    # [35] 内核同源（第六百一十二批接线，599 批登记）：kernel/ 是内核唯一真源，
    # 两科 core/ 都是 sync_kernel.py 的产物；手改产物、塞野文件、第二份拷贝都判红。
    # 为什么之前一直缺：599 批实测——591 批改命宫身宫时只改了产物没改真源，六爻
    # [35] 红光着而八字侧连续八批「全绿」，因为八字 check.py 里根本没有这一节。
    # 口径与六爻完全一致（同一脚本同一 --selftest，含改字节/塞野文件两类负例＋真盘对拍）。
    print("\n[35] 内核同源（kernel/ 唯一真源；两科 core 是产物，手改/野文件即红）")
    code, out = run(["../kernel/sync_kernel.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("内核同源未过（bazi/core 与 kernel/ 不一致／core 里有野文件／第二份拷贝）")
    else:
        print("[35] 内核同源 √")

    # [35] 续：节气时刻表副本同源（时间边界正确性批）。kernel/data/solar_terms/ 单一真源，
    # 两科 data/solar_terms/ 是 sync_solar_terms.py 的逐字节产物；改表改真源后 --write。
    print("\n[35] 节气表同源（kernel/data/solar_terms 真源；两科副本逐字节一致）")
    code, out = run(["../kernel/sync_solar_terms.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("节气表同源未过（bazi/liuyao 副本与真源不一致／副本有野文件）")
    else:
        print("[35] 节气表同源 √")

    # [37] 门禁同源（第三百三十一批 A1-2）：devkit/ 是共享门的唯一真源，两科
    # dev_tools/ 里的同名文件是产物；手改、野文件、第二份拷贝都判红。
    # 编号 [29]–[36] 在八字侧除 [35] 外仍未使用（[37] 与六爻统一，便于跨科对表）。
    code, out = run(["../devkit/sync_devkit.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("门禁同源未过（共享件被手改／产物缺失／dev_tools 野文件／第二份拷贝）")
    else:
        print("[37] 门禁同源 √")

    # [38] 八字 tests（A2-A·第三百三十五批）：smoke＝四段接线有产出，
    # regression＝固定 3 例的四柱与 conclusion 指纹。编号取当前最大号 +1（[37] 之后）。
    print("\n[38] 八字 tests（smoke 接线 + regression 定点）")
    tests_ok = True
    for script in ("tests/smoke_test.py", "tests/regression_test.py"):
        code, out = run([script])
        for line in out.splitlines():
            if line.strip():
                print("  " + line.strip())
        if code != 0:
            fails.append(f"{script} 未过")
            tests_ok = False
    if tests_ok:
        print("[38] 八字 tests √")

    # [39] 象层门（第三百六十二批）：宫位/六亲/脏腑三象须齐且带出处、六亲按性别
    # 分野须真生效、象层不得倒灌评分。此前宫位与六亲在正文实测为 0——素材在盘面里、
    # 能力不在交付面，这种缺口原有门一条都拦不住。
    print("\n[39] 象层门（三象齐备／六亲分野／禁倒灌评分）")
    code, out = run(["dev_tools/check_xiang.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("象层门未过（象目缺出处／六亲未按性别分野／象层倒灌评分）")
    else:
        print("[39] 象层门 √")

    # [40] expected 覆盖生存线（第四百二十批）：419 批在六爻侧抓到 403 批重建
    # dz 案例册时清空 18 例用神书证、聚合分只掉一点而所有门全绿的事故。八字有
    # 7 个案例文件与多个构建器，同一类清空在本科此前没有任何门能拦。
    print("\n[40] expected 覆盖生存线（构建器重生成不得清空书证/机械派生字段）")
    code, out = run(["dev_tools/check_expected_coverage.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("expected 覆盖生存线未过（案例数或受控字段非空数跌破登记下限）")
    else:
        print("[40] expected 覆盖生存线 √")

    # [41] 案例引文逐字性（第四百三十批恢复）：扁平化删除了旧 tools/check_case_quotes.py
    # 与 [1k]，464 条 source_quote 从此无门；本门按书源路由 + 豁免册逐条披露。
    print("\n[41] 案例引文逐字性（source_quote 必须回书源逐字；不可路由/夹注段逐条披露；豁免册自洽；案例目录 tests 指针可达；excluded/source_evidence/observations/cross_source 引文逐字；446/459–461 批扩）")
    code, out = run(["dev_tools/check_case_quotes.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("案例引文逐字性门未过（书源不在库的书/伪造引文/豁免过期）")
    else:
        print("[41] 案例引文逐字性 √")

    # [47] expected 誊抄静态门（805 批 G3）：expected 字段三分类——A 类书证逐字回验、
    # B 类书载真值＋core 定义表复算、C 类枚举合法；未在册字段只披露不判红；
    # 判据不读引擎推演结果（AGENTS §三.4）。
    print("\n[47] expected 誊抄静态门（A 逐字／B 定义表派生／C 枚举；待分类披露；805 批新增）")
    code, out = run(["dev_tools/check_expected_transcription.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("expected 誊抄静态门未过（誊抄改字／派生不符／枚举越界，或负例失效／0 例检视）")
    else:
        print("[47] expected 誊抄静态门 √")

    # [48] warnings/lineage 元数据面门（808 批）：码表合法（code 唯一／severity 枚举／
    # 含义非断语词）、analyze 三键齐备且版本可复现、chart 不扩面、两次运行一致。
    print("\n[48] warnings 码表 + 版本血缘（808 批新增）")
    code, out = run(["dev_tools/check_warnings_lineage.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("warnings/lineage 门未过（码表非法／元数据面缺键／版本不可复现／chart 偷挂）")
    else:
        print("[48] warnings/lineage √")

    # [49] 时间输入门（816 批）：农历转换锚点／闰月歧义拒绝／真太阳时缺参与越界／
    # 跨日标注／未知时辰不伪造时柱；默认公历路径不带 time_input 块。
    print("\n[49] 时间输入门（农历转换＋真太阳时校正＋未知时辰不伪造时柱；816 批新增）")
    code, out = run(["dev_tools/check_time_input.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("时间输入门未过（农历/真太阳时锚点失配／应拒未拒／伪造时柱／默认路径漂移）")
    else:
        print("[49] 时间输入 √")

    # [50] 版本择优台账门（第八百一十七批）：[42] 只证明「文件没被改过」，证明不了「文件是不是好书」——
    # 这份底本是哪一版、有没有第二条独立转录链、同一书有两条链时为什么选它，三问此前全无登记。
    # 本门把三问答成机读台账 data/sources/edition_register.json，并用共享内核 collate_editions
    # 现场重算每条双链的覆盖率（登记值与实测差 >0.01 即红）。499 批那套「40 字定步长窗口」的旧尺子
    # 已下线：它会把维基的 {{*|原注}}／{{annotate|任氏曰}} 整段注文当模板丢弃（滴天髓因此虚报 54.0%）。
    print("\n[50] 版本择优台账门（每份底本登记版本／择优理由／转录链；双链覆盖率现场重算；817 批新增）")
    ledger_ok = True
    for flags in (("--selftest",), ("--recompute",)):
        code, out = run(["dev_tools/check_edition_register.py", *flags])
        for line in out.splitlines():
            if line.strip():
                print("  " + line.strip())
        if code != 0:
            ledger_ok = False
            fails.append(f"版本择优台账门未过（登记／择优理由／风险字段缺失，或覆盖率与现场重算不符；{flags[0]}）")
    if ledger_ok:
        print("[50] 版本择优台账 √")

    # [42] 底本完整性（第四百三十三批）：所有逐字回验的根是 data/sources/*.txt；
    # provenance 的 sha256/stats 与在盘底本逐项核对，根上漂移会让上面所有门失去意义。
    print("\n[42] 底本完整性（provenance 基础统计＋扩展统计＋元数据＋双口径行数须与在盘底本逐项相等；台账表同源；433 批新增，442–445 批扩）")
    code, out = run(["dev_tools/check_source_provenance.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("底本完整性门未过（provenance 与在盘底本失配/缺登记）")
    else:
        print("[42] 底本完整性 √")

    # [43] 三命通会四库本 raw→dz 重算（第四百三十九批）：raw 是 .gitignore 的抓取件，
    # 不在盘时显式跳过；在盘时核对 meta 并跑 builder --check，防 raw 已换而 dz 未重建。
    print("\n[43] 三命通会四库本 raw→dz 重算一致性（raw 不在盘时显式跳过）")
    raw_siku = DISC / "data" / "sources" / "sanming_tonghui_siku.wikitext.txt"
    meta_siku = DISC / "data" / "sources" / "sanming_tonghui_siku.meta.json"
    if not raw_siku.is_file():
        print("  · raw 转写件不在盘（按 .gitignore 不入库）→ 本门未核，不冒充通过")
    else:
        ok_meta = True
        try:
            meta = json.loads(meta_siku.read_text(encoding="utf-8"))
        except Exception as exc:
            ok_meta = False
            print(f"  × meta 读取失败：{exc}")
        if ok_meta:
            raw_bytes = raw_siku.read_bytes()
            raw_text = raw_bytes.decode("utf-8", errors="replace")
            sha = hashlib.sha256(raw_bytes).hexdigest()
            for key, got in (("sha256", sha), ("bytes", len(raw_bytes)), ("chars", len(raw_text))):
                if meta.get(key) != got:
                    ok_meta = False
                    print(f"  × meta.{key} {meta.get(key)} ≠ 在盘 {got}")
            if ok_meta:
                print(f"  √ meta 与 raw 一致（{len(raw_bytes)} 字节 / {len(raw_text)} 字）")
        code, out = run(["dev_tools/build_siku_dz.py", "--check"])
        for line in out.splitlines():
            if line.strip():
                print("  " + line.strip())
        if code != 0:
            fails.append("四库本 raw→dz 重算不一致（先跑 build_siku_dz.py 重建）")
        elif not ok_meta:
            fails.append("四库本 raw 的 meta 与在盘转写件失配")
        else:
            print("[43] 四库本 raw→dz 重算 √")

    # [44] 覆盖水位（第六百九十四批）：694 批在干净克隆上实跑本门——EXIT=0，而书证门只检视
    # 11 份文档、170 条可验（本机 120 份、775 条）。缺件不报红，是因为本门根本不去看那些件。
    # 这一节把"本门看得见多少东西"钉成下限：跌破即红，克隆态不再静默变绿。
    print("\n[44] 覆盖水位（references/ 与 tests/ 的检视面不得低于登记下限）")
    refs_n = len(list((DISC / "references").glob("*.md")))
    tests_n = len([p for p in (DISC / "tests").glob("*.py") if p.name != "__init__.py"])
    print(f"  · references {refs_n} 份（下限 {FLOOR_REFS}）｜tests {tests_n} 个（下限 {FLOOR_TESTS}）")
    floor_fails = coverage_floor_fails(refs_n, tests_n, FLOOR_REFS, FLOOR_TESTS)
    for line in floor_fails:
        print("  × " + line)
    if floor_fails:
        fails.extend(floor_fails)
    else:
        print("[44] 覆盖水位 √")

    # [45] 层次边界（第七百六十七批）：BC015 裁定①——成格只判结构成立，命贫／富贵属另一维，
    # 不进对齐分。本门守三条：expected 无层次类键／神峰「书判贫·引擎成格」两造不得入评分集／
    # 破格期望不得少于 2 例（防档位退化）。负例三条见 check_level_boundary.py --selftest。
    print("\n[45] 层次边界（成格≠命贫，富贵层次不进对齐分）")
    code, out = run(["dev_tools/check_level_boundary.py", "--selftest"])
    for line in out.splitlines():
        if line.strip():
            print("  " + line.strip())
    if code != 0:
        fails.append("层次边界未过（富贵层次被塞进对齐分／神峰两造误入评分集／破格档退化）")
    else:
        print("[45] 层次边界 √")

    # [46] 全测面（第七百六十八批）：此前 161 个测试里只有 smoke/regression 两个被点名，
    # 其余全靠人手跑——765 批扩例后实测 24 个静默变红而全门仍绿。本门并发跑全部测试，
    # 任一红即判门红；负例（临时假测试退码 1）写在 run_all_tests.py --selftest。
    print(f"\n[46] 全测面（tests 下限 {FLOOR_TESTS} 个 *_test.py 全量跑）")
    if "--full" not in sys.argv:
        print("  · 跳过（默认门跑 --full 才跑全测；CI 与发版须 --full）")
    else:
        code, out = run_step(["dev_tools/run_all_tests.py", "--selftest"],
                             cwd=DISC, timeout=STEP_TIMEOUTS["dev_tools/run_all_tests.py"],
                             python=True)
        for line in out.splitlines():
            if line.strip():
                print("  " + line.strip())
        if code != 0:
            fails.append("全测面未过（有 *_test.py 变红，见上）")
        else:
            print("[46] 全测面 √")

    if ENC_WITNESS:
        fails.extend("产物编码退化：" + w for w in ENC_WITNESS)
    if fails:
        print("失败：", *fails, sep="\n  ")
        return 1

    if args.raise_baseline:
        if measured:
            # 241 批修：合并基取 _effective_baseline()（含盘上抬过的覆盖）非字面默认——
            # 旧形在 --fast 部分跑时把未测键的覆盖整段丢弃（读守卫防"写低"防不了"删键"）。
            new = dict(_effective_baseline())
            # 735 批：`measured` 里的 `_note` 是给人看的说明，不是基线键，不许落进覆盖文件。
            new.update({k: v for k, v in measured.items() if not k.startswith("_")})
            BASELINE_FILE.write_text(json.dumps(new, ensure_ascii=False, indent=1) + "\n",
                                     encoding="utf-8")
            print(f"基线已登记 → {BASELINE_FILE}")
            print(json.dumps(new, ensure_ascii=False))
            print("注：维度命中数下限（DIM_HITS）不在 --raise 范围，改它要走代码字面量 + "
                  "docs/CHANGELOG.md 登记（§四.4 口径变更必须写明）。")
        else:
            print("× 本次未取到任何对齐分，拒绝登记基线")
            return 1

    if args.fast:
        print("注意：本次为 --fast，[7] 对齐分下限未生效；此结论不代表合入门槛。")
    print("八字科质量门通过。")
    print("分数含义：与古籍案例要点的一致性，不代表现实预测命中率（SKILL.md 铁律三）。")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException:
        _crash_dump()
        raise
