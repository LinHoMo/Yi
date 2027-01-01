# -*- coding: utf-8 -*-
r"""根 docs 活引用门（第八百零七批）。

背景：两科文档门（`check_doc_refs.py`）只扫两科 `docs/` 与 `references/`，仓根
`docs/*.md` 与根 `README.md`／`NOTICE.md`／`LICENSE` 不在扫描面——架构、审计、
对标、许可文档里的死指针此前无门可抓。本器补这一层（与两科门同口径：宁可少判，
也不造逼人删注释的假红）。

扫描面：
  · `docs/*.md`（`--fast` 仅此项）；
  · 根 `README.md`、`NOTICE.md`、`LICENSE`（`--full`；LICENSE 为许可证文本，
    一般不含引用）。

抽取对象：
  (a) 反引号内的相对路径与命令脚本路径；
  (b) markdown 链接 `[text](target)` 的相对目标。

判据与豁免：
  1. 被引用的本地路径必须在盘上存在（文件或目录）；命令里的 `.py` 脚本静态解析到
     存在即可，不实跑 `--help`（任务口径：不必逐条实跑）。
  2. `__` 双下划线前缀路径是约定假路径（门内负例靶子），豁免。
  3. `http(s)://`、`git+http`、`mailto:` 外链不判可达性，只判 scheme 格式。
  4. 占位符 `<...>`、通配 `*`、花括号展开 `{a,b}`、省略号 `…` 不是可解析路径，豁免。
  5. gitignore 运行时／生成物目录（`scratch/`、`outputs/`、`logs/`、`dist/`、
     `workspace/`、`data/cache/`、`data/cases/`、`data/feedback/`、`data/collation/`、
     `.pytest_cache/`）引用不判存在性。
  6. 对标报告事实卡（`## 2.` 整段）描述外部候选仓，其中路径字样不是对本仓的声明，按外部
     描述豁免；科内相对路径（`data/...`、`eval/...`、`tests/...`、`references/...`、
     `dev_tools/...`、`engine/...`、`core/...`）无根前缀，根层不解析，保守放过。
  7. 裸文件名（无目录前缀）不归根层硬判：证据索引、产物名、学科内同名件不构成根层声明；
     根层只硬判带目录前缀的路径、markdown 相对链接与命令脚本（与两科门同口径：宁可少判）。
  8. 仓根文档内禁止本机家目录绝对路径（`C:\Users\<名>\`、`/Users/<名>/`）与登记用户名
     片段（`31103`）；反引号内按 `__` 双下划线前缀约定的假路径豁免（AGENTS.md §四.8）。
  9. markdown 相对链接按**文档自身目录**解析（`docs/INDEX.md` 的 `../README.md` 指仓根），
     且解析结果必须仍在仓库内；逃出仓库（`../../…`）与真不存在分报。旧实现用
     `lstrip("./")` 把任意层 `../` 一并剥掉，`docs/` 里写 `../../devkit/x.py` 会被改写成
     仓根 `devkit/x.py` 而误判可达（第八百九十批修正；实踩见同批 CHANGELOG）。

用法：

    python devkit/check_root_docs_refs.py            # 全量（默认 --full）
    python devkit/check_root_docs_refs.py --fast     # 只扫 docs/*.md
    python devkit/check_root_docs_refs.py --selftest # 内存负例自证（不写盘、不留夹具）
    python devkit/check_root_docs_refs.py --help

退出码：全绿 0；任一判据失败 1；参数/用法错误 2。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = ROOT / "docs"
ROOT_FILES = ("README.md", "NOTICE.md", "LICENSE")

SUFFIXES = (".md", ".py", ".json", ".txt", ".yml", ".yaml", ".toml",
            ".sh", ".css", ".html", ".jsonc")
RUNTIME_PREFIX = ("scratch/", "outputs/", "logs/", "dist/", "workspace/",
                  ".pytest_cache/", "data/cache/", "data/cases/",
                  "data/feedback/", "data/collation/")
PLACEHOLDER_MARK = ("<", ">", "…", "*", "{", "}")
# 科内相对前缀：无根前缀，根层不解析（保守放过，归两科文档门射程）
SUBJECT_REL_PREFIX = ("data/", "eval/", "tests/", "references/", "dev_tools/",
                      "engine/", "core/", "scripts/", "rules/")

BACKTICK = re.compile(r"`([^`]+)`")
LINK = re.compile(r"\]\(([^)\s]+)")
PY_CMD = re.compile(r"python(?:\s+-m\s+[\w.]+)?\s+([A-Za-z0-9_\-./\\<>=]+\.py)")
CD = re.compile(r"^\s*cd\s+([A-Za-z0-9_\-./]+)\s*$")
# 二级章节号：对标报告 §2「事实卡」整段描述外部候选仓，其中路径字样不是本仓声明
SECTION = re.compile(r"^##\s+(\d+)")
URL_FORMAT = re.compile(r"^https?://[^/\s]+")
LINE_NO = re.compile(r":\d+(?:[-–]\d+)?$")
# 本机家目录绝对路径（Windows / POSIX）与登记用户名片段（判据 8：禁现，__ 假路径豁免）
HOME_WIN = re.compile(r"[A-Za-z]:[\\/]Users[\\/]")
HOME_POSIX = re.compile(r"/Users/")
LOCAL_USER_FRAGMENT = "31103"


def _top_dirs() -> set[str]:
    return {p.name for p in ROOT.iterdir()
            if p.is_dir() and not p.name.startswith(".")}


TOP_DIRS = _top_dirs()


def _clean(token: str) -> str:
    return token.strip().strip("'\"").rstrip(".,;:，。；：")


def _exempt(rel: str) -> str | None:
    """返回豁免理由；不豁免返回 None。"""
    if rel.startswith(("http://", "https://", "git+http", "mailto:")):
        return "外链"
    if rel.startswith(("~", "@", "%")) or rel.startswith("/"):
        return "绝对路径/家目录/作用域"
    if re.match(r"^[A-Za-z]:[\\/]", rel):
        return "本机盘符绝对路径"
    if any(m in rel for m in PLACEHOLDER_MARK):
        return "占位符/通配/花括号"
    if rel.startswith(RUNTIME_PREFIX):
        return "运行时/gitignore 目录"
    if any(part.startswith("__") for part in rel.split("/")):
        return "__ 假路径约定"
    return None


def _resolves(rel: str, cwd: str | None) -> bool:
    """相对 ROOT（或代码块 cd 后的学科目录）解析；文件或目录存在即认。"""
    norm = rel.replace("\\", "/").lstrip("./")
    norm = LINE_NO.sub("", norm)
    candidates = [ROOT / norm]
    if cwd:
        candidates.insert(0, ROOT / cwd / norm)
    for cand in candidates:
        if cand.exists():
            return True
    return False


def _link_problem(target: str, base_dir: Path, cwd: str | None, root: Path) -> str | None:
    """判定 markdown 相对链接：返回不达理由，可达返回 None。

    与 `_resolves` 的关键差别：不做 `lstrip("./")`（那会把上层目录一并剔掉，
    令逃出仓库的链接被静默重写成仓根路径），而是真解析到绝对路径后核对仍在仓内。
    """
    norm = LINE_NO.sub("", target.replace("\\", "/"))
    bases = [base_dir]
    if cwd:
        bases.insert(0, base_dir / cwd)
    escaped = False
    for base in bases:
        try:
            cand = (base / norm).resolve()
        except OSError:
            continue
        if cand != root and root not in cand.parents:
            escaped = True
            continue
        if cand.exists():
            return None
    return "逃出仓库" if escaped else "不存在"


def scan_text(text: str, source_rel: str, root: Path = ROOT,
              base_dir: Path | None = None) -> list[str]:
    """扫描单份文档文本；返回问题明细列表。"""
    problems: list[str] = []
    top_section: int | None = None
    cwd: str | None = None
    in_fence = False
    # markdown 链接按文档自身目录解析；未明给时退回仓根（内存负例的旧口径）。
    base = Path(base_dir) if base_dir is not None else root

    for n, raw_line in enumerate(text.splitlines(), 1):
        line = raw_line.strip()
        if line.startswith("```"):
            in_fence = not in_fence
            if not in_fence:
                cwd = None
            continue

        # 二级章节号：§2 事实卡整段描述外部候选仓，路径字样不按本仓声明判
        m_sec = SECTION.match(line)
        if m_sec:
            top_section = int(m_sec.group(1))
            continue
        external_card = top_section == 2

        # 代码块内 cd 跟踪（`cd liuyao` 后脚本相对学科目录解析）
        if in_fence:
            m_cd = CD.match(raw_line)
            if m_cd:
                cwd = m_cd.group(1).strip("/")
                continue

        # 判据 8：__ 假路径 / 占位符反引号区间整段豁免本机路径禁现检查
        bt_spans: list[tuple[int, int, str]] = [
            (m.start(1), m.end(1), m.group(1)) for m in BACKTICK.finditer(raw_line)
        ]

        def _home_ctx(start: int, end: int) -> tuple[str | None, bool]:
            """返回 (反引号内记号, 是否豁免)；不在反引号内返回 (None, False)。"""
            for a, b, tok in bt_spans:
                if a <= start and end <= b:
                    exempt = (any(part.startswith("__") for part in re.split(r"[\\/]", tok))
                              or any(ch in tok for ch in PLACEHOLDER_MARK))
                    return tok, exempt
            return None, False

        for pat in (HOME_WIN, HOME_POSIX):
            for m_home in pat.finditer(raw_line):
                ctx_tok, exempt = _home_ctx(*m_home.span())
                if exempt:
                    continue
                shown = ctx_tok or m_home.group(0)
                problems.append(
                    f"{source_rel}:{n} 本机家目录绝对路径不得写入根文档 → {shown}")
        frag = LOCAL_USER_FRAGMENT
        if frag in raw_line:
            idx = raw_line.index(frag)
            _, exempt = _home_ctx(idx, idx + len(frag))
            if not exempt:
                problems.append(
                    f"{source_rel}:{n} 登记用户名片段「{frag}」不得写入根文档")

        # (b) markdown 相对链接
        for m in LINK.finditer(raw_line):
            target = _clean(m.group(1))
            if target.startswith(("http://", "https://", "mailto:", "#", "data:")):
                continue
            target = target.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            why = _exempt(target)
            if why:
                continue
            reason = _link_problem(target, base, cwd, root)
            if reason == "逃出仓库":
                problems.append(f"{source_rel}:{n} 链接逃出仓库 → {target}")
            elif reason:
                problems.append(f"{source_rel}:{n} 链接指向不存在的文件 → {target}")

        # (a) 反引号内路径
        for m in BACKTICK.finditer(raw_line):
            tok = _clean(m.group(1))
            why = _exempt(tok)
            if why:
                continue
            if external_card:
                continue  # 外部候选仓描述，不是本仓声明
            if "/" not in tok and "\\" not in tok:
                continue  # 裸文件名：根层不硬判（与两科门同口径；证据索引/产物名不构成声明）
            norm = tok.replace("\\", "/")
            first = norm.split("/", 1)[0]
            if not tok.lower().endswith(SUFFIXES):
                continue  # 目录性裸引用不硬判（与两科门同口径）
            # 科内相对路径，根层不解析；**必须先于 TOP_DIRS 判定**，否则同名根目录
            # （如游离的根 `data/`）会把 `data/sources/...` 劫持成根级路径而全量误报。
            # 注意 SUBJECT_REL_PREFIX 成员带尾斜杠，首段须补回斜杠再比。
            if f"{first}/" in SUBJECT_REL_PREFIX:
                continue
            if first not in TOP_DIRS:
                continue
            if not _resolves(norm, cwd):
                problems.append(f"{source_rel}:{n} 指向不存在的文件 → {tok}")

        # 命令脚本（代码块或正文行内 `python <script>.py`）
        for m in PY_CMD.finditer(raw_line):
            tok = _clean(m.group(1))
            why = _exempt(tok)
            if why:
                continue
            if external_card:
                continue
            norm = tok.replace("\\", "/")
            if not _resolves(norm, cwd):
                problems.append(f"{source_rel}:{n} 命令指向不存在的脚本 → {tok}")

    return problems


def collect_targets(fast: bool) -> list[Path]:
    targets: list[Path] = []
    if DOCS_DIR.is_dir():
        targets.extend(sorted(DOCS_DIR.glob("*.md")))
    if not fast:
        for name in ROOT_FILES:
            p = ROOT / name
            if p.is_file():
                targets.append(p)
    return targets


def scan_disk(fast: bool) -> tuple[list[str], int]:
    problems: list[str] = []
    examined = 0
    for p in collect_targets(fast):
        rel = p.relative_to(ROOT).as_posix()
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            problems.append(f"{rel} 读不到：{exc}")
            continue
        problems.extend(scan_text(text, rel, base_dir=p.parent))
        examined += 1
    return problems, examined


def selftest() -> list[str]:
    """内存负例自证：不写盘、不留夹具。返回失败明细（空＝全负例判红、正例不误伤）。"""
    fails: list[str] = []

    doc = r"""# 对标与架构测试件

## 2. 事实卡

#### 2.2.1 yaomancy/liuyao-engine

外部仓描述：`docs/PARITY.md` 与 `tests/` 不属本仓。

## 3. 本地引用

- 死文档：`docs/zz_probe_deadref.md`
- 死脚本（未加 `__`）：`devkit/zz_probe_deadref.py`
- 假路径约定豁免：`devkit/__no_such__.py`
- 链接死目标：[说明](docs/zz_probe_deadref_link.md)
- 命令死脚本：`python devkit/zz_probe_deadref_cli.py --check`
- 占位符豁免：`python <科>/dev_tools/check.py`
- 运行时产物豁免：`scratch/chart.json`
- 外链不判可达：https://github.com/yaomancy/liuyao-engine
- 本机 Windows 家目录必红：`C:\Users\31103\Desktop\Yi\docs\probe.md`
- 本机 POSIX 家目录必红：`/Users/developer/yi/docs/probe.md`
- 假路径家目录豁免：`C:\Users\__fake_user\proj\docs\probe.md`
- 真文档不误伤：`docs/ARCHITECTURE-THREE-LAYERS.md`
- 真脚本不误伤：`bazi/scripts/chart.py`
- 裸文件名不误伤：`README.md`
- 根级死路径必红（科内前缀不得吞掉真相）：`bazi/zz_probe_deadref.md`
- 科内相对路径不归本门（`data/` 首段恒按科内口径）：`data/sources/zz_probe_missing.txt`

```bash
cd liuyao
python scripts/chart.py --mode manual
```
"""
    problems = scan_text(doc, "<selftest>")
    text = "\n".join(problems)

    expected_hits = [
        "docs/zz_probe_deadref.md",
        "devkit/zz_probe_deadref.py",
        "docs/zz_probe_deadref_link.md",
        "devkit/zz_probe_deadref_cli.py",
        "C:\\Users\\31103",
        "/Users/developer/yi",
        "31103",
        "bazi/zz_probe_deadref.md",
    ]
    for needle in expected_hits:
        if needle not in text:
            fails.append(f"负例自证失效：{needle} 未被判红")

    exempt_must_miss = [
        "devkit/__no_such__.py",
        "<科>/dev_tools/check.py",
        "scratch/chart.json",
        "docs/PARITY.md",
        "https://github.com/yaomancy/liuyao-engine",
        "__fake_user",
        "data/sources/zz_probe_missing.txt",  # 科内相对路径：根层不判（归两科门）
    ]
    for needle in exempt_must_miss:
        if needle in text:
            fails.append(f"负例假阳性：豁免项 {needle} 被误判")

    positive_must_miss = [
        "docs/ARCHITECTURE-THREE-LAYERS.md",
        "bazi/scripts/chart.py",
        "README.md",
        "scripts/chart.py",  # cd liuyao 上下文解析到 liuyao/scripts/chart.py
    ]
    for needle in positive_must_miss:
        if needle in text:
            fails.append(f"负例假阳性：真实存在的 {needle} 被误判")

    # 0 结果兜底：扫描面清空必须判红（scan_disk 在空目录上不代本器断言，此处证空集语义）
    empty = scan_text("# 无引用\n", "<empty>")
    if empty:
        fails.append("负例假阳性：无引用文本被报红")

    # 第八百九十批回归：markdown 链接按文档自身目录解析，且不得逃出仓库。
    # 旧实现 `lstrip("./")` 把任意层 `../` 一并剥掉，`docs/` 里的 `../../README.md`
    # 会被重写成仓根 `README.md` 而误判可达（实踩：INTERDISCIPLINARY.md 死链过去全绿）。
    depth = scan_text(
        "- 逃出仓库，旧版误判可达：[x](../../README.md)\n"
        "- 文档内相对死链：[y](zz_probe_deadref_rel.md)\n"
        "- 文档内相对上层存在：[z](../README.md)\n",
        "<depth>", base_dir=ROOT / "docs")
    dtext = "\n".join(depth)
    if "逃出仓库" not in dtext:
        fails.append("负例自证失效：逃出仓库的相对链接未被判红")
    if "zz_probe_deadref_rel.md" not in dtext:
        fails.append("负例自证失效：文档内相对死链未被判红（未按文档目录解析）")
    # 注意用消息形态（`→ 目标`）锁定，不能用裸子串：`../../README.md` 本身包含 `../README.md`。
    if "→ ../README.md" in dtext:
        fails.append("负例假阳性：文档目录的合法上层链接被误判")

    # 批次 819 回归：根层一旦出现同名 `data/` 目录，科内 `data/...` 不得被 TOP_DIRS 劫持
    # （事故：816 证据脚本在仓根造出 data/cache/，令 docs/SOURCE-LICENSES.md 45 条全量误报）
    global TOP_DIRS
    saved_top = TOP_DIRS
    try:
        TOP_DIRS = set(saved_top) | {"data"}
        hijack = scan_text("- 科内：`data/sources/zz_probe_missing.txt`\n", "<hijack>")
        if hijack:
            fails.append(f"负例假阳性：根 data/ 存在时科内 data/... 被劫持判红 → {hijack}")
    finally:
        TOP_DIRS = saved_top
    return fails


def main() -> int:
    ap = argparse.ArgumentParser(description="根 docs 活引用门（第八百零七批）")
    ap.add_argument("--fast", action="store_true", help="只扫 docs/*.md")
    ap.add_argument("--full", action="store_true", help="全量（默认）")
    ap.add_argument("--selftest", action="store_true",
                    help="内存负例自证，不写盘、不留夹具")
    args = ap.parse_args()

    fast = args.fast and not args.full
    problems, examined = scan_disk(fast=fast)

    if args.selftest:
        problems.extend(selftest())
        print("  [selftest] 负例已跑（死文档/死脚本/死链接/本机家目录路径必判红；__ 假路径、"
              "占位符、运行时产物、外部仓描述、外链不误伤；链接逃出仓库与文档目录相对死链必判红）")

    scope = "fast（仅 docs/*.md）" if fast else "full（docs/*.md + 根 README/NOTICE/LICENSE）"
    print(f"扫描面：{scope}；检视 {examined} 份文档，{len(problems)} 条活引用问题")

    if examined == 0:
        print("× 0 份文档被检视——本器等于没跑，不判通过")
        return 1
    for p in problems:
        print(f"  × {p}")
    if problems:
        return 1
    print("√ 根 docs 活引用全部可达（外链只判格式；运行时产物与外部仓描述按口径豁免）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
