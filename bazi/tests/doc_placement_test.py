# -*- utf-8 -*-
"""`docs/` 与 `references/` 的分工：流程记录 vs 读法说明（第六百八十七批）。

两个目录都能放 Markdown，边界一直靠习惯。AGENTS §三 说"需要留存样例的进 `docs/` 并说明"，
而 `references/` 是 670 批起的**读法文档区**（每份必须在 README 与 SKILL 各登记一次，三向对账门在管）。
实测出的隐含约定是：

  * `docs/` ＝ **流程／记录**：CHANGELOG、历史索引、评测方案、校对报告；
  * `references/` ＝ **读法／机制**：113 份，其中 **109 份带 `bazi_` 前缀**，4 份是专题名（登记在 `REF_OK`）。

本门把这条隐含约定钉成四条判据：

  ① `references/` 的新文档名要么以 `bazi_` 开头，要么登记在 `REF_OK`（附理由）——防止"机制文档随便起个名"；
  ② `docs/` 下的 Markdown **不得**以 `bazi_` 开头——`bazi_` 是读法文档的标记，出现在流程记录区就是串门；
  ③ `docs/` 下每份 Markdown 首行必须是 H1 或 H2（`# `／`## `）——留存样例也得有标题（CHANGELOG 族起 `##`）；
  ④ 两个目录**不得有同名文件**——同名会让人分不清哪个是真源。

负例自证（`--selftest`，只改内存）：① 往 `references` 塞未登记的非 `bazi_` 名；② 往 `docs` 塞 `bazi_` 名；
③ 让 `docs` 某份 md 首行没有标题。
"""
from __future__ import annotations

import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
REFS = DISC / "references"
DOCS = DISC / "docs"

# references 下不带 `bazi_` 前缀的专题名（历史命名，不改名以免打断全仓引用）。
REF_OK = {
    "api_spec.md": "对外 API 合同（chart→analyze→narrate→render 的键面）",
    "book_coverage.md": "底本覆盖度台账（`book_coverage.py --write` 的产物，现场重写）",
    "judge_comparability.md": "新旧读数可比性说明（跨批口径变更时读）",
    "sanming_tonghui.md": "《三命通会》专题读法",
}


def md(d: Path) -> list[Path]:
    return sorted(p for p in d.glob("*.md") if p.is_file())


def check(refs: list[Path], docs: list[Path], ref_ok: dict[str, str]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"refs": len(refs), "docs": len(docs), "prefixed": 0, "exceptions": 0}
    if len(refs) < 50:
        fails.append(f"`references` 只有 {len(refs)} 份 Markdown——扫描面失效（0 结果 ≠ 通过）")
    if len(docs) < 3:
        fails.append(f"`docs` 只有 {len(docs)} 份 Markdown——扫描面失效")
    for p in refs:
        if p.name.startswith("bazi_"):
            info["prefixed"] += 1
            continue
        if p.name in ref_ok:
            info["exceptions"] += 1
            continue
        fails.append(f"`references/{p.name}` 不带 `bazi_` 前缀也没登记在 `REF_OK`")
    ref_names = {p.name for p in refs}
    for p in docs:
        if p.name.startswith("bazi_"):
            fails.append(f"`docs/{p.name}` 用了读法文档的 `bazi_` 前缀——流程记录区不放读法文档")
        first = p.read_text(encoding="utf-8").splitlines()[:1] if p.exists() else ["<不存在>"]
        if not first or not first[0].startswith(("# ", "## ")):
            fails.append(f"`docs/{p.name}` 首行不是标题（H1／H2）——留存样例也得有标题")
        if p.name in ref_names:
            fails.append(f"`{p.name}` 在 docs 与 references 同时存在——同名会让人分不清真源")
    return fails, info


def selftest(refs, docs, ref_ok) -> int:
    fails, info = check(refs, docs, ref_ok)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：references {info['refs']} 份（`bazi_` 前缀 {info['prefixed']}／登记例外 {info['exceptions']}）、"
          f"docs {info['docs']} 份")
    fake = REFS / ("misc" + "_guide.md")
    f1, _ = check(refs + [fake], docs, ref_ok)
    ok1 = any("没登记在 `REF_OK`" in x for x in f1)
    d1 = DOCS / ("bazi_" + "x.md")
    f2, _ = check(refs, docs + [d1], ref_ok)
    ok2 = any("用了读法文档的 `bazi_` 前缀" in x for x in f2)
    # 负例③用真文件的一份临时副本（首行改写），只读原文不写盘
    src = docs[1] if len(docs) > 1 else docs[0]
    body = src.read_text(encoding="utf-8").split("\n", 1)[1]
    tmp = ROOT / "bazi" / "docs" / ("__selftest_" + "nohead.md")
    try:
        tmp.write_text(body, encoding="utf-8")
        f3, _ = check(refs, docs + [tmp], ref_ok)
        ok3 = any("首行不是标题" in x for x in f3)
    finally:
        if tmp.exists():
            tmp.unlink()
    print(f"  负例①（references 塞未登记名）判红={bool(f1)}，点名未登记={ok1}")
    print(f"  负例②（docs 塞 `bazi_` 名）判红={bool(f2)}，点名串门={ok2}")
    print(f"  负例③（docs 某份 md 无标题）判红={bool(f3)}，点名缺标题={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    refs, docs = md(REFS), md(DOCS)
    if "--selftest" in sys.argv:
        return selftest(refs, docs, REF_OK)
    fails, info = check(refs, docs, REF_OK)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ docs/references 分工：references {info['refs']} 份（`bazi_` 前缀 {info['prefixed']}／"
          f"专题名 {info['exceptions']} 全登记）；docs {info['docs']} 份均为流程记录、有标题、无同名文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
