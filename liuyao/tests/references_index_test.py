# -*- utf-8 -*-
"""references 三向对账：实存 ↔ 入口索引 ↔ 主题索引（2026-12-14，对齐八字 670/753 批）。

为什么需要它：六爻 24 份 references 里 README 只列 15 份、SKILL 只列 16 份，
**6 份两边都没登记**（baseline_amendments／closed_levers／oc008_dedupe_shadow／
open_conflicts_for_decision／readout_alignment／yuanshen_jishen_khyu）。
写了等于没写——任何人翻索引都找不到它。这与八字侧修掉的是同一类静默失效。

判据：
  1. 入口侧（README ∪ SKILL）必须**指向主题索引**，且入口侧引用不得有幽灵；
     —— 2026-12-14 改判据：README 是入口第一屏，不承担逐份罗列职责（与八字侧
     `references_index_test` 的「链式登记」同口径）。**覆盖责任在索引**，不在入口侧。
  2. SKILL 必须**点名** `references/liuyao_doc_index.md`（链式登记入口不可断）；
  3. 主题索引里被反引号包住的裸件名（补 `.md` 后）必须覆盖实存全部；
  4. 不得有幽灵项（登记了但盘上没有）；
  5. 计数非零（实存 ≥ 10），防「扫了 0 份文件」式假绿。

负例自证（`--selftest`，只改内存）四例：① 索引删一件 → 判红；② 塞幽灵路径 → 判红；
③ SKILL 删一行但索引仍在 → **不判红**（链式登记生效）；④ 索引也删 → 判红。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pytest

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
REFS = DISC / "references"
INDEX_NAME = "liuyao_doc_index.md"
CITE = re.compile(r"references/[A-Za-z0-9_\-\u4e00-\u9fff]+\.md")
BARE = re.compile(r"`([A-Za-z0-9_]+)`")
MIN_DISK = 10


def cited(text: str) -> set[str]:
    return {m.split("/")[-1] for m in CITE.findall(text)}


def index_cited(text: str, on_disk: set[str]) -> set[str]:
    return {t + ".md" for t in BARE.findall(text)} & on_disk


def check(readme: str, skill: str, on_disk: set[str], index_text: str) -> tuple[list[str], dict]:
    fails: list[str] = []
    r = cited(readme)
    k = cited(skill)
    ki = index_cited(index_text, on_disk)
    entry = r | k
    eff = k | ki
    info = {"disk": len(on_disk), "readme": len(r), "skill": len(k),
            "index": len(ki), "entry": len(entry)}
    if len(on_disk) < MIN_DISK:
        fails.append(f"references 只扫到 {len(on_disk)} 份 .md——0 结果 ≠ 通过")
    if INDEX_NAME not in k:
        fails.append(f"SKILL 未指向主题索引 references/{INDEX_NAME}（链式登记的入口断了）")
    if INDEX_NAME not in r:
        fails.append(f"README 未指向主题索引 references/{INDEX_NAME}（入口侧断了）")
    for label, got in (("README∪SKILL", entry), ("主题索引", ki)):
        # 索引自身允许被入口侧点名（那正是「指向索引」），不算幽灵
        ghost = sorted(got - on_disk - {INDEX_NAME})
        if ghost:
            fails.append(f"{label} 登记了盘上不存在的 references 文档：{ghost}")
    # 覆盖责任在索引：入口侧只需指向索引，不必逐份列（README 是入口第一屏）。
    miss = sorted(on_disk - ki)
    if miss:
        fails.append(f"主题索引漏登记（索引里查不到）：{miss}")
    return fails, info


def selftest(readme: str, skill: str, on_disk: set[str], index_text: str) -> int:
    fails, info = check(readme, skill, on_disk, index_text)
    if fails:
        print("✗ 正例未过，先补索引")
        for f in fails:
            print("  ", f)
        return 1

    # 负例①：索引删一份（覆盖责任在索引）→ 判红
    victim = sorted(cited(readme) - {INDEX_NAME})[0]
    rm = readme
    sk = skill
    ix = index_text.replace(f"`{victim[:-3]}`", "")
    f1, _ = check(rm, sk, on_disk, ix)
    ok1 = any("漏登记" in x for x in f1)

    # 负例②：塞幽灵
    f2, _ = check(readme, skill + "\n| `references/__no_such__doc.md` | 幽灵 |\n",
                  on_disk, index_text)
    ok2 = any("盘上不存在" in x for x in f2)

    # 负例③：SKILL 删一份非索引件的行但索引仍在 → 不判红（链式登记）
    victim2 = sorted(cited(skill) & {t + ".md" for t in BARE.findall(index_text)})[0]
    if victim2 == INDEX_NAME:
        victim2 = sorted((cited(skill) & {t + ".md" for t in BARE.findall(index_text)})
                         - {INDEX_NAME})[0]
    sk3 = "\n".join(l for l in skill.splitlines() if f"references/{victim2}" not in l)
    f3, _ = check(readme, sk3, on_disk, index_text)
    ok3 = not any("漏登记" in x for x in f3)

    # 负例④：SKILL 与索引都删 → 判红
    ix4 = index_text.replace(f"`{victim2[:-3]}`", "")
    f4, _ = check(readme, sk3, on_disk, ix4)
    ok4 = any("漏登记" in x for x in f4)

    print(f"  负例①（入口+索引删 `{victim}`）判红={bool(f1)}，点名漏登记={ok1}")
    print(f"  负例②（塞幽灵路径）判红={bool(f2)}，点名盘上不存在={ok2}")
    print(f"  负例③（SKILL 删 `{victim2}`·索引仍在）不判红={ok3}（链式登记生效）")
    print(f"  负例④（SKILL 与索引都删 `{victim2}`）判红={bool(f4)}，点名漏登记={ok4}")
    ok = ok1 and ok2 and ok3 and ok4
    print(f"[selftest] {'√ 四个负例自证成立：' if ok else '× 负例自证未过：'}"
          f"实存 {info['disk']}／入口 {info['entry']}"
          f"（README {info['readme']}＋SKILL {info['skill']}）／索引 {info['index']}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="六爻 references 三向对账门")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()

    # 索引自身不登记自己（同八字侧 references_index_test 的 EXEMPT 口径）
    on_disk = {p.name for p in REFS.glob("*.md")} - {INDEX_NAME}
    readme = (DISC / "README.md").read_text(encoding="utf-8")
    skill = (DISC / "SKILL.md").read_text(encoding="utf-8")
    index_path = REFS / INDEX_NAME
    if not index_path.is_file():
        print(f"× 缺主题索引：{index_path}")
        return 1
    index_text = index_path.read_text(encoding="utf-8")

    if args.selftest:
        return selftest(readme, skill, on_disk, index_text)

    fails, info = check(readme, skill, on_disk, index_text)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ references 三向对账（链式）：实存 {info['disk']} 份 ＝ 入口侧 "
          f"{info['entry']}（README {info['readme']}＋SKILL {info['skill']}）＝ "
          f"索引 {info['index']}（SKILL 以 `references/{INDEX_NAME}` 为入口；"
          f"无漏登记、无幽灵项）")
    return 0


# ---------------------------------------------------------------- pytest 原生入口
# 同 doc_topic_index_test.py：不登记进 bridge（避免拖慢 CI 的子进程），
# 但提供原生 `def test_` 让 pytest 真收集到，不留「import 了却 0 用例」的空转。

def _load() -> tuple[str, str, set[str], str]:
    on_disk = {p.name for p in REFS.glob("*.md")} - {INDEX_NAME}
    readme = (DISC / "README.md").read_text(encoding="utf-8")
    skill = (DISC / "SKILL.md").read_text(encoding="utf-8")
    index_text = (REFS / INDEX_NAME).read_text(encoding="utf-8")
    return readme, skill, on_disk, index_text


def test_three_way_index_consistent():
    readme, skill, on_disk, index_text = _load()
    fails, _ = check(readme, skill, on_disk, index_text)
    assert fails == [], fails


def test_selftest_negative_cases():
    readme, skill, on_disk, index_text = _load()
    assert selftest(readme, skill, on_disk, index_text) == 0


if __name__ == "__main__":
    raise SystemExit(main())
