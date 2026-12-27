# -*- utf-8 -*-
"""旗标注册面（703 建门；704 补盲点；704b 补路径基准与动态目标）。

702 批发现 4 份脚本**自己不注册** `--selftest`，只把它转给别的脚本
（`bazi/dev_tools/check.py`、`bazi/dev_tools/check_feedback.py`、
`liuyao/dev_tools/check.py`、`liuyao/dev_tools/static_enhancement_guard.py`）。
给它们传 `--selftest`，`argparse` 会 `unrecognized arguments` 并 rc=2——
"看起来在跑自证，其实脚本连旗标都不认"。

703 的门只看"**同一个参数容器**里既有一个 `.py` 又有 `--selftest`"，704 批量出它的盲点：
`bazi/dev_tools/check.py:549` 写 `run([script, "--selftest"])`（脚本名来自上方 `for` 循环元组），
`liuyao/dev_tools/sweep_selftests.py:91` 写 `[sys.executable, "-X", "utf8", rel, "--selftest"]`
（`rel` 来自 `declared_files()` 的登记表），`bazi/dev_tools/check_feedback.py:53` 写
`str(DISC / "dev_tools/feedback_store.py")`（路径由表达式拼出）——三种形状在旧判据下**全被静默跳过**。
所以"0 处违规"是可以假绿的。

本批把判据改成三道：

  ① **参数容器**里既有一个 `.py` 又有 `--selftest` → 该脚本必须自己注册；
  ② 只有 `--selftest`、脚本是变量 → 所在 `for` 循环源里的每个 `.py` 都必须注册；
  ③ ①②都不沾、且不在 `DYNAMIC` 登记里 → **红**（无归属就说明这行没人管得着）。

外加：只认真正的子进程调用（`run`／`subprocess.*`／`Popen`／`system`…），
`ap.add_argument("--selftest", …)`（注册自己）与 `re.compile("…--selftest…")`（正则文本）不算。

`DYNAMIC`：目标来自运行时登记表、静态解析不到的调用，必须逐条登记理由。当前 1 条
（`sweep_selftests.py` 遍历 `declared_files()`）。将来谁把目标改回字面量、或删了那段，
登记会红（要求同批改账）。

【跨科只读】只读源码文本做 AST 判定，不执行、不写六爻目录。
"""
from __future__ import annotations

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import ast
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
REG = re.compile(r'add_argument\(\s*"--selftest|"--selftest"\s+in\s+sys\.argv|'
                 r'"--selftest"\s*==\s*|sys\.argv\.count\("--selftest"\)')
CI = ROOT / ".github" / "workflows" / "ci.yml"

INVOKE = {"run", "Popen", "call", "check_call", "check_output", "system",
          "run_check", "spawn"}
# 目标来自运行时登记表，静态解析不到（必须逐条写理由）
DYNAMIC = {
    ("liuyao/dev_tools/sweep_selftests.py", 91):
        "遍历 `declared_files()` 返回的登记表，目标不在字面量里；覆盖面由该脚本自身的 sweep 保证",
    ("bazi/tests/selftest_face_test.py", 127):
        "`--deep` 分支遍历本门刚扫出的 `with_st` 列表（都是自己注册了旗标的那批），目标不在字面量里",
    ("liuyao/dev_tools/check.py", 1080):
        "门控并行化后，注册组闭包 `_one(_k,_title,_script)` 的目标 `_script` 来自 `_items` 元组表"
        "（静态解析落在 for 循环源之外）；覆盖面由 34 个 --selftest 门各自的 selftest 保证",
}


VANISHED: list[str] = []   # 739 批：读取时已消失的文件（只报 NOTE，不判红）


def registers(path: Path) -> bool:
    # 721 批抓到过一次瞬时 FileNotFoundError：`rglob()` 之后、真读之前，那个文件被另一节自检
    # 的夹具（`_selftest_*` 一键建一键删）删掉了。判据不该因此整门崩——读不到就当"没注册"，
    # 不影响结论（那一份本来就是要被删的临时件）。
    try:
        if not path.is_file():
            return False
        src = path.read_text(encoding="utf-8", errors="replace")
        if REG.search(src):
            return True
        # 805 批誊抄静态门：变体文件不自己建 argparse，旗标由同层共用骨架
        # `expected_tx_core.py` 的 `run_cli` 注册——跟进骨架文件判定，别把委托误判成未注册。
        m = re.search(r"import\s+(\w+)\s+as\s+core", src)
        if m:
            sib = path.parent / (m.group(1) + ".py")
            return sib.is_file() and bool(REG.search(
                sib.read_text(encoding="utf-8", errors="replace")))
        return False
    except OSError:
        return False


def resolve(text: str, caller: Path | None = None) -> Path | None:
    """认被调脚本。基准顺序：调用方所在学科根 → 仓库根 → 唯一同名文件。

    `dev_tools/__no_such__.py` 这种写法是相对**学科根**的（两科都有 dev_tools/），
    而 `bazi/dev_tools/__no_such__.py` 是相对仓库根。只按文件名找会二义 → 解析失败 → 静默漏判。
    """
    roots = [ROOT]
    if caller is not None:
        for anc in caller.parents:
            if anc.parent == ROOT:
                roots.insert(0, anc)
                break
    for m in re.finditer(r"(?:[A-Za-z0-9_\-]+/)+[A-Za-z0-9_\-]+\.py", text):
        tok = m.group(0)
        for base in roots:
            cand = base / tok
            if cand.is_file():
                return cand
    for m in re.finditer(r"[A-Za-z0-9_\-]+\.py", text):
        hits = [q for q in roots[0].rglob(m.group(0)) if "scratch" not in q.parts]
        if len(hits) != 1:
            hits = [q for q in ROOT.rglob(m.group(0))
                    if "scratch" not in q.parts and ".git" not in q.parts]
        if len(hits) == 1:
            return hits[0]
    return None


def _consts(node) -> list[str]:
    return [n.value for n in ast.walk(node)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def _is_invocation(call: ast.Call) -> bool:
    f = call.func
    name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
    return name in INVOKE


def _loop_targets(node: ast.Call, loops: list[ast.For]) -> list[str]:
    lo, hi = node.lineno, node.end_lineno or node.lineno
    for loop in loops:
        blo = loop.body[0].lineno
        bhi = loop.body[-1].end_lineno or loop.body[-1].lineno
        if blo <= lo and hi <= bhi:
            pys = [s for s in _consts(loop.iter) if s.endswith(".py")]
            if pys:
                return pys
    return []


def scan_code() -> list[tuple[str, int, list[str], bool]]:
    """(文件, 行, 目标列表, 是否动态登记)。

    动态登记的判定由 `check()` 按 `DYNAMIC` 的键完成（这里只给出"认不出目标"的行，
    与"参数里就写明了目标"的行区分开）。
    """
    out = []
    # 739 批：`rglob()` 是惰性遍历——列出来与真读到之间，文件可能已被别处的自检夹具
    # （`_selftest_*` 一键建一键删）删掉。721 只在 `registers()` 里加了 OSError 兜底，
    # 这里（仓库级全扫）一直是裸读，于是整门偶发 `FileNotFoundError`：
    # 736、738 两批各撞一次，单独复现全绿、整门偶发。读不到不判红，但**不许静默**。
    for p in sorted(ROOT.rglob("*.py")):
        if "scratch" in p.parts or ".git" in p.parts:
            continue
        try:
            src = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            VANISHED.append(p.relative_to(ROOT).as_posix())
            continue
        try:
            tree = ast.parse(src)
        except SyntaxError:
            continue
        loops = [n for n in ast.walk(tree) if isinstance(n, ast.For)]
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not _is_invocation(node):
                continue
            strs = _consts(node)
            if not any("--selftest" in s for s in strs):
                continue
            py = [s for s in strs if s.endswith(".py")]
            loop_py = [] if py else _loop_targets(node, loops)
            out.append((p.relative_to(ROOT).as_posix(), node.lineno, py or loop_py))
    return out


def scan_ci() -> list[tuple[int, str]]:
    if not CI.is_file():
        return []
    return [(i, ln.strip()) for i, ln in enumerate(CI.read_text(encoding="utf-8").splitlines(), 1)
            if "--selftest" in ln and "python" in ln]


def check(code: list[tuple[str, int, list[str]]], ci: list[tuple[int, str]], reg_fn,
          dynamic: dict[tuple[str, int], str] | None = None) -> tuple[list[str], dict]:
    dynamic = DYNAMIC if dynamic is None else dynamic
    fails: list[str] = []
    checked = 0
    skipped = 0
    for caller, line, targets in code:
        tgt_caller = ROOT / caller
        if not targets:
            if (caller, line) in dynamic:
                why = dynamic[(caller, line)]
                if not why.strip():
                    fails.append(f"`{caller}:{line}` 的动态登记没写理由")
                skipped += 1
                continue
            fails.append(f"`{caller}:{line}` 传了 `--selftest` 但认不出被调脚本"
                         f"（既不在参数里、也不在任何 for 循环源里）——没人管得着")
            continue
        for seg in targets:
            tgt = resolve(seg, tgt_caller)
            if tgt is None:
                fails.append(f"`{caller}:{line}` 的目标 `{seg}` 解析不到唯一文件")
                continue
            checked += 1
            if not reg_fn(tgt):
                fails.append(f"`{caller}:{line}` 给 `{tgt.relative_to(ROOT).as_posix()}` 传了 "
                             f"`--selftest`，但它不注册该旗标——argparse 会 rc=2，这行等于没跑自证")
    for line, txt in ci:
        tgt = resolve(txt)
        if tgt is None:
            continue
        checked += 1
        if not reg_fn(tgt):
            fails.append(f"`ci.yml:{line}` 给 `{tgt.relative_to(ROOT).as_posix()}` 传了 "
                         f"`--selftest`，但它不注册该旗标")
    # 动态登记必须指向真存在的行（否则是幽灵豁免）
    present = {(c, l) for c, l, _ in code}
    for key in dynamic:
        if key not in present:
            fails.append(f"动态登记 `{key[0]}:{key[1]}` 在盘上找不到这条调用——删了就同批删登记")
    if checked == 0:
        fails.append("一处可归因的调用都没找到——扫描面失效（0 结果 ≠ 通过）")
    return fails, {"checked": checked, "ci": len(ci), "dynamic": skipped}


def main() -> int:
    code = scan_code()
    ci = scan_ci()
    if "--selftest" in sys.argv:
        fails, info = check(code, ci, registers)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：可归因调用 {info['checked']} 处（含 ci.yml {info['ci']} 行）、"
              f"动态登记 {info['dynamic']} 处，全部指向注册了该旗标的脚本")
        fake = code + [("bazi/tests/" + "fake_caller.py", 1, ["dev_tools/check.py"])]
        f1, _ = check(fake, ci, registers)
        ok1 = any("不注册该旗标" in x for x in f1)
        fake_ci = ci + [(99, "run: python bazi/dev_tools/check.py --selftest")]
        f2, _ = check(code, fake_ci, registers)
        ok2 = any("`ci.yml:99`" in x for x in f2)
        f3, _ = check([], [], registers)
        ok3 = any("扫描面失效" in x for x in f3)
        never = lambda _p: False  # noqa: E731
        f4, _ = check(code, ci, never)
        ok4 = bool(f4) and any("不注册该旗标" in x for x in f4)
        fake5 = code + [("bazi/tests/" + "fake_loop.py", 7, ["dev_tools/check.py"])]
        f5, _ = check(fake5, ci, registers)
        ok5 = any("不注册该旗标" in x for x in f5)
        fake6 = code + [("bazi/tests/" + "fake_un.py", 3, [])]
        f6, _ = check(fake6, ci, registers)
        ok6 = any("认不出被调脚本" in x for x in f6)
        # 负例⑦：幽灵动态登记（登记的行在盘上不存在）
        ghost = {**DYNAMIC, ("bazi/tests/" + "nope_caller.py", 5): "幽灵"}
        f7, _ = check(code, ci, registers, ghost)
        ok7 = any("找不到这条调用" in x for x in f7)
        for label, ok_n in (("①（注入假调用）", ok1), ("②（ci.yml 假行）", ok2),
                             ("③（扫描面清空）", ok3), ("④（注册判成未注册）", ok4),
                             ("⑤（循环源含不注册脚本）", ok5), ("⑥（无法归因）", ok6),
                             ("⑦（幽灵动态登记）", ok7)):
            print(f"  负例{label}判红={ok_n}，点名={ok_n}")
        ok = ok1 and ok2 and ok3 and ok4 and ok5 and ok6 and ok7
        print(f"[selftest] {'√ 七个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails, info = check(code, ci, registers)
    for f in fails:
        print("×", f)
    if VANISHED:
        # 739 批：读不到的件逐份点名并计数——「跳过」必须留痕，否则又是一处静默。
        print(f"  NOTE 读取时已消失 {len(VANISHED)} 份（自检夹具建删窗口；不影响结论）："
              + "、".join(VANISHED[:3]) + ("…" if len(VANISHED) > 3 else ""))
    if fails:
        return 1
    print(f"√ 旗标注册面：可归因调用 {info['checked']} 处（含 ci.yml {info['ci']} 行）、"
          f"动态登记 {info['dynamic']} 处，全部指向真注册该旗标的脚本")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
