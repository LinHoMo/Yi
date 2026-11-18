# -*- utf-8 -*-
"""兜底入口之前，不许有裸崩点（第七百二十八批）。

707 批把 `try/except BaseException → _crash_dump()` 挂在 `if __name__ == "__main__"` 里。
但那条兜底**只在 `main()` 之后才生效**：模块级代码（`from yishu_core.gate_kit import …`、
常量求值）失败时崩在兜底之前，`_crash_dump` 接不住，控制台只剩一段没人接的 traceback，
`scratch/_check_run.log` 也不会创建——**连"门根本没跑起来"这件事都不会落盘**。

728 批做了两件事：
1. 把那两行内核 import 包进 `try/except Exception`，失败时先给一句**能照着做的处方**
   （"`bazi/core/yishu_core/` 不可用 → 跑 `kernel/sync_kernel.py --write`"），再原样抛出；
2. 本门把这条边界钉住：模块级只许"定义与纯常量"，不许任何 I/O 调用；兜底 try 必须在 `__main__`。

判据（AST 级，不执行 `check.py`）：
1. 模块体只含：docstring／`import`／`from … import`／`Assign`（右值限 `Path`／`str`／`list`／
   `dict`／`set`／`tuple`／常量运算）／`Try`（仅内核 import 那一处）／`If`（`__main__`）／
   函数与类定义。出现别的语句类型即红；
2. 模块级**不许**任何表达式语句（`Expr`），也就是不许有裸的 `print(...)`／`open(...)`；
3. 模块级 `Assign` 的右值不许调 I/O 函数（`open`／`read_text`／`write_text`／`mkdir`／`run`／
   `Popen`／`unlink`／`rename`／`getpid`）；
4. 内核 import 必须在 `Try` 体内，且 handler 的 `print` 里同时有「门禁自身起不来」与
   `sync_kernel.py --write`；
5. `__main__` 块必须有 `except BaseException` 调 `_crash_dump()` 再 `raise`。

负例自证（`--selftest`，只改内存）：① 模块级插一句 `open(...)`；② 内核 import 移出 `try`；
③ `__main__` 的 try 去掉；④ `__main__` 里 `except` 不再调 `_crash_dump`。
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
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"

PURE_CALLS = {"Path", "str", "list", "dict", "set", "tuple", "frozenset", "len", "int", "float",
              "resolve", "joinpath", "with_name", "glob", "iterdir"}
# 允许在模块级做的纯"就地"调用（`sys.path.insert` 这类只动内存、不碰盘）
PURE_SIDE = {"insert", "append", "extend"}
IO_CALLS = {"open", "read_text", "write_text", "mkdir", "run", "Popen", "unlink", "rename",
            "replace", "getpid", "gettempdir", "iterdir", "glob", "rglob", "exists", "is_file"}
ALLOWED_STMTS = (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign, ast.FunctionDef,
                 ast.AsyncFunctionDef, ast.ClassDef, ast.Try, ast.If, ast.For)


def _calls(node: ast.AST) -> list[str]:
    names = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                names.append(f.id)
            elif isinstance(f, ast.Attribute):
                names.append(f.attr)
    return names


def judge(src: str) -> list[str]:
    fails: list[str] = []
    tree = ast.parse(src)
    body = tree.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
        body = body[1:]  # docstring
    for st in body:
        if isinstance(st, ast.Expr):
            fails.append(f"模块级第 {st.lineno} 行是裸表达式——兜底之前不许有副作用语句")
            continue
        if not isinstance(st, ALLOWED_STMTS):
            fails.append(f"模块级第 {st.lineno} 行出现了 {type(st).__name__}——只许定义与纯常量")
        if isinstance(st, (ast.Assign, ast.AnnAssign)) and st.value is not None:
            bad = [c for c in _calls(st.value) if c in IO_CALLS]
            if bad:
                fails.append(f"模块级第 {st.lineno} 行的常量求值在调 I/O：{'、'.join(bad)}")
            bad2 = [c for c in _calls(st.value)
                    if c not in PURE_CALLS and c not in IO_CALLS and c not in PURE_SIDE]
            if bad2:
                fails.append(f"模块级第 {st.lineno} 行的常量求值调了非纯函数：{'、'.join(bad2)}")
        if isinstance(st, ast.For):
            bad = [c for c in _calls(st) if c not in PURE_CALLS and c not in PURE_SIDE]
            if bad:
                fails.append(f"模块级第 {st.lineno} 行的 for 体调了非纯函数：{'、'.join(sorted(set(bad)))}")
    # 内核 import 必须在 Try 里，且处方齐全
    guarded = False
    for st in body:
        if isinstance(st, ast.Try):
            text = ast.get_source_segment(src, st) or ""
            if "yishu_core" in text and "门禁自身起不来" in text and "sync_kernel.py --write" in text:
                guarded = True
    if not guarded:
        fails.append("内核 `yishu_core` 的 import 没有包在带处方的 `try` 里——起不来时只剩裸 traceback")
    # __main__ 兜底
    main_ok = False
    for st in body:
        if isinstance(st, ast.If):
            test = ast.get_source_segment(src, st.test) or ""
            if "__name__" not in test:
                continue
            for sub in ast.walk(st):
                if isinstance(sub, ast.ExceptHandler) and sub.type is not None:
                    tname = ast.get_source_segment(src, sub.type) or ""
                    if "BaseException" in tname and "_crash_dump()" in (ast.get_source_segment(src, sub) or ""):
                        main_ok = True
            if not main_ok:
                fails.append("`__main__` 块里没有 `except BaseException → _crash_dump(); raise` 兜底")
    if not main_ok:
        fails.append("找不到 `if __name__ == \"__main__\"` 的崩栈兜底")
    return fails


def main() -> int:
    src = io.open(CHECK, encoding="utf-8", errors="replace").read()

    if "--selftest" in sys.argv:
        base = judge(src)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print("  正例：模块级只有定义与纯常量｜内核 import 带处方｜`__main__` 有 BaseException 兜底")
        v1 = src.replace("BASELINE_FILE = DISC", "open('x')\nBASELINE_FILE = DISC", 1)
        # 负例②：整块带处方的 try 拿掉（只留裸 import 会先 SyntaxError，测不到判据）
        s0 = src.index("try:\n    from yishu_core.gate_kit")
        e0 = src.index("BASELINE_FILE = DISC", s0)
        block = src[s0:e0]
        assert block.rstrip().endswith("raise"), "取块没取到 `raise` 尾巴"
        v2 = src.replace(block, "from yishu_core.gate_kit import eval_metrics, run_step\n"
                                "from yishu_core.runtime import force_utf8_stdio\n\n", 1)
        # 负例③：整个 `__main__` 的 try/except 拆掉，只剩一行调用（留着 except 会 SyntaxError）
        m0 = src.index('if __name__ == "__main__":')
        v3 = src[:m0] + 'if __name__ == "__main__":\n    raise SystemExit(main())\n'
        v4 = src.replace("        _crash_dump()\n        raise", "        raise", 1)
        f1, f2, f3, f4 = judge(v1), judge(v2), judge(v3), judge(v4)
        ok1 = any("裸表达式" in x for x in f1)
        ok2 = any("没有包在带处方的" in x for x in f2)
        ok3 = any("__main__" in x and "兜底" in x for x in f3)
        ok4 = any("__main__" in x and "兜底" in x for x in f4)
        for label, v in (("①（模块级 open）", ok1), ("②（import 移出 try）", ok2),
                          ("③（__main__ 去掉 try）", ok3), ("④（except 不调 _crash_dump）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 兜底入口之前没有裸崩点：模块级只有定义与纯常量｜内核 import 带处方｜"
          "`__main__` 的 BaseException 兜底在")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
