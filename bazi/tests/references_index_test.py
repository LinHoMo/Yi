# -*- utf-8 -*-
"""references 文档三向对账：实存 ↔ 入口索引 ↔ 主题索引（670 批／753 批／R3 尾项改判据）。

`bazi/references/*.md` 是学科的知识面（读法、口径、取证台账），入口侧两张表——`README.md`（贡献者视角）
与 `SKILL.md`（调用者视角，行里还带「何时问」列）——各自列一份索引。两张表长期只增不减、靠手写维护，
于是有两种静默失效：**新写的文档没人登记**（写了等于没写，任何人翻索引都找不到它）、
**登记的路径不存在**（死指针，本该由死链门抓，但索引行是表格里的反引号串，容易被同一行的其它措辞带过）。

**753 批改判据（链式登记）**：SKILL 是**调用者**入口，不该承担逐份罗列 170 篇的职责——那份清单
的单一真源改为 `references/bazi_doc_index.md`（10 簇，自带「每份恰好出现一次」门
`tests/doc_topic_index_test.py`）。于是 SKILL 的义务从「列出全部」改为「指向索引」，而索引
必须自己完整。判据由「三向相等」改为「README ＝ 索引 ＝ 实存，且 SKILL 指向索引」：

**R3 尾项改判据（2026-12，README 瘦身）**：README 从 39.9KB 降到 4.9KB——它是**入口第一屏**，
同样不该承担逐份罗列 179 篇的职责。逐条摘要迁到 `docs/REFERENCES-CATALOG.md`（`docs/` 是
流程/记录区，`check_source_readings` 不扫它，不会把摘要里的「源L」当成待回验引文）。
判据再改一次：**README ∪ 目录文件 ＝ 实存**，README 自己只需保留指针与最常问的几行。

  1. README ∪ `docs/REFERENCES-CATALOG.md` 的 `references/*.md` 引用集必须等于实存集合；
  2. SKILL 必须**点名** `references/bazi_doc_index.md`（链不可断）；
  3. 索引里被反引号包住的**裸件名**（补 `.md` 后）必须覆盖实存全部——SKILL 与索引的并集也须等于实存；
  4. 不得有幽灵项（登记了但盘上没有）；
  5. 计数非零（实存 ≥ 50、README∪目录 ≥ 50），防「扫了 0 份文件」式假绿。

负例自证（`--selftest`，只改内存）四例：① 目录文件删一行 → 判红；② SKILL 塞幽灵 → 判红；
③ SKILL 删一行（索引仍在）→ **不判红**（这正是改判据的目的，必须显式证明它没退化）；
④ SKILL 与索引都删 → 判红。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "bazi" / "references"
CATALOG = ROOT / "bazi" / "docs" / "REFERENCES-CATALOG.md"
INDEX_NAME = "bazi_doc_index.md"
CITE = re.compile(r"references/[A-Za-z0-9_\-\u4e00-\u9fff]+\.md")
BARE = re.compile(r"`([A-Za-z0-9_]+)`")
EXEMPT_FROM_INDEX: set[str] = set()


def cited(text: str) -> set[str]:
    return {m.split("/")[-1] for m in CITE.findall(text)}


def index_cited(text: str, on_disk: set[str]) -> set[str]:
    """索引用**裸件名**（不带 `references/` 与 `.md`），补后缀后与实存取交。

    取交的原因：索引里还夹着别的反引号词（如 `MAIN_STYLE_TESTS`），那些不是文档名；
    索引自身的幽灵项由 `doc_topic_index_test.py` 逐条判，本门不重复管。
    """
    return {t + ".md" for t in BARE.findall(text)} & on_disk


def check(readme: str, skill: str, on_disk: set[str], index_text: str,
          catalog: str = "") -> tuple[list[str], dict]:
    fails = []
    r_readme = cited(readme)
    r_catalog = cited(catalog)
    r = r_readme | r_catalog          # 入口侧＝README ∪ 全量目录（R3 尾项）
    k = cited(skill)
    ki = index_cited(index_text, on_disk)
    eff = k | ki
    info = {"disk": len(on_disk), "readme": len(r), "readme_only": len(r_readme),
            "catalog": len(r_catalog), "skill": len(k), "index": len(ki)}
    if len(on_disk) < 50:
        fails.append(f"references 只扫到 {len(on_disk)} 份 .md——0 结果 ≠ 通过")
    if len(r) < 50:
        fails.append(f"索引识别量异常：README∪目录 {len(r)} 条（应 ≥ 50）")
    if not r_catalog:
        fails.append(
            f"全量目录 `docs/{CATALOG.name}` 未贡献任何 references 引用——"
            f"README 瘦身后目录是唯一逐份登记面，缺了就等于漏登记全部")
    if INDEX_NAME not in k:
        fails.append(f"SKILL 未指向主题索引 references/{INDEX_NAME}（链式登记的入口断了）")
    for label, got in (("README∪目录", r), ("SKILL", k)):
        ghost = sorted(got - on_disk)
        if ghost:
            fails.append(f"{label} 登记了盘上不存在的 references 文档：{ghost}")
    miss = sorted(on_disk - eff - EXEMPT_FROM_INDEX)
    if miss:
        fails.append(f"索引漏登记（README∪目录/SKILL/索引三处都查不到）：{miss}")
    if r != eff:
        only_r = sorted(r - eff)
        only_k = sorted(eff - r)
        fails.append(f"两张索引不对应：仅入口侧 {only_r}／仅 SKILL＋索引 {only_k}")
    return fails, info


def selftest(readme: str, skill: str, on_disk: set[str], index_text: str,
             catalog: str = "") -> int:
    fails, info = check(readme, skill, on_disk, index_text, catalog)
    if fails:
        print("✗ 正例未过，先补索引")
        for f in fails:
            print("  ", f)
        return 1
    # 负例①：从全量目录里删一行（README 已瘦身，逐份登记面在目录文件）
    # 取样必须避开 README 保留的少数几行——否则删了目录也仍被 README 覆盖，测不出东西。
    catalog_only = sorted(cited(catalog) - cited(readme))
    if not catalog_only:
        print("✗ 负例①取样失效：目录与 README 没有差集（README 又列全量了？）")
        return 1
    victim = catalog_only[0]
    f1, _ = check(readme, skill, on_disk, index_text,
                  "\n".join(l for l in catalog.splitlines()
                            if f"references/{victim}" not in l))
    ok1 = any("不对应" in x or "索引漏登记" in x for x in f1)
    f2, _ = check(readme, skill + "\n| `references/__no_such__doc.md` | 幽灵 | 幽灵 |\n",
                  on_disk, index_text, catalog)
    ok2 = any("盘上不存在" in x for x in f2)
    ki = index_cited(index_text, on_disk)
    victim2 = sorted(cited(skill) & ki)[0]
    stripped_skill = "\n".join(l for l in skill.splitlines() if f"references/{victim2}" not in l)
    f3, _ = check(readme, stripped_skill, on_disk, index_text, catalog)
    ok3 = not any("漏登记" in x for x in f3)
    stripped_index = index_text.replace(f"`{victim2[:-3]}`", "")
    f4, _ = check(readme, stripped_skill, on_disk, stripped_index, catalog)
    ok4 = any("索引漏登记" in x for x in f4)
    print(f"  负例①（全量目录删 `{victim}` 那行）判红={bool(f1)}，点名漏登记={ok1}")
    print(f"  负例②（SKILL 塞幽灵路径）判红={bool(f2)}，点名盘上不存在={ok2}")
    print(f"  负例③（SKILL 删 `{victim2}` 那行·索引仍在）不判红={ok3}（链式登记生效）")
    print(f"  负例④（SKILL 与索引都删 `{victim2}`）判红={bool(f4)}，点名漏登记={ok4}")
    ok = ok1 and ok2 and ok3 and ok4
    print(f"[selftest] {'√ 四个负例自证成立：' if ok else '× 负例自证未过：'}"
          f"实存 {info['disk']}／入口侧 {info['readme']}"
          f"（README {info['readme_only']}＋目录 {info['catalog']}）"
          f"／SKILL {info['skill']}／索引 {info['index']}")
    return 0 if ok else 1


def main() -> int:
    on_disk = {p.name for p in REFS.glob("*.md")}
    readme = (ROOT / "bazi" / "README.md").read_text(encoding="utf-8")
    skill = (ROOT / "bazi" / "SKILL.md").read_text(encoding="utf-8")
    index_text = (REFS / INDEX_NAME).read_text(encoding="utf-8")
    catalog = CATALOG.read_text(encoding="utf-8") if CATALOG.is_file() else ""
    if "--selftest" in sys.argv:
        return selftest(readme, skill, on_disk, index_text, catalog)
    fails, info = check(readme, skill, on_disk, index_text, catalog)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ references 三向对账（链式）：实存 {info['disk']} 份 ＝ 入口侧 {info['readme']} 条"
          f"（README {info['readme_only']}＋`docs/{CATALOG.name}` {info['catalog']}）＝ "
          f"索引 {info['index']} 条（SKILL 以 `references/{INDEX_NAME}` 为入口；"
          f"无漏登记、无幽灵项）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
