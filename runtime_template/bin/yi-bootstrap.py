# -*- coding: utf-8 -*-
"""运行区稳定入口：一次原子指针切换同时选择两科技能包和配套启动实现。

安装代是不可变目录 `runtime/generations/<id>/`；本文件不随日常升级改写。
没有当前指针时明确报错，让用户重跑初始化，不悄悄回落源码树或旧包。
"""
from __future__ import annotations

import json
import os
import re
import runpy
import sys
from pathlib import Path


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    workspace = Path(__file__).resolve().parents[1]
    runtime = workspace / "runtime"
    try:
        pointer = json.loads((runtime / "current.json").read_text(encoding="utf-8"))
        if pointer.get("schema") != "yi-runtime-current/1":
            raise ValueError("指针格式不符")
        generation = pointer.get("generation")
        if not isinstance(generation, str) or not re.fullmatch(r"[0-9a-f]{16,64}", generation):
            raise ValueError("代编号非法")
        gen_dir = (runtime / "generations" / generation).resolve()
        if not gen_dir.is_relative_to((runtime / "generations").resolve()):
            raise ValueError("代目录越界")
        entry = gen_dir / "bin" / "yi.py"
        if not entry.is_file():
            raise ValueError("当前代缺少启动实现")
    except (OSError, ValueError, TypeError) as exc:
        print(f"× 运行区尚未就绪或安装指针损坏：{exc}。请重跑 python bin/yi-init.py",
              file=sys.stderr)
        return 2
    os.environ["YI_RUNTIME_WORKSPACE"] = str(workspace)
    os.environ["YI_RUNTIME_GENERATION"] = str(gen_dir)
    runpy.run_path(str(entry), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
