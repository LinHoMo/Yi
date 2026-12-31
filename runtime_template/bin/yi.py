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
宿主可用 ``--save-run`` 独立保存每盘并返回 JSON，``--from-run 记录编号`` 只导出原盘。
默认单进程执行，可显式用 ``--subprocess`` 逐段隔离。任一步失败都直接退出，避免再次起卦。
报告格式：``--fmt md|html``（两科；缺省 md）。
使用旧版难以重放的新字段时，保存记录同时留存两种格式，回滚后仍可按原编号读取。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager, nullcontext
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

_RUNTIME_WORKSPACE = os.environ.get("YI_RUNTIME_WORKSPACE")
WORKSPACE = (Path(_RUNTIME_WORKSPACE).resolve() if _RUNTIME_WORKSPACE
             else Path(__file__).resolve().parents[1])
_RUNTIME_GENERATION = os.environ.get("YI_RUNTIME_GENERATION")
# dist/VERSION 在 L1 仓根（运行区是其子目录）；只读，不写回 L1。
ROOT_DIST_VERSION = WORKSPACE.parent / "dist" / "VERSION"
CONFIG_DIR = WORKSPACE / "config"
LOCAL_CONFIG = CONFIG_DIR / "local.json"
EXAMPLE_CONFIG = CONFIG_DIR / "local.example.json"

# 各科 chart 段透传旗标；analyze 段透传口径、同盘对照与流年。
CHART_FLAGS: dict[str, tuple[str, ...]] = {
    "bazi": ("--datetime", "--date", "--hour-branch", "--gender",
             "--question", "--period", "--longitude", "--calendar", "--lunar",
             "--leap", "--utc-offset", "--true-sun", "--tz", "--boundary"),
    "liuyao": ("--mode", "--yao", "--question", "--datetime",
               "--numbers", "--seed", "--longitude", "--hour", "--boundary",
               "--tz", "--utc-offset"),
}
# 只属于某一科的旗标：给另一科时显式拒绝（rc=2），不静默忽略。
# 为什么：`liuyao --gender 男` 此前 rc=0、旗标被丢掉——用户以为传进去了，
# 实际没生效，属 AGENTS §一.1「失败不得静默」的反例。
SUBJECT_ONLY_FLAGS: dict[str, dict[str, str]] = {
    "bazi": {
        "--gender": "性别定大运顺逆", "--date": "只给日期（时辰未知）",
        "--hour-branch": "十二支时辰", "--calendar": "历法（solar/lunar）",
        "--lunar": "农历日期", "--leap": "闰月标记", "--period": "时段候选",
        "--true-sun": "真太阳时校正", "--year": "指定流年", "--view": "报告视图",
    },
    "liuyao": {
        "--mode": "起卦方式", "--yao": "六爻爻值", "--numbers": "数字起卦",
        "--seed": "随机种子", "--hour": "时辰覆盖",
    },
}
ANALYZE_FLAGS = ("--profile", "--compare-profile", "--year")
RENDER_VIEW_FLAG = "bazi"  # 仅八字 render 接受 --view


def _force_utf8_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def load_config() -> tuple[dict | None, Path | None]:
    paths = [LOCAL_CONFIG]
    if os.environ.get("YI_DSH_WORKSPACE"):
        bundled = Path(__file__).resolve().parents[1] / "config"
        paths.extend([bundled / "local.json", bundled / "local.example.json"])
    paths.append(EXAMPLE_CONFIG)
    for path in paths:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8")), path
    return None, None


def resolve_skill(subject: str, config: dict, config_path: Path) -> tuple[Path | None, str | None]:
    skills_dir_rel = config.get("skills_dir", "../skills")
    # 受管安装只在使用默认 skills_dir 时接管；显式自定义目录始终归用户。
    if _RUNTIME_GENERATION and skills_dir_rel == "../skills":
        skills_dir = (Path(_RUNTIME_GENERATION) / "skills").resolve()
    else:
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
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        cmd, cwd=str(cwd), capture_output=True, text=True,
        encoding="utf-8", errors="replace", env=env,
    )


def _flags_given(argv: list[str]) -> set[str]:
    """从命令行原始 argv 里抽出用户**真正写过**的旗标（`--x` 或 `--x=v`）。

    为什么不看 argparse 的解析结果：带默认值的旗标（`--calendar` 默认 `solar`、
    `--mode` 默认 None）在未给时也有值，按「值非 None」判会把每个调用都误判成交了旗标。
    看原始 argv 最直接：没写就是没给。
    """
    out: set[str] = set()
    for tok in argv:
        if not tok.startswith("--"):
            continue
        name = tok.split("=", 1)[0]
        out.add(name)
    return out


def show_version(subject: str) -> int:
    """打印版本：dist/VERSION（发布面）+ 已装技能包 revision + 本科规则集版本。

    三个口径分别回答「发布面是哪次构建」「装的是哪个包」「规则册内容哈希是多少」——
    只印其中一个会让人以为三者同源。
    """
    print(f"yi {subject}")
    dist_version = ROOT_DIST_VERSION
    if dist_version.is_file():
        print(f"  dist/VERSION      : {dist_version.read_text(encoding='utf-8').strip()}")
    else:
        print(f"  dist/VERSION      : （缺失：先跑 python bin/yi-init.py）")

    config, config_path = load_config()
    if config is None or config_path is None:
        print("  技能包            : （配置缺失，无法定位）")
        return 0
    skill, err = resolve_skill(subject, config, config_path)
    if err is not None or skill is None:
        print(f"  技能包            : （{err}）")
        return 0
    meta = skill / ".yi-package.json"
    try:
        data = json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        print("  技能包            : （元数据读不到）")
        return 0
    print(f"  技能包 revision   : {data.get('revision', '—')}")
    print(f"  技能包路径        : {skill}")

    # 规则集版本：跑一次本科 lineage（只读，不产盘面）
    try:
        proc = run_step([sys.executable, "-c",
                         "import sys; sys.path[:0]=['scripts','core'];"
                         "import lineage; print(lineage.rule_set_version())"], skill)
        if proc.returncode == 0 and proc.stdout.strip():
            print(f"  规则集版本        : {proc.stdout.strip()}")
    except OSError:
        pass
    return 0


@contextmanager
def _skill_imports(skill: Path):
    """同一次调用复用本科模块。退出时还原调用方，防止连续调用串科或沿用旧代。"""
    # 脚本及其子目录使用裸导入，两科有同名模块，内核也各带私有副本。
    roots = {"yishu_core", "tzdata"}
    for folder in ("scripts", "engine", "rules"):
        for source in (skill / folder).rglob("*.py"):
            roots.add(source.parent.name if source.name == "__init__.py" else source.stem)

    def detach():
        return {name: sys.modules.pop(name) for name in tuple(sys.modules)
                if name.partition(".")[0] in roots}

    previous = detach()
    old_bytecode = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        yield
    finally:
        detach()
        sys.modules.update(previous)
        sys.dont_write_bytecode = old_bytecode


def run_inproc(argv: list[str], skill: Path) -> tuple[int, str, str]:
    """在本进程内跑一段脚本（--inproc）。

    用 runpy 以 ``__main__`` 身份执行目标脚本，捕获 stdout/stderr 与退出码；
    脚本之间仍只经 JSON 文件传递盘面和推演结果。
    """
    import contextlib
    import io
    import runpy

    script = argv[1]
    old_argv = sys.argv
    old_path = sys.path[:]
    old_cwd = Path.cwd()
    out, err = io.StringIO(), io.StringIO()
    rc = 0
    try:
        sys.argv = [script] + argv[2:]
        sys.path[:0] = [str((skill / script).parent), str(skill / "core"), str(skill)]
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
        sys.path[:] = old_path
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
    ap = argparse.ArgumentParser(description="Yi 运行区入口（L3）", allow_abbrev=False)
    ap.add_argument("subject", choices=("bazi", "liuyao"), help="学科")
    ap.add_argument("--version", action="store_true",
                    help="打印引擎版本（读 dist/VERSION 与已装技能包 revision）后退出")
    # 八字 chart 旗标
    ap.add_argument("--datetime", help='出生/起卦公历 "YYYY-MM-DD HH:MM"')
    ap.add_argument("--date", help="出生日期公历 YYYY-MM-DD（时辰未知时只给日期）")
    ap.add_argument("--hour-branch", help="时辰（十二支之一）：子／丑／…／亥")
    ap.add_argument("--gender", choices=("男", "女"), help="性别（八字）")
    ap.add_argument("--question", default=None, help="求测问题（一卦一事）")
    ap.add_argument("--period", default=None, help="八字时段候选")
    ap.add_argument("--year", type=int, help="八字所问流年（从当年立春起）")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--save-run", action="store_true", help="独立保存本次结果，返回编号、报告路径和要点")
    group.add_argument("--from-run", help="凭原记录编号导出报告，不重新排盘")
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
    ap.add_argument("--compare-profile", help="使用同一原盘对照另一套已实现口径")
    ap.add_argument("--view", choices=("summary", "evidence", "audit", "default", "full", "time"),
                    default=None,
                    help="报告视图（八字 render）；default/full/evidence 为三档分层视图，summary/audit 为兼容旧称，time 为时间基准视图")
    ap.add_argument("--fmt", choices=("md", "html"), default=None,
                    help="两科均可选 md 默认报告或 html 单文件网页")
    ap.add_argument("--print-paths", action="store_true",
                    help="打印解析后的技能目录/产物/日志路径后照常运行")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--inproc", action="store_const", const=True,
                      help="默认使用单进程，脚本之间仍通过 JSON 文件传递结果")
    mode.add_argument("--subprocess", dest="inproc", action="store_const", const=False,
                      help="让排盘、推演和报告脚本各自使用独立进程，失败时不重试")
    ap.add_argument("--serve", action="store_true",
                    help="本机只读预览服务（127.0.0.1）：浏览 out/ 报告与 logs/；不写盘")
    ap.add_argument("--port", type=int, default=0,
                    help="--serve 的端口（默认 0＝随机可用端口）")
    args = ap.parse_args()
    if args.inproc is None:
        args.inproc = True
    given = _flags_given(sys.argv[1:])
    if args.from_run is not None:
        if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}/[0-9a-f]{32}", args.from_run):
            ap.error("记录编号格式不正确，请使用原工具返回的 run_id")
        if given - {"--from-run", "--fmt", "--inproc", "--subprocess"}:
            ap.error("导出只接受原记录编号和报告格式，不能同时更改问题或排盘参数")
    if args.save_run and given & {"--print-paths", "--serve", "--version"}:
        ap.error("--save-run 与路径、预览或版本查询不兼容")
    return args


def publish_report(target: Path, report: Path) -> None:
    """同盘同格式可以并发渲染。首个完整成品发布后，其余调用核对内容即可。"""
    try:
        if report.is_file() and report.stat().st_size == 0:
            target.replace(report)
        else:
            # Windows 的 rename 在已有目标时拒绝覆盖，避免替换正被读取的报告。
            target.rename(report)
    except (FileExistsError, PermissionError):
        if not report.is_file() or report.resolve() != report or report.read_bytes() != target.read_bytes():
            raise


def needs_companion_report(analysis: dict) -> bool:
    """同盘比较、问期与新增书证须由原版渲染，避免回滚后首次导出丢失依据。"""
    if analysis.get("profile_comparison") or (analysis.get("question_calendar") or {}).get("segments"):
        return True
    conclusion = analysis.get("conclusion") or {}
    window = conclusion.get("应期窗口") or {}
    if any(window.get(key) for key in ("所问时段", "所问单位", "期限限制", "日支复现")):
        return True
    if any("natal_relations" in year for year in conclusion.get("liunian") or []):
        return True
    chain = analysis.get("thinking_chain") or {}
    context = (chain.get("step2_use_god_identification") or {}).get("question_context") or {}
    changes = chain.get("step4_change_analysis") or {}
    if context.get("payer") or context.get("focus") == "偿债能力" or changes.get("rescue_dispute"):
        return True
    if any(row.get("advance_state") for row in changes.get("details") or []):
        return True
    if (analysis.get("strength") or {}).get("grade") == "印重待辨":
        return True
    newer_rules = {"liuyao.yimao.collection", "liuyao.yimao.growth", "qianli.years",
                   "ming.cong_er_use", "qianli.secondary"}
    return any(event.get("rule_id") in newer_rules for event in analysis.get("rule_trace") or [])


def main() -> int:
    _force_utf8_stdio()
    args = parse_args()
    subject = args.subject

    if args.version:
        return show_version(subject)

    # 跨科旗标：显式拒绝，不静默忽略（AGENTS §一.1）。
    # 只看**用户真给了**的旗标：带默认值的（--calendar 默认 solar、--view 默认 None）
    # 不能按「值非 None」判，否则每个 liuyao 调用都会被误判成给了 --calendar。
    # 判据改为「值非 None 且不是该旗标的默认值」，默认值从 parser 现取。
    given = _flags_given(sys.argv[1:])
    other = "liuyao" if subject == "bazi" else "bazi"
    crossed = [f for f in SUBJECT_ONLY_FLAGS[other] if f in given]
    if crossed:
        detail = "、".join(f"{f}（{SUBJECT_ONLY_FLAGS[other][f]}）" for f in crossed)
        print(f"× {subject} 不接受 {other} 专用旗标：{detail}", file=sys.stderr)
        print(f"  这些旗标对 {subject} 无效；确认是否传错科目，或用 --help 看本科可用旗标",
              file=sys.stderr)
        return 2

    config, config_path = load_config()
    if config is None:
        print("× 运行区配置缺失：config/local.json 与 config/local.example.json 均不存在",
              file=sys.stderr)
        return 2

    skill, err = resolve_skill(subject, config, config_path)
    if err is not None or skill is None:
        print(f"× {err}", file=sys.stderr)
        return 2

    root = WORKSPACE / config.get("out_dir", "out")
    logs_dir = WORKSPACE / config.get("logs_dir", "logs")
    if args.save_run:
        # Windows 冷启动时，对其他进程正在创建的目录 resolve 可能得到不同的长路径前缀。
        root.mkdir(parents=True, exist_ok=True)
        logs_dir.mkdir(parents=True, exist_ok=True)
    root = root.resolve()
    logs_dir = logs_dir.resolve()
    if args.serve:
        return serve(root, logs_dir, args.port)

    today = datetime.now().strftime("%Y-%m-%d")
    if args.save_run:
        (root / today).mkdir(exist_ok=True)
    # 常规 CLI 保留按日文件名。宿主每次请求独立保存，导出只读指定结果。
    run_id = args.from_run or (f"{today}/{uuid4().hex}" if args.save_run else None)
    if args.from_run and os.environ.get("YI_DSH_WORKSPACE") and not (root / run_id).exists():
        # 兼容旧插件按 engine/config/local.json 配置保存的原盘。仅在按编号导出时查询。
        legacy = Path(__file__).resolve().parents[1]
        old_config = legacy / "config" / "local.json"
        old = json.loads(old_config.read_text(encoding="utf-8")) if old_config.is_file() else {}
        root = (legacy / old.get("out_dir", "out")).resolve()
    out_dir = (root / (run_id or today)).resolve()
    if run_id and (out_dir != root / run_id or not out_dir.is_relative_to(root)):
        print("× 记录目录与运行区不符", file=sys.stderr)
        return 2
    if args.save_run:
        # 同卷暂存并整目录发布，避免回滚或并发导出读到半份记录。
        try:
            with tempfile.TemporaryDirectory(dir=out_dir.parent, prefix=".yi-") as staging:
                return write_reports(args, skill, logs_dir, run_id, out_dir, Path(staging) / "run")
        except (OSError, ValueError) as exc:
            print(f"× 记录保存失败：{exc}", file=sys.stderr)
            return 2
    return write_reports(args, skill, logs_dir, run_id, out_dir, out_dir)


def write_reports(args: argparse.Namespace, skill: Path, logs_dir: Path, run_id: str | None,
                  out_dir: Path, work_dir: Path) -> int:
    subject = args.subject
    fmt = args.fmt or "md"
    chart_out = work_dir / f"{subject}_chart.json"
    analyze_out = work_dir / f"{subject}_analyze.json"
    report_out = out_dir / f"{subject}_report.{fmt}"
    if args.from_run:
        try:
            if any(p.resolve() != p for p in (analyze_out, report_out)):
                raise ValueError("文件路径异常")
            saved = json.loads(analyze_out.read_text(encoding="utf-8"))
            if not isinstance(saved, dict) or not saved.get("chart_summary") or not saved.get("conclusion"):
                raise ValueError("缺少分析结果")
        except (OSError, ValueError):
            print("× 找不到该科的完整分析，请核对原记录编号。", file=sys.stderr)
            return 2
        if report_out.is_file() and report_out.stat().st_size:
            print(json.dumps({"run_id": run_id, "report_path": str(report_out)}, ensure_ascii=False))
            return 0
    else:
        work_dir.mkdir(parents=True, exist_ok=not args.save_run)
    logs_dir.mkdir(parents=True, exist_ok=True)
    utc_stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    log_path = logs_dir / f"run-{utc_stamp}-{uuid4().hex[:8]}.log"

    if args.print_paths:
        print(f"skill_dir = {skill}")
        print(f"out_dir   = {out_dir}")
        print(f"logs_dir  = {logs_dir}")
        print(f"chart     = {chart_out}")
        print(f"analyze   = {analyze_out}")
        print(f"report    = {report_out}")
        print(f"log       = {log_path}")

    steps = []
    if not args.from_run:
        chart_argv = [sys.executable, "scripts/chart.py"]
        for flag in CHART_FLAGS[subject]:
            val = getattr(args, flag[2:].replace("-", "_"))
            if isinstance(val, bool):
                if val:
                    chart_argv.append(flag)
            elif val is not None:
                chart_argv.append(f"{flag}={val}")
        chart_argv += ["-o", str(chart_out)]
        analyze_argv = [sys.executable, "scripts/analyze.py", str(chart_out), "-o", str(analyze_out)]
        for flag in ANALYZE_FLAGS:
            val = getattr(args, flag[2:].replace("-", "_"))
            if val is not None:
                analyze_argv.append(f"{flag}={val}")
        if args.profile is None and args.compare_profile is None:
            analyze_argv.append("--auto-review")
        steps.extend([("chart", chart_argv, chart_out), ("analyze", analyze_argv, analyze_out)])

    render_argv = [sys.executable, "scripts/render.py", str(analyze_out)]
    if subject == RENDER_VIEW_FLAG and args.view is not None:
        render_argv += ["--view", args.view]
    target = work_dir / report_out.name
    if args.from_run:
        target = out_dir / f".{subject}_{uuid4().hex}.{fmt}"
    primary = render_argv.copy()
    if args.fmt is not None:
        primary += ["--fmt", fmt]
    if args.save_run:
        primary.append("--print-brief")
    primary += ["-o", str(target)]
    steps.append(("render", primary, target))
    if args.save_run:
        other_fmt = "html" if fmt == "md" else "md"
        companion = target.with_suffix("." + other_fmt)
        steps.append(("companion", render_argv + ["--fmt", other_fmt, "-o", str(companion)], companion))

    log_lines = [f"workspace = {WORKSPACE}", f"skill_dir = {skill}", f"out_dir = {out_dir}",
                 f"chart = {out_dir / chart_out.name}", f"analyze = {out_dir / analyze_out.name}", f"report = {report_out}"]
    brief = ""
    # 原编号命中已有报告时无需枚举源码，也不应改动调用方的模块缓存。
    with _skill_imports(skill) if args.inproc else nullcontext():
        for label, argv, artifact in steps:
            if label == "companion":
                analysis = json.loads(analyze_out.read_text(encoding="utf-8"))
                if not needs_companion_report(analysis):
                    continue
            if args.inproc:
                rc, out, err = run_inproc(argv, skill)
            else:
                r = run_step(argv, skill)
                rc, out, err = r.returncode, r.stdout, r.stderr
            if not rc and (not artifact.is_file() or not artifact.stat().st_size):
                rc, err = 2, f"缺少 {label} 产物"
            if not rc and label == "render" and args.save_run:
                brief = out.strip()
                if not brief:
                    rc, err = 2, "未读取到解读要点"
            # 宿主日志不另存用户问句、出生时间或解读内容。
            log_lines.append(f"[{label}] rc={rc}")
            if not run_id:
                log_lines.append("argv=" + " ".join(argv))
                if out.strip():
                    log_lines.append("[stdout] " + out.strip()[-500:])
                if err.strip():
                    log_lines.append("[stderr] " + err.strip()[-500:])
            if rc:
                message = (err or out).strip()[-500:]
                if label == "chart" and not message and chart_out.is_file():
                    try:
                        error = json.loads(chart_out.read_text(encoding="utf-8")).get("error") or {}
                        message = error.get("message") or ""
                    except (OSError, ValueError):
                        pass
                print(message or f"× [{label}] 失败 rc={rc}", file=sys.stderr)
                break

    if args.from_run:
        try:
            if rc == 0:
                publish_report(target, report_out)
        except OSError as exc:
            rc = 2
            log_lines.append(f"[publish] rc={rc} errno={exc.errno}")
            print("× 报告保存失败，请核对文件权限或已有报告内容。", file=sys.stderr)
        finally:
            target.unlink(missing_ok=True)
    log_path.write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    if rc:
        return rc
    if args.save_run:
        work_dir.rename(out_dir)
    if run_id:
        response = {"run_id": run_id, "report_path": str(report_out)}
        if args.save_run:
            response["brief"] = brief
        print(json.dumps(response, ensure_ascii=False))
    else:
        print(f"√ {subject} 完成：{report_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
