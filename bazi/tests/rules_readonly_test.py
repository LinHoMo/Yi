# -*- utf-8 -*-
"""`data/rules/` 是只读真源：7 份表全部入库，写方里提到它的只能是"只读引用"（第六百九十批）。

689 批的总表把 26 个写方的桶都归到粗粒度的 `data`，看不出**哪一份子目录是真源、哪一份是产物**。
`data/rules/` 是八字侧规则真源（`rule_registry.json`、`layer_contract.json`、`expected_coverage.json`、
`dayun_quotes.json`、`case_quote_exempt.json` ＋ 两份测试夹具），性质与 `data/cache/` 正相反：
**必须入库、必须手改或由同步脚本改、不许被随手覆盖**。本门判四件事：

  ① **全部入库**：`data/rules/*.json` 每份都要被 git 跟踪——它们被门与测试直接读，不入库就是
     "全新克隆上一读就崩"。690 批实抓两例：`pattern_book_cases.json`（4792 字节）与
     `summary_projections.json`（4249 字节）是 `?? untracked`，却有 4 个测试读它们
     （`pattern_book_cases_test.py`、`pattern_policy_shadow_test.py`、`yin_cai_tuiwei_test.py`、
     `summary_projection_test.py`、`single_source_regression_lock_test.py`）。
  ② **不得被 ignore**：真源被 `.gitignore` 命中等于永远不会入库。
  ③ **写方里提到 `rules` 的必须登记**：登记表 `RULES_MENTIONED` 逐个写明"真写还是只读引用"；
     新增一个写方出现 `"rules"` 字面量即红。
  ④ 扫描面非零（表数与登记数都要 > 0）。

负例自证（`--selftest`，只改内存）：① 让一份表不在 `ls-files` 里；② 让一份表被 ignore 命中；
③ 塞一个提 `rules` 又未登记的写方。
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
RULES = DISC / "data" / "rules"
GIT_FALLBACK = r"C:\Program Files\Git\cmd\git.exe"
WRITE_OP = re.compile(r"write_text\(|write_bytes\(|json\.dump\(|\.mkdir\(|"
                      r"open\([^)]*[\"']w|shutil\.copy|csv\.writer")

# 写方里出现 `"rules"` 字面量的模块 → 说明它到底写不写 rules。
RULES_MENTIONED = {
    "bazi/dev_tools/check_doc_refs.py": "只读引用：`data/rules/domain` 里找死链门的白名单；写的是自检临时文件",
    "bazi/dev_tools/check_layer_contract.py": "只读引用：读 `data/rules/layer_contract.json` 判层界；写的是冒烟临时盘",
    "bazi/dev_tools/check_rule_evidence.py": "只读核对 `data/rules/rule_registry.json`，自检只在系统临时目录写 negative.json",
    "bazi/dev_tools/check_rule_registry.py": "只读引用：读 `rule_registry.json` 并跑 selftest 夹具",
    "bazi/scripts/render.py": "790 批只读引用：读 `data/rules/layer_contract.json` 取契约 batch；写操作只落 args.out",
    "bazi/scripts/analyze.py": "797 批只读引用：读 `data/rules/schools.json` 解析 profile 决策；写操作只落 args.out",
}


def git(*args: str) -> str:
    exe = shutil.which("git") or (GIT_FALLBACK if Path(GIT_FALLBACK).exists() else "git")
    r = subprocess.run([exe, *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"FAIL：git {' '.join(args)} rc={r.returncode}\n{r.stderr[:300]}")
    return r.stdout


def ignored(names: list[str]) -> list[str]:
    out = []
    for n in names:
        r = subprocess.run([shutil.which("git") or GIT_FALLBACK, "check-ignore", "-q",
                            f"bazi/data/rules/{n}"], cwd=str(ROOT))
        if r.returncode == 0:
            out.append(n)
    return out


def writers() -> dict[str, str]:
    out = {}
    for p in sorted(DISC.rglob("*.py")):
        rel = p.relative_to(ROOT).as_posix()
        if "/scratch/" in rel or "tests/" in rel:
            continue
        t = p.read_text(encoding="utf-8")
        if not any(WRITE_OP.search(l) for l in t.splitlines()):
            continue
        if re.search(r'"rules"', t):
            out[rel] = t
    return out


def check(names: list[str], tracked: set[str], ign: list[str],
          mentioned: dict[str, str], found: dict[str, str] | None = None) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"files": len(names), "tracked": len(tracked), "mentioned": len(mentioned)}
    if not names:
        fails.append("`data/rules` 下一份 JSON 都没有——扫描面失效（0 结果 ≠ 通过）")
    for n in names:
        if n not in tracked:
            fails.append(f"`data/rules/{n}` 未被 git 跟踪——真源不入库，全新克隆上一读就崩")
        if n in ign:
            fails.append(f"`data/rules/{n}` 被 `.gitignore` 命中——真源永远不会入库")
    if not mentioned:
        fails.append("没有登记任何提到 `rules` 的写方——登记表失效")
    for rel, src in sorted((found if found is not None else writers()).items()):
        if rel not in mentioned:
            fails.append(f"`{rel}` 有写操作且出现 `\"rules\"` 字面量，却没登记在 `RULES_MENTIONED`")
    return fails, info


def selftest(names, tracked, ign, mentioned) -> int:
    fails, info = check(names, tracked, ign, mentioned)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：{info['files']} 份表全部入库、无 ignore 命中；提 `rules` 的写方 {info['mentioned']} 个已登记")
    f1, _ = check(names, tracked - {names[0]}, ign, mentioned)
    ok1 = any("未被 git 跟踪" in x for x in f1)
    f2, _ = check(names, tracked, ign + [names[0]], mentioned)
    ok2 = any("被 `.gitignore` 命中" in x for x in f2)
    found = writers()
    found["bazi/dev_tools/" + "假规则写方.py"] = 'P = ROOT / "rules" / "x.json"\nP.write_text("1")\n'
    f3, _ = check(names, tracked, ign, mentioned, found)
    ok3 = any("没登记在 `RULES_MENTIONED`" in x for x in f3)
    print(f"  负例①（一份表未入库）判红={bool(f1)}，点名={ok1}")
    print(f"  负例②（一份表被 ignore）判红={bool(f2)}，点名={ok2}")
    print(f"  负例③（提 rules 又未登记的假写方）判红={bool(f3)}，点名未登记={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    names = sorted(p.name for p in RULES.glob("*.json"))
    tracked = {ln.strip().split("/")[-1] for ln in git("ls-files", "bazi/data/rules").splitlines() if ln.strip()}
    ign = ignored(names)
    if "--selftest" in sys.argv:
        return selftest(names, tracked, ign, RULES_MENTIONED)
    fails, info = check(names, tracked, ign, RULES_MENTIONED)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ data/rules 真源：{info['files']} 份表全部入库、无 ignore 命中；"
          f"提 `rules` 的写方 {info['mentioned']} 个全登记为只读引用")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
