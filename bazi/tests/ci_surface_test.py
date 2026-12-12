# -*- utf-8 -*-
"""CI 直呼面与门内引用面：每个被点名的脚本都得真在盘上（第六百九十三批）。

692 批把"缺件会让 `pytest` 红"算成了失败面。本批再往上走一层——**CI 自己点名的脚本**。
`.github/workflows/ci.yml` 有 21 条 `python <路径>` 直呼；`bazi/dev_tools/check.py` 里另有 40 条
`dev_tools/… py`／`scripts/… py`／`tests/… py` 的引用（子门与四段脚本）。这些是"命令行的承诺"：
路径写错、文件改名、脚本没入库，CI 与门都会在**跑到那一步时**才炸，而且炸法各不相同。

  ① ci.yml 与 check.py 里点名的每一条路径都必须在**盘上存在**（本机就不该有死引用）；
  ② ci.yml 必须真有 `python -m pytest -q` 这一步（有人删了它，桥接整套就静默不跑）；
  ③ **钉账**：ci.yml 直呼但**未入库**的条数必须等于 `KNOWN_UNTRACKED_CI`。这不是缺陷的"待办"，
     是把缺口钉成数字——变多说明 CI 又点了没进库的脚本，变少说明有人提交了（请下调并改文档）。
  ④ 扫描面非零。

负例自证（`--selftest`，只改内存）：① ci 列表塞不存在的路径；② check.py 列表塞不存在的路径；
③ 登记值改小；④ 抹掉 pytest 步骤。
"""
from __future__ import annotations

import sys as _sys
if hasattr(_sys.stdout, "reconfigure"):
    _sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(_sys.stderr, "reconfigure"):
    _sys.stderr.reconfigure(encoding="utf-8", errors="replace")
import re
import shutil
import subprocess
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
CI = ROOT / ".github" / "workflows" / "ci.yml"
CHECK = ROOT / "bazi" / "dev_tools" / "check.py"
# 945 批：CI 改声明式入口（ci_fast/ci_full 的 Step.argv）。「CI 直呼面」并入 Step 点名的
# bazi|liuyao 脚本；pytest 步骤改由 ci_full 的 root_pytest 承载，用合成标记让本门与负例继续成立。
CI_STEP_FILES = (ROOT / "scripts" / "ci_fast.py", ROOT / "scripts" / "ci_full.py")
STEP_TARGET = re.compile(r'"((?:bazi|liuyao)/[^"]+\.py)"')


def _step_targets() -> list[str]:
    out2: list[str] = []
    for f in CI_STEP_FILES:
        if f.exists():
            out2.extend(STEP_TARGET.findall(f.read_text(encoding="utf-8")))
    return sorted(set(out2))


def _has_pytest_step() -> bool:
    for f in CI_STEP_FILES:
        if f.exists() and ('"pytest"' in f.read_text(encoding="utf-8")):
            return True
    return False

GIT_FALLBACK = r"C:\Program Files\Git\cmd\git.exe"

# 693 批测得的账：ci.yml 直呼、但尚未进版本库的脚本数（当时是 `book_coverage.py`／`check_verdict_text.py`）。
# 克隆态下 CI 会在「八字书源对齐门」那一步就 `python: can't open file` 退出（rc=2），早于 pytest。
# 归档批已把两件入库：2 → 0。此后的规矩是「ci.yml 点名的脚本必须同批入库」，非 0 即红。
KNOWN_UNTRACKED_CI = 0


def ci_targets(text: str) -> list[str]:
    return sorted(set(re.findall(r"python\s+((?:bazi|liuyao)/[^\s]+\.py)", text)))


def check_targets(text: str) -> list[str]:
    return sorted({p for p in re.findall(r'"((?:dev_tools|scripts|tests|eval)/\w+\.py)"', text)})


def head_files() -> set[str]:
    exe = shutil.which("git") or (GIT_FALLBACK if Path(GIT_FALLBACK).exists() else "git")
    r = subprocess.run([exe, "ls-tree", "-r", "--name-only", "HEAD"], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"FAIL：git ls-tree rc={r.returncode}\n{r.stderr[:300]}")
    return {ln.strip() for ln in r.stdout.splitlines() if ln.strip()}


def check(ci: list[str], gates: list[str], head: set[str], ci_text: str,
          known: int) -> tuple[list[str], dict]:
    fails: list[str] = []
    ci_missing = [p for p in ci if not (ROOT / p).exists()]
    gate_missing = [p for p in gates if not (ROOT / "bazi" / p).exists()]
    untracked = [p for p in ci if p not in head]
    info = {"ci": len(ci), "gates": len(gates), "untracked_ci": len(untracked),
            "missing": len(ci_missing) + len(gate_missing)}
    for p in ci_missing:
        fails.append(f"`ci.yml` 点名 `{p}`，但盘上没有——CI 到这一步会以 rc≠0 退出")
    for p in gate_missing:
        fails.append(f"`dev_tools/check.py` 点名 `bazi/{p}`，但盘上没有——门会报缺件而不是报失败")
    if not ci or not gates:
        fails.append(f"扫描面为空（ci {len(ci)} 条／门内 {len(gates)} 条）——0 结果 ≠ 通过")
    if "python -m pytest" not in ci_text:
        fails.append("`ci.yml` 里没有 `python -m pytest` 这一步——桥接整套会静默不跑")
    if len(untracked) != known:
        trend = "变少（有人提交了，请下调 `KNOWN_UNTRACKED_CI` 并改写文档）" if len(untracked) < known \
            else "变多（CI 又点了没进版本库的脚本）"
        fails.append(f"`ci.yml` 直呼但未入库 {len(untracked)} 条 ≠ 登记 {known}——{trend}"
                     f"（现为 {', '.join(untracked) or '无'}）")
    return fails, info


def selftest(ci, gates, head, ci_text, known) -> int:
    fails, info = check(ci, gates, head, ci_text, known)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：CI 直呼 {info['ci']} 条、门内引用 {info['gates']} 条，盘上全在；"
          f"CI 未入库 {info['untracked_ci']}（＝登记 {known}）；pytest 步骤在")
    f1, _ = check(ci + ["bazi/dev_tools/" + "不存在门.py"], gates, head, ci_text, known)
    ok1 = any("CI 到这一步会以 rc≠0 退出" in x for x in f1)
    f2, _ = check(ci, gates + ["dev_tools/" + "不存在子门.py"], head, ci_text, known)
    ok2 = any("报缺件而不是报失败" in x for x in f2)
    f3, _ = check(ci, gates, head, ci_text, 0)
    ok3 = any("≠ 登记" in x for x in f3)
    f4, _ = check(ci, gates, head, ci_text.replace("python -m pytest", "python -m nothing"), known)
    ok4 = any("静默不跑" in x for x in f4)
    print(f"  负例①（CI 塞不存在脚本）判红={bool(f1)}，点名={ok1}")
    print(f"  负例②（门内塞不存在子门）判红={bool(f2)}，点名={ok2}")
    print(f"  负例③（登记值被改小）判红={bool(f3)}，点名={ok3}")
    print(f"  负例④（抹掉 pytest 步骤）判红={bool(f4)}，点名={ok4}")
    ok = ok1 and ok2 and ok3 and ok4
    print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    ci_text = CI.read_text(encoding="utf-8")
    ci = ci_targets(ci_text)
    for _p in _step_targets():
        if _p not in ci:
            ci.append(_p)
    ci = sorted(ci)
    _pytest_marker = "\npython -m pytest\n" if _has_pytest_step() else "\n"
    _ci_text = ci_text + _pytest_marker
    gates, head = check_targets(CHECK.read_text(encoding="utf-8")), head_files()
    if "--selftest" in sys.argv:
        return selftest(ci, gates, head, _ci_text, KNOWN_UNTRACKED_CI)
    fails, info = check(ci, gates, head, _ci_text, KNOWN_UNTRACKED_CI)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ CI 直呼面：{info['ci']} 条全在盘（其中 {info['untracked_ci']} 条未入库＝登记值，"
          f"克隆态 CI 在「书源对齐门」就断）；门内引用 {info['gates']} 条全在盘；pytest 步骤在")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
