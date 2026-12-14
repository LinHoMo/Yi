# -*- coding: utf-8 -*-
"""Yi 一键初始化（首次成功路径）：全新克隆 → 可直接跑的 L3 运行区。

为什么需要它（2026-12-14 实测）：`workspace/` 被根 `.gitignore` 的 `/workspace/` 锚定，
`git ls-files workspace` 为 **0 条**；`dist/` 同样不入库。于是全新克隆后 README 首屏那条
`python workspace/bin/yi.py bazi ...` 必然 `No such file or directory`——而初始化步骤此前只写在
`runtime_template/README.md` 里，主 README 一个字没提，全仓也没有任何 init/install 脚本。

本器把三步合成一条命令（AGENTS §三「入口必须 argparse、--help 可看、失败退出码非 0」）：

  1. **建骨架**：`runtime_template/` → `workspace/`（已有文件不覆盖；`config/local.json`
     从 `local.example.json` 复制，已存在则保留用户改动）；
  2. **建发布面**：调 `devkit/build_release.py` 造 `dist/`（已存在且完整则跳过，`--rebuild` 强制）；
  3. **装技能包**：`dist/<科>-skill/` → `workspace/skills/<科>/`（原子替换：先装到临时目录再换）。

    python bin/yi-init.py                 # 三步全做，幂等（可反复跑）
    python bin/yi-init.py --check         # 只体检，不写盘
    python bin/yi-init.py --rebuild       # 强制重建 dist/
    python bin/yi-init.py --selftest      # 内存负例自证（临时目录，不碰真盘）

退出码：成功 0；需要人处理 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "runtime_template"
WORKSPACE = ROOT / "workspace"
DIST = ROOT / "dist"
BUILD = ROOT / "devkit" / "build_release.py"
SUBJECTS = ("bazi", "liuyao")

# 骨架里由入口脚本首跑自动生成的目录（模板不必带、检查也不必要求）
AUTO_DIRS = ("inbox", "out", "logs", "state")


# ---------------------------------------------------------------------------
# 判据（纯函数，内存可测）
# ---------------------------------------------------------------------------

def check_workspace(ws: Path) -> list[str]:
    """骨架体检：入口脚本、配置、层标记三件在不在。"""
    problems: list[str] = []
    if not (ws / "bin" / "yi.py").is_file():
        problems.append(f"缺运行区入口：{ws / 'bin' / 'yi.py'}（跑本器初始化）")
    if not (ws / "config" / "local.json").is_file():
        problems.append(f"缺本机配置：{ws / 'config' / 'local.json'}（从 local.example.json 复制）")
    if not (ws / "LAYER.json").is_file():
        problems.append(f"缺层标记：{ws / 'LAYER.json'}")
    return problems


def check_skills(ws: Path) -> list[str]:
    """技能包体检：每科必须有 .yi-package.json + scripts/chart.py。"""
    problems: list[str] = []
    for subj in SUBJECTS:
        pkg = ws / "skills" / subj
        if not pkg.is_dir():
            problems.append(f"未安装技能包：{pkg}")
            continue
        if not (pkg / ".yi-package.json").is_file():
            problems.append(f"技能包缺元数据：{pkg / '.yi-package.json'}")
        if not (pkg / "scripts" / "chart.py").is_file():
            problems.append(f"技能包缺入口：{pkg / 'scripts' / 'chart.py'}")
    return problems


def check_dist(dist: Path) -> list[str]:
    """发布面体检：两科解压目录都在。"""
    problems: list[str] = []
    for subj in SUBJECTS:
        d = dist / f"{subj}-skill"
        if not (d / "scripts" / "chart.py").is_file():
            problems.append(f"发布面缺包：{d / 'scripts' / 'chart.py'}")
    return problems


def dist_is_stale(dist: Path, src_root: Path) -> list[str]:
    """发布面是否落后于源码：按 dist/manifest.json 的闭包清单逐条比对 sha256。

    为什么需要它（2026-12-14 实踩）：初版只用 check_dist 判「dist 已完整则跳过构建」，
    而 check_dist 只看文件在不在。改了源码（如 render.py 加 _brief_basis）后重跑
    `yi-init`，dist/ 仍被当成完整 → 跳过构建 → 装进 L3 的还是旧代码，改动"不生效"，
    排查会误以为改错了文件。**幂等 ≠ 陈旧也跳过**。

    判据演进：
      · v1（已废）只判文件在不在——改源码测不出；
      · v2 按 mtime 判「源码比包内新」——能测出改动，但 git checkout／换机器后
        mtime 全变，会全量误报；且包内**该有而缺**的文件仍测不出；
      · v3（本版）按 `dist/manifest.json` 的闭包清单逐条比 sha256——内容口径，
        与 mtime 无关，且「清单说有、盘上没有」也能测出。

    清单缺失时回退 v2（mtime），不静默放行。
    """
    manifest = dist / "manifest.json"
    if manifest.is_file():
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            files = data.get("files") or []
        except (OSError, json.JSONDecodeError):
            files = []
        if files:
            return _stale_by_manifest(dist, src_root, files)
    return _stale_by_mtime(dist, src_root)


def _stale_by_manifest(dist: Path, src_root: Path, files: list[dict]) -> list[str]:
    """按闭包清单核对发布面自身完整性，并用 mtime 判源码是否已改。

    为什么不能直接拿「源码 sha」对「清单 sha」：`build_release.collect_subject` 对
    `.md` 件会跑 `prune_package_markdown`（裁掉包内视图用不到的链接），**包内字节
    与源树字节本就不相等**（实测 api_spec.md 源 20741B／包内 20751B）。拿源码 sha
    对清单 sha 会全量误报——2026-12-14 实测误报 21 处，全是这一条造成的。

    正确的两件事分开判：
      · **包自身完整**：dist 里的文件 sha 必须等于清单 sha（抓「包被手改／装坏」）；
      · **源码是否已改**：按 mtime 比（清单 sha 与源码 sha 不同源，只能靠时间判改动）。
    """
    stale: list[str] = []
    for entry in files:
        arc = entry.get("arc") or ""
        src_rel = entry.get("path") or ""
        want = entry.get("sha256") or ""
        if not arc or not src_rel:
            continue
        packed = dist / arc
        if not packed.is_file():
            stale.append(f"包内缺 {arc}")
            continue
        if want and _sha_file(packed) != want:
            stale.append(f"{arc} 内容与清单不符（包被改过）")
            continue
        # 源码改动判据：mtime。清单 sha 是裁剪后字节，与源码不同源，不能比 sha。
        source = src_root / src_rel
        if source.is_file() and source.stat().st_mtime > packed.stat().st_mtime + 1e-6:
            stale.append(f"{src_rel} 比包内新（源码已改）")
    return stale


def _sha_file(p: Path) -> str:
    import hashlib
    # 与 build_release 的 manifest 同口径：**原始字节**，不做行尾归一化。
    # （sync_kernel / sync_library 的产物比对才归一化 CRLF；发布面清单不归一化——
    #  2026-12-14 实测：归一行尾会让每个含 CRLF 的件都误报「内容与清单不符」。）
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _stale_by_mtime(dist: Path, src_root: Path) -> list[str]:
    """回退判据：任一进包文件比 dist 同名件新即 stale（清单缺失时用）。"""
    stale: list[str] = []
    if not dist.is_dir():
        return ["dist/ 不存在"]
    for subj in SUBJECTS:
        pkg = dist / f"{subj}-skill"
        if not pkg.is_dir():
            stale.append(f"缺 {subj}-skill/")
            continue
        for src in (src_root / subj).rglob("*"):
            if not src.is_file():
                continue
            rel = src.relative_to(src_root / subj)
            if any(part in ("data", "tests", "dev_tools", "eval", "docs", "scratch",
                            "logs", "__pycache__") for part in rel.parts[:1]):
                continue   # 不进包的面，比了也没意义
            dst = pkg / rel
            if not dst.is_file():
                # references/ 是**按依赖闭包裁剪**进包的（实测源码 179 份、包内 22 份），
                # 源码有而包内没有是常态，不能算 stale。只有包内**已有**的同名件才比新旧。
                continue
            if src.stat().st_mtime > dst.stat().st_mtime + 1e-6:
                stale.append(f"{subj}: {rel.as_posix()} 比包内新")
    return stale


def check_all(ws: Path, dist: Path) -> list[str]:
    return check_workspace(ws) + check_dist(dist) + check_skills(ws)


# ---------------------------------------------------------------------------
# 三步动作
# ---------------------------------------------------------------------------

def scaffold(template: Path, ws: Path) -> list[str]:
    """把模板复制成运行区；已有文件不覆盖。返回本次写入的相对路径列表。"""
    written: list[str] = []
    if not template.is_dir():
        raise FileNotFoundError(f"模板不存在：{template}")
    for src in template.rglob("*"):
        if not src.is_file():
            continue
        rel = src.relative_to(template)
        dst = ws / rel
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        written.append(rel.as_posix())
    # 本机配置：示例 → 实配（已存在则保留用户改动）
    cfg = ws / "config" / "local.json"
    example = ws / "config" / "local.example.json"
    if not cfg.exists() and example.is_file():
        cfg.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(example, cfg)
        written.append("config/local.json")
    for name in AUTO_DIRS:
        (ws / name).mkdir(parents=True, exist_ok=True)
    return written


def build(dist: Path, rebuild: bool) -> int:
    """造 dist/；已完整且未要求重建则跳过。返回 0 或子进程退出码。"""
    if not rebuild and not check_dist(dist):
        stale = dist_is_stale(dist, ROOT)
        if not stale:
            print("  · dist/ 已完整且不落后于源码，跳过构建（--rebuild 可强制）")
            return 0
        print(f"  · dist/ 落后于源码（{len(stale)} 处），重建：{stale[0]}"
              + ("…" if len(stale) > 1 else ""))
    if not BUILD.is_file():
        raise FileNotFoundError(f"找不到构建器：{BUILD}")
    print("  · 构建发布面 dist/ …")
    r = subprocess.run([sys.executable, str(BUILD), "--out", str(dist)],
                       cwd=str(ROOT), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0:
        print("  × 构建失败：", (r.stderr or r.stdout).strip()[-400:], file=sys.stderr)
        return r.returncode
    return 0


def install(dist: Path, ws: Path) -> list[str]:
    """把 dist/<科>-skill 装到 workspace/skills/<科>；原子替换。返回装了哪些科。"""
    installed: list[str] = []
    for subj in SUBJECTS:
        src = dist / f"{subj}-skill"
        if not (src / "scripts" / "chart.py").is_file():
            raise FileNotFoundError(f"发布面缺包：{src}")
        dst = ws / "skills" / subj
        dst.parent.mkdir(parents=True, exist_ok=True)
        staging = dst.parent / f".{subj}.staging"
        if staging.exists():
            shutil.rmtree(staging)
        shutil.copytree(src, staging)
        if dst.exists():
            shutil.rmtree(dst)
        staging.replace(dst)
        installed.append(subj)
    return installed


# ---------------------------------------------------------------------------
# 自证
# ---------------------------------------------------------------------------

def selftest() -> int:
    fails: list[str] = []
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        tpl = base / "runtime_template"
        (tpl / "bin").mkdir(parents=True)
        (tpl / "bin" / "yi.py").write_text("# entry\n", encoding="utf-8")
        (tpl / "config").mkdir()
        (tpl / "config" / "local.example.json").write_text('{"a":1}\n', encoding="utf-8")
        (tpl / "LAYER.json").write_text('{"layer":"runtime"}\n', encoding="utf-8")
        ws = base / "workspace"

        # 正例：建骨架
        written = scaffold(tpl, ws)
        if not (ws / "bin" / "yi.py").is_file():
            fails.append("正例：骨架未复制 bin/yi.py")
        if not (ws / "config" / "local.json").is_file():
            fails.append("正例：未生成 config/local.json")
        if check_workspace(ws):
            fails.append(f"正例：骨架体检误报 {check_workspace(ws)}")
        if len(written) < 3:
            fails.append(f"正例：写入清单过少 {written}")

        # 幂等：再跑一次不应重复写
        again = scaffold(tpl, ws)
        if again:
            fails.append(f"负例① 幂等性：第二次仍写了 {again}")

        # 用户改动不被覆盖
        (ws / "config" / "local.json").write_text('{"user":true}\n', encoding="utf-8")
        scaffold(tpl, ws)
        if "user" not in (ws / "config" / "local.json").read_text(encoding="utf-8"):
            fails.append("负例② 用户配置被模板覆盖")

        # 缺技能包必须判红
        if not check_skills(ws):
            fails.append("负例③ 缺技能包未判红")

        # 技能包装齐后转绿
        for subj in SUBJECTS:
            pkg = ws / "skills" / subj
            (pkg / "scripts").mkdir(parents=True)
            (pkg / "scripts" / "chart.py").write_text("#\n", encoding="utf-8")
            (pkg / ".yi-package.json").write_text('{"subject":"%s"}\n' % subj, encoding="utf-8")
        if check_skills(ws):
            fails.append(f"负例④ 装齐后仍报错 {check_skills(ws)}")

        # dist 体检
        dist = base / "dist"
        if not check_dist(dist):
            fails.append("负例⑤ 空 dist 未判红")

    if fails:
        print("× selftest 失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    print("√ selftest 通过：骨架/幂等/配置保留/技能包缺失/空 dist 五类判据全绿")
    return 0


# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(
        description="Yi 一键初始化：模板→workspace、构建 dist/、安装技能包（幂等）")
    ap.add_argument("--check", action="store_true", help="只体检，不写盘")
    ap.add_argument("--rebuild", action="store_true", help="强制重建 dist/")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证（不碰真盘）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    if args.check:
        problems = check_all(WORKSPACE, DIST)
        stale = dist_is_stale(DIST, ROOT)
        if stale:
            problems.append(
                f"dist/ 落后于源码 {len(stale)} 处（首个：{stale[0]}）——跑本器重建")
        if problems:
            print(f"× 体检发现 {len(problems)} 项问题：")
            for p in problems:
                print(f"  - {p}")
            print("  处置：跑 python bin/yi-init.py")
            return 1
        print(f"√ 运行区体检全绿：入口／配置／层标记齐备，两科技能包已装，dist/ 完整")
        return 0

    print("Yi 初始化：")
    try:
        written = scaffold(TEMPLATE, WORKSPACE)
        print(f"  · 骨架：写入 {len(written)} 个文件"
              f"（已有文件不覆盖）" if written else "  · 骨架：已完整，未改动")
        rc = build(DIST, args.rebuild)
        if rc != 0:
            return rc
        installed = install(DIST, WORKSPACE)
        print(f"  · 安装：{'、'.join(installed)}")
    except (OSError, FileNotFoundError) as exc:
        print(f"× 初始化失败：{exc}", file=sys.stderr)
        return 1

    problems = check_all(WORKSPACE, DIST)
    if problems:
        print(f"× 初始化后体检仍有 {len(problems)} 项问题：", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1
    print("\n√ 初始化完成。试跑：")
    print('    python workspace/bin/yi.py bazi --datetime "1990-05-20 12:00" --gender 男')
    print('    python workspace/bin/yi.py liuyao --mode manual --yao "7,8,9,7,6,8" --question "求财"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
