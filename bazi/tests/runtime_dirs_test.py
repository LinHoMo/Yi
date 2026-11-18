# -*- utf-8 -*-
"""运行期输出区 `outputs/`／`logs/`／`assets/`：三界之外的第四界（第六百八十八批）。

683–687 五批钉住了三类落点：`data/cache/`（可重生）、`scratch/`（工作目录）、`docs/`（留存样例）。
还剩一类没门——**运行期输出区**：`outputs/`（报告）、`logs/`（事件日志）、`assets/`（门户产物）。
它们与前三者的区别是：**由产品路径在运行时创建**，仓库里通常一个文件都没有（实测 `bazi/` 下三者皆不存在），
但 `.gitignore` 必须预先把它们挡住，否则第一次真跑就会把产物扫进版本库。

四条判据：

  ① `.gitignore` 必须有无锚定的 `outputs/` 与 `logs/`——两科通用，第一次运行就会生成；
  ② 生产代码里构造这三个目录路径的模块必须登记在 `TOUCH`（附角色），新器偷偷往运行期目录落文件即红；
  ③ 角色含"读"的必须同文件有 `.exists(`／`is_file(` 兜底，**或**能现场生成（`mkdir`／`write_text`）；
  ④ **跨门一致**：死链门的 `RUNTIME_DIRS`（文档里指向这些目录的路径按"运行期"豁免，不判死链）里
     每个条目，`.gitignore` 里都必须至少有一条规则覆盖它的名字——否则"文档写了不判红、文件却不入库"，
     等于文档可以引用一个永远不会存在的东西。

负例自证（`--selftest`，只改内存）：① 抹掉 `outputs/` 那行；② 塞未登记却写 `logs/` 的假器；
③ 往 `RUNTIME_DIRS` 里加一个 `.gitignore` 没覆盖的目录。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"
DOCGATE = DISC / "dev_tools" / "check_doc_refs.py"

TOUCH = {
    # 740 批补登记：727 批给 check.py 加了崩栈第三处留存 `logs/check_crash.log`，
    # 但 TOUCH 没跟上——本门从 727 起就是红的，只因它挂在 bridge 名单（pytest 跑），
    # 而本机无 pytest、check.py 又不跑它，红了 13 批没人知道。
    "dev_tools/check.py": "写：`logs/check_crash.log`（崩栈第三处留存，727 批加；上限 64KB、块边界 `# ---`）",
    "dev_tools/feedback_store.py": "写：`logs/reading_events.jsonl`（反馈事件流默认落盘路径，可 `--path` 覆盖）",
    "dev_tools/check_feedback.py": "读：`logs/reading_events.jsonl`（只读回验，`_digest` 里带 `.exists` 兜底）",
}
DIRS = ("outputs", "logs", "assets")
READ_ROLES = {"读", "写＋读"}


VANISHED: list[str] = []   # 740 批：读取时已消失的件（只报 NOTE，不判红）


def modules() -> dict[str, str]:
    out = {}
    # 740 批：先按路径筛、再读。739 那类"惰性遍历 + 裸读"在自检夹具的建删窗口里会崩；
    # 这里同样加 `OSError` 兜底并记进 `VANISHED`（跳过要留痕，不许静默）。
    for p in DISC.rglob("*.py"):
        rel = p.relative_to(DISC).as_posix()
        if "scratch" in p.parts or rel.startswith("tests/"):
            continue  # 测试自身会写这些名字做负例，不算生产写方
        try:
            t = p.read_text(encoding="utf-8")
        except OSError:
            VANISHED.append(rel)
            continue
        if any(re.search(rf'"{d}"', t) for d in DIRS):
            out[f"bazi/{rel}"] = t
    return out


def runtime_dirs() -> list[str]:
    t = DOCGATE.read_text(encoding="utf-8")
    m = re.search(r"RUNTIME_DIRS\s*=\s*\(([^)]*)\)", t)
    return re.findall(r'"([^"]+)"', m.group(1)) if m else []


def check(gitignore: str, mods: dict[str, str], touch: dict[str, str],
          rt: list[str], present: set[str]) -> tuple[list[str], dict]:
    fails: list[str] = []
    info = {"mods": len(mods), "rt": len(rt), "present": sorted(present)}
    for d in ("outputs", "logs"):
        if not re.search(rf"^{d}/\s*$", gitignore, re.M):
            fails.append(f"`.gitignore` 里没有无锚定的 `{d}/`——第一次运行就会把 {d} 扫进版本库")
    if len(mods) < 1:
        fails.append("没扫到构造运行期目录路径的生产模块——扫描失效（0 结果 ≠ 通过）")
    for rel, src in sorted(mods.items()):
        short = rel[len("bazi/"):]
        if short not in touch:
            fails.append(f"`{rel}` 构造了运行期目录路径却没登记在 `TOUCH`——写方须先登记用途")
            continue
        role = touch[short].split("：")[0]
        if role in READ_ROLES:
            guarded = ".exists(" in src or "is_file(" in src
            makes_it = "mkdir(" in src or "write_text(" in src
            if not (guarded or makes_it):
                fails.append(f"`{rel}` 读运行期目录却无兜底、也不能现场生成——目录可能根本不存在")
    if not rt:
        fails.append("没能从死链门解析出 `RUNTIME_DIRS`——跨门一致性判据失效")
    for d in rt:
        name = d.rstrip("/")
        if not re.search(rf"{re.escape(name)}/", gitignore):
            fails.append(f"死链门把 `{d}` 当运行期目录豁免，但 `.gitignore` 没有任何规则覆盖 `{name}`——"
                         f"文档可引用、文件却永不存在")
    return fails, info


def selftest(gitignore, mods, touch, rt, present) -> int:
    fails, info = check(gitignore, mods, touch, rt, present)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：生产模块 {info['mods']} 个构造运行期路径；死链门豁免 {info['rt']} 个目录；"
          f"在盘目录 {info['present'] or '无（符合预期：运行期才创建）'}")
    g1 = re.sub(r"^outputs/\s*\n", "", gitignore, flags=re.M)
    f1, _ = check(g1, mods, touch, rt, present)
    ok1 = any("没有无锚定的 `outputs/`" in x for x in f1)
    fake = dict(mods)
    fake["bazi/dev_tools/" + "假日志写方.py"] = ('LOG = ROOT / "logs" / "x.jsonl"\nLOG.write_text("1")\n')
    f2, _ = check(gitignore, fake, touch, rt, present)
    ok2 = any("没登记在 `TOUCH`" in x for x in f2)
    f3, _ = check(gitignore, mods, touch, rt + ["reports/"], present)
    ok3 = any("永不存在" in x for x in f3)
    print(f"  负例①（抹掉 `outputs/`）判红={bool(f1)}，点名={ok1}")
    print(f"  负例②（未登记却写 logs）判红={bool(f2)}，点名未登记={ok2}")
    print(f"  负例③（豁免一个 gitignore 没覆盖的目录）判红={bool(f3)}，点名口径分歧={ok3}")
    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    gi = (ROOT / ".gitignore").read_text(encoding="utf-8")
    mods, rt = modules(), runtime_dirs()
    present = {d for d in DIRS if (DISC / d).exists()}
    if "--selftest" in sys.argv:
        return selftest(gi, mods, TOUCH, rt, present)
    fails, info = check(gi, mods, TOUCH, rt, present)
    for f in fails:
        print("×", f)
    if VANISHED:
        # 740 批：跳过必须留痕，否则"修崩"就成了"修成静默"。
        print(f"  NOTE 读取时已消失 {len(VANISHED)} 份（自检夹具建删窗口；不影响结论）："
              + "、".join(VANISHED[:3]) + ("…" if len(VANISHED) > 3 else ""))
    if fails:
        return 1
    print(f"√ 运行期输出区：`outputs/`／`logs/` 已忽略；{info['mods']} 个生产模块构造其路径且全部登记；"
          f"死链门豁免的 {info['rt']} 个目录都有 ignore 规则覆盖；在盘 {info['present'] or '无'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
