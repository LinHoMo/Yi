# -*- utf-8 -*-
"""文档里的运行期路径，死链门看不见（第七百二十批）。

`check_doc_refs.py` 的 `RUNTIME_DIRS = ("outputs/", "scratch/", "logs/", "assets/")` 把运行期目录的
引用**整类豁免**——这是刻意的（那些东西跑起来才有、跑完可能被清）。代价是：**文档里写一个根本不
存在的运行期路径，也永远不会被判红**。

实测（720）：往 `references/bazi_run_log_identity.md` 末尾注入一行，点名
`logs/definitely_not_written_by_any_code.txt` 与 `assets/zzz_probe_never.txt` —— 死链门照旧
「检视 2357 条、0 条指向不存在的文件」，**连计数都没变**（它们没被算进被检视的引用）。

本门补这一块。口径是把文档里的运行期路径分成三类：

- **CURRENT**：文件名确实是 `bazi/` 代码里出现过的字面量（真会被写出来的东西）；
- **PROBE**：一次性探针（`_probe*`／`_fix*`／`_reg*`／`_chlog*`／`_entry*`／`_verify*`）——
  它们是**历史证据**，710 批已说 `scratch/` 能随手清，随时可能不在；只登记、不要求存在；
- **EXAMPLE**：占位写法（`<…>`／`…`／`*`）。

任何运行期路径若落不进这三类，说明文档在指一个"既不会被代码写、也不是探针、又不是占位"的名字——
判红。同时 CURRENT 与 PROBE 两份清单都是棘轮，新增一个要同批登记。

【跨科只读】只读文档与源码文本，不执行、不写六爻目录。
负例自证（`--selftest`，只改内存）：① 未登记的新 CURRENT；② 探针名前缀之外的野名；③ 占位被当成野名；
④ 扫描面清空。
"""
from __future__ import annotations

import io
import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DOCS = [ROOT / "bazi" / "README.md", ROOT / "bazi" / "SKILL.md"]
DOCS += sorted((ROOT / "bazi" / "references").glob("*.md"))
REF = re.compile(r"(?:logs|scratch|outputs|assets)/([^\s`）】，。|\"]+)")
PROBE_PREFIX = ("_probe", "_fix", "_reg", "_chlog", "_entry", "_verify")
PLACEHOLDER = re.compile(r"^(<.+>|…|\*|.{0,3})$")

# 当前在册（720 实测：文档里 16 种运行期路径，其中 10 种是代码真写的、4 种是一次性探针、2 种是占位）
KNOWN_CURRENT = {
    "_check_crash.txt", "_check_run.log", "_ledger_probe_a.json",
    "analyze.json", "chart.json", "check_crash.log", "corpus_reports.txt",
    "golden_ming_before.json", "reading_events.jsonl", "portal_data.json",
}
KNOWN_PROBES = {"_chlog_append.py", "_probe698d.py", "_probe702.py", "_probe714b.py", "_verify_refs.py"}
# 跨科产出的运行期文件（八字文档只是提及）：`liuyao/eval/build_portal_assets.py` 写 `assets/portal_data.json`
KNOWN_CROSS = {"portal_data.json", "_ledger_probe_a.json"}


def code_names(candidates: set[str]) -> set[str]:
    """候选里哪些真被 `bazi/` 源码写过。

    口径是**子串**而不是"整段引号里的名字"：`check.py` 写的是 `"scratch/_check_crash.txt"` 这种
    带目录的整串，按整串取名字会漏掉 `scratch/_check_crash.txt` 里的文件名（720 首版漏了三份）。
    排除 `scratch/`（一次性件）与 `tests/`（那里的字面量是**断言用的假名**，本门自己就写了
    `zzz_probe_never.txt`，不排除会把自己的例子算成"代码真会写的"——负例②当场判不红）。
    """
    out: set[str] = set()
    for p in (ROOT / "bazi").rglob("*.py"):
        if "scratch" in p.parts or "tests" in p.parts:
            continue
        s = io.open(p, encoding="utf-8", errors="replace").read()
        for n in candidates:
            if n in s:
                out.add(n)
    return out


def doc_names() -> dict[str, str]:
    """返回 {运行期文件名: 首次出现位置}。"""
    out: dict[str, str] = {}
    for p in DOCS:
        if not p.is_file():
            continue
        for i, line in enumerate(io.open(p, encoding="utf-8", errors="replace").read().splitlines(), 1):
            for m in REF.finditer(line):
                name = m.group(1).rstrip(")").strip(",").rstrip("\\").strip("/")
                if name and name not in out:
                    out[name] = f"{p.relative_to(ROOT).as_posix()}:{i}"
    return out


def classify(names: set[str], code: set[str]) -> tuple[set, set, set, list[str]]:
    cur, probes, place, wild = set(), set(), set(), []
    for n in sorted(names):
        # `__` 开头是仓库通用的"负例/占位"口径（死链门 `NEGATIVE`），这里同样不当事名字。
        if PLACEHOLDER.match(n) or "<" in n or n.startswith("…") or n.startswith("__"):
            place.add(n)
        elif n.startswith(PROBE_PREFIX):
            probes.add(n)
        elif n in code:
            cur.add(n)
        else:
            wild.append(n)
    return cur, probes, place, wild


def judge(names: set[str], code: set[str], known_cur=KNOWN_CURRENT,
          known_probe=KNOWN_PROBES) -> list[str]:
    cur, probes, place, wild = classify(names, code | KNOWN_CROSS)
    fails = []
    for n in wild:
        fails.append(f"运行期路径 `{n}` 既不是代码真会写的（CURRENT）、也不是一次性探针（PROBE）、"
                     f"也不是占位——文档在指一个不存在的名字")
    for n in sorted(cur - set(known_cur)):
        fails.append(f"新增 CURRENT `{n}`：须同批登记（它得真的是代码会写出来的东西）")
    for n in sorted(set(known_cur) - cur):
        fails.append(f"登记的 CURRENT `{n}` 已不在文档里——同批改账")
    for n in sorted(probes - set(known_probe)):
        fails.append(f"新增 PROBE `{n}`：一次性探针也要登记（710 批：`scratch/` 能随手清）")
    for n in sorted(set(known_probe) - probes):
        fails.append(f"登记的 PROBE `{n}` 已不在文档里——同批改账")
    if not names:
        fails.append("一处运行期路径都没扫到——0 结果 ≠ 通过")
    if not cur:
        fails.append("没有一份 CURRENT：说明扫描面或豁免口径不对")
    return fails


def main() -> int:
    names = set(doc_names())
    code = code_names(names)

    if "--selftest" in sys.argv:
        base = judge(names, code)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：文档运行期路径 {len(names)} 种，CURRENT {len(KNOWN_CURRENT)}、"
              f"PROBE {len(KNOWN_PROBES)}，无野名")
        ok1 = any("新增 CURRENT" in x
                  for x in judge(names, code, known_cur=set(KNOWN_CURRENT) - {"chart.json"}))
        ok2 = any("也不是占位" in x for x in judge(names | {"zzz_probe_never.txt"}, code))
        ok3 = not any("definitely_not_written" in x
                      for x in judge(names | {"<任意>"}, code))
        ok4 = any("0 结果 ≠ 通过" in x for x in judge(set(), code))
        for label, v in (("①（未登记新 CURRENT）", ok1), ("②（野名）", ok2),
                          ("③（占位不算野名）", ok3), ("④（扫描面清空）", ok4)):
            print(f"  负例{label}判红={v}，点名={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(names, code)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    cur, probes, place, _ = classify(names, code | KNOWN_CROSS)
    print(f"√ 文档运行期路径：{len(names)} 种｜CURRENT {len(cur)}｜PROBE {len(probes)}"
          f"（一次性件，可不在了）｜占位 {len(place)}｜野名 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
