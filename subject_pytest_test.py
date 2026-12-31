# -*- coding: utf-8 -*-
"""根级分科子进程 runner（第七百九十批）。

## 为什么根级不能单进程混跑两科测试

- `bazi/tests/` 与 `liuyao/tests/` 各有 `__init__.py`，同名顶层包都叫 `tests`；
  两科内核裸包 `yishu_core`（以及 `chart`／`analyze`／`render`）同样同名，
  在同一个 Python 进程内 `sys.modules` 先绑先赢：一科先导入并缓存自己的变体后，
  另一科的专有子模块就会 `ModuleNotFoundError`，调换收集顺序则反向污染。
- 因此根级 `python -m pytest -q` 不直接收集两科原生测试，而是由本文件各起一个
  **独立子进程**分别跑 `pytest bazi` 与 `pytest liuyao`，进程间缓存互不污染；
  main() 式测试仍由 `bridge_test.py` 的子进程桥接，两条隔离路径互不重叠。

## 断言口径

每个分科子进程必须 `rc == 0`，且输出解析到的 `N passed` 必须大于 `MIN_PASSED`。
**为什么下限必须 >0**：空收集（0 个用例）在 pytest 下也可能 rc=0，若只断言退出码，
分科路径失效／测试被全部忽略会被静默放过；`N > 0` 保证该科确实有测试被执行。
"""
from __future__ import annotations

import json
import re
import runpy
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

# 分科至少要跑出多少个用例才算有效收集；0 结果 ≠ 通过。
MIN_PASSED = 1

_PASSED_RE = re.compile(r"(\d+)\s+passed")


def _run_subject(subject: str) -> tuple[int, int, float, str]:
    """起子进程跑一科 pytest，返回 (rc, passed 数, 秒数, 合并输出)。"""
    started = time.perf_counter()
    # `-o addopts=` 清掉根 ini 继承的 addopts：实测 ini 注入的 `-q` 会让汇总行
    # （`N passed`）不落捕获流，分科用例数无法解析；显式 `-q` 再由 CLI 传入。
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", subject, "-o", "addopts=", "-q"],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    elapsed = time.perf_counter() - started
    output = (proc.stdout or "") + (proc.stderr or "")
    match = _PASSED_RE.search(output)
    passed = int(match.group(1)) if match else 0
    return proc.returncode, passed, elapsed, output


def _assert_subject(subject: str) -> None:
    rc, passed, elapsed, output = _run_subject(subject)
    print(f"[{subject}] rc={rc} passed={passed} elapsed={elapsed:.2f}s")
    assert rc == 0, f"{subject} 子进程退出码 {rc}，输出尾部：\n{output[-1500:]}"
    assert passed > MIN_PASSED, (
        f"{subject} 解析到 {passed} 个 passed（下限 {MIN_PASSED}），"
        "疑似空收集，分科路径可能未生效"
    )


def test_bazi_subject_in_subprocess() -> None:
    _assert_subject("bazi")


def test_liuyao_subject_in_subprocess() -> None:
    _assert_subject("liuyao")


def test_offline_execution_modes(tmp_path, monkeypatch, capsys) -> None:
    """同一解释器串行换科，逐项对照独立进程。只用本次源码打出的临时运行区。"""
    ws, dist = tmp_path / "ws", tmp_path / "dist"
    subprocess.run([sys.executable, str(ROOT / "devkit" / "build_release.py"),
                    "--out", str(dist), "--allow-outside"], check=True, cwd=ROOT)
    installer = runpy.run_path(str(ROOT / "bin" / "yi-init.py"))
    installer["scaffold"](ROOT / "runtime_template", ws)
    generation = ws / "runtime" / "generations" / installer["install"](dist, ws)
    monkeypatch.delenv("YI_DSH_WORKSPACE", raising=False)
    monkeypatch.setenv("YI_RUNTIME_WORKSPACE", str(ws))
    monkeypatch.setenv("YI_RUNTIME_GENERATION", str(generation))
    entry = generation / "bin" / "yi.py"
    main = runpy.run_path(str(entry))["main"]
    calls = []

    def track(name):
        original = main.__globals__[name]

        def wrapped(cmd, skill):
            calls.append((name, Path(cmd[1]).stem))
            return original(cmd, skill)

        monkeypatch.setitem(main.__globals__, name, wrapped)

    track("run_inproc")
    track("run_step")
    # 调用方已导入同名内核时，也须使用本次安装代并在调用后还原。
    sentinel = object()
    monkeypatch.setitem(sys.modules, "yishu_core", sentinel)
    old_path, old_cwd, old_flag = sys.path[:], Path.cwd(), sys.dont_write_bytecode

    def invoke(subject, flags, *args, rc=0):
        calls.clear()
        capsys.readouterr()
        monkeypatch.setattr(sys, "argv", [str(entry), subject, *flags, *args])
        code = main()
        out, err = capsys.readouterr()
        assert code == rc, err + out
        assert sys.modules["yishu_core"] is sentinel
        assert (sys.path, Path.cwd(), sys.dont_write_bytecode) == (old_path, old_cwd, old_flag)
        runner = "run_step" if "--subprocess" in flags else "run_inproc"
        assert all(name == runner for name, _ in calls)
        return err if code else json.loads(out)

    samples = {
        "bazi": ["--datetime", "1982-03-03 12:00", "--gender", "男", "--question", "身强还是身弱"],
        "liuyao": ["--datetime", "2026-06-10 12:00", "--mode", "manual",
                   "--yao", "9,6,9,7,9,7", "--question", "月底前客户能回款吗"],
    }
    invalid = {"bazi": ["--datetime", "2026-02-30 12:00"],
               "liuyao": ["--mode", "manual", "--yao", "9,6,9"]}
    baseline = {}
    for flags in (["--subprocess"], [], ["--inproc"]):
        for subject, inputs in samples.items():
            saved = invoke(subject, flags, "--save-run", *inputs)
            assert [step for _, step in calls] == ["chart", "analyze", "render", "render"]
            report = Path(saved["report_path"])
            files = {p.name: p.read_bytes() for p in report.parent.iterdir()}
            analysis = json.loads(files[subject + "_analyze.json"])
            assert analysis["profile_comparison"]["auto_review"] is True
            replay = ["--from-run", saved["run_id"], "--fmt", "html"]
            cached = invoke(subject, flags, *replay)
            assert not calls and cached["run_id"] == saved["run_id"]
            html = report.with_suffix(".html")
            assert Path(cached["report_path"]) == html
            html.unlink()  # 临时夹具缺一种格式时仅重渲染，不再排盘。
            assert invoke(subject, flags, *replay) == cached
            assert [step for _, step in calls] == ["render"]
            assert html.read_bytes() == files[html.name]
            records = set(report.parent.parent.iterdir())
            chart_error = invoke(subject, flags, "--save-run", *invalid[subject], rc=2)
            assert chart_error and [step for _, step in calls] == ["chart"]
            err = invoke(subject, flags, "--save-run", *inputs, "--profile", "__invalid", rc=2)
            assert err and [step for _, step in calls] == ["chart", "analyze"]
            assert set(report.parent.parent.iterdir()) == records
            actual = (saved["brief"], files, chart_error, err)
            assert actual == baseline.setdefault(subject, actual)

    bad = subprocess.run([sys.executable, str(ws / "bin" / "yi.py"), "bazi",
                          "--inproc", "--subprocess"], capture_output=True)
    assert bad.returncode == 2 and b"--subprocess" in bad.stderr and b"--inproc" in bad.stderr
    assert installer["_verify_generation"](ws, generation.name) == []


def test_offline_timezone_generations(tmp_path, monkeypatch) -> None:
    """串行切换安装代。同名时区应读本代 TZif，不能沿用上一代缓存。"""
    from datetime import datetime
    from zoneinfo import ZoneInfo

    runtime = runpy.run_path(str(ROOT / "runtime_template/bin/yi.py"))
    wall = datetime(1984, 1, 12, 12, 30)
    for subject in ("bazi", "liuyao"):
        src = ROOT / subject
        key = f"Asia/YiProbe_{subject}"  # 系统时区库中不存在，只能读临时包。
        for city in ("Shanghai", "Tokyo"):
            skill = tmp_path / city / subject
            scripts = skill / "scripts"
            scripts.mkdir(parents=True)
            (scripts / "time_tz.py").write_bytes((src / "scripts/time_tz.py").read_bytes())
            zones = skill / "data/runtime_tz/tzdata/zoneinfo"
            (zones / "Asia").mkdir(parents=True)
            for package in (zones.parent, zones, zones / "Asia"):
                (package / "__init__.py").touch()
            tzif = src / "data/runtime_tz/tzdata/zoneinfo/Asia" / city
            (zones / key).write_bytes(tzif.read_bytes())
            with tzif.open("rb") as f:
                expected = ZoneInfo.from_file(f).utcoffset(wall)
            with runtime["_skill_imports"](skill), monkeypatch.context() as local:
                local.syspath_prepend(str(scripts))
                from time_tz import resolve_zone

                assert resolve_zone(key).utcoffset(wall) == expected, (subject, city)
