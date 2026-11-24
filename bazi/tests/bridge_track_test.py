# -*- utf-8 -*-
"""`bridge_test.py` 的登记项与 HEAD 的一致性：CI 会不会在克隆上必红（第六百九十二批）。

`bridge_test.py` 是 `MAIN_STYLE_TESTS` 的**唯一真源**：根 `conftest.py` 的 `collect_ignore` 与桥接用例
都从它派生。桥接用例的实现是 `subprocess.run([sys.executable, path])` 后 `assert rc == 0`——
**没有存在性守卫**。所以只要名单里有一条在盘上不存在（例如没进版本库），`pytest -q` 就会红出一条。

691 批量到：`bazi/tests` 盘上 110 份 / `HEAD` 4 份。本门把这个缺口钉成数字：

  ① 名单里的每一条都必须在**盘上存在**（否则本机 `pytest` 也红）；
  ② 名单里**未入库**（不在 `git ls-tree HEAD`）的条数必须等于 `KNOWN_UNTRACKED`——这是 691／692 批
     披露的账（八字侧这一长串批次的测试产物还没进版本库）。**数一变就红**：
     变少＝有人提交了（请下调登记数并改写文档），变多＝又有新测试没入库；
  ③ `dev_tools/check.py` 里跑的测试必须都在名单里（门里跑的东西不能游离在清单之外）；
  ④ 扫描面非零。

负例自证（`--selftest`，只改内存）：① 名单塞一条不存在的路径；② 把 `KNOWN_UNTRACKED` 改小；
③ 让 `check.py` 跑一个不在名单里的测试。
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "bridge_test.py"
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
GIT_FALLBACK = r"C:\Program Files\Git\cmd\git.exe"

# 691／692 批披露的账：名单里尚未进版本库的条数（变少＝已提交，请下调；变多＝新增未入库测试需同步上调）。
# 692 批自身那条也已计入；此后每批新增一份八字测试都要同批 +1（不 +1 即红）。
# 归档批（666–752 批的本地产物入库）：158 → 0。此后的规矩是「新增测试与名单同批入库」，
# 不是「再把数字调大」——非 0 即说明又有孤本只活在这台机器上。
# 2026-11-24 时间边界批：bazi／liuyao 两份 time_boundary_test.py 已随本批 commit 入库，
# 登记数回落 0；此后仍守「新增测试与名单同批入库」，非 0 即红。
KNOWN_UNTRACKED = 0


def listed() -> list[str]:
    t = BRIDGE.read_text(encoding="utf-8")
    return re.findall(r'"((?:bazi|liuyao)/tests/[^"]+\.py)"', t)


def head_files() -> set[str]:
    exe = shutil.which("git") or (GIT_FALLBACK if Path(GIT_FALLBACK).exists() else "git")
    r = subprocess.run([exe, "ls-tree", "-r", "--name-only", "HEAD"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"FAIL：git ls-tree rc={r.returncode}\n{r.stderr[:300]}")
    return {ln.strip() for ln in r.stdout.splitlines() if ln.strip()}


def gate_tests() -> list[str]:
    t = CHECK.read_text(encoding="utf-8")
    return re.findall(r'"(tests/[^"]+_test\.py)"', t)


def check(items: list[str], head: set[str], gates: list[str],
          known: int) -> tuple[list[str], dict]:
    fails: list[str] = []
    missing_disk = [p for p in items if not (ROOT / p).exists()]
    untracked = [p for p in items if p not in head]
    info = {"items": len(items), "untracked": len(untracked),
            "missing_disk": len(missing_disk), "gates": len(gates), "head": len(head)}
    for p in missing_disk:
        fails.append(f"`{p}` 在名单里但盘上没有——`pytest` 会因 `rc≠0` 红出这一条")
    if not items:
        fails.append("名单解析为空——0 结果 ≠ 通过")
    if len(untracked) != known:
        trend = "变少（有人提交了，请下调 `KNOWN_UNTRACKED` 并改写文档）" if len(untracked) < known \
            else "变多（又有新测试没进版本库）"
        fails.append(f"名单里未入库 {len(untracked)} 条 ≠ 登记 {known}——{trend}")
    for g in gates:
        full = "bazi/" + g
        if full not in items:
            fails.append(f"`dev_tools/check.py` 跑 `{g}`，但它不在 `MAIN_STYLE_TESTS` 里——门里的测试游离于清单")
    if not gates:
        fails.append("没能从 `dev_tools/check.py` 解析出它跑的测试——判据失效")
    return fails, info


def selftest(items, head, gates, known) -> int:
    fails, info = check(items, head, gates, known)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：名单 {info['items']} 条，盘上全在；未入库 {info['untracked']}（＝登记 {known}）；"
          f"门里跑的 {info['gates']} 条都在名单")
    f1, _ = check(items + ["bazi/tests/" + "不存在_test.py"], head, gates, known)
    ok1 = any("盘上没有" in x for x in f1)
    f2, _ = check(items, head, gates, len(items) - 1)
    ok2 = any("≠ 登记" in x for x in f2)
    f3, _ = check(items, head, gates + ["tests/" + "游离_test.py"], known)
    ok3 = any("游离于清单" in x for x in f3)
    print(f"  负例①（名单塞不存在路径）判红={bool(f1)}，点名={ok1}")
    print(f"  负例②（登记数被改小）判红={bool(f2)}，点名={ok2}")
    print(f"  负例③（门里跑清单外的测试）判红={bool(f3)}，点名={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    items, head, gates = listed(), head_files(), gate_tests()
    if "--selftest" in sys.argv:
        return selftest(items, head, gates, KNOWN_UNTRACKED)
    fails, info = check(items, head, gates, KNOWN_UNTRACKED)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ bridge 名单：{info['items']} 条全部在盘；其中 {info['untracked']} 条尚未进版本库"
          f"（＝登记值，`HEAD` 上 `pytest -q` 会红这么多条，见 `references/bazi_bridge_track.md`）；"
          f"门里跑的 {info['gates']} 条都在名单")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
