# -*- utf-8 -*-
"""入库的生成物必须自己声明"我是生成物"（第七百二十五批）。

699 批抓到过：六爻驱动八字 `check.py` → `dev_tools/regression.py` 把内置常量 `REGRESSION`
当**输出**写进 `data/cases/bazi_cases.json`——一个受 git 管的真源目录里的文件。三层叠加让它藏住：
内容确定所以字节永远相同、`git status` 一直干净、没有门看得见。

当时的修法是"写点收进 `write_cases()`、内容收进 `payload()`"。但**文件本身**没说自己是谁：
`_meta` 只有"说明"和"用途"，没有一句"别手改，这是生成物"。于是任何人（包括 Agent）都可能把它
当手写真源去编辑——改完下一次跑 regression 就被静默覆盖，改动蒸发且无人知情。

本批把这句话写进文件自己身上（`_meta["生成"]`），并用门钉住四件事：

1. `payload()` 与盘上文件**逐字节相同**（生成物没有漂移成"第二真源"）；
2. `_meta` 里有 `生成` 键，且写明"勿手改"与生成者；
3. `write_cases()` 幂等：内容一致时不落盘（返回 `False`、mtime 不变）；
4. `CASES` 在盘、`REGRESSION` 非空（0 结果 ≠ 通过）。

负例自证（`--selftest`，只改内存）：① 盘上多一个字节；② `_meta` 去掉 `生成` 键；③ `REGRESSION` 为空；
④ `CASES` 不存在。
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT / "bazi" / "dev_tools", ROOT / "bazi" / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import regression as G  # noqa: E402

CASES = ROOT / "bazi" / "data" / "cases" / "bazi_cases.json"


def judge(payload: str, disk: str, cases_exist: bool, reg_len: int) -> list[str]:
    fails = []
    if not cases_exist:
        fails.append("`data/cases/bazi_cases.json` 不在盘——0 结果 ≠ 通过")
    elif payload != disk:
        fails.append("盘上文件与 `payload()` 不一致：生成物已漂移，盘上那份成了第二真源")
    try:
        meta = json.loads(disk).get("_meta") or {}
    except json.JSONDecodeError:
        meta = {}
        fails.append("盘上文件不是合法 JSON")
    gen = (meta.get("生成") or "").strip()
    if not gen:
        fails.append("`_meta` 缺 `生成` 说明：这文件是生成物，却没说自己是")
    elif "勿手改" not in gen:
        fails.append("`_meta[\"生成\"]` 没写「勿手改」——警告不明确等于没有")
    elif "regression" not in gen:
        fails.append("`_meta[\"生成\"]` 没写生成者（应当在 dev_tools/regression.py）")
    if reg_len == 0:
        fails.append("`REGRESSION` 是空的——生成物没内容，等于没判")
    return fails


def main() -> int:
    payload = G.payload()
    cases_exist = CASES.is_file()
    disk = io.open(CASES, encoding="utf-8", errors="replace").read() if cases_exist else ""

    if "--selftest" in sys.argv:
        base = judge(payload, disk, cases_exist, len(G.REGRESSION))
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：payload＝盘上（{len(payload.encode())} 字节）｜_meta 有「生成」｜"
              f"REGRESSION {len(G.REGRESSION)} 例")
        f1 = judge(payload, disk + " ", cases_exist, len(G.REGRESSION))
        f2 = judge(payload, disk.replace('"生成"', '"备注"'), cases_exist, len(G.REGRESSION))
        f3 = judge(payload, disk, cases_exist, 0)
        f4 = judge(payload, "", False, len(G.REGRESSION))
        ok1 = any("包上" in x or "不一致" in x for x in f1)
        ok2 = any("缺 `生成` 说明" in x for x in f2)
        ok3 = any("是空的" in x for x in f3)
        ok4 = any("不在盘" in x for x in f4)
        for label, v in (("①（盘上多一字节）", ok1), ("②（去掉生成声明）", ok2),
                          ("③（REGRESSION 为空）", ok3), ("④（文件不在盘）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(payload, disk, cases_exist, len(G.REGRESSION))
    if not fails:
        mtime = CASES.stat().st_mtime_ns
        wrote = G.write_cases()
        if wrote:
            fails.append("`write_cases()` 在内容一致时仍然落盘——幂等守卫失效（mtime 噪声回来了）")
        elif CASES.stat().st_mtime_ns != mtime:
            fails.append("`write_cases()` 返回 False 却改了 mtime")
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 入库生成物：`bazi_cases.json` 与 `payload()` 逐字节相同｜`_meta` 自报「生成物·勿手改」｜"
          f"`write_cases()` 幂等（mtime 不变）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
