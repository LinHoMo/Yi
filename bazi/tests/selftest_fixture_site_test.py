# -*- utf-8 -*-
"""自检夹具落点（第七百一十一批）：负例不许写进真源目录。

710 批问过"`scratch/` 能不能随手清"，本批问另一半：**负例夹具落在哪儿？**
`AGENTS.md` §四.8 的口径是"自检夹具只走临时目录"。实测（711）全仓只有 **2 类**固定名夹具
**落在真源目录里**：

| 门 | 夹具 | 落点 |
|---|---|---|
| `check_case_isolation.py:87` | `_selftest_isolation_core_leak.py` | **`<科>/core/`**（产物目录） |
| `check_doc_refs.py:244` | `_selftest_deadref.md` | **`<科>/references/`**（留存区、计入 `FLOOR_REFS`） |

它在两科 `dev_tools/` 与 `devkit/shared/` 各一份，共 **6 处**。代价实测：**同时起两个
`check.py --fast`，两个都 rc=1**（点名 `[11] 文档活引用可达性`、`[13] 案例库隔离`）——因为
两个进程互踩同一批固定名文件；单跑则绿。若某次跑到一半被杀，`_selftest_deadref.md` 会留在
`references/`，把"实存 133 份"顶成 134，三向对账当场红。

判据：
  ① 源码里"固定名 `_selftest_*` 文件 ＋ 真源目录（core／data／docs／references／cases）"的写点，
     必须与登记值**逐条相符**（新出现即红；哪天修成临时目录，登记变空 → 也要同批改账）；
  ② 每个写点所在文件必须有 `unlink` 清理（不许只写不清）；
  ③ **盘上不许有残留**：这些固定名文件此刻不允许存在（跑到一半被杀留下的就是残留）；
  ④ 扫描面非零。

【跨科只读】只读源码文本与盘面，不执行、不写六爻目录。
负例自证（`--selftest`，只改内存）：① 多一处未登记夹具；② 假残留（盘上存在的固定名）；
③ 写点没有 unlink；④ 扫描面清空。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DIRS = ("bazi/dev_tools", "liuyao/dev_tools", "devkit/shared")
PRODUCT = r'"(core|data|docs|references|cases)"'
HIT = re.compile(r'"_selftest[_A-Za-z0-9.\-]*"')

# 已登记（711 批实测：6 处，两科 ＋ devkit 各一份）
KNOWN_FIXED = {
    ("bazi/dev_tools/check_case_isolation.py", "_selftest_isolation_core_leak.py"): "core/",
    ("bazi/dev_tools/check_doc_refs.py", "_selftest_deadref.md"): "references/",
    ("liuyao/dev_tools/check_case_isolation.py", "_selftest_isolation_core_leak.py"): "core/",
    ("liuyao/dev_tools/check_doc_refs.py", "_selftest_deadref.md"): "references/",
    ("devkit/shared/check_case_isolation.py", "_selftest_isolation_core_leak.py"): "core/",
    ("devkit/shared/check_doc_refs.py", "_selftest_deadref.md"): "references/",
}


def scan_sites() -> dict[tuple[str, str], str]:
    """返回 {(文件, 夹具名): 目录桶}。"""
    out: dict[tuple[str, str], str] = {}
    for d in DIRS:
        for p in sorted((ROOT / d).glob("*.py")):
            rel = p.relative_to(ROOT).as_posix()
            for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
                if not re.search(PRODUCT, line):
                    continue
                for m in HIT.finditer(line):
                    out[(rel, m.group(0).strip('"'))] = re.search(PRODUCT, line).group(1)
    return out


def has_cleanup(rel: str) -> bool:
    src = (ROOT / rel).read_text(encoding="utf-8", errors="replace")
    return "unlink(" in src


def leftovers(names: set[str]) -> list[str]:
    """盘上是否真有这些固定名文件（在任一路径下）。"""
    out = []
    for name in sorted(names):
        for p in list((ROOT / "bazi").rglob(name)) + list((ROOT / "liuyao").rglob(name)):
            out.append(p.relative_to(ROOT).as_posix())
    return out


def check(sites: dict[tuple[str, str], str], known: dict[tuple[str, str], str],
          cleanup: dict[str, bool], left: list[str]) -> tuple[list[str], dict]:
    fails: list[str] = []
    for key, bucket in sorted(sites.items()):
        if key not in known:
            fails.append(f"`{key[0]}` 把自检夹具 `{key[1]}` 写进 **{bucket}**（真源目录）——"
                         f"固定名夹具必须挪临时目录，或登记理由")
        elif not cleanup.get(key[0], False):
            fails.append(f"`{key[0]}` 写了固定名夹具却没有 `unlink` 清理——跑到一半被杀就留残留")
    for key in sorted(known):
        if key not in sites:
            fails.append(f"登记的夹具 `{key[1]}`（{key[0]}）在盘上找不到——修成临时目录了就同批删登记")
    for rel in left:
        fails.append(f"盘上残留 `{rel}`——这是自检跑到一半被杀留下的，会污染真源目录的计数")
    if not sites:
        fails.append("一处固定名夹具都没扫到——0 结果 ≠ 通过")
    return fails, {"sites": len(sites), "left": len(left)}


def main() -> int:
    sites = scan_sites()
    cleanup = {rel: has_cleanup(rel) for rel in {k[0] for k in sites} | {k[0] for k in KNOWN_FIXED}}
    left = leftovers({k[1] for k in sites})
    if "--selftest" in sys.argv:
        f0, info = check(sites, KNOWN_FIXED, cleanup, left)
        if f0:
            print("✗ 正例未过：")
            for f in f0:
                print("  ", f)
            return 1
        print(f"  正例：固定名夹具 {info['sites']} 处（全在册、都有 unlink）、盘上残留 0")
        f1, _ = check({**sites, ("bazi/dev_tools/" + "new_gate.py", "_selftest_x.md"): "docs"},
                      KNOWN_FIXED, cleanup, left)
        ok1 = any("未登记" not in x and "必须挪临时目录" in x for x in f1)
        f2, _ = check(sites, KNOWN_FIXED, cleanup, ["bazi/references/_selftest_deadref.md"])
        ok2 = any("盘上残留" in x for x in f2)
        f3, _ = check(sites, KNOWN_FIXED, {k[0]: False for k in sites}, left)
        ok3 = any("没有 `unlink`" in x for x in f3)
        f4, _ = check({}, KNOWN_FIXED, cleanup, left)
        ok4 = any("0 结果 ≠ 通过" in x for x in f4)
        for label, v in (("①（未登记夹具）", ok1), ("②（盘上残留）", ok2),
                          ("③（写点无 unlink）", ok3), ("④（扫描面清空）", ok4)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails, info = check(sites, KNOWN_FIXED, cleanup, left)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 自检夹具落点：固定名夹具 {info['sites']} 处全在册、都有 `unlink`、盘上无残留；"
          f"其中 6 处写在真源目录（并发互踩、残留污染已在账上，见"
          f"`references/bazi_selftest_fixture_site.md`）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
