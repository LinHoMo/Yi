# -*- utf-8 -*-
"""references 文档三向对账：实存 ↔ README 索引 ↔ SKILL 索引（第六百七十批）。

`bazi/references/*.md` 是学科的知识面（读法、口径、取证台账），入口侧两张表——`README.md`（贡献者视角）
与 `SKILL.md`（调用者视角，行里还带「何时问」列）——各自列一份索引。两张表长期只增不减、靠手写维护，
于是有两种静默失效：**新写的文档没人登记**（写了等于没写，任何人翻索引都找不到它）、
**登记的路径不存在**（死指针，本该由死链门抓，但索引行是表格里的反引号串，容易被同一行的其它措辞带过）。

本门判四条：
  1. README 的 `references/*.md` 引用集、SKILL 的同集合，**都必须等于** `references/` 实存集合（三向相等）；
  2. 不得有幽灵项（登记了但盘上没有）；
  3. 不得有 `EXEMPT_FROM_INDEX` 之外的漏登记项；该集合当前为空，只为将来「确有不该公开索引的文档」留位；
  4. 计数非零（实存 ≥ 50、两表各 ≥ 50），防「扫了 0 份文件」式假绿。

负例自证（--selftest，只改内存）：① 从 README 删一行 → 点名 README 漏登记；② 往 SKILL 塞一个不存在的
`references/__no_such__doc.md` → 点名幽灵；③ 从 SKILL 删一行 → 点名 SKILL 漏登记。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "bazi" / "references"
CITE = re.compile(r"references/[A-Za-z0-9_\-\u4e00-\u9fff]+\.md")
EXEMPT_FROM_INDEX: set[str] = set()


def cited(text: str) -> set[str]:
    return {m.split("/")[-1] for m in CITE.findall(text)}


def check(readme: str, skill: str, on_disk: set[str]) -> tuple[list[str], dict]:
    fails = []
    r = cited(readme)
    k = cited(skill)
    info = {"disk": len(on_disk), "readme": len(r), "skill": len(k)}
    if len(on_disk) < 50:
        fails.append(f"references 只扫到 {len(on_disk)} 份 .md——0 结果 ≠ 通过")
    if len(r) < 50 or len(k) < 50:
        fails.append(f"索引识别量异常：README {len(r)}／SKILL {len(k)}（应 ≥ 50）")
    for label, got in (("README", r), ("SKILL", k)):
        ghost = sorted(got - on_disk)
        if ghost:
            fails.append(f"{label} 登记了盘上不存在的 references 文档：{ghost}")
        miss = sorted(on_disk - got - EXEMPT_FROM_INDEX)
        if miss:
            fails.append(f"{label} 漏登记（文档写了但索引查不到）：{miss}")
    if r != k:
        only_r = sorted(r - k)
        only_k = sorted(k - r)
        fails.append(f"两张索引不对应：仅 README {only_r}／仅 SKILL {only_k}")
    return fails, info


def selftest(readme: str, skill: str, on_disk: set[str]) -> int:
    fails, info = check(readme, skill, on_disk)
    if fails:
        print("✗ 正例未过，先补索引")
        for f in fails:
            print("  ", f)
        return 1
    victim = sorted(cited(readme))[0]
    f1, _ = check("\n".join(l for l in readme.splitlines() if f"references/{victim}" not in l), skill, on_disk)
    ok1 = any("README 漏登记" in x for x in f1)
    f2, _ = check(readme, skill + "\n| `references/__no_such__doc.md` | 幽灵 | 幽灵 |\n", on_disk)
    ok2 = any("盘上不存在" in x for x in f2)
    victim2 = sorted(cited(skill))[0]
    f3, _ = check(readme, "\n".join(l for l in skill.splitlines() if f"references/{victim2}" not in l), on_disk)
    ok3 = any("SKILL 漏登记" in x for x in f3)
    print(f"  负例①（README 删 `{victim}` 那行）判红={bool(f1)}，点名 README 漏登记={ok1}")
    print(f"  负例②（SKILL 塞幽灵路径）判红={bool(f2)}，点名盘上不存在={ok2}")
    print(f"  负例③（SKILL 删 `{victim2}` 那行）判红={bool(f3)}，点名 SKILL 漏登记={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红：' if ok else '× 负例自证未过：'}"
          f"实存 {info['disk']}／README {info['readme']}／SKILL {info['skill']}")
    return 0 if ok else 1


def main() -> int:
    on_disk = {p.name for p in REFS.glob("*.md")}
    readme = (ROOT / "bazi" / "README.md").read_text(encoding="utf-8")
    skill = (ROOT / "bazi" / "SKILL.md").read_text(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest(readme, skill, on_disk)
    fails, info = check(readme, skill, on_disk)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ references 三向对账：实存 {info['disk']} 份 ＝ README {info['readme']} 条 ＝ SKILL {info['skill']} 条"
          f"（无漏登记、无幽灵项）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
