# -*- utf-8 -*-
"""文档里的命令行不能是"写着好看的"（第六百九十五批）。

死链门只判**路径**是否可达；它管不到"这条命令本身跑不跑得起来"。于是有三类错能一路绿：
① 文档写了个不存在的 `--flag`（脚本根本没注册，复制粘贴的人第一次跑就撞）；② 命令指向一个
不被任何入口执行的测试文件（跑不动，也没人发现）；③ 文档里的入口脚本自身 import 就坏了。

本门把"文档命令"当契约核四条：

  ① 命令里的脚本**盘上存在**；
  ② 命令里出现的每个 `--flag` 都在该脚本源码的 `add_argument()` 里**注册过**；
  ③ 非 `tests/` 的入口脚本必须 **`--help` 跑通（rc=0）**（`tests/` 一律不跑：没有 argparse 的
     测试会被 `--help` 一跑到底，那是拿文档检查当测试执行）；
  ④ 命令里提到的 `tests/*.py` 必须在 `bridge_test.py` 的名单里（否则它不被任何入口执行）。

负例自证（`--selftest`，只改内存）：① 注入不存在的脚本；② 注入未注册的旗标；
③ 命令数压到 0；④ 注入一个不在 bridge 名单里的测试。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
BRIDGE = ROOT / "bridge_test.py"
MIN_COMMANDS = 40

CMD_RE = re.compile(
    r"python\s+((?:bazi/)?(?:dev_tools|scripts|eval|tests)/[\w./]+\.py)"
    r"((?:\s+--?[\w-]+(?:[ =][\w./:-]+)?)*)")


def doc_paths() -> list[Path]:
    out = sorted(DISC.glob("references/*.md")) + sorted(DISC.glob("docs/*.md"))
    out += [DISC / "README.md", DISC / "SKILL.md", ROOT / "CONTRACT.md", ROOT / "AGENTS.md"]
    return [p for p in out if p.is_file()]


def commands() -> list[tuple[str, str, str]]:
    found: list[tuple[str, str, str]] = []
    for d in doc_paths():
        for ln in d.read_text(encoding="utf-8", errors="replace").splitlines():
            for m in CMD_RE.finditer(ln):
                found.append((d.name, m.group(1), m.group(2).strip()))
    return found


def resolve(script: str) -> Path:
    return ROOT / (script if script.startswith("bazi/") else "bazi/" + script)


def bridge_set() -> set[str]:
    return set(re.findall(r'"((?:bazi|liuyao)/tests/[^"]+\.py)"', BRIDGE.read_text(encoding="utf-8")))


def registered(p: Path) -> set[str]:
    src = p.read_text(encoding="utf-8", errors="replace")
    regs = set(re.findall(r'add_argument\(\s*["\'](--[\w-]+)', src))
    # argparse 自动注册 `-h/--help`（不出现 add_argument 里）；695 批自咬：文档写 `--help` 时一度判红。
    if "ArgumentParser(" in src:
        regs |= {"--help"}
    return regs


def check(cmds: list[tuple[str, str, str]], bridge: set[str],
          help_runner=None) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"commands": len(cmds), "scripts": len({c[1] for c in cmds})}
    for name, script, args in cmds:
        p = resolve(script)
        if not p.is_file():
            fails.append(f"`{name}` 写的命令指向 `{script}`，但盘上没有这个脚本")
            continue
        flags = re.findall(r"(--[\w-]+)", args)
        regs = registered(p)
        if flags and not regs:
            fails.append(f"`{name}` 给 `{script}` 传了 {', '.join(flags)}，但该脚本没有 argparse（参数无处注册）")
        for f in flags:
            if regs and f not in regs:
                fails.append(f"`{name}` 写 `{script} {f}`，但脚本没注册 `{f}`（照抄的人第一次跑就撞）")
    # ④ 文档提到的测试必须在 bridge 名单
    # 注意：以 `tests/` 开头的写法里**没有** `/tests/` 子串（695 批踩过：条件写成 `"/tests/" in script`
    # 会让这种写法整个漏判——负例④因此一度恒绿；判定一律走 re.match 的前缀形态）。
    for name, script, _args in cmds:
        norm = script if script.startswith("bazi/") else "bazi/" + script
        if re.match(r"bazi/tests/", norm) and norm not in bridge:
            fails.append(f"`{name}` 提到 `{norm}`，但它不在 `bridge_test.py` 名单里——没有任何入口会执行它")
    # ③ 非 tests 入口的 --help
    if help_runner is not None:
        for script in sorted({c[1] for c in cmds}):
            if re.match(r"(?:bazi/)?tests/", script):
                continue
            p = resolve(script)
            if not p.is_file():
                continue
            rc, tail = help_runner(p)
            if rc != 0:
                fails.append(f"`{script} --help` rc={rc}——文档点名的入口自身跑不起来（{tail[:80]}）")
    if len(cmds) < MIN_COMMANDS:
        fails.append(f"只解析到 {len(cmds)} 条文档命令（下限 {MIN_COMMANDS}）——正则或文档面失效，0 结果 ≠ 通过")
    return fails, info


def run_help(p: Path) -> tuple[int, str]:
    r = subprocess.run([sys.executable, str(p), "--help"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    return r.returncode, (r.stdout + r.stderr)[-200:]


def main() -> int:
    cmds, bridge = commands(), bridge_set()
    if "--selftest" in sys.argv:
        fails, info = check(cmds, bridge, help_runner=run_help)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：{info['commands']} 条命令／{info['scripts']} 个脚本；旗标均已注册；"
              f"入口 `--help` 全通；文档提到的测试都在 bridge 名单")
        fake = cmds + [("_selftest_.md", "dev_tools/" + "__no_such_gate" + ".py", "")]
        f1, _ = check(fake, bridge)
        ok1 = any("盘上没有这个脚本" in x for x in f1)
        fake2 = cmds + [("_selftest_.md", "dev_tools/check.py", "--not-a-flag")]
        f2, _ = check(fake2, bridge)
        ok2 = any("没注册" in x for x in f2)
        f3, _ = check([], bridge)
        ok3 = any("0 结果 ≠ 通过" in x for x in f3)
        # 用盘上真实存在、但不在 bridge 名单里的文件当靶子（`__init__.py` 就是这样一个），
        # 否则 R1（脚本不存在）先命中、R4 还没轮到（负例①的坑，695 批踩过一次）。
        fake4 = cmds + [("_selftest_.md", "tests/__init__.py", "")]
        f4, _ = check(fake4, bridge)
        ok4 = any("不在 `bridge_test.py` 名单" in x for x in f4)
        print(f"  负例①（不存在的脚本）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（未注册旗标）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（命令数 0）判红={bool(f3)}，点名={ok3}")
        print(f"  负例④（测试不在名单）判红={bool(f4)}，点名={ok4}")
        ok = ok1 and ok2 and ok3 and ok4
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1
    fails, info = check(cmds, bridge, help_runner=run_help)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 文档命令：{info['commands']} 条／{info['scripts']} 个脚本，路径可解析、旗标全注册、"
          f"入口 `--help` 全通、提到的测试都在 bridge 名单")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
