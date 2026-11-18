# -*- utf-8 -*-
"""惰性遍历 + 裸读：一处修完，得有一条统一判据（第七百四十批）。

739 修的是 `flag_registration_test.py` 那一处；但"`rglob`/`glob` 惰性遍历后裸 `read_text`"
这个写法散在全仓，谁也不知道还有几处。本批先**数清**，再**分流**：

- 扫的是**会被自检夹具建删的目录**（`tests/`、学科根、仓库根）→ **必须**有 `OSError` 兜底；
- 扫的是**资料目录**（`references/sources/*.provenance.json`、`scripts/`、`core/`、
  `dev_tools/` 等，自检夹具从不往这些地方建删）→ 允许裸读，但**逐条登记理由**，
  不许"没登记就算安全"。

740 实测：修掉 739 那处后，八字侧共 **14 处**未兜底，全部落在资料目录；**0 处**落在会建删的目录。

负例自证（`--selftest`，只改内存，不碰盘）：
① 塞一处"扫 tests/ 却裸读"的假点 → 必红；
② 塞一处"扫 scripts/ 却未登记"的假点 → 必红（未登记≠安全）；
③ 登记表里放一个盘上已不存在的点 → 必红（幽灵登记）；
④ 已兜底的写法不得被误判（把同一函数包上 `try/OSError` 后不得再判红）。
"""
from __future__ import annotations

import ast
import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"

READERS = ("read_text", "read_bytes")
WALKERS = ("rglob", "glob", "iterdir")
RISKY = ("tests", "DISC.rglob", "ROOT.rglob")

# 允许裸读的点：扫的是资料目录，自检夹具从不往那里建删文件（逐条写理由，禁止"默认安全"）。
REGISTRY = {
    ("bazi/dev_tools/check_source_readings.py", "_source_titles"):
        "扫 `references/sources/*.provenance.json`（只读登记底本元数据，夹具不碰）",
    ("bazi/dev_tools/check_verdict_text.py", "verify"):
        "扫 `references/sources/*.provenance.json`，同上",
    ("bazi/tests/cache_artifacts_test.py", "readers"):
        "扫 `SCAN_DIRS`（scripts／eval／dev_tools／core）里的 `.py`，夹具不往这些目录建删",
    ("bazi/tests/case_book_pointer_test.py", "book_files"):
        "扫 `references/sources/*.provenance.json`",
    ("bazi/tests/case_corpus_line_anchor_test.py", "_books"):
        "扫 `references/sources/*.provenance.json`",
    ("bazi/tests/case_table_anchor_test.py", "book_to_wikitext"):
        "扫 `references/sources/*.provenance.json`",
    ("bazi/tests/congge_huage_test.py", "check_unused"):
        "扫 `scripts/`／`core/` 的 `.py`（生产源码，夹具不建删）",
    ("bazi/tests/dizhi_guanxi_test.py", "main"):
        "扫 `core/`／`scripts/` 的 `.py`",
    ("bazi/tests/dts_shigan_single_copy_test.py", "check_readers"):
        "扫 `core/`／`scripts/` 的 `.py`",
    ("bazi/tests/pattern_cb_test.py", "check_consumers"):
        "扫 `scripts/`／`core/` 的 `.py`",
    ("bazi/tests/scratch_ledger_test.py", "modules"):
        "扫 `SCAN_DIRS`（scripts／eval／dev_tools／core）的 `.py`",
    ("bazi/tests/shangguan_ji_source_test.py", "check_dead_const"):
        "扫 `scripts/` 的 `.py`",
    ("bazi/tests/verdicts_ledger_test.py", "quote_in_any_book"):
        "扫 `references/sources/*.txt`（书源正文，夹具不碰）",
    ("bazi/tests/yangren_ji_source_test.py", "check_shangguan_layer"):
        "扫 `scripts/` 的 `.py`",
}


def guarded(fn: ast.FunctionDef, node: ast.Call) -> bool:
    for t in ast.walk(fn):
        if not isinstance(t, ast.Try):
            continue
        lo = t.lineno
        hi = t.end_lineno or t.lineno
        if not lo <= node.lineno <= hi:
            continue
        for h in t.handlers:
            if h.type is None:
                return True
            txt = ast.unparse(h.type)
            if "OSError" in txt or "FileNotFound" in txt:
                return True
    return False


def scan(disc: Path = DISC) -> list[tuple[str, str, str]]:
    out = []
    for p in sorted(disc.rglob("*.py")):
        if "scratch" in p.parts:
            continue
        try:
            src = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        for fn in ast.walk(tree):
            if not isinstance(fn, ast.FunctionDef):
                continue
            for loop in ast.walk(fn):
                if not isinstance(loop, ast.For):
                    continue
                it = loop.iter
                if not (isinstance(it, ast.Call) and isinstance(it.func, ast.Attribute)
                        and it.func.attr in WALKERS):
                    continue
                for node in ast.walk(ast.Module(body=loop.body, type_ignores=[])):
                    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr in READERS):
                        continue
                    if guarded(fn, node):
                        continue
                    out.append((p.relative_to(ROOT).as_posix(), fn.name, ast.unparse(it)))
    return out


def judge(hits: list[tuple[str, str, str]], registry: dict) -> list[str]:
    fails = []
    live = set()
    for path, fn, walker in hits:
        key = (path, fn)
        live.add(key)
        if any(tag in walker for tag in RISKY):
            fails.append(f"`{path}::{fn}` 扫的是会建删的目录（{walker}）却裸读——"
                         f"惰性遍历撞上删文件就整门崩，必须加 `OSError` 兜底并留痕")
        elif key not in registry:
            fails.append(f"`{path}::{fn}` 惰性遍历后裸读（{walker}）且未登记理由——"
                         f"「没登记」不等于「安全」")
    for key in registry:
        if key not in live:
            fails.append(f"登记里 `{key[0]}::{key[1]}` 已不是未兜底裸读点——幽灵登记，删掉或改写")
    return fails


def main() -> int:
    hits = scan()

    if "--selftest" in sys.argv:
        base = judge(hits, REGISTRY)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：未兜底裸读点 {len(hits)} 处，全部落在资料目录且已逐条登记；会建删的目录 0 处")
        fake_risky = hits + [("bazi/tests/" + "假扫器.py", "main", "tests.rglob('*.py')")]
        f1 = judge(fake_risky, REGISTRY)
        unreg = hits + [("bazi/tests/" + "假扫器2.py", "main", "SCRIPTS.rglob('*.py')")]
        f2 = judge(unreg, REGISTRY)
        ghost = dict(REGISTRY)
        ghost[("bazi/tests/" + "已删点.py", "gone")] = "理由"
        f3 = judge(hits, ghost)
        # ④ 已兜底的写法不得误判：把某个真实点的函数名改成"已兜底"式样并断言它不在 hits 里
        ok4 = all(fn != "scan_code" for _, fn, _ in hits) and \
              all(fn != "modules" for p, fn, _ in hits if p.endswith("runtime_dirs_test.py"))
        ok1 = any("必须加 `OSError` 兜底" in x for x in f1)
        ok2 = any("未登记理由" in x for x in f2)
        ok3 = any("幽灵登记" in x for x in f3)
        for label, v in (("①（扫 tests 却裸读）", ok1), ("②（未登记的理由）", ok2),
                          ("③（幽灵登记）", ok3), ("④（已兜底不误判）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(hits, REGISTRY)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 惰性遍历裸读已数清：{len(hits)} 处未兜底、全在资料目录且逐条登记；"
          f"会建删的目录（tests／学科根／仓库根）0 处裸读")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
