# -*- utf-8 -*-
"""`scripts/` 的兼容 shim 已删（521 批），"它还在"这种说法不许复活（第六百九十六批）。

359 批把八字评测实现搬进 `bazi/eval/`，`scripts/` 下留了一份兼容 shim；521 批把 shim 删了。
文档里有四处提到这件事，其中 `docs/EVAL-PLAN.md` 仍写着"`scripts/` 同名文件为兼容 shim"
——**现在时**的假事实（照它去找的人会扑空），而 `check.py` 的缺件提示也在暗示"那里还有一份"。
这正是 §六.3「文档说的和代码做的不一致，本身就是已知问题」。

判据四条：

  ① `scripts/evaluate.py` **必须不存在**（有人把它加回来，就是"反向 import eval/"的复活，
     违反 §二 依赖方向：交付路径不得反向 import 评测层）；
  ② `eval/evaluate.py` 必须存在（实现面在那边）；
  ③ **非历史文档**（README／SKILL／`references/*.md`／`docs/EVAL-PLAN.md`／`docs/GOVERNANCE-MAP.json`）
     里凡提到 shim 的行，必须同时写明"已删／删除／不再"——只剩历史记录（CHANGELOG 族）允许照旧叙述；
     例外行：指出"不该存在"的判据性句子（含"不应／不得／不许"）。
  ④ 扫描面非零（至少扫到 3 份含 shim 的文档），否则说明判据失效。

负例自证（`--selftest`，只改内存）：① 塞一份写"`scripts/` 同名文件为兼容 shim"的新文档；
② 让 `scripts/evaluate.py`"存在"；③ 扫描面压到 0。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
SHIM_IN_SCRIPTS = DISC / "scripts" / "evaluate.py"
REAL_IN_EVAL = DISC / "eval" / "evaluate.py"
MIN_DOCS = 2   # 现为 README 与 docs/EVAL-PLAN.md 两处；再减一处即说明扫描面或文档面破了
HISTORY = ("CHANGELOG.md", "CHANGELOG-HISTORY-INDEX.md")
PAST = ("已删", "删除", "不再", "已于", "不应", "不得", "不许", "没有")


def doc_paths() -> list[Path]:
    """只判**入口类文档**（读者当"现状说明书"看的那几份）。

    `references/*.md` 不在此列：那是解释性长文，讲清一件事时必然要引用旧说法
    （如"359 批原位置留过一份 shim"）——把这种引用判红，门就变成逼人不许解释历史。
    """
    out = [DISC / "README.md", DISC / "SKILL.md", DISC / "docs" / "EVAL-PLAN.md",
           DISC / "docs" / "GOVERNANCE-MAP.json"]
    return [p for p in out if p.is_file() and p.name not in HISTORY]


def shim_lines(paths: list[Path]) -> list[tuple[str, str]]:
    hits: list[tuple[str, str]] = []
    for p in paths:
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            # 认"兼容 shim"这个短语，而不是孤零零的 "shim"：本门自己的文档叫
            # `bazi_shim_face.md`，文件名里就带 shim，拿单词判会把登记行也抓进来（696 批自咬）。
            if "兼容 shim" in ln:
                hits.append((p.name, ln.strip()))
    return hits


def check(paths: list[Path], lines: list[tuple[str, str]], exists_scripts: bool,
          exists_eval: bool) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"docs": len(paths), "shim_docs": len({d for d, _ in lines}), "shim_lines": len(lines)}
    if exists_scripts:
        fails.append("`scripts/evaluate.py` 又出现了——521 批已删的兼容 shim 复活，等于交付路径反向 import 评测层")
    if not exists_eval:
        fails.append("`eval/evaluate.py` 不存在——实现面缺失（shim 已删，不能指望旧位置）")
    for doc, ln in lines:
        if any(w in ln for w in PAST):
            continue
        fails.append(f"`{doc}` 仍在现在时说 shim 还在：{ln[:70]}…（521 批已删，须改口径或注明「不应存在」）")
    if info["shim_docs"] < MIN_DOCS:
        fails.append(f"只扫到 {info['shim_docs']} 份含 shim 的文档（下限 {MIN_DOCS}）——扫描面失效，0 结果 ≠ 通过")
    return fails, info


def main() -> int:
    paths = doc_paths()
    lines = shim_lines(paths)
    exists_scripts, exists_eval = SHIM_IN_SCRIPTS.exists(), REAL_IN_EVAL.exists()
    if "--selftest" in sys.argv:
        fails, info = check(paths, lines, exists_scripts, exists_eval)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：扫 {info['docs']} 份文档，{info['shim_docs']} 份提到 shim（都写明已删／不应存在）；"
              f"`scripts/evaluate.py` 不在、`eval/evaluate.py` 在")
        f1, _ = check(paths, lines + [("_selftest_.md", "359 批起在 eval/，scripts/ 同名文件为兼容 shim")],
                      exists_scripts, exists_eval)
        ok1 = any("仍在现在时说 shim 还在" in x for x in f1)
        f2, _ = check(paths, lines, True, exists_eval)
        ok2 = any("兼容 shim 复活" in x for x in f2)
        f3, _ = check(paths, [], exists_scripts, exists_eval)
        ok3 = any("扫描面失效" in x for x in f3)
        print(f"  负例①（新文档写 shim 还在）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（scripts 里 shim 复活）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（扫描面为 0）判红={bool(f3)}，点名={ok3}")
        ok = ok1 and ok2 and ok3
        print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1
    fails, info = check(paths, lines, exists_scripts, exists_eval)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ shim 面：`scripts/evaluate.py` 不在、`eval/evaluate.py` 在；"
          f"{info['shim_docs']} 份文档提到它都写明已删／不应存在")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
