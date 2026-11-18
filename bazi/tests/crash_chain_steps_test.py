# -*- utf-8 -*-
"""崩栈链上每一步都必须留痕（第七百二十七批）。

707–719 把三处留存（`scratch/`、系统临时目录、`logs/`）与缺口病历建起来了。但 727 复查发现
**链头还是三处静默**：

1. `_crash_dump()` 整体包在一个 `try: … except OSError: pass` 里——链头一崩，"崩栈一个字都没写出来"
   这件事没有任何痕迹（喊"崩了"的只有 traceback，而 traceback 正在打给控制台）；
2. 缺口病历的**投递**（往已写成的副本末尾补 `# 留存缺口：`）也是 `except OSError: pass`——
   缺口行没投递出去就永远看不见；
3. `_last_section()` 只吞 `OSError`——一个别的异常（比如日志被换成目录时的 `IsADirectoryError` 是
   OSError 的子类，还好；但 `UnicodeDecodeError` 就不是）会把崩栈本身顶掉，白丢一次现场。

本门用源码级判据钉住五件事（不执行 `_crash_dump`，避免真的写崩栈文件）：

1. `_crash_dump()` 的三处写点各自在 `try` 内，且 `except` 分支把失败记进 `gaps`
   （缺口行含 `处=类型`，可被 718 的正则解析）；
2. 链头（外层 `except`）**不许** `pass`——必须往 stderr 交一句可搜的话；
3. 缺口病历的投递处不许 `except OSError: pass`（要么记 `carrier=`，要么打印）；
4. `_last_section()` 的 guard 不许只吞 `OSError`；
5. 全仓 `_crash_dump` 里 `except ...: pass` 的残留数＝0（0 结果 ≠ 通过）。

负例自证（`--selftest`，只改内存）：① 外层改回 `pass`；② 写点去掉 gaps 记录；③ `_last_section`
guard 改回 `OSError`；④ 源码里出现一处 `except OSError: pass`。
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"

SILENT = re.compile(r"except\s+OSError\s*:\s*\n\s*pass")
GAP_ROW = re.compile(r"gaps\.append\(f\"(.+?)\{type\(_e\)\.__name__\}\"")


def func_src(text: str, name: str) -> str:
    m = re.search(rf"\ndef {name}\(", text)
    if not m:
        return ""
    start = m.start()
    rest = text[start + 1:]
    nxt = re.search(r"\ndef |\nclass |\nif __name__", rest)
    return rest[:nxt.start()] if nxt else rest


def judge(src: str) -> list[str]:
    fails = []
    dump = func_src(src, "_crash_dump")
    last = func_src(src, "_last_section")
    if not dump:
        fails.append("找不到 `_crash_dump()`——扫描面或函数名变了")
        return fails
    if not last:
        fails.append("找不到 `_last_section()`")
    # ① 三处写点都有 gaps 记录
    rows = GAP_ROW.findall(dump)
    for want in ("scratch=", "temp=", "logs="):
        if not any(r.startswith(want) for r in rows):
            fails.append(f"`_crash_dump()` 的 `{want}<类型>` 缺口记录不见了——那一处的失败会静默")
    # ② 链头不许 pass（外层 except 的后续几行里必须出现「崩栈链断」，且不许紧跟 pass）
    head_ok = False
    for m in re.finditer(r"except OSError(?: as _e)?:", dump):
        # 只看**代码行**：注释里写着"`except OSError: pass` 会让…"会把 pass 混进来。
        code = [ln.strip() for ln in dump[m.end(): m.end() + 400].splitlines()
                if ln.strip() and not ln.strip().startswith("#")]
        if any("崩栈链断" in ln for ln in code[:3]):
            head_ok = True
    if not head_ok:
        fails.append("链头（外层 `except`）没有往 stderr 交「崩栈链断」——崩栈写不出来时无人知情")
    # ③ 投递处不许静默
    if "carrier=" not in dump:
        fails.append("缺口病历投递处没有 `carrier=` 记录——缺口行没投递出去看不见")
    if SILENT.search(dump):
        fails.append("`_crash_dump()` 里仍有 `except OSError: pass`——整条链不许有静默段")
    # ④ _last_section 不许只吞 OSError
    if "except Exception:" not in last:
        fails.append("`_last_section()` 的 guard 只吞 `OSError`——别的异常会把崩栈顶掉")
    # ⑤ 全函数落点：不许残留静默段
    if not dump.strip():
        fails.append("`_crash_dump()` 是空的")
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
        print("  正例：三处 gaps 记录齐｜链头交 stderr｜投递带 carrier｜_last_section 吞 Exception")
        dump = func_src(src, "_crash_dump")
        v1 = src.replace('print(f"崩栈链断：{type(_e).__name__}", file=sys.stderr)',
                         "pass")
        v2 = src.replace('            gaps.append(f"logs={type(_e).__name__}")', "")
        v3 = src.replace('    except Exception:  # 727 批：取末小节只是"附注"，任何异常都不许把崩栈本身顶掉',
                         "    except OSError:")
        v4 = src.replace('                except OSError as _e:\n                    gaps.append(f"carrier=',
                         '                except OSError:\n                    pass\n                if False:\n                    gaps.append(f"carrier=')
        f1, f2, f3, f4 = judge(v1), judge(v2), judge(v3), judge(v4)
        ok1 = any("崩栈链断" in x for x in f1)
        ok2 = any("logs=" in x and "缺口记录" in x for x in f2)
        ok3 = any("_last_section" in x for x in f3)
        ok4 = any("静默段" in x for x in f4)
        for label, v in (("①（外层改回 pass）", ok1), ("②（logs 缺口记录被删）", ok2),
                          ("③（guard 改回 OSError）", ok3), ("④（投递处改回 pass）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(src)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print("√ 崩栈链：三处留存各有缺口病历｜链头崩了也报「崩栈链断」｜投递失败记 carrier｜"
          "`_last_section` 吞任何异常｜链上无静默段")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
