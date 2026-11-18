# -*- utf-8 -*-
"""惰性遍历 + 裸读 = 整门偶发崩（第七百三十九批）。

716／736／738 的实况：`flag_registration_test.py` 的 `scan_code()` 用 `rglob("*.py")` **惰性**
遍历仓库，随后**裸读**每个文件。列出来与真读之间，文件可能已被别处自检的夹具删掉
（`_selftest_*` 一键建一键删）——于是整门偶发 `FileNotFoundError`：

- 736、738 两批各撞一次（都在整门里、都在 `check_cli_encoding` 的 `--help` 探针里）；
- 单独跑该测试 5 次（三个不同 cwd、含 `PYTHONIOENCODING=cp936` 与 `PYTHONUTF8=1`）全绿；
- 单跑 `check_cli_encoding.py` 连跑 3 次全绿；整门复跑 3 次全绿。

721 只在 `registers()` 里加过 `OSError` 兜底，**仓库级全扫这一处一直裸读**。

739 处置：`scan_code()` 的读取包 `try/except OSError`，消失的件记进 `VANISHED` 并逐份点名
打 NOTE（**跳过必须留痕**，否则又是一处静默）；`registers()` 的兜底保留。

本门核四件事：

1. `scan_code()` 里的 `read_text` 必须在带 `OSError` 处理器（或裸 `except`）的 `try` 体内；
2. `registers()` 的读取同样有 `OSError` 兜底；
3. `VANISHED` 存在，且非空时**打印**（不许只 append 不报）；
4. **功能实证**：把 `read_text` 换成"读某个指定文件就抛 `OSError`"的桩，调 `scan_code()`
   必须不崩、且 `VANISHED` 里出现该文件——这条不靠读源码，靠真跑。

负例自证（`--selftest`）：① 抽掉 `scan_code` 的 try；② 抽掉 `registers` 的 try；
③ 删掉 NOTE 打印；④ 桩改成抛 `ValueError`（不是 `OSError`）时必须照旧崩——证明兜底
**只兜文件消失**，不吞别的缺陷。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "bazi" / "tests" / "flag_registration_test.py"


def guarded(src: str, func: str, call: str) -> bool:
    """`func` 内的 `call(...)` 是否落在带 OSError 处理的 try 里。"""
    tree = ast.parse(src)
    fn = next((n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == func), None)
    if fn is None:
        return False
    for node in ast.walk(fn):
        if isinstance(node, ast.Try):
            for m in ast.walk(node):
                if isinstance(m, ast.Call) and call in ast.unparse(m.func):
                    if any(h.type is None
                           or "OSError" in ast.unparse(h.type)
                           or "FileNotFoundError" in ast.unparse(h.type)
                           for h in node.handlers):
                        return True
    return False


def judge(src: str) -> list[str]:
    fails = []
    if not guarded(src, "scan_code", "read_text"):
        fails.append("`scan_code()` 的 `read_text` 没有 `OSError` 兜底——惰性遍历撞上删文件就整门崩")
    if not guarded(src, "registers", "read_text"):
        fails.append("`registers()` 的 `read_text` 没有 `OSError` 兜底（721 的兜底被撤了）")
    if "VANISHED" not in src:
        fails.append("没有 `VANISHED` 台账——消失的件连痕迹都不留")
    if "if VANISHED:" not in src:
        fails.append("`VANISHED` 没有作为打印条件（`if VANISHED:`）——只 append 不报")
    if "读取时已消失" not in src:
        fails.append("`VANISHED` 非空时不打印——跳过必须留痕，否则又是一处静默")
    return fails


def live_proof() -> tuple[bool, str]:
    """真跑：把 read_text 打成"对某个指定文件抛 OSError"的桩，看 `scan_code()` 崩不崩。"""
    spec = importlib.util.spec_from_file_location("flag_reg_probe", TARGET)
    if spec is None or spec.loader is None:
        return False, "载不进门"
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    victim = "bridge_test.py"
    real = Path.read_text

    def stub(self, *a, **k):
        if self.name == victim:
            raise OSError(2, "No such file or directory")
        return real(self, *a, **k)

    Path.read_text = stub
    try:
        mod.VANISHED.clear()
        mod.scan_code()
        ok = any(victim in v for v in mod.VANISHED)
        return ok, ("桩触发后未崩且记进 VANISHED" if ok else "未崩但没记进 VANISHED")
    except Exception as exc:  # noqa: BLE001
        return False, f"崩了：{type(exc).__name__}: {exc}"
    finally:
        Path.read_text = real


def main() -> int:
    src = io.open(TARGET, encoding="utf-8", errors="replace").read()

    if "--selftest" in sys.argv:
        base = judge(src)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        ok_live, msg = live_proof()
        print(f"  正例：两处读取都有 OSError 兜底｜VANISHED 有打印｜功能实证 {msg}")
        if not ok_live:
            return 1
        v1 = src.replace('''        try:
            src = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            VANISHED.append(p.relative_to(ROOT).as_posix())
            continue''', '''        src = p.read_text(encoding="utf-8", errors="replace")''', 1)
        v2 = src.replace('''    try:
        return path.is_file() and bool(REG.search(path.read_text(encoding="utf-8", errors="replace")))
    except OSError:
        return False''', '''    return path.is_file() and bool(REG.search(path.read_text(encoding="utf-8", errors="replace")))''', 1)
        v3 = src.replace("    if VANISHED:", "    if False:", 1)
        f1, f2, f3 = judge(v1), judge(v2), judge(v3)
        ok1 = any("scan_code" in x for x in f1)
        ok2 = any("registers" in x for x in f2)
        ok3 = any("只 append 不报" in x for x in f3)
        # ④ 兜底只该吞 OSError：桩抛 ValueError 时必须崩
        spec = importlib.util.spec_from_file_location("flag_reg_probe2", TARGET)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        real = Path.read_text

        def stub2(self, *a, **k):
            if self.name == "bridge_test.py":
                raise ValueError("不是文件消失")
            return real(self, *a, **k)

        Path.read_text = stub2
        ok4 = False
        try:
            mod.scan_code()
        except ValueError:
            ok4 = True
        finally:
            Path.read_text = real
        for label, v in (("①（抽掉 scan_code 的 try）", ok1), ("②（抽掉 registers 的 try）", ok2),
                          ("③（删掉 NOTE 打印）", ok3), ("④（非 OSError 照旧崩）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    ok_live, msg = live_proof()
    print(f"√ 惰性遍历的裸读已兜底：两处 `OSError` 兜底在位｜`VANISHED` 逐份点名打 NOTE｜"
          f"功能实证 {msg}")
    return 0 if ok_live else 1


if __name__ == "__main__":
    raise SystemExit(main())
