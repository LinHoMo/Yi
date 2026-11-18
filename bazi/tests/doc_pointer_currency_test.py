# -*- utf-8 -*-
"""文档里的「断言指针」必须指得对、且不钉会漂的项号（第七百五十一批）。

751 收口时实测：references 里有 **131 处**写着「`bridge_test.py` 第 N 项」。N 是**位置**，
名单每插一件就整体漂——实测 78 处已经漂了（例：`banhe_test` 记第 27 项，实际第 29 项）。
§六.6 的口径是「现在时数字改指真源」，所以本门：

① **硬编号即红**：文档里再出现「第 <数字> 项」这种位置指针就判红——位置会漂，件名不会；
② **件名必须真在册**：文档引用的每个 `bazi/tests/*.py` 必须在盘，且确实在 `MAIN_STYLE_TESTS`；
   不在册 = 文档声称"有门"，实际桥测跑不到它（假事实）；
③ **dev_tools 引用必须在盘**（`__` 前缀的负例词表除外，沿用死链门口径）。

负例自证（`--selftest`，只改内存）：① 塞一条硬编号；② 引用幽灵测试件；③ 引用在盘但不在册的件；
④ 引用不存在的 dev_tool。

⚠ 本门读 168 份文档 + README/SKILL，只读。
"""
from __future__ import annotations

import ast
import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DOCS = [*sorted((ROOT / "bazi" / "references").glob("*.md")),
        ROOT / "bazi" / "README.md", ROOT / "bazi" / "SKILL.md"]

HARD_IDX = re.compile(r"bridge_test\.py`?\s*第\s*\d+\s*项")
TEST_REF = re.compile(r"`?(bazi/(?:tests|dev_tools)/[A-Za-z0-9_]+\.py)")
NEGATIVE = ("__does_not_exist__", "definitely_missing", "nope.py", "_selftest_", "__no_such__")


def bridge_names() -> list[str]:
    src = io.open(ROOT / "bridge_test.py", encoding="utf-8").read()
    tree = ast.parse(src)
    vals = [list(ast.literal_eval(n.value)) for n in ast.walk(tree)
            if isinstance(n, ast.AnnAssign) and getattr(n.target, "id", "") == "MAIN_STYLE_TESTS"]
    assert len(vals) == 1, "MAIN_STYLE_TESTS 必须只有一处"
    return vals[0]


def scan(names: list[str]) -> dict:
    hard, ghost, untracked, bad_tool, refs = [], [], [], [], 0
    for p in DOCS:
        t = io.open(p, encoding="utf-8").read()
        for m in HARD_IDX.finditer(t):
            hard.append((p.name, t[:m.start()].count("\n") + 1, m.group(0)))
        # 同一行里既有 bridge_test.py 又有「第 N 项」也算位置指针（含「最后一项，第 95 项」式）
        for i, line in enumerate(t.split("\n"), 1):
            if "bridge_test.py" in line and re.search(r"第\s*\d+\s*项", line):
                hard.append((p.name, i, line.strip()[:80]))
        for m in TEST_REF.finditer(t):
            rel = m.group(1)
            if any(n in rel for n in NEGATIVE):
                continue
            refs += 1
            if not (ROOT / rel).exists():
                ghost.append((p.name, rel))
            elif rel.startswith("bazi/tests/") and rel not in names:
                untracked.append((p.name, rel))
            elif rel.startswith("bazi/dev_tools/") and not (ROOT / rel).exists():
                bad_tool.append((p.name, rel))
    return {"hard": hard, "ghost": ghost, "untracked": untracked, "bad_tool": bad_tool,
            "refs": refs, "names": names}


def judge(m: dict) -> list[str]:
    fails = []
    for name, line, txt in m["hard"]:
        fails.append(f"{name}:{line} 钉了位置指针「{txt}」——名单一插件就漂，改写成「`MAIN_STYLE_TESTS` 名单内」")
    for name, rel in m["ghost"]:
        fails.append(f"{name} 引用的 {rel} 不存在——文档在指一件不存在的门")
    for name, rel in m["untracked"]:
        fails.append(f"{name} 引用的 {rel} 在盘但不在 `MAIN_STYLE_TESTS`——声称有门，桥测却跑不到")
    for name, rel in m["bad_tool"]:
        fails.append(f"{name} 引用的 {rel} 不在盘")
    return fails


def main() -> int:
    names = bridge_names()
    m = scan(names)

    if "--selftest" in sys.argv:
        base = judge(m)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(DOCS)} 份文档、{m['refs']} 处件名引用，硬编号 0；件全部在盘且在册（名单 {len(names)} 件）")
        f1 = judge({"hard": [("x.md", 1, "bridge_test.py 第 42 项")], "ghost": [], "untracked": [], "bad_tool": [], "refs": 0, "names": names})
        f2 = judge({"hard": [], "ghost": [("x.md", "bazi/tests/__does_not_exist__ghost.py")], "untracked": [], "bad_tool": [], "refs": 1, "names": names})
        f3 = judge({"hard": [], "ghost": [], "untracked": [("x.md", "bazi/tests/banhe_test.py")], "bad_tool": [], "refs": 1, "names": [n for n in names if n != "bazi/tests/banhe_test.py"]})
        f4 = judge({"hard": [], "ghost": [], "untracked": [], "bad_tool": [("x.md", "bazi/dev_tools/__no_such__probe.py")], "refs": 1, "names": names})
        ok1 = any("位置指针" in x for x in f1)
        ok2 = any("不存在的门" in x for x in f2)
        ok3 = any("桥测却跑不到" in x for x in f3)
        ok4 = any("不在盘" in x for x in f4)
        for label, v in (("①（硬编号）", ok1), ("②（幽灵件）", ok2),
                          ("③（在盘但不在册）", ok3), ("④（dev_tool 不存在）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(m)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 断言指针：{len(DOCS)} 份文档、{m['refs']} 处件名引用——硬编号 0，件名全部在盘且在册")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
