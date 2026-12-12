# -*- utf-8 -*-
"""`data/` 侧的"干净树自足"：没有既未入库又不被忽略的件（第六百九十一批）。

683 批在 `data/cache` 上抓过"读方没守卫"，690 批在 `data/rules` 上抓过"测试夹具没入库"。本批把同一
问题在 `data/` **整棵树**上机械扫一遍——判据只有一条，但它是"干净树能否跑"的地基：

  ① **在盘、未入库、又没被忽略的文件数必须为 0**（`git ls-files --others --exclude-standard bazi/data` 为空）。
     这类文件最阴：本机能跑（文件就在盘上），全新克隆上要么被门判红、要么直接 FileNotFoundError，
     而且谁都没意识到它没进版本库。
  ② **被忽略的件必须落在登记过的生成区**：`data/cache/`（可重生）、`data/sources/` 的抓取/元数据件、
     `data/collation/`（对拍产物）、`data/cases/eval_*.json`、`data/**/*_diff.json`、`data/feedback/`。
     出现一条件不匹配的忽略件即红——说明有人在 `data/` 下新开了个"谁也没管"的生成区。
  ③ **数字自洽**：磁盘上的文件数 ＝ 入库数 ＋ 忽略数。差不为 0 就是说扫描漏了目录（"扫了 0 个 ≠ 通过"）。

负例自证（`--selftest`，只改内存）：① 注入一条未入库非忽略路径；② 注入一条不匹配白名单的忽略路径；
③ 让磁盘数与"入库＋忽略"对不上。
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
DATA = ROOT / "bazi" / "data"
GIT_FALLBACK = r"C:\Program Files\Git\cmd\git.exe"

# 允许被忽略的生成区（与 .gitignore 的口径一一对应；新增生成区必须同批登记进来）。
IGNORE_OK = (
    r"^bazi/data/cache/",                    # 337 批：评测/构建生成物，清掉即重生
    r"^bazi/data/collation/",                # 转录/对拍产物
    r"^bazi/data/feedback/",                 # 真实应期反馈（永不入参调参）
    r"^bazi/data/cases/eval_",               # 案例评测明细
    r"^bazi/data/cases/blind_engine_output_",
    r"^bazi/data/cases/.*_summary\.json$",
    r"^bazi/data/sources/.*\.wikitext\.txt$",  # 抓取原始件（校订件 .dz.txt 才是真源）
    r"^bazi/data/sources/.*\.meta\.json$",     # 同上，元数据
    r"_diff\.json$",                          # 校对衍生比对件
    r"^bazi/data/.*__pycache__/",             # 817 批：`data/runtime_tz/tzdata` 被 import 时产生的字节码缓存
                                             # （不是数据；本地跑过 tz 相关门就会出现，CI 干净树上没有）
)


def git(*args: str) -> list[str]:
    exe = shutil.which("git") or (GIT_FALLBACK if Path(GIT_FALLBACK).exists() else "git")
    r = subprocess.run([exe, *args], cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise SystemExit(f"FAIL：git {' '.join(args)} rc={r.returncode}\n{r.stderr[:300]}")
    return [ln for ln in r.stdout.splitlines() if ln.strip()]


def snapshot() -> dict:
    untracked = git("ls-files", "--others", "--exclude-standard", "bazi/data")
    ignored = git("ls-files", "--others", "--ignored", "--exclude-standard", "bazi/data")
    tracked = git("ls-files", "bazi/data")
    on_disk = [p.relative_to(ROOT).as_posix() for p in DATA.rglob("*") if p.is_file()]
    return {"untracked": untracked, "ignored": ignored, "tracked": tracked, "disk": on_disk}


def check(snap: dict) -> tuple[list[str], dict]:
    fails: list[str] = []
    u, ig, tr, disk = snap["untracked"], snap["ignored"], snap["tracked"], snap["disk"]
    info = {"disk": len(disk), "tracked": len(tr), "ignored": len(ig), "untracked": len(u)}
    for f in u:
        fails.append(f"`{f}` 在盘上、没入库、也没被忽略——全新克隆上它不存在，本机却跑得通")
    for f in ig:
        if not any(re.search(p, f) for p in IGNORE_OK):
            fails.append(f"`{f}` 被忽略，但不落在登记过的生成区（`data/cache`／`collation`／`feedback`／"
                         f"抓取件／评测明细）——新开了一个没人管的生成区")
    if len(disk) != len(tr) + len(ig):
        missing = sorted(set(disk) - set(tr) - set(ig))
        fails.append(f"磁盘 {len(disk)} 份 ≠ 入库 {len(tr)} ＋ 忽略 {len(ig)}；对不上的有 "
                     f"{missing[:3]}{'…' if len(missing) > 3 else ''}（扫描口径有漏）")
    if not disk or not tr:
        fails.append("`bazi/data` 扫描为空——0 结果 ≠ 通过")
    return fails, info


def selftest(snap: dict) -> int:
    fails, info = check(snap)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：data 下磁盘 {info['disk']} 份 ＝ 入库 {info['tracked']} ＋ 忽略 {info['ignored']}，"
          f"未入库非忽略 {info['untracked']}")
    s1 = dict(snap, untracked=snap["untracked"] + ["bazi/data/cases/" + "孤儿案例.json"])
    f1, _ = check(s1)
    ok1 = any("没入库、也没被忽略" in x for x in f1)
    s2 = dict(snap, ignored=snap["ignored"] + ["bazi/data/" + "tmp_out/x.json"])
    f2, _ = check(s2)
    ok2 = any("没人管的生成区" in x for x in f2)
    s3 = dict(snap, disk=snap["disk"] + ["bazi/data/cases/" + "漏扫案例.json"])
    f3, _ = check(s3)
    ok3 = any("扫描口径有漏" in x for x in f3)
    print(f"  负例①（未入库非忽略）判红={bool(f1)}，点名={ok1}")
    print(f"  负例②（忽略件不落登记区）判红={bool(f2)}，点名={ok2}")
    print(f"  负例③（磁盘数与入库＋忽略对不上）判红={bool(f3)}，点名={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    snap = snapshot()
    if "--selftest" in sys.argv:
        return selftest(snap)
    fails, info = check(snap)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ data 干净树自足：磁盘 {info['disk']} 份 ＝ 入库 {info['tracked']} ＋ 忽略 {info['ignored']}；"
          f"没有「在盘、未入库、又没被忽略」的件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
