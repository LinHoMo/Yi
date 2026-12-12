# -*- utf-8 -*-
"""`data/cache/` 的口径：生成物必须「清掉即重生」，读它的代码必须自带缺失守卫（第六百八十三批）。

`data/cache/` 是 337 批定的**生成物收容所**（`**/data/cache/` 整目录 gitignore，清掉即现场重生）。这条口径有
两个能机械判的后果，此前都没门：

  1. **目录真被忽略**：`.gitignore` 里必须还有 `**/data/cache/`——否则 20MB 的评测明细会入库；
  2. **读它的代码必须容忍缺失**：凡在源码里构造 `data/cache` 路径的模块，同文件必须出现 `.exists(` 判断。
     「清掉即重生」不是一句口号：没有守卫的读取方在全新克隆上会抛 `FileNotFoundError`，而 `.exists` 正是那条
     分界线。683 批实抓一例——`corpus_wiring_report.py::reachable()` 直接 `read_text`，已按 `corpus_reports.py`
     的既有范式（缺件现场 `--split all --save` 生成、失败即 `SystemExit`）补齐。

另两条：`evaluate.py` 的 `OUT_DIR` 必须指向 `data/cache`（唯一写出口径）；目录里现存的文件名必须都是
`eval_<split>.json`（split 取自 `--split` 的 choices），防「有人把别的产物顺手落这儿」。

负例自证（--selftest，只改内存）：① 抹掉 `.gitignore` 那一行 → 点名未忽略；② 塞一个非法文件名 → 点名越界；
③ 塞一个读 cache 却没有 `.exists` 的假模块 → 点名缺守卫。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
EVAL = DISC / "eval" / "evaluate.py"
CACHE = DISC / "data" / "cache"
SCAN_DIRS = ("scripts", "scripts/bazi_factors", "eval", "dev_tools", "core/yishu_core")
CACHE_LITERAL = re.compile(r'"cache"')
ALLOWED = re.compile(r"^eval_(tune|holdout|all|external_holdout)\.json$")
# 809 批：三级评测产物子目录（评测产物，整目录 gitignore；清掉即由 `eval/tiered_eval.py` 现场重生）。
# 2026-12-12 新增 `engine_cache/`：评测引擎输出内容寻址缓存（按 git 状态失效，仅缓存 engine_out，
# 打分每次重算；清掉即由 `eval/evaluate.py` 现场重生）。新增别的子目录须同批在此登记并写理由。
ALLOWED_DIRS = {"tiered_eval", "engine_cache"}


def splits() -> list[str]:
    text = EVAL.read_text(encoding="utf-8")
    m = re.search(r'--split"\s*,\s*choices=\[([^\]]+)\]', text)
    if not m:
        m = re.search(r"default=\"all\"\s*\)", text)
        return ["tune", "holdout", "all", "external_holdout"]
    return re.findall(r'"([^"]+)"', m.group(1))


def readers() -> dict[str, str]:
    """只认**读／命名生成物**的模块：同一行里既有 `"cache"` 又有 `.json` 或 `eval_`。

    `evaluate.py` 只写（`OUT_DIR = … / "cache"`，行内没有文件名），由 `OUT_DIR` 那条判据管，不按本规则算读取方。
    """
    out = {}
    for d in SCAN_DIRS:
        for p in (DISC / d).glob("*.py"):
            t = p.read_text(encoding="utf-8")
            for line in t.splitlines():
                if CACHE_LITERAL.search(line) and (".json" in line or "eval_" in line):
                    out[str(p.relative_to(DISC))] = t
                    break
    return out


def check(gitignore: str, eval_src: str, cache_names: list[str],
          readers_src: dict[str, str], split_names: list[str],
          cache_dirs: list[str] | None = None) -> tuple[list[str], dict]:
    fails = []
    cache_dirs = cache_dirs or []
    info = {"splits": split_names, "readers": len(readers_src),
            "files": len(cache_names), "dirs": len(cache_dirs)}
    if "**/data/cache/" not in gitignore:
        fails.append("`.gitignore` 里没有 `**/data/cache/`——生成物会入库（20MB 级评测明细）")
    if not re.search(r'OUT_DIR\s*=\s*\w+\s*/\s*"data"\s*/\s*"cache"', eval_src):
        fails.append("`evaluate.py` 的 `OUT_DIR` 没指向 `data/cache`——写出口径变了")
    allowed = {f"eval_{s}.json" for s in split_names}
    if not allowed:
        fails.append("没解析出 `--split` 的 choices——解析失效")
    for name in cache_names:
        if name not in allowed:
            fails.append(f"`data/cache/{name}` 不是评测明细的命名（只允许 "
                         f"{sorted(allowed)}）——别的产物别往这儿落")
    for d in cache_dirs:
        if d not in ALLOWED_DIRS:
            fails.append(f"`data/cache/{d}/` 不是在册评测产物子目录（只允许 "
                         f"{sorted(ALLOWED_DIRS)}）——别的产物目录别往这儿落")
    if len(readers_src) < 2:
        fails.append(f"只找到 {len(readers_src)} 个构造 cache 路径的模块——扫描失效（0 结果 ≠ 通过）")
    for rel, src in sorted(readers_src.items()):
        if ".exists(" not in src:
            fails.append(f"`{rel}` 读 `data/cache` 却没有 `.exists(` 守卫——全新克隆上会抛 FileNotFoundError")
    return fails, info


def selftest(gitignore: str, eval_src: str, cache_names: list[str],
             readers_src: dict[str, str], split_names: list[str],
             cache_dirs: list[str] | None = None) -> int:
    fails, info = check(gitignore, eval_src, cache_names, readers_src, split_names, cache_dirs)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    g1 = gitignore.replace("**/data/cache/", "")
    f1, _ = check(g1, eval_src, cache_names, readers_src, split_names, cache_dirs)
    ok1 = any("没有 `**/data/cache/`" in x for x in f1)
    f2, _ = check(gitignore, eval_src, cache_names + ["__manifest.json"], readers_src, split_names, cache_dirs)
    ok2 = any("不是评测明细的命名" in x for x in f2)
    fake = dict(readers_src)
    fake["dev_tools/" + "假" + "读取器.py"] = 'P = ROOT / "data" / "cache" / "x.json"\njson.loads(P.read_text())\n'
    f3, _ = check(gitignore, eval_src, cache_names, fake, split_names)
    ok3 = any("没有 `.exists(` 守卫" in x for x in f3)
    print(f"  正例：split {info['splits']}、读 cache 的模块 {info['readers']} 个、目录内文件 {info['files']} 个")
    print(f"  负例①（抹掉 `.gitignore` 的 `**/data/cache/`）判红={bool(f1)}，点名未忽略={ok1}")
    print(f"  负例②（往目录里塞 `manifest.json`）判红={bool(f2)}，点名命名越界={ok2}")
    print(f"  负例③（塞一个无 `.exists` 的假读取器）判红={bool(f3)}，点名缺守卫={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    es = EVAL.read_text(encoding="utf-8")
    entries = list(CACHE.glob("*")) if CACHE.exists() else []
    names = sorted(p.name for p in entries if p.is_file())
    dirs = sorted(p.name for p in entries if p.is_dir())
    rd = readers()
    sp = splits()
    if "--selftest" in sys.argv:
        return selftest(gi, es, names, rd, sp, dirs)
    fails, info = check(gi, es, names, rd, sp, dirs)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ data/cache 口径：目录被 `**/data/cache/` 忽略；`OUT_DIR` 指向它；现存 {info['files']} 个文件"
          f"全是 eval_<split>.json（{info['splits']}）、{info['dirs']} 个在册产物子目录；"
          f"{info['readers']} 个读取模块都带 `.exists` 守卫")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
