# -*- utf-8 -*-
"""`docs/` 是"要留存的样例"——三界里的第三界（第六百八十六批）。

AGENTS §三 表最后一行：产物（`outputs/`、`*.html`、`*.jsonl`）全部 gitignore，**需要留存样例的进 `docs/`
并说明**。于是生成物有三个落点，三批各钉一个：`data/cache/`（可重生，683 批）、`scratch/`（工作目录，
685 批）、`docs/`（要留存的样例，本批）。`docs/` 与前两者的差别是**进版本库**，所以它能机械判三件事：

  ① **全部被 git 跟踪**：`docs/` 里的文件若没入库，就不算"留存样例"——下次清理 `scratch/`／`cache/`
     时它照样消失；
  ② **非 `.md` 件必须在册**：文档区默认只放 Markdown；放结构化件（如治理表 JSON）必须登记并写明用途，
     不许"顺手把生成物拷进来"；
  ③ **不得被 `.gitignore` 命中**：`git check-ignore` 命中的文件既被 ignore 又被跟踪，说明口径自相矛盾。

负例自证（`--selftest`，只改内存）：① 塞一个未跟踪文件名；② 塞一个未登记的非 `.md` 件；
③ 塞一个被 ignore 命中的文件。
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
DOCS = ROOT / "bazi" / "docs"
GIT_FALLBACK = r"C:\Program Files\Git\cmd\git.exe"

# docs 下的非 Markdown 件：必须登记用途。
REGISTERED = {
    "GOVERNANCE-MAP.json": "治理表（本文档区唯一的机器件）：治理面/挂载/口径的机器真源；读它的是六爻侧 `readout_ledger.py` 与 `governance_map.py`（跨科只读）",
    "scratch_manifest.csv": "`bazi/scratch/` 383 件的只读盘点册（754 批）：path／bytes／mtime／首行；"
                            "scratch 目录本身不入库，本表是它唯一的检索入口，故须入库",
}


def git(*args: str) -> str:
    exe = shutil.which("git") or (GIT_FALLBACK if Path(GIT_FALLBACK).exists() else "git")
    r = subprocess.run([exe, *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"FAIL：git {' '.join(args)} rc={r.returncode}\n{r.stderr[:400]}")
    return r.stdout


def snapshot() -> tuple[list[str], set[str], list[str]]:
    """返回（docs 下的文件名，git 跟踪的 docs 路径，被 ignore 命中的 docs 路径）。"""
    names = sorted(p.name for p in DOCS.iterdir() if p.is_file())
    tracked = {ln.strip().split("/")[-1] for ln in git("ls-files", "bazi/docs").splitlines() if ln.strip()}
    ignored = []
    for n in names:
        r = subprocess.run([shutil.which("git") or GIT_FALLBACK, "check-ignore", "-q", f"bazi/docs/{n}"],
                           cwd=str(ROOT))
        if r.returncode == 0:
            ignored.append(n)
    return names, tracked, ignored


def check(names: list[str], tracked: set[str], ignored: list[str],
          registered: dict[str, str]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"files": len(names), "md": 0, "other": 0}
    if len(names) < 3:
        fails.append(f"`bazi/docs` 只有 {len(names)} 个文件——扫描面失效（0 结果 ≠ 通过）")
    for n in names:
        if n.endswith(".md"):
            info["md"] += 1
        else:
            info["other"] += 1
            if n not in registered:
                fails.append(f"`bazi/docs/{n}` 不是 Markdown 却没登记在 `REGISTERED`——"
                             f"「需要留存样例的进 docs 并说明」，说明在哪儿")
        if n not in tracked:
            fails.append(f"`bazi/docs/{n}` 未被 git 跟踪——没入库就不算留存样例，清 cache 时照样丢")
        if n in ignored:
            fails.append(f"`bazi/docs/{n}` 被 `.gitignore` 命中——留存区与忽略区口径打架")
    return fails, info


def selftest(names, tracked, ignored, registered) -> int:
    fails, info = check(names, tracked, ignored, registered)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：docs {info['files']} 个文件（md {info['md']}／机器件 {info['other']}），全部入库、无 ignore 命中")
    f1, _ = check(names, tracked - {names[0]}, ignored, registered)
    ok1 = any("未被 git 跟踪" in x for x in f1)
    f2, _ = check(names + ["snapshot.json"], tracked | {"snapshot.json"}, ignored, registered)
    ok2 = any("没登记在 `REGISTERED`" in x for x in f2)
    f3, _ = check(names, tracked, ignored + [names[0]], registered)
    ok3 = any("被 `.gitignore` 命中" in x for x in f3)
    print(f"  负例①（有一个文件未入库）判红={bool(f1)}，点名未跟踪={ok1}")
    print(f"  负例②（塞一个未登记的机器件）判红={bool(f2)}，点名未登记={ok2}")
    print(f"  负例③（有一个文件被 ignore 命中）判红={bool(f3)}，点名口径打架={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    names, tracked, ignored = snapshot()
    if "--selftest" in sys.argv:
        return selftest(names, tracked, ignored, REGISTERED)
    fails, info = check(names, tracked, ignored, REGISTERED)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ docs 三界之三：{info['files']} 个文件（Markdown {info['md']}／登记机器件 {info['other']}）"
          f"全部入库、无 ignore 命中、非 md 件均已登记")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
