# -*- coding: utf-8 -*-
"""DSH 与 Codex 插件归档检查。

临时构建并核验 DSH 归档、升级回滚和 Codex 的独立启动。在 `scripts/ci_fast.py`
中仍用原步骤名 dsh_plugin，以便已有命令继续选择这一步。

  1. 定位 `node`（`DSH_NODE_EXECUTABLE` → PATH 的 node）；找不到即判红——
     插件是 node 侧交付物，「没装 node」不等于「跳过检查」；
  2. 以 UTF-8 环境跑自检，透传退出码与输出（cp936 控制台下也不退化）；
  3. `--check` 只校验构建产物齐备（`build.mjs --check`），不跑引擎；
  4. `--selftest` 跑本器自身的负例（改坏一个探针路径 → 必须判红）。

用法：

    python devkit/check_dsh_plugin.py             # 全量自检（构建产物 + 引擎真跑）
    python devkit/check_dsh_plugin.py --check     # 只校验产物齐备
    python devkit/check_dsh_plugin.py --selftest  # 本器负例自证

退出码：全绿 0；判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins" / "dsh"
SELFTEST = PLUGIN / "scripts" / "selftest.mjs"
BUILD = PLUGIN / "scripts" / "build.mjs"
ENTRY = PLUGIN / "src" / "index.js"
PATCH = PLUGIN / "cordis.patch.yml"
PKG = PLUGIN / "package.json"
CODEX = ROOT / "plugins/codex"
MCP = ROOT / "plugins/magpie/server.mjs"


def find_node() -> str | None:
    explicit = os.environ.get("DSH_NODE_EXECUTABLE")
    if explicit and Path(explicit).exists():
        return explicit
    return shutil.which("node")


def preflight() -> list[str]:
    """插件壳齐备性：壳文件必须在盘（engine/ 与 skills/ 是产物，由自检段判）。"""
    problems = []
    for p in (PKG, PATCH, ENTRY, SELFTEST, BUILD, MCP, CODEX / "marketplace.json",
              CODEX / "mcp.json", CODEX / "selftest.mjs"):
        if not p.is_file():
            problems.append(f"缺件：{p.relative_to(ROOT).as_posix()}")
    if not PKG.is_file():
        return problems
    import json

    try:
        manifest = json.loads(PKG.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        problems.append(f"package.json 解析失败：{exc}")
        return problems
    patch = (manifest.get("dsh") or {}).get("bundle", {}).get("patch")
    if patch != "./cordis.patch.yml":
        problems.append(f"dsh.bundle.patch={patch!r}，应为 './cordis.patch.yml'")
    engines = (manifest.get("engines") or {}).get("dsh")
    if not engines:
        problems.append("engines.dsh 缺失——运行版本不钉，升级后可能静默不加载")
    exports = manifest.get("exports") or {}
    for key in ("./locale/*.json", "./icon"):
        if key not in exports:
            problems.append(f"exports 缺 {key}（插件管理器读不到显示元数据/图标）")
    files = manifest.get("files") or []
    for need in ("cordis.patch.yml", "src", "locale/*.json", "docs", "icon.svg"):
        if need not in files:
            problems.append(f"files 缺 {need}")
    return problems


def run_node(node: str, script: Path, *args: str, timeout: int = 600) -> tuple[int, str]:
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    try:
        proc = subprocess.run(
            [node, str(script), *args],
            cwd=str(PLUGIN), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=timeout, env=env,
        )
    except subprocess.TimeoutExpired:
        return 1, f"超时 {timeout}s 被终止"
    return proc.returncode, (proc.stdout or "") + (proc.stderr or "")


def selftest() -> int:
    """本器负例自证：改坏一份壳路径 → preflight 必须判红（只改内存常量）。"""
    global ENTRY, MCP
    fails = []
    original = ENTRY
    try:
        ENTRY = PLUGIN / "src" / "__no_such_entry_833.js"
        neg1 = any("缺件" in p for p in preflight())
    finally:
        ENTRY = original
    if not neg1:
        fails.append("负例①未被抓到：壳文件缺失没判红")
    original_mcp = MCP
    try:
        MCP = CODEX / "_no_such_entry.mjs"
        if not any(MCP.name in p for p in preflight()):
            fails.append("Codex 入口缺失没判红")
    finally:
        MCP = original_mcp
    real = preflight()
    if real:
        fails.append("正例未过：真盘插件壳不齐——" + "；".join(real))
    node = find_node()
    if node is None:
        fails.append("负例②无法验证：本机找不到 node（这是环境限制，不是通过）")
    print(f"  负例①（壳文件缺失）判红={neg1}")
    print(f"  node 定位：{node or '未找到'}")
    if fails:
        for f in fails:
            print("  ×", f)
        return 1
    print("√ 本器负例自证通过（壳缺失判红、真盘壳齐备）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="DSH 与 Codex 插件归档检查")
    ap.add_argument("--check", action="store_true", help="只校验构建产物齐备（不跑引擎）")
    ap.add_argument("--selftest", action="store_true", help="本器负例自证（不碰真盘产物）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    problems = preflight()
    if problems:
        print("× 插件壳不齐：")
        for p in problems:
            print("   -", p)
        return 1

    node = find_node()
    if node is None:
        print("× 找不到 node——插件是 node 侧交付物，没装 node 不等于跳过检查")
        print("  补救：装 Node.js 22+，或设 DSH_NODE_EXECUTABLE 指向 node 可执行文件")
        return 1

    # 打包器还会启动 npm，Codex 归档则按 mcp.json 中的 node 启动。
    node = str(Path(node).resolve())
    os.environ["PATH"] = str(Path(node).parent) + os.pathsep + os.environ.get("PATH", "")
    if args.check:
        code, out = run_node(node, BUILD, "--check")
        print(out.strip())
        if code != 0:
            print("× 构建产物不齐——跑 node plugins/dsh/scripts/build.mjs")
        return 0 if code == 0 else 1

    # 一次临时构建，先验实际 npm 归档，再用其中的引擎打包并启动 Codex。
    from release_candidate import pack_codex, verify_plugin
    with tempfile.TemporaryDirectory(prefix="yi-plugins-") as tmp:
        target = Path(tmp) / "release"
        code, out = run_node(node, BUILD, "--pack", str(target), timeout=900)
        print(out.strip())
        if code != 0:
            return 1
        archive, = target.glob("*.tgz")
        pack_codex(archive, verify_plugin(archive, target), node=node)
    print("√ DSH 与 Codex 插件归档、升级回滚和引擎调用通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
