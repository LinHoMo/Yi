# -*- utf-8 -*-
"""六爻侧自证的实测结果登记（第七百零二批）。

702 批把六爻 `dev_tools` 里 69 份"字面量含 `--selftest`"的脚本全跑了一遍（只读实测，前后快照）。
结果分两层：

1. **口径问题**：69 份里有 2 份（`check.py`、`static_enhancement_guard.py`）**自己并不接受**这个旗标，
   只是把 `--selftest` 转给别的脚本——按字面量数会把它们算成自证（`check.py --selftest` 当场 rc=2
   `unrecognized arguments`）。按"真注册"重算：**六爻 67 份**、**八字 33 份**。701 的 69／35 虚高。
2. **真红 5 份**（其中 1 份是级联）：清单见 `LIUYAO_RED`。

本门只做**登记与在位核对**，不跑子进程（69 份实跑要 4 分钟，且会动对方目录，不适合放进默认门）：
① 登记的红项必须仍在盘、仍注册 `--selftest`（删了或修了都要同批改登记）；
② 红项条数必须等于登记值（变少＝有人修好了却没改账；变多＝又多一份红的）；
③ 扫描面非零。

【跨科只读】本门只读 `liuyao/dev_tools/*.py` 的源码文本，不执行、不写其目录。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
REG = re.compile(r'add_argument\(\s*"--selftest|"--selftest"\s+in\s+sys\.argv|'
                 r'"--selftest"\s*==\s*|sys\.argv\.count\("--selftest"\)')

# 702 批实测（2026-11-15 23:19–23:23，69 份全跑，非零 6）：真注册的 67 份里 5 份 rc≠0。
LIUYAO_RED = {
    "liuyao/dev_tools/governance_map.py": "注入损坏后没判红（自证不成立）",
    "liuyao/dev_tools/open_bushi_yingqi_candidates.py": "篡改判卷行后指纹没漂移（负例没被抓）",
    "liuyao/dev_tools/verify_bushi_yingqi_candidates.py": "健康副本被放行（负例没被抓）",
    "liuyao/dev_tools/readout_ledger.py": "`QUICK_SKIP` 指向已不存在的读数项（登记过期）",
    "liuyao/dev_tools/sweep_selftests.py": "级联：它跑全部门并把上面几条汇总成 FAIL",
}
RED_N = 5


def registered(p: Path) -> bool:
    return bool(REG.search(p.read_text(encoding="utf-8", errors="replace")))


def check(red: dict[str, str], n_red: int, scanned: int) -> list[str]:
    fails: list[str] = []
    if scanned <= 0:
        fails.append("没扫到任何 dev_tools 脚本——0 结果 ≠ 通过")
    if len(red) != n_red:
        fails.append(f"登记的红项 {len(red)} 条 ≠ 登记值 {n_red}——修好了就下调，变多就补登记")
    for rel, why in sorted(red.items()):
        p = ROOT / rel
        if not p.is_file():
            fails.append(f"红项 `{rel}` 不在盘——删了就同批删这条登记")
            continue
        if not registered(p):
            fails.append(f"红项 `{rel}` 现在不注册 `--selftest` 了——它已不是'自证'，须改登记")
        if not why.strip():
            fails.append(f"红项 `{rel}` 没写为什么红")
    return fails


def main() -> int:
    scanned = len([p for p in (ROOT / "liuyao" / "dev_tools").glob("*.py")
                   if p.name != "__init__.py" and registered(p)])
    if "--selftest" in sys.argv:
        fails = check(LIUYAO_RED, RED_N, scanned)
        if fails:
            print("✗ 正例未过：")
            for f in fails:
                print("  ", f)
            return 1
        print(f"  正例：六爻 dev_tools 真注册 {scanned} 份；登记红项 {len(LIUYAO_RED)} 条都在位")
        f1 = check(LIUYAO_RED, RED_N + 1, scanned)
        ok1 = any("≠ 登记值" in x for x in f1)
        f2 = check(dict(LIUYAO_RED, **{"liuyao/dev_tools/" + "gone_tool.py": "幽灵"}),
                   RED_N + 1, scanned)
        ok2 = any("不在盘" in x for x in f2)
        f3 = check(LIUYAO_RED, RED_N, 0)
        ok3 = any("0 结果 ≠ 通过" in x for x in f3)
        # 靶子必须取一份"字面量有、真注册无"的（`check.py` 是叫别去跑的那种）
        f4 = check(dict(LIUYAO_RED, **{"liuyao/dev_tools/check.py": "错登记成红"}),
                   RED_N + 1, scanned)
        ok4 = any("不注册 `--selftest`" in x for x in f4)
        print(f"  负例①（红项数与登记值不符）判红={bool(f1)}，点名={ok1}")
        print(f"  负例②（幽灵红项）判红={bool(f2)}，点名={ok2}")
        print(f"  负例③（扫描面为 0）判红={bool(f3)}，点名={ok3}")
        print(f"  负例④（把没自证的文件登记成红）判红={bool(f4)}，点名={ok4}")
        ok = ok1 and ok2 and ok3 and ok4
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = check(LIUYAO_RED, RED_N, scanned)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 六爻自证实测记录：真注册 {scanned} 份、已知红 {len(LIUYAO_RED)} 条"
          f"（待 owner 处置；本门只登记不修）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
