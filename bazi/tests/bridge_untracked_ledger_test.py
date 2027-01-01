# -*- utf-8 -*-
"""未入库的桥测清单，从"一个数"变成"可点名的集合"（第七百三十批）。

`bridge_test.py` 的名单（143 条）是"`HEAD` 上 `pytest -q` 会红多少条"的账本；对账靠
`bridge_track_test.py` 里的 `KNOWN_UNTRACKED = 135` —— **一个整数**。整数只能说明"总数对得上"，
不能说明"红的是哪 135 条"：名单里换掉一条、同时盘上换掉一条，总数照旧，账本却在说假话。

本批把口径改成**集合对拍**（双向）：

- `bridge_test.py` 名单 L；
- 盘上**未跟踪**（`git status --porcelain` 的 `??`）且落在 `*/tests/*.py` 的集合 U；
- 已跟踪（`git ls-files`）的 tests 文件集合 T。

判据：① 名单里未入库的那部分 ∪ 本门待入库登记 ＝ 盘上未入库的那部分——**逐条**，不是只比个数；
② 名单里每个文件都在盘（不许挂幽灵）；③ 名单里未入库的条数与 `KNOWN_UNTRACKED` 相等；
④ `L` 无重复。

804 批补记：`MAIN_STYLE_TESTS` 只收 main() 式测试；原生 pytest 风格的未入库测试不进该名单，
改在本文件 `PENDING_UNTRACKED` 字典逐条登记（每条注明"待随提交入库"），与名单侧未入库条目
并集后再和盘上 `git status` 的未跟踪集合对拍。

2026-11-23 checkpoint：12 条原生 pytest 测试已随 checkpoint 入库，条目**不删**，从待入库面
移入 `SHIPPED_AT_CHECKPOINT` 已登记面（措辞"已随 checkpoint 入库"）。已登记面仍受断言约束：
每条必须在盘上、必须已被 index 跟踪；若盘上仍未跟踪，判"登记说已入库、盘上却仍未跟踪"。
这是登记回挂，不是把期望值改小。

git 不可用时不假装通过：`shutil.which` 与 `C:\\Program Files\\Git\\cmd\\git.exe` 两路都失败，
就报"无从核对"并返回 2（**不是 0**），把"没核"和"核过通过"分开。

负例自证（`--selftest`，只改内存）：① 名单里塞一条盘上没有的；② 名单里出现重复；
③ 名单与未跟踪集合差一条；④ `KNOWN_UNTRACKED` 与实测不等。

【跨科只读】本门会构造 `liuyao/` 下的路径做比对（只读、不写、不执行），产物一律留内存。
"""
from __future__ import annotations

import io
import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "bridge_test.py"
TRACK = ROOT / "bazi" / "tests" / "bridge_track_test.py"
GIT_FALLBACK = Path("C:/Program Files/Git/cmd/git.exe")

# 804 批：原生 pytest 风格、不在 `MAIN_STYLE_TESTS` 名单内的**待入库**测试。
# 键＝相对仓库根的测试路径；值＝登记状态（每条注明"待随提交入库"）。
# 这些文件由 pytest 直接收集，不进 bridge_test.py 名单；入库后移入已登记面并复跑本门。
#
# R3 尾项（2026-12-13）：上一批（1dd6e47）已把这 8 份随提交入库，故本表清空、
# 逐条移入下方 SHIPPED_AT_CHECKPOINT 登记回挂。**不是放宽期望**——判据仍是
# 「登记面 ∪ 待入库 ＝ 盘上未入库」逐条相等，只是这些文件的真实状态变了。
PENDING_UNTRACKED: dict[str, str] = {}

# 2026-11-24 时间边界批：B-1 收口新增的 entry_passthrough_test.py 已随本批 commit 入库，
# 按 2026-11-23 checkpoint 的同一口径从待入库面移入已登记面（条目保留不删，仍是登记回挂而非改小期望）。
SHIPPED_AT_CHECKPOINT: dict[str, str] = {
    "bazi/tests/qianli_candidates_test.py": "第八百五十九批候选池，fabcdde 入库",
    "liuyao/tests/eval_cache_env_test.py": "第九百八十八批评测缓存回归，纳入跟踪",
    "liuyao/tests/yingqi_order_rule_test.py": "第九百八十七批应期排序回归，纳入跟踪",
    "liuyao/tests/feedback_delivery_test.py": "已随 2026-12-12 提交入库（登记回挂；原待入库面移入）",
    "bazi/tests/entry_passthrough_test.py": "已随 2026-11-24 时间边界批入库（B-1 L3 入口 --tz/--boundary 透传回归）",
    "bazi/tests/canonical_tables_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/divergence_registry_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/input_contract_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/profile_selection_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/release_package_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/report_views_default_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/report_views_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/skill_routing_matrix_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "bazi/tests/skill_routing_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "liuyao/tests/canonical_tables_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "liuyao/tests/divergence_registry_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    "liuyao/tests/profile_selection_test.py": "已随 2026-11-23 checkpoint 入库（登记回挂）",
    # R3 尾项（2026-12-13）：1dd6e47 一次提交把下列 8 份随批入库，由 PENDING_UNTRACKED 回挂。
    "bazi/tests/fail_loud_delivery_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "bazi/tests/lineage_coverage_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "bazi/tests/dst_fold_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "bazi/tests/standalone_export_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "liuyao/tests/rule_registry_keys_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "liuyao/tests/lineage_coverage_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "liuyao/tests/time_tz_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    "liuyao/tests/report_mobile_test.py": "已随 1dd6e47 入库（登记回挂；原待入库面移入）",
    # 2026-12-14 好用化批（7d20af2）：六爻两份新门随批入库，由 PENDING 回挂。
    "liuyao/tests/doc_topic_index_test.py":
        "已随 7d20af2 入库（登记回挂；六爻主题索引完整性门）",
    "liuyao/tests/references_index_test.py":
        "已随 7d20af2 入库（登记回挂；六爻 references 三向对账门）",
    # 第一千零二十八批（六爻）：事件日志单位收据去重齿，原生 pytest 风格，随本批入库。
    "liuyao/tests/event_logger_receipt_test.py":
        "已随第一千零二十八批入库（登记回挂；原待入库面移入）",
}


def git_bin() -> str | None:
    p = shutil.which("git")
    if p:
        return p
    if GIT_FALLBACK.is_file():
        return str(GIT_FALLBACK)
    return None


def bridge_list(src: str) -> list[str]:
    return re.findall(r'"((?:bazi|liuyao)/tests/[^"]+\.py)"', src)


def git_state(git: str) -> tuple[set[str], set[str]]:
    tracked = subprocess.run([git, "ls-files", "--", "bazi/tests", "liuyao/tests"],
                             cwd=str(ROOT), capture_output=True, text=True).stdout
    T = {ln.strip().replace("\\", "/") for ln in tracked.splitlines() if ln.strip()}
    st = subprocess.run([git, "status", "--porcelain", "--untracked-files=all"],
                        cwd=str(ROOT), capture_output=True, text=True).stdout
    U = set()
    for ln in st.splitlines():
        if ln.startswith("?? "):
            p = ln[3:].strip().strip('"').replace("\\", "/")
            if p.endswith(".py") and "/tests/" in p:
                U.add(p)
    return T, U


def judge(L: list[str], T: set[str], U: set[str], known: int, disk: bool = True,
          pending: dict[str, str] | None = None,
          shipped: dict[str, str] | None = None) -> list[str]:
    fails = []
    pending = pending or {}
    shipped = shipped or {}
    dup = sorted({p for p in L if L.count(p) > 1})
    if dup:
        fails.append(f"名单里有重复：{'、'.join(dup)}")
    ghosts = [p for p in L if disk and not (ROOT / p).is_file()]
    if ghosts:
        fails.append(f"名单挂了盘上没有的文件：{'、'.join(ghosts)}")
    pending_ghosts = [p for p in pending if disk and not (ROOT / p).is_file()]
    if pending_ghosts:
        fails.append(f"待入库登记挂了盘上没有的文件：{'、'.join(pending_ghosts)}")
    shipped_ghosts = [p for p in shipped if disk and not (ROOT / p).is_file()]
    if shipped_ghosts:
        fails.append(f"已登记面挂了盘上没有的文件：{'、'.join(shipped_ghosts)}")
    no_reason = [p for p, why in pending.items() if not str(why).strip()]
    if no_reason:
        fails.append(f"待入库登记条目没写状态：{'、'.join(no_reason)}")
    shipped_no_reason = [p for p, why in shipped.items() if not str(why).strip()]
    if shipped_no_reason:
        fails.append(f"已登记面条目没写状态：{'、'.join(shipped_no_reason)}")
    cross_dup = sorted(set(pending) & set(shipped))
    if cross_dup:
        fails.append(f"同一条目同时落在待入库与已登记两面：{'、'.join(cross_dup)}")
    shipped_not_tracked = [p for p in shipped if p not in T]
    if shipped_not_tracked:
        fails.append("登记说已随 checkpoint 入库、盘上却仍未跟踪：" + "、".join(shipped_not_tracked))
    got = {p for p in L if p not in T}
    registered = got | set(pending)
    if registered != U:
        only_L = sorted(registered - U)
        only_U = sorted(U - registered)
        detail = []
        if only_L:
            detail.append("登记说未入库、盘上却已跟踪：" + "、".join(only_L))
        if only_U:
            detail.append("盘上未入库、登记漏了：" + "、".join(only_U))
        fails.append("未入库集合对不上（" + "；".join(detail) + "）")
    if len(got) != known:
        fails.append(f"未入库 {len(got)} 条 ≠ `KNOWN_UNTRACKED = {known}`")
    return fails


def main() -> int:
    src = io.open(BRIDGE, encoding="utf-8", errors="replace").read()
    L = bridge_list(src)
    known = int(re.search(r"KNOWN_UNTRACKED = (\d+)",
                          io.open(TRACK, encoding="utf-8").read()).group(1))

    if "--selftest" in sys.argv:
        # 只改内存：用一组人工构造的 T／U 验判据，不碰 git
        demo_L = ["bazi/tests/__does_not_exist___a.py", "bazi/tests/__does_not_exist___b.py", "bazi/tests/__does_not_exist___c.py"]
        demo_T = {"bazi/tests/__does_not_exist___a.py"}
        demo_U = {"bazi/tests/__does_not_exist___b.py", "bazi/tests/__does_not_exist___c.py"}
        base = judge(demo_L, demo_T, demo_U, 2, disk=False)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print("  正例：3 条名单／1 条已跟踪／2 条未入库，集合与登记一致")
        f1 = judge(demo_L + ["bazi/tests/__does_not_exist___zz.py"], demo_T, demo_U, 2, disk=False)
        f2 = judge(demo_L + ["bazi/tests/__does_not_exist___a.py"], demo_T, demo_U, 2, disk=False)
        f3 = judge(demo_L, demo_T, {"bazi/tests/__does_not_exist___b.py"}, 2, disk=False)
        f4 = judge(demo_L, demo_T, demo_U, 99, disk=False)
        ok1 = any("盘上没有" in x for x in judge(demo_L + ["bazi/tests/__does_not_exist___zz.py"], demo_T, demo_U, 2, disk=True))
        ok2 = any("重复" in x for x in f2)
        ok3 = any("未入库集合对不上" in x for x in f3)
        ok4 = any("KNOWN_UNTRACKED" in x for x in f4)
        for label, v in (("①（名单挂幽灵）", ok1), ("②（名单重复）", ok2),
                          ("③（集合差一条）", ok3), ("④（登记数不等）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    git = git_bin()
    if not git:
        print("无从核对：找不到 git（`shutil.which` 与 `C:/Program Files/Git/cmd/git.exe` 都失败）"
              "——本门**没有跑过**，不是通过。")
        return 2
    T, U = git_state(git)
    fails = judge(L, T, U, known, pending=PENDING_UNTRACKED, shipped=SHIPPED_AT_CHECKPOINT)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    in_list_tracked = [p for p in L if p in T]
    listed_untracked = len(L) - len(in_list_tracked)
    print(f"√ 未入库名单逐条对得上：名单 {len(L)} 条｜名单内已入库 {len(in_list_tracked)} 条｜"
          f"名单侧未入库 {listed_untracked} 条＝`KNOWN_UNTRACKED`｜待入库登记 {len(PENDING_UNTRACKED)} 条｜"
          f"已登记面（随 checkpoint 入库）{len(SHIPPED_AT_CHECKPOINT)} 条｜"
          f"盘上未入库合计 {len(U)} 条｜无幽灵、无重复、无漏登记")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
