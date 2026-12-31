# -*- coding: utf-8 -*-
"""CI 两层入口的共享运行器（P1-6：快档＋完整档，本地与 CI 同一套口径）。

口径纪律（AGENTS.md §一）：
  · 本模块只做**编排**（分组并行、可选缓存、计时、汇总 rc），不实现任何判据；门/测试全部调用既有
    dev_tools／eval／devkit 脚本，不在此复制第二份。
  · 快档/完整档的差别只是「何时跑」分层：不删门、不放宽判据（见 scripts/ci_fast.py
    与 scripts/ci_full.py 的清单）。
  · 中文 CLI 编码守卫（AGENTS.md §四.9）写在入口文件自身；子进程默认带 PYTHONUTF8=1。

用法见 ci_fast.py / ci_full.py 的 --help。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from functools import lru_cache

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
CACHE_DIR = ROOT / "data" / "cache" / "ci_runner"
MAX_PARALLEL_WORKERS = max(1, min(4, os.cpu_count() or 2))
CACHE_ENV_KEYS = ("PYTHONUTF8", "PYTHONIOENCODING", "TZ", "CI",
                  "GITHUB_ACTIONS", "OS", "COMPUTERNAME")


@dataclass(frozen=True)
class Step:
    id: str                 # 稳定短名（--only 选择用）
    label: str             # 人读说明
    argv: list[str]         # 相对仓根的命令（解释器占位用 "-python-"，运行期替换）
    group: str = ""         # 分层分组名（对照表用）
    timeout: int = 600      # 单步超时帽（秒）；超时记 rc=124
    parallel_group: str = "" # 同组 Step 并发启动；空串＝串行
    cacheable: bool = False  # 只有显式登记的内容寻址 Step 才允许缓存


@dataclass(frozen=True)
class StepResult:
    step: Step
    rc: int
    elapsed: float
    stdout: str = ""
    stderr: str = ""
    cached: bool = False


def _resolve_argv(argv: list[str]) -> list[str]:
    return [sys.executable if a == "-python-" else a for a in argv]


def _decode_stream(value: bytes | str | None) -> str:
    if not value:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _git_text(args: list[str]) -> str | None:
    try:
        proc = subprocess.run(["git", *args], cwd=str(ROOT),
                              capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


@lru_cache(maxsize=1)
def _repo_state_digest() -> str | None:
    revision = _git_text(["rev-parse", "HEAD"])
    status = _git_text(["status", "--porcelain", "--untracked-files=all"])
    diff = _git_text(["diff", "--no-ext-diff", "--binary", "HEAD"])
    if revision is None or status is None or diff is None:
        return None
    payload: dict[str, object] = {"revision": revision.strip(), "status": status,
                                  "tracked_diff": diff}
    paths: list[list[str]] = []
    for line in status.splitlines():
        raw = line[3:].strip().strip('"') if len(line) > 3 else ""
        if " -> " in raw:
            raw = raw.split(" -> ", 1)[1]
        if not raw:
            continue
        normalized = raw.replace("\\", "/")
        if normalized.startswith("data/cache/"):
            continue
        path = ROOT / raw
        try:
            if path.is_file():
                paths.append([raw, hashlib.sha256(path.read_bytes()).hexdigest()])
        except OSError:
            return None
    payload["paths"] = paths
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True)
                          .encode("utf-8")).hexdigest()


def _cache_key(step: Step, env: dict[str, str]) -> str | None:
    repo_digest = _repo_state_digest()
    if repo_digest is None:
        return None
    payload = {
        "argv": step.argv,
        "resolved_argv": _resolve_argv(step.argv),
        "python": sys.version,
        "clock_date_utc": datetime.now(timezone.utc).date().isoformat(),
        "node": _tool_version("node"),
        "platform": platform.platform(),
        "env": {key: env.get(key, "") for key in CACHE_ENV_KEYS},
        "repo": repo_digest,
    }
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True)
                          .encode("utf-8")).hexdigest()


def _tool_version(name: str) -> str:
    try:
        proc = subprocess.run([name, "--version"], capture_output=True, text=True,
                              timeout=10, encoding="utf-8", errors="replace")
        return proc.stdout.strip() if proc.returncode == 0 else "unavailable"
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def _cache_path(key: str) -> Path:
    return CACHE_DIR / f"{key}.json"


def _load_cache(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        if data.get("schema") != "yi-ci-cache/1":
            return None
        # 旧版可能已落盘失败结果。只回放本版本写方能产生的完整成功记录。
        if type(data.get("rc")) is not int or data["rc"] != 0:
            return None
        elapsed = data.get("elapsed")
        if type(elapsed) not in (int, float) or elapsed < 0 or not math.isfinite(elapsed):
            return None
        if not all(isinstance(data.get(k), str) for k in ("stdout", "stderr")):
            return None
        return data
    except (OSError, ValueError, TypeError, OverflowError):
        return None


def _save_cache(path: Path, result: StepResult) -> None:
    """只缓存**成功**结果（840 批修）。

    原实现连 rc≠0 一起写盘，于是并行竞争产生的**假失败**会被内容寻址永久回放：
    828 批实测——`check_house_conventions` 的负例自证临时建了 `probe_house_tmp.py`，
    并行的 [11] 文档门恰在夹具存活窗口扫到它，记成死链判红；该 rc=1 连同缓存键写盘后，
    之后缓存键没变，**失败读数一直回放**，而单独重跑该门永远全绿——「重跑也复现不了」
    的假红，排查成本极高。

    口径：缓存是**加速器**，不是**判据**。失败必须每次实跑（失败可能来自环境、竞争、
    临时状态，只有当场复现才算数）。成功结果才是幂等的，可安全回放。
    """
    if result.rc != 0:
        return
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema": "yi-ci-cache/1",
            "rc": result.rc,
            "elapsed": result.elapsed,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }
        fd, tmp_name = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp",
                                        dir=str(CACHE_DIR))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False)
            os.replace(tmp_name, path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)
    except (OSError, TypeError, ValueError):
        return


def _run_one(step: Step, env: dict[str, str], use_cache: bool) -> StepResult:
    key = _cache_key(step, env) if (use_cache and step.cacheable) else None
    if key:
        cached = _load_cache(_cache_path(key))
        if cached is not None:
            return StepResult(step, cached["rc"], float(cached["elapsed"]),
                              cached["stdout"], cached["stderr"], cached=True)
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            _resolve_argv(step.argv), cwd=str(ROOT), env=env,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=step.timeout, check=False,
        )
        result = StepResult(step, proc.returncode, time.perf_counter() - t0,
                            _decode_stream(proc.stdout), _decode_stream(proc.stderr))
    except subprocess.TimeoutExpired as exc:
        stderr = _decode_stream(exc.stderr)
        stderr += f"\n× 步超时：超过 {step.timeout}s 未返回（TimeoutExpired）\n"
        result = StepResult(step, 124, time.perf_counter() - t0,
                            _decode_stream(exc.stdout), stderr)
    if key:
        _save_cache(_cache_path(key), result)
    return result


def _execution_units(run_list: list[Step]) -> list[list[Step]]:
    units: list[list[Step]] = []
    for step in run_list:
        if (step.parallel_group and units and units[-1]
                and units[-1][0].parallel_group == step.parallel_group):
            units[-1].append(step)
        else:
            units.append([step])
    return units


def run_steps(steps: list[Step], *, only: set[str] | None = None,
              stop_on_error: bool = False, use_cache: bool = True) -> int:
    """按清单跑步骤；返回 0 全绿，否则 1。

    - only：只跑给定 id 子集；给了对不上的 id 即退出码 2（不假绿）。
    - stop_on_error：一步失败即停；默认跑完全部步再汇总（与现有 CI 同口径：
      后续步仍执行，job 末尾按汇总 rc 判红）。并发组视为同一步集合，组内
      失败后不再启动后续分组。
    """
    if only is not None:
        known = {s.id for s in steps}
        unknown = sorted(only - known)
        if unknown:
            print(f"× --only 认不出这些步：{unknown}\n可用步：{sorted(known)}")
            return 2
        run_list = [s for s in steps if s.id in only]
    else:
        run_list = list(steps)
    if not run_list:
        print("× 没有可执行的 CI 步骤，请检查步骤清单和 --only 参数。", file=sys.stderr)
        return 2

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"

    results: list[StepResult] = []
    t0_all = time.perf_counter()
    stopped = False
    for unit in _execution_units(run_list):
        if stopped:
            break
        if len(unit) > 1:
            group = unit[0].parallel_group
            print(f"\n▶ 并行组 [{group}]（{len(unit)} 步；workers≤{MAX_PARALLEL_WORKERS}）",
                  flush=True)
            with concurrent.futures.ThreadPoolExecutor(
                    max_workers=min(MAX_PARALLEL_WORKERS, len(unit))) as pool:
                futures = [pool.submit(_run_one, step, env, use_cache) for step in unit]
                batch = [future.result() for future in futures]
        else:
            batch = [_run_one(unit[0], env, use_cache)]
        for result in batch:
            step = result.step
            print("\n" + "=" * 72)
            print(f"▶ [{step.id}] {step.label}")
            print(f"  命令：{' '.join(_resolve_argv(step.argv))}")
            print("=" * 72, flush=True)
            if result.stdout:
                print(result.stdout, end="" if result.stdout.endswith("\n") else "\n")
            if result.stderr:
                print(result.stderr, end="" if result.stderr.endswith("\n") else "\n",
                      file=sys.stderr)
            mark = "√" if result.rc == 0 else "×"
            cache_tag = " cache hit" if result.cached else ""
            print(f"  {mark} [{step.id}] rc={result.rc}  耗时 {result.elapsed:.1f}s{cache_tag}")
            results.append(result)
            if result.rc != 0 and stop_on_error:
                stopped = True
        if stopped:
            print(f"\n× 按 --stop-on-error 在失败步骤处停止；并发组内已启动的步均会计入结果。")

    total = time.perf_counter() - t0_all
    print("\n" + "#" * 72)
    print(f"{'步':<28}{'rc':>5} {'耗时(s)':>10}  说明")
    print("-" * 72)
    for result in results:
        tag = " [cache]" if result.cached else ""
        print(f"{result.step.id:<28}{result.rc:>5} {result.elapsed:>10.1f}  "
              f"{result.step.label}{tag}")
    print("-" * 72)
    bad = [result for result in results if result.rc != 0]
    print(f"合计 {len(results)} 步；失败 {len(bad)} 步；总耗时 {total:.1f}s")
    if bad:
        for result in bad:
            print(f"  × {result.step.id}（rc={result.rc}）：{result.step.label}")
        return 1
    print("全部步骤通过。")
    return 0


def parse_only(raw: str) -> set[str]:
    """argparse 只在指定 --only 时调用。空选择必须报错。"""
    selected = set(raw.replace(",", " ").split())
    if not selected:
        raise argparse.ArgumentTypeError("--only 至少需要一个步骤 id")
    return selected


def selftest() -> int:
    """负例自证（840 批起）：失败结果不得进缓存或回放，空步骤不得报绿。

    828 批实踩：并行竞争造出的假红被内容寻址缓存永久回放，单独重跑却全绿——
    「重跑也复现不了」的假失败。本自检只改内存与系统临时目录，不碰真缓存。
    """
    from contextlib import redirect_stderr
    from io import StringIO
    from unittest.mock import patch

    fails: list[str] = []
    step = Step(id="probe", label="自检夹具", argv=["-python-", "-c", "raise SystemExit(1)"],
                group="selftest", timeout=60, cacheable=True)
    if parse_only("a, b a c") != {"a", "b", "c"}:
        fails.append("--only 未正确解析逗号和空格分隔的步骤")
    for raw in ("", "  ", " , , "):
        try:
            parse_only(raw)
        except argparse.ArgumentTypeError:
            continue
        fails.append(f"--only 接受了空选择 {raw!r}")
    with redirect_stderr(StringIO()):
        if run_steps([], use_cache=False) != 2 or run_steps([step], only=set(), use_cache=False) != 2:
            fails.append("零步执行未返回退出码 2")
    with tempfile.TemporaryDirectory(prefix="yi_ci_cache_st_") as td:
        global CACHE_DIR
        original = CACHE_DIR
        CACHE_DIR = Path(td)
        try:
            failed = StepResult(step, 1, 0.01, "", "probe failure")
            target = Path(td) / "probe.json"
            _save_cache(target, failed)
            neg1 = not target.exists()
            ok_result = StepResult(step, 0, 0.01, "probe ok", "")
            _save_cache(target, ok_result)
            pos1 = target.exists() and _load_cache(target) is not None
            loaded = _load_cache(target) or {}
            pos2 = loaded.get("rc") == 0
            for override in ({"rc": 1}, {"rc": False}, {"rc": "bad"}, {"elapsed": -1},
                             {"elapsed": float("nan")}, {"elapsed": float("inf")},
                             {"elapsed": False}, {"elapsed": "bad"}, {"elapsed": 10**400},
                             {"stdout": []}, {"stderr": None}):
                target.write_text(json.dumps({**loaded, **override}), encoding="utf-8")
                if _load_cache(target) is not None:
                    fails.append(f"错误回放异常记录 {override!r}")
            # 只固定临时键，真实启动一个不访问仓库的合成子进程，验证先重跑再命中。
            target.write_text(json.dumps({**loaded, "rc": 1}), encoding="utf-8")
            probe = Step("fresh", "缓存重算", ["-python-", "-I", "-B", "-c", "print('fresh')"],
                         cacheable=True)
            with patch.object(sys.modules[__name__], "_cache_key", return_value="probe"):
                fresh = _run_one(probe, dict(os.environ), True)
                replay = _run_one(probe, dict(os.environ), True)
            if (fresh.cached or not replay.cached or
                    any(r.rc != 0 or r.stdout.strip() != "fresh" for r in (fresh, replay))):
                fails.append("旧失败缓存未触发重跑，或成功重跑后未正常回放")
        finally:
            CACHE_DIR = original
    print(f"  负例①（rc=1 结果不写缓存）判红={neg1}")
    print(f"  正例①（rc=0 结果正常写盘）通过={pos1}")
    print(f"  正例②（回放读回 rc=0）通过={pos2}")
    if not neg1:
        fails.append("负例①未被抓到：失败结果仍被写进缓存（会永久回放假红）")
    if not pos1:
        fails.append("正例①失效：成功结果没写进缓存（缓存失效，CI 变慢但不致错）")
    if not pos2:
        fails.append("正例②失效：回放读不回 rc=0")
    if fails:
        for f in fails:
            print("  ×", f)
        return 1
    print("√ ci_common 负例自证通过（拒绝零步，失败不入缓存，异常缓存重跑，成功可回放）")
    return 0


if __name__ == "__main__":
    _ap = argparse.ArgumentParser(description="CI 编排公共层（自检入口）")
    _ap.add_argument("--selftest", action="store_true", help="步骤选择与缓存判据负例自证")
    _args = _ap.parse_args()
    if _args.selftest:
        raise SystemExit(selftest())
    print("本模块是 ci_fast/ci_full 的公共层；用 --selftest 跑负例自证，或直接调两者。")
    raise SystemExit(0)
