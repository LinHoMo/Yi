# -*- utf-8 -*-
"""文档引用运行期文件时，不许带学科前缀（第七百二十一批）。

死链门只看**带学科前缀**的路径（`bazi/scratch/…`），而运行期目录整类豁免的是**不带前缀的**
相对写法（`RUNTIME_DIRS = ("outputs/", "scratch/", "logs/", "assets/")`）。于是同一个文件两种写法，
命运完全不同：

- `scratch/_check_run.log` —— 豁免，随时清掉也不会判红；
- `bazi/scratch/_check_run.log` —— 当真路径校验，`scratch/` 一清就成死链。

实测（721，把整个 `bazi/scratch/` 删掉后跑 `check.py`）：**EXIT=1**，6 条死链全部指向
`scratch/` 里的一次性探针（`scratch/_probe714b.py`、`scratch/_probe698d.py`、`scratch/_probe702.py`、`scratch/_chlog_append.py`）。
也就是说：**照仓库自己的口径清一次 `scratch/`，门禁就红** —— 而 710 批已经说过 `scratch/`
能随手清。这不是探针的错，是文档写法选了会死链的那一种。

本门把这条写法钉住：说明性文档（`README.md`／`SKILL.md`／`references/*.md`／`docs/*.md` 不含
历史 CHANGELOG）与 `dev_tools/`／`eval/` 的注释里，运行期路径一律用**学科内相对形式**。

负例自证（`--selftest`，只改内存）：① 注入一条带前缀的引用；② 同一条改成相对写法不判红；
③ 扫描面清空。
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
PREFIXED = re.compile(r"(?:bazi|liuyao)/(?:scratch|logs|assets|outputs)/[A-Za-z0-9_.\-]+")
BARE = re.compile(r"(?<![\w./])(?:scratch|logs|assets|outputs)/[A-Za-z0-9_.\-]+")

HISTORIC = {"CHANGELOG.md", "CHANGELOG-HISTORY-INDEX.md", "CHANGELOG-ARCHIVE.md"}
# 跨科只读的**实测记录**：EVAL-PLAN 里对照六爻侧真实在盘的文件（2167 B），不是本书科会写的东西，
# 清本书科的 `scratch/` 也不会让它失效。它记的是"当时实测"，改写成占位反而丢掉证据。
KNOWN_CROSS = {("docs/EVAL-PLAN.md", "liuyao/logs/divination_events.jsonl")}


def targets() -> list[Path]:
    out = [DISC / "README.md", DISC / "SKILL.md"]
    out += sorted((DISC / "references").glob("*.md"))
    out += [p for p in sorted((DISC / "docs").glob("*.md")) if p.name not in HISTORIC]
    out += sorted((DISC / "dev_tools").glob("*.py"))
    out += sorted((DISC / "eval").glob("*.py"))
    return [p for p in out if p.is_file()]


def scan(texts: dict[str, str]) -> tuple[list[tuple[str, int, str]], int]:
    """返回（违规清单, 裸写法条数）。"""
    bad, bare = [], 0
    for rel, s in texts.items():
        for i, line in enumerate(s.splitlines(), 1):
            for m in PREFIXED.finditer(line):
                if (rel.split("/", 1)[1], m.group(0)) in KNOWN_CROSS:
                    continue
                bad.append((rel, i, m.group(0)))
            bare += len(BARE.findall(line))
    return bad, bare


def judge(texts: dict[str, str]) -> tuple[list[str], int]:
    bad, bare = scan(texts)
    fails = [f"{rel}:{ln} 运行期引用带学科前缀 → `{hit}`（清一次 `scratch/` 就成死链；"
             f"改成学科内相对写法 `scratch/…`）" for rel, ln, hit in bad]
    if not texts:
        fails.append("扫描面为空——0 结果 ≠ 通过")
    if bare == 0:
        fails.append("一条相对写法的运行期引用都没扫到——口径或扫描面不对")
    return fails, bare


def read_all() -> dict[str, str]:
    return {p.relative_to(ROOT).as_posix(): io.open(p, encoding="utf-8", errors="replace").read()
            for p in targets()}


def main() -> int:
    texts = read_all()

    if "--selftest" in sys.argv:
        fails, bare = judge(texts)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：{len(texts)} 份文件｜相对写法 {bare} 处｜带前缀 0")
        inj = (("bazi" + "/scratch/" + "_check_run.log"),)
        bad = dict(texts)
        k = next(iter(sorted(bad)))
        bad[k] = bad[k] + "\n注入：`" + inj[0] + "`\n"
        f1, _ = judge(bad)
        f2, _ = judge({k: texts[k] + "\n注入：`scratch/" + "_check_run.log`\n"})
        f3, _ = judge({})
        ok1 = any("带学科前缀" in x for x in f1)
        ok2 = not any("带学科前缀" in x for x in f2)
        ok3 = any("扫描面为空" in x for x in f3)
        for label, v in (("①（注入带前缀引用）", ok1), ("②（相对写法不判红）", ok2),
                          ("③（扫描面清空）", ok3)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3))
        print(f"[selftest] {'√ 三个负例都判对' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails, bare = judge(texts)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 运行期引用写法：{len(texts)} 份文件｜学科内相对写法 {bare} 处｜带学科前缀 0"
          f"（清 `scratch/` 不会造出死链）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
