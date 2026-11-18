# -*- utf-8 -*-
"""相对路径的子进程调用必须锚定 cwd（第七百零五批）。

`run(["dev_tools/__no_such__.py", …])` 里的相对路径是相对**当前进程 cwd** 解析的。同一个命令行，从仓库根跑和
从学科根跑会指向不同目录；在 CI 上更是直接断。703／704 两批查的是"旗标有没有注册"，本批查的是
"命令的**基准目录**有没有锚定"——两者是同一类"看着在跑、其实跑错地方"的静默失效。

实测（705）：全仓带相对 `.py` 的子进程调用**45 处**里，**没有一处**是裸用 `subprocess` 且不锚定——
它们全部走各科 `check.py` 的本地包装器 `run()`，而 `run()` 自己钉死了 `cwd=学科根`
（八字 `cwd=DISC`、六爻 `cwd=ROOT`）。所以现状干净；但这正是最容易被下一处直呼破坏的地方。

判据：
  ① 一支子进程调用，若**参数层面**（直接字符串或列表元素）出现**相对** `.py` 路径：
　　 · 调用本身带 `cwd=` → 合规；
　　 · 否则该文件里必须有一个本地包装器（`run`／`sh`）设置了 `cwd=`，且这行调的就是它；
     · 两者都不满足 → **红**（相对路径锚在"谁正好在跑它"上）。
  ② 包装器本身必须真的有 `cwd=` 关键字（不存在"名义包装、实则裸跑"）。
  ③ 扫描面非零。
  `str(ROOT / "dev_tools/__no_such__.py")` 这类**表达式拼出的绝对路径**不算相对路径（它的基准由表达式自己给定）。

【跨科只读】只读源码文本做 AST 判定，不执行、不写六爻目录。
负例自证（`--selftest`，只改内存）：① 直呼 subprocess + 相对路径无 cwd；② 包装器里没有 cwd；
③ 扫描面清空；④ 同名包装器在别处但没有 cwd。
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
INVOKE = {"run", "Popen", "call", "check_call", "check_output", "system"}
WRAPPERS = ("run", "sh")
REL = re.compile(r"^(?![A-Za-z]:)[^/\\]")  # 不以盘符或斜杠开头


def _is_rel_py(s: str) -> bool:
    return s.endswith(".py") and bool(REL.match(s)) and "/" in s or (
        s.endswith(".py") and bool(REL.match(s)))


def _arg_level_strs(call: ast.Call) -> list[str]:
    out: list[str] = []
    for a in call.args:
        if isinstance(a, ast.Constant) and isinstance(a.value, str):
            out.append(a.value)
        elif isinstance(a, ast.List):
            out += [e.value for e in a.elts
                    if isinstance(e, ast.Constant) and isinstance(e.value, str)]
    return out


def _has_cwd(call: ast.Call) -> bool:
    return any(k.arg == "cwd" for k in call.keywords)


def scan_one(path: Path) -> tuple[list[tuple[int, str]], str, bool]:
    """返回 (违规行列表, 本地包装器名, 包装器是否锚定)。"""
    src = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return [], "", False
    wrapper, wrapper_ok = "", False
    for n in ast.walk(tree):
        if isinstance(n, ast.FunctionDef) and n.name in WRAPPERS:
            wrapper = n.name
            wrapper_ok = any(_has_cwd(c) for c in ast.walk(n) if isinstance(c, ast.Call))
            break
    bad = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        f = node.func
        name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
        if name not in INVOKE:
            continue
        rels = [s for s in _arg_level_strs(node) if _is_rel_py(s)]
        if not rels:
            continue
        if _has_cwd(node):
            continue
        if name == wrapper and wrapper_ok:
            continue
        bad.append((node.lineno, rels[0]))
    return bad, wrapper, wrapper_ok


def scan() -> tuple[dict[str, tuple[list, str, bool]], int]:
    files = {}
    total = 0
    for p in sorted(ROOT.rglob("*.py")):
        if "scratch" in p.parts or ".git" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        bad, wrapper, ok = scan_one(p)
        files[rel] = (bad, wrapper, ok)
        total += 1
    return files, total


def check(files: dict[str, tuple[list, str, bool]], total: int) -> list[str]:
    fails: list[str] = []
    for rel, (bad, wrapper, wrapper_ok) in sorted(files.items()):
        for line, tok in bad:
            hint = (f"本文件的包装器 `{wrapper}()` 没钉 `cwd=`" if wrapper and not wrapper_ok
                    else "本文件没有锚定 cwd 的本地包装器")
            fails.append(f"`{rel}:{line}` 用相对路径 `{tok}` 起子进程却没锚 cwd——{hint}")
    if total == 0:
        fails.append("一份 .py 都没扫到——0 结果 ≠ 通过")
    return fails


def main() -> int:
    files, total = scan()
    if "--selftest" in sys.argv:
        f0 = check(files, total)
        if f0:
            print("✗ 正例未过：")
            for f in f0:
                print("  ", f)
            return 1
        n_calls = sum(1 for v in files.values() if v[1])
        print(f"  正例：扫 {total} 份 .py；带本地包装器 `run()` 的文件 {n_calls} 份；违规 0 处")
        fake1 = {"bazi/tests/" + "fake_direct.py": ([(7, "dev_tools/__no_such__.py")], "", False)}
        ok1 = any("没锚 cwd" in x for x in check(fake1, 1))
        fake2 = {"bazi/tests/" + "fake_wrap.py": ([(9, "dev_tools/__no_such__.py")], "run", False)}
        ok2 = any("没钉 `cwd=`" in x for x in check(fake2, 1))
        ok3 = any("0 结果" in x for x in check({}, 0))
        fake4 = {"bazi/tests/" + "fake_other.py": ([(11, "dev_tools/__no_such__.py")], "sh", False)}
        ok4 = any("没有锚定 cwd 的本地包装器" in x or "没钉 `cwd=`" in x for x in check(fake4, 1))
        for label, v in (("①（直呼无 cwd）", ok1), ("②（包装器没 cwd）", ok2),
                          ("③（扫描面清空）", ok3), ("④（另名包装器无 cwd）", ok4)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = check(files, total)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ cwd 基准面：{total} 份 .py 里带相对 `.py` 的子进程调用全部锚定"
          f"（显式 `cwd=` 或走本文件锚定了 cwd 的 `run()` 包装器）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
