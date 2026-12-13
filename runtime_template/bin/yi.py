# -*- coding: utf-8 -*-
"""L3 运行区唯一入口（第七百九十二批·三层物理边界）。

解析本机配置 → 调用已安装技能包 → 产物只落本运行区（``out/``、``logs/``）。

边界约定：
- 本脚本所有路径由 ``__file__`` 向上推导到运行区根，**不引用 L1 源码仓**，
  任何情况下不向 L1 回写文件；
- 找不到 ``skills/<科>`` 或包不完整时 rc=2 明确报错，不回落源码树；
- 技能包来自 L2 发布面（``<科>-skill/`` 副本），包内 ``core/yishu_core`` 为生成物。

用法（在运行区根或 ``bin/`` 下均可）：

    python bin/yi.py bazi --datetime "1990-05-20 12:00" --gender 男 --view summary
    python bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --question "自检"
    python bin/yi.py bazi --print-paths

子命令：``bazi``／``liuyao``。参数透传给包内 ``scripts/chart.py``、
``analyze.py``、``render.py``；``-o`` 一律重定向到 ``out/<YYYY-MM-DD>/``。
报告格式：``--fmt md|html``（六爻；缺省 md），八字只出 md，显式要 html 即 rc=2 拒绝。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
CONFIG_DIR = WORKSPACE / "config"
LOCAL_CONFIG = CONFIG_DIR / "local.json"
EXAMPLE_CONFIG = CONFIG_DIR / "local.example.json"

# 各科 chart 段透传旗标；analyze 段只接 --profile（第七百九十七批契约）。
CHART_FLAGS: dict[str, tuple[str, ...]] = {
    "bazi": ("--datetime", "--date", "--hour-branch", "--gender",
             "--question", "--period", "--longitude", "--calendar", "--lunar",
             "--leap", "--utc-offset", "--true-sun", "--tz", "--boundary"),
    "liuyao": ("--mode", "--yao", "--question", "--datetime",
               "--numbers", "--seed", "--longitude", "--hour", "--boundary",
               "--tz", "--utc-offset"),
}
ANALYZE_FLAGS = ("--profile",)
RENDER_VIEW_FLAG = "bazi"  # 仅八字 render 接受 --view


def _force_utf8_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def load_config() -> tuple[dict | None, Path | None]:
    path = LOCAL_CONFIG if LOCAL_CONFIG.is_file() else EXAMPLE_CONFIG
    if not path.is_file():
        return None, None
    return json.loads(path.read_text(encoding="utf-8")), path


def resolve_skill(subject: str, config: dict, config_path: Path) -> tuple[Path | None, str | None]:
    skills_dir_rel = config.get("skills_dir", "../skills")
    skills_dir = (config_path.parent / skills_dir_rel).resolve()
    skill = skills_dir / subject
    if not skill.is_dir():
        return None, f"技能包目录不存在：{skill}"
    meta = skill / ".yi-package.json"
    chart = skill / "scripts" / "chart.py"
    if not meta.is_file() or not chart.is_file():
        return None, f"技能包不完整（缺 .yi-package.json 或 scripts/chart.py）：{skill}"
    try:
        meta_data = json.loads(meta.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return None, f"技能包元数据损坏：{meta}（{exc}）"
    if meta_data.get("subject") != subject:
        return None, f"技能包科目不符：{skill}（meta.subject={meta_data.get('subject')}）"
    return skill, None


def run_step(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    return subprocess.run(
        cmd, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env,
    )


def run_inproc(argv: list[str], skill: Path) -> tuple[int, str, str]:
    """在本进程内跑一段脚本（--inproc）。

    用 runpy 以 ``__main__`` 身份执行目标脚本，捕获 stdout/stderr 与退出码；
    四段之间仍只经 JSON 文件（信封）传递，不共享进程内状态——契约不因性能而破。
    """
    import contextlib
    import io
    import runpy

    script = argv[1]
    old_argv = sys.argv[:]
    old_cwd = Path.cwd()
    out, err = io.StringIO(), io.StringIO()
    rc = 0
    try:
        sys.argv = [script] + argv[2:]
        os.chdir(skill)
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                runpy.run_path(str(skill / script), run_name="__main__")
            except SystemExit as exc:
                rc = int(exc.code) if isinstance(exc.code, int) else (
                    0 if exc.code is None else 1)
    except BaseException as exc:  # noqa: BLE001 — 与子进程语义对齐：任何崩溃都记非零
        err.write(f"{type(exc).__name__}: {exc}\n")
        rc = rc or 1
    finally:
        sys.argv = old_argv
        os.chdir(old_cwd)
    return rc, out.getvalue(), err.getvalue()


def serve(out_root: Path, logs_dir: Path, port: int = 0) -> int:
    """本机只读预览（127.0.0.1）；只 GET，不写盘。"""
    import http.server
    import socketserver

    roots = {"out": out_root, "logs": logs_dir}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            path = self.path.split("?")[0].strip("/")
            if path in ("", "index"):
                prefix = "/"
                rows = "".join(
                    "<li><a href=" + prefix + name + ">" + name + "</a> — "
                    + str(root) + "</li>"
                    for name, root in roots.items())
                html = ("<html><meta charset='utf-8'><h1>Yi 运行区预览</h1>"
                        f"<ul>{rows}</ul></html>")
                return self._send(html, "text/html; charset=utf-8")
            head, _, rest = path.partition("/")
            root = roots.get(head)
            if root is None:
                return self._send("404", "text/plain; charset=utf-8", 404)
            if not rest:
                items = sorted(p.name for p in root.iterdir()) if root.is_dir() else []
                prefix = "/" + head + "/"
                links = "".join(
                    "<li><a href=" + prefix + n + ">" + n + "</a></li>"
                    for n in items)
                html = "<html><meta charset='utf-8'><ul>" + links + "</ul></html>"
                return self._send(html, "text/html; charset=utf-8")
            target = (root / rest).resolve()
            try:
                target.relative_to(root.resolve())
            except ValueError:
                return self._send("403", "text/plain; charset=utf-8", 403)
            if not target.is_file():
                return self._send("404", "text/plain; charset=utf-8", 404)
            ctype = ("text/html; charset=utf-8" if target.suffix == ".html"
                     else "text/plain; charset=utf-8")
            return self._send(target.read_text(encoding="utf-8", errors="replace"), ctype)

        def _send(self, body: str, ctype: str, code: int = 200):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *args):  # 静默访问日志
            pass

    with socketserver.TCPServer(("127.0.0.1", port), Handler) as httpd:
        actual = httpd.server_address[1]
        print("√ 只读预览已启动：127.0.0.1:" + str(actual) +
              "（Ctrl+C 退出；只 GET、不写盘）", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n已退出")
    return 0


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Yi 运行区入口（L3）")
    ap.add_argument("subject", choices=("bazi", "liuyao"), help="学科")
    # 八字 chart 旗标
    ap.add_argument("--datetime", help='出生/起卦公历 "YYYY-MM-DD HH:MM"')
    ap.add_argument("--date", help="出生日期公历 YYYY-MM-DD（时辰未知时只给日期）")
    ap.add_argument("--hour-branch", help="时辰（十二支之一）：子／丑／…／亥")
    ap.add_argument("--gender", choices=("男", "女"), help="性别（八字）")
    ap.add_argument("--question", default=None, help="求测问题（一卦一事）")
    ap.add_argument("--period", default=None, help="八字时段候选")
    ap.add_argument("--longitude", type=float, default=None,
                    help="记录经度；未开 --true-sun 时只记录、不参与排盘")
    ap.add_argument("--calendar", choices=("solar", "lunar"), default="solar",
                    help="输入历法；默认公历 solar，农历 lunar 须配 --lunar")
    ap.add_argument("--lunar", default=None, help="农历日期 YYYY-M-D（仅 --calendar lunar）")
    ap.add_argument("--leap", action="store_true", help="标记 --lunar 为闰月（仅农历模式）")
    ap.add_argument("--utc-offset", type=float, default=None,
                    help="标准时偏移（东经为正；八字＝小时，六爻＝分钟），不含 DST；不得与 --tz 同给")
    ap.add_argument("--tz", default=None,
                    help="IANA 时区名（两科）：按历史规则扣 DST 后归一标准时；不得与 --utc-offset 同给")
    ap.add_argument("--true-sun", action="store_true",
                    help="显式启用真太阳时校正；须同时给 --longitude 与 --utc-offset 或 --tz")
    # 六爻 chart 旗标
    ap.add_argument("--mode", choices=("coin", "time", "number", "manual"),
                    help="起卦方式（六爻）")
    ap.add_argument("--yao", help="手动指定 6 个爻值，格式 v1,...,v6（六爻）")
    ap.add_argument("--numbers", help='数字起卦三数 "a,b,c"（六爻）')
    ap.add_argument("--seed", type=int, default=None, help="随机种子（六爻）")
    ap.add_argument("--hour", type=int, default=None, help="手动小时 0-23（六爻）")
    ap.add_argument("--boundary", choices=("instant", "day"), default=None,
                    help="交节分柱口径（两科）：instant 默认按交节瞬间；day 整日切换无古籍明文")
    # 通用旗标
    ap.add_argument("--profile", default=None, help="口径 profile（显式传入才透传）")
    ap.add_argument("--view", choices=("summary", "evidence", "audit", "default", "full", "time"),
                    default=None,
                    help="报告视图（八字 render）；default/full/evidence 为三档分层视图，summary/audit 为兼容旧称，time 为时间基准视图")
    ap.add_argument("--fmt", choices=("md", "html"), default=None,
                    help="报告格式（六爻 render）：md 默认；html 出单文件网页报告。八字 render 只出 md，给 html 会 rc=2 拒绝")
    ap.add_argument("--print-paths", action="store_true",
                    help="打印解析后的技能目录/产物/日志路径后照常运行")
    ap.add_argument("--inproc", action="store_true",
                    help="单进程模式：四段在本解释器内依次调用（省 2×解释器启动；"
                         "四段仍只经 JSON 信封传递，契约不破）")
    ap.add_argument("--serve", action="store_true",
                    help="本机只读预览服务（127.0.0.1）：浏览 out/ 报告与 logs/；不写盘")
    ap.add_argument("--port", type=int, default=0,
                    help="--serve 的端口（默认 0＝随机可用端口）")
    return ap.parse_args()


def main() -> int:
    _force_utf8_stdio()
    args = parse_args()
    subject = args.subject

    config, config_path = load_config()
    if config is None:
        print("× 运行区配置缺失：config/local.json 与 config/local.example.json 均不存在",
              file=sys.stderr)
        return 2

    skill, err = resolve_skill(subject, config, config_path)
    if err is not None or skill is None:
        print(f"× {err}", file=sys.stderr)
        return 2

    out_dir = (WORKSPACE / config.get("out_dir", "out")
               / datetime.now().strftime("%Y-%m-%d")).resolve()
    logs_dir = (WORKSPACE / config.get("logs_dir", "logs")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    # 报告格式：六爻 render 支持 md/html；八字 render 只出 md，显式要 html 即拒绝，
    # 不静默回落成 md（AGENTS.md §一.1：失败不得手动替代）。
    fmt = args.fmt or "md"
    if fmt != "md" and subject != "liuyao":
        print(f"× {subject} 的报告只支持 md；--fmt {fmt} 仅六爻可用", file=sys.stderr)
        return 2

    chart_out = out_dir / f"{subject}_chart.json"
    analyze_out = out_dir / f"{subject}_analyze.json"
    report_out = out_dir / f"{subject}_report.{fmt}"
    utc_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    log_path = logs_dir / f"run-{utc_stamp}.log"

    if args.print_paths:
        print(f"skill_dir = {skill}")
        print(f"out_dir   = {out_dir}")
        print(f"logs_dir  = {logs_dir}")
        print(f"chart     = {chart_out}")
        print(f"analyze   = {analyze_out}")
        print(f"report    = {report_out}")
        print(f"log       = {log_path}")

    if args.serve:
        return serve(WORKSPACE / config.get("out_dir", "out"), logs_dir, args.port)

    # chart 段：透传本科旗标，-o 落运行区 out/。
    chart_argv = [sys.executable, "scripts/chart.py"]
    for flag in CHART_FLAGS[subject]:
        attr = flag.lstrip("-").replace("-", "_")
        val = getattr(args, attr, None)
        if isinstance(val, bool):
            if val:
                chart_argv.append(flag)
        elif val is not None:
            chart_argv += [flag, str(val)]
    chart_argv += ["-o", str(chart_out)]

    analyze_argv = [sys.executable, "scripts/analyze.py", str(chart_out),
                    "-o", str(analyze_out)]
    if args.profile is not None:
        analyze_argv += ["--profile", args.profile]

    render_argv = [sys.executable, "scripts/render.py", str(analyze_out)]
    if subject == RENDER_VIEW_FLAG and args.view is not None:
        render_argv += ["--view", args.view]
    if subject == "liuyao" and args.fmt is not None:
        render_argv += ["--fmt", args.fmt]
    render_argv += ["-o", str(report_out)]

    log_lines: list[str] = [
        f"workspace = {WORKSPACE}",
        f"skill_dir = {skill}",
        f"out_dir = {out_dir}",
        f"chart = {chart_out}",
        f"analyze = {analyze_out}",
        f"report = {report_out}",
    ]
    steps = [("chart", chart_argv), ("analyze", analyze_argv), ("render", render_argv)]
    ok = True
    fail_rc = 1
    if args.inproc:
        for label, argv in steps:
            log_lines.append(f"\n[{label}] inproc argv={' '.join(argv)}")
            rc, out, err = run_inproc(argv, skill)
            log_lines.append(f"[{label}] rc={rc}")
            if out.strip():
                log_lines.append("[stdout] " + out.strip()[-500:])
            if err.strip():
                log_lines.append("[stderr] " + err.strip()[-500:])
            if rc != 0:
                ok = False
                fail_rc = rc
                print(f"× [{label}] 失败 rc={rc}", file=sys.stderr)
                print((err or out).strip()[-500:], file=sys.stderr)
                break
    else:
        for label, argv in steps:
            log_lines.append(f"\n[{label}] rc-pending argv={' '.join(argv)}")
            r = run_step(argv, skill)
            log_lines.append(f"[{label}] rc={r.returncode}")
            if r.stdout.strip():
                log_lines.append("[stdout] " + r.stdout.strip()[-500:])
            if r.stderr.strip():
                log_lines.append("[stderr] " + r.stderr.strip()[-500:])
            if r.returncode != 0:
                ok = False
                fail_rc = r.returncode
                print(f"× [{label}] 失败 rc={r.returncode}", file=sys.stderr)
                print((r.stderr or r.stdout).strip()[-500:], file=sys.stderr)
                break

    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    if ok:
        print(f"√ {subject} 完成：{report_out}")
        return 0
    # 透传失败步的退出码（入参拒绝 rc=2 不被压成 1）；包装层自身缺配置/缺包仍为 2。
    return fail_rc


if __name__ == "__main__":
    raise SystemExit(main())
