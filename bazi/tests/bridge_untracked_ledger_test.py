# -*- utf-8 -*-
"""未入库的桥测清单，从"一个数"变成"可点名的集合"（第七百三十批）。

`bridge_test.py` 的名单（143 条）是"`HEAD` 上 `pytest -q` 会红多少条"的账本；对账靠
`bridge_track_test.py` 里的 `KNOWN_UNTRACKED = 135` —— **一个整数**。整数只能说明"总数对得上"，
不能说明"红的是哪 135 条"：名单里换掉一条、同时盘上换掉一条，总数照旧，账本却在说假话。

本批把口径改成**集合对拍**（双向）：

- `bridge_test.py` 名单 L；
- 盘上**未跟踪**（`git status --porcelain` 的 `??`）且落在 `*/tests/*.py` 的集合 U；
- 已跟踪（`git ls-files`）的 tests 文件集合 T。

判据：① 名单里未入库的那部分 ＝ 盘上未入库的那部分——**逐条**，不是只比个数；
② 名单里每个文件都在盘（不许挂幽灵）；③ 名单里未入库的条数与 `KNOWN_UNTRACKED` 相等；
④ `L` 无重复。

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


def judge(L: list[str], T: set[str], U: set[str], known: int, disk: bool = True) -> list[str]:
    fails = []
    dup = sorted({p for p in L if L.count(p) > 1})
    if dup:
        fails.append(f"名单里有重复：{'、'.join(dup)}")
    ghosts = [p for p in L if disk and not (ROOT / p).is_file()]
    if ghosts:
        fails.append(f"名单挂了盘上没有的文件：{'、'.join(ghosts)}")
    got = {p for p in L if p not in T}
    if got != U:
        only_L = sorted(got - U)
        only_U = sorted(U - got)
        detail = []
        if only_L:
            detail.append("名单说未入库、盘上却已跟踪：" + "、".join(only_L))
        if only_U:
            detail.append("盘上未入库、名单漏了：" + "、".join(only_U))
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
    fails = judge(L, T, U, known)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    in_list_tracked = [p for p in L if p in T]
    print(f"√ 未入库名单逐条对得上：名单 {len(L)} 条｜名单内已入库 {len(in_list_tracked)} 条｜未入库 "
          f"{len(L) - len(in_list_tracked)} 条＝`KNOWN_UNTRACKED`｜无幽灵、无重复、无漏登记")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
