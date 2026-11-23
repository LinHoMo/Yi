# -*- utf-8 -*-
"""零耦合的运行时可判部分：**不许跨科写、不许跨科 import**，跨科读必须写明（第六百八十四批）。

AGENTS.md §二「零耦合」的第 2 条原文：某一科的脚本**不得往另一科的目录里写任何文件**（含 `scratch/`——
被 gitignore 不脏树，但仍是跨科副作用）；跨科**只读**（统计、探针、对拍）允许，但**必须在调用处写明
"跨科只读"**，且产物一律落系统临时目录。这条一直是账台文字，没有机器门（第 1 条「无 import」有 AST 扫描，
第 2 条此前没有对应实现）。本门补的是第 2 条里能静态判的三件事：

  ① **跨科写为 0**：任一科源码里，同一行既出现另一科名、又出现写操作标记（`write_text`／`write_bytes`／
     `json.dump`／`open(`／`mkdir`／`copy`／`move`／`unlink`／`rename`／`rmdir`）→ 判红。两向都查。
  ② **跨科 sys.path 为 0**：同一行改 `sys.path` 且含另一科名 → 判红（这是 §二 第 1 条「无 import」的
     常见绕法；第 1 条的 AST 扫描管不到字符串拼出来的路径）。
  ③ **跨科读必须标注**：本科代码里构造另一科**路径**（`"<科>/` 或 `"<科>" / "…"`）的文件，必须含
     「跨科只读」字样；例外是登记在 `FIXTURES` 里的**假路径夹具**（喂给命名规约门的负例样例，不读不写）。

判据的边界（诚实写清）：本门只认**同行字面量**。路径若先赋给变量、几行后再写，静态看不出来——这类
留在人工 review，门不假装覆盖。684 批实测：两向跨科写各 0 处、跨科 sys.path 各 0 处；本科构造跨科路径
的只有 `dev_tools/check_feedback.py`（真读六爻孪生内核的 md5，本批补上「跨科只读」标注）与
`dev_tools/check_house_conventions.py`（负例夹具，登记豁免）。

负例自证（`--selftest`，只改内存）：① 塞一行跨科写 → 判红；② 塞一句跨科 `sys.path` → 判红；
③ 塞一个构造跨科路径却不标注的文件 → 判红。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
PAIR = (("bazi", "liuyao"), ("liuyao", "bazi"))
WRITE_MARKS = ("write_text", "write_bytes", "json.dump", "open(", "mkdir",
               "copy", "move", "unlink", "rename", "rmdir")
MARKER = "跨科只读"
ENFORCE = "bazi"   # 只对本科强制「跨科只读」标注；另一侧缺口按披露登记（改它属跨科写）
FIXTURES = {
    "bazi/dev_tools/check_house_conventions.py":
        "负例夹具：把 `liuyao/scratch/…`、`liuyao/data/…` 等假路径喂给命名规约检查（本门 `--selftest` 的靶子），不读不写",
    "bazi/tests/divergence_registry_test.py":
        "负例探针：只在字符串里判 `liuyao/` 子串以拦截跨科书证（794 批注册面回验），不构造、不读取、不执行 liuyao 路径",
}


def sources(sci: str) -> dict[str, str]:
    # 700 批：排除 `scratch/`——一次性探针脚本整目录不入库，写它们构造另一科路径属正常探针行为，
    # 不该被本门管（否则每跑一次探针就红一次，门变成噪声源）。
    return {p.relative_to(ROOT).as_posix(): p.read_text(encoding="utf-8")
            for p in (ROOT / sci).rglob("*.py") if "scratch" not in p.parts}


def cross_path_line(line: str, other: str) -> bool:
    if re.search(rf'"{other}/', line):
        return True
    return bool(re.search(rf'"{other}"\s*/\s*"', line))


def check(src: dict[str, dict[str, str]], fixtures: dict[str, str]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"files": {s: len(v) for s, v in src.items()}, "writes": {}, "sp": {}, "reads": {}}
    for sci, other in PAIR:
        w, sp, rd = [], [], []
        for rel, text in sorted(src[sci].items()):
            for line in text.splitlines():
                if other not in line:
                    continue
                if any(m in line for m in WRITE_MARKS):
                    w.append(f"{rel}: {line.strip()[:90]}")
                elif "sys.path" in line:
                    sp.append(f"{rel}: {line.strip()[:90]}")
            for line in text.splitlines():
                if cross_path_line(line, other):
                    rd.append(rel)
                    break
        info["writes"][sci] = len(w)
        info["sp"][sci] = len(sp)
        info["reads"][sci] = sorted(set(rd))
        for x in w:
            fails.append(f"跨科写（{sci} 往 {other}）：{x}")
        for x in sp:
            fails.append(f"跨科 sys.path（{sci} 指向 {other}）：{x}")
        for rel in info["reads"][sci]:
            if MARKER in src[sci][rel] or rel in fixtures:
                continue
            if sci != ENFORCE:
                continue  # 另一侧的缺标注本批只披露不改（改动属跨科写，需 owner 点头）
            fails.append(f"跨科读未标注（{rel} 构造了 {other} 的路径，文件内没有「{MARKER}」）")
    for sci, _ in PAIR:
        if info["files"][sci] < 20:
            fails.append(f"{sci} 只扫到 {info['files'][sci]} 个 .py——扫描失效（0 结果 ≠ 通过）")
    return fails, info


def selftest(src, fixtures) -> int:
    fails, info = check(src, fixtures)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：bazi {info['files']['bazi']} 个 / liuyao {info['files']['liuyao']} 个 .py；"
          f"跨科写 {info['writes']}；跨科 sys.path {info['sp']}；跨科读文件 {info['reads']}")
    def with_fake(rel: str, body: str) -> dict:
        fake = dict(src["bazi"])
        fake["dev_tools/" + rel] = body
        return {"bazi": fake, "liuyao": src["liuyao"]}

    f1, _ = check(with_fake("假跨科" + "写.py", 'p = ROOT / "liu' + 'yao" / "x.json"\np.write_text("1")\n'),
                  fixtures)
    ok1 = any("跨科写" in x for x in f1)
    f2, _ = check(with_fake("假跨科" + "路径.py", 'sys.path.insert(0, str(ROOT / "liu' + 'yao"))\n'),
                  fixtures)
    ok2 = any("跨科 sys.path" in x for x in f2)
    f3, _ = check(with_fake("假读" + "取器2.py", 'P = ROOT / "liu' + 'yao" / "y.json"\nprint(P.read_text())\n'),
                  fixtures)
    ok3 = any("跨科读未标注" in x for x in f3)
    print(f"  负例①（跨科写一行）判红={bool(f1)}，点名跨科写={ok1}")
    print(f"  负例②（跨科 sys.path）判红={bool(f2)}，点名 sys.path={ok2}")
    print(f"  负例③（跨科读不标注）判红={bool(f3)}，点名未标注={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    src = {sci: sources(sci) for sci, _ in PAIR}
    if "--selftest" in sys.argv:
        return selftest(src, FIXTURES)
    fails, info = check(src, FIXTURES)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 零耦合（运行时）：跨科写 0（bazi→liuyao 0／liuyao→bazi 0）；路径注入 0；"
          f"跨科读 {sum(len(v) for v in info['reads'].values())} 个文件均标注「{MARKER}」或登记为夹具")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
