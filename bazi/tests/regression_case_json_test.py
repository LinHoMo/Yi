# -*- utf-8 -*-
"""生成物落进真源目录：`data/cases/bazi_cases.json` 的门（第六百九十九批）。

699 批实测（快照取证）：六爻的 `check_raise_regression.py --with-bazi` 驱动八字 `check.py` 时，
八字树里**新增 0 份、删除 0 份、改动 4 份而内容全部不变（sha256 相同）**——其中
`data/cases/bazi_cases.json` 是被 `dev_tools/regression.py` **无条件重写**的：它把内置常量
`REGRESSION` 当"输出"写进**受 git 管的案例目录**。由此三个后果：

1. `git status` 永远干净（内容确定），所以**没有任何门看得见**这次重写；
2. mtime 每次重跑都变——本批实测就是靠这个才把它抓出来；
3. 一旦有人手改过该文件（本仓口径允许案例只改 metadata），重写会**静默覆盖**人工修订。

本批修法（零行为变更）：写点收进单一函数 `write_cases()`，**内容相同则不落盘**；
`--json` 与 run() 两条写点的 `_meta` 文案从"短/长两套"统一为一套（否则幂等守卫每次都重写，
两套文案轮流翻转）。判据如下。

判据：
  ① 盘上文件的 `regression` 段与模块常量 `REGRESSION` **结构相等**（不是比字节、不比 _meta 文案）；
  ② `CASES.write_text` 只许出现在 `write_cases()` 体内，且该函数必须有"读现值 + 相等则跳过"的守卫；
  ③ 全仓只有这一个写方（别的脚本不许也写这同一份文件）；
  ④ 读方登记在册（`tests/shangguan_ji_source_test.py`，613 批的伤官格登记靠它核对）；
  ⑤ 幂等实测：调一次 `write_cases()`，mtime 必须不动（内容一致时不许落盘）。

负例自证（`--selftest`，只改内存）：① 变异 REGRESSION；② 去掉守卫的源码；③ 多出一个写方；
④ 读方不在盘。
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
CASES = DISC / "data" / "cases" / "bazi_cases.json"
WRITER = "bazi/dev_tools/regression.py"
READERS = {"bazi/tests/shangguan_ji_source_test.py": "613 批的伤官格「1 例、非金水」登记靠它核对"}
WRITE_CALL = "CASES.write_text"


def load_regression():
    spec = importlib.util.spec_from_file_location("bazi_regression_mod", ROOT / WRITER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def written_by_others() -> list[str]:
    out = []
    for p in sorted(DISC.rglob("*.py")):
        if "scratch" in p.parts:
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel == WRITER or rel == "bazi/tests/regression_case_json_test.py":
            continue  # 本门自己在源码里写着 `CASES.write_text` 这个字面量，别把自己算成写方
        src = p.read_text(encoding="utf-8", errors="replace")
        if "bazi_cases.json" in src and WRITE_CALL in src:
            out.append(rel)
    return out


def guard_shape(src: str) -> tuple[bool, str]:
    """② 判据：写调用只在 write_cases 体内；该函数体里有读现值 + 相等判断。"""
    i = src.find("def write_cases(")
    if i < 0:
        return False, "`write_cases()` 不见了——写点回到散落状态"
    body = src[i:]
    nxt = re.search(r"\ndef [a-zA-Z_]", body[1:])
    body = body[: nxt.start() + 1] if nxt else body
    if WRITE_CALL not in body:
        return False, "`write_cases()` 体内没有写调用（写点被挪走了）"
    if "read_text" not in body:
        return False, "`write_cases()` 不读现值——无从判断'内容是否相同'"
    if "==" not in body:
        return False, "`write_cases()` 没有相等判断——幂等守卫缺失"
    outside = src.replace(body, "")
    if WRITE_CALL in outside:
        return False, "`write_cases()` 之外还有裸写 `CASES.write_text`"
    return True, ""


def check(doc: dict, const: list, src: str, others: list[str], readers: dict,
          cases_path: Path) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {}
    got = doc.get("regression")
    info["cases_n"] = len(got or [])
    if got != const:
        fails.append(f"盘上 `regression` 段（{len(got or [])} 例）与模块常量（{len(const)} 例）不一致——"
                     f"先跑 `dev_tools/regression.py` 重生成，别手改这份文件")
    ok, why = guard_shape(src)
    if not ok:
        fails.append(why)
    for o in others:
        fails.append(f"`{o}` 也在写 `data/cases/bazi_cases.json`——一个生成物只许一个写方")
    for f, why_read in readers.items():
        if not (ROOT / f).is_file():
            fails.append(f"登记的读方 `{f}` 不在盘（{why_read}）")
    if not cases_path.is_file():
        fails.append("`data/cases/bazi_cases.json` 不在盘")
    info["others"] = len(others)
    info["readers"] = len(readers)
    return fails, info


def main() -> int:
    mod = load_regression()
    doc = json.loads(CASES.read_text(encoding="utf-8"))
    src = (ROOT / WRITER).read_text(encoding="utf-8")
    if "--selftest" in sys.argv:
        fails, info = check(doc, mod.REGRESSION, src, written_by_others(), READERS, CASES)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        before = CASES.stat().st_mtime_ns
        wrote = mod.write_cases()
        after = CASES.stat().st_mtime_ns
        if wrote or before != after:
            print(f"✗ 幂等实测失败：wrote={wrote}, mtime {before} → {after}")
            return 1
        print(f"  正例：盘上 {info['cases_n']} 例＝常量 {len(mod.REGRESSION)} 例；"
              f"写方 1／读方 {info['readers']}；幂等实测 mtime 未动")

        bad = copy.deepcopy(mod.REGRESSION)
        bad[0]["id"] = bad[0]["id"] + "_X"
        f1, _ = check(doc, bad, src, written_by_others(), READERS, CASES)
        ok1 = any("不一致" in x for x in f1)
        # 负例②：把"读现值 + 相等则跳过"整段拆掉，只留裸写
        naked = re.sub(r"\n    if CASES\.is_file\(\)[^\n]*\n        return False", "", src)
        f2, _ = check(doc, mod.REGRESSION, naked, written_by_others(), READERS, CASES)
        ok2 = any(("幂等守卫缺失" in x) or ("不读现值" in x) for x in f2)
        f3, _ = check(doc, mod.REGRESSION, src, written_by_others() + ["bazi/dev_tools/" + "fake_writer.py"],
                      READERS, CASES)
        ok3 = any("只许一个写方" in x for x in f3)
        f4, _ = check(doc, mod.REGRESSION, src, written_by_others(),
                      {"bazi/tests/" + "__no_such_reader.py": "负例"}, CASES)
        ok4 = any("不在盘" in x for x in f4)
        print(f"  负例①（变异常量）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（拆掉幂等守卫）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（多出一个写方）判红={bool(f3)}，点名={ok3}")
        print(f"  负例④（读方不在盘）判红={bool(f4)}，点名={ok4}")
        ok = ok1 and ok2 and ok3 and ok4
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails, info = check(doc, mod.REGRESSION, src, written_by_others(), READERS, CASES)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 回归用例文件：{info['cases_n']} 例＝模块常量；写方 1（`{WRITER}`，幂等守卫）；"
          f"读方 {info['readers']} 在盘")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
