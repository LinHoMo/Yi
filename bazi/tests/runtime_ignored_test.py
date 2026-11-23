# -*- utf-8 -*-
"""运行期文件一个都不许进版本库（第七百二十四批）。

722／723 把 7 对运行期路径与读点钉住了。这一批补最后一段：**它们必须真的被 git 忽略**。

这不是空话：`.gitignore` 的 `logs/` 与 `scratch/` 是**无斜杠锚定**的写法（同时覆盖仓库根与两科内部），
而缓存走 `**/data/cache/`。任何一条被改成锚定写法（`/logs/`、`bazi/logs/`），对应文件就会以
"未跟踪"身份躺在工作树里——重一点的崩栈留档（100 KB 级）会直接变成待提交的脏文件，
而门禁只看"文件在不在"，不会喊。

实测（724，`git check-ignore -v`；792 批三层子目录化后行号重核）：运行期路径全部被忽略，规则分别是
`.gitignore:9:logs/`、`.gitignore:10:scratch/`、`.gitignore:24:**/data/cache/`；
另锚定 L2/L3 生成物目录 `.gitignore:18:/dist/`、`.gitignore:19:/workspace/`（根锚定，非通配）。

本门**不依赖 git 二进制**（门禁要在无 PATH 的机器上也跑得动）：直接按 `.gitignore` 的行读规则，
用与 git 同口径的"无锚定目录名 = 任意层同名目录"匹配，再核对登记的规则行号。

负例自证（`--selftest`，只改内存）：① 删掉一条规则；② 多出一条没被覆盖的运行期路径；
③ 规则行号漂移；④ 规则改成锚定写法。
"""
from __future__ import annotations

import io
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
GI = ROOT / ".gitignore"

# 登记：规则行号 → 规则原文（724 实测；792 批三层子目录化后行号漂移重核）
KNOWN_RULES = {
    9: "logs/",
    10: "scratch/",
    18: "/dist/",
    19: "/workspace/",
    24: "**/data/cache/",
}
# 登记：运行期路径 → 覆盖它的规则原文
# 清单用**学科内相对写法**（721 批的口径）：带 `bazi/` 前缀会被死链门当真路径校验，
# 而运行期件清一次 `scratch/` 就没了——第一版写成 `bazi/scratch/…`，当场被死链门抓两条。
KNOWN_PATHS = {
    "scratch/_check_run.log": "scratch/",
    "scratch/analyze.json": "scratch/",
    "scratch/corpus_reports.txt": "scratch/",
    "scratch/golden_ming_before.json": "scratch/",
    "scratch/_check_crash.txt": "scratch/",
    "logs/check_crash.log": "logs/",
    "logs/reading_events.jsonl": "logs/",
    "data/cache/eval_all.json": "**/data/cache/",
}


def rules(text: str) -> dict[int, str]:
    """读 `.gitignore`：行号 → 规则（去注释、去空行、去行尾空格）。"""
    out: dict[int, str] = {}
    for i, line in enumerate(text.splitlines(), 1):
        s = line.strip()
        if not s or s.startswith("#") or s.startswith("!"):
            continue
        out[i] = s
    return out


def covers(rule: str, path: str) -> bool:
    """与 git 同口径的简化匹配：无前导斜杠的目录规则＝任意层同名目录。"""
    if rule.startswith("/"):
        return path.lstrip("./").startswith(rule.lstrip("/").rstrip("/") + "/")
    if rule.startswith("**/"):
        tail = rule[3:].rstrip("/")
        return ("/" + path + "/").find("/" + tail + "/") >= 0
    if rule.endswith("/"):
        seg = rule.rstrip("/")
        return any(part == seg for part in path.split("/")[:-1])
    return path.split("/")[-1] == rule


def judge(gl: dict[int, str], paths: dict[str, str], known_rules=None,
          known_paths=None) -> list[str]:
    """`paths` 就是要核的清单（负例靠往里塞一条来测），`known_*` 只用来读登记值。"""
    known_rules = KNOWN_RULES if known_rules is None else known_rules
    known_paths = KNOWN_PATHS if known_paths is None else known_paths
    fails = []
    for ln, rule in sorted(known_rules.items()):
        got = gl.get(ln)
        if got != rule:
            fails.append(f"`.gitignore` 第 {ln} 行应为 `{rule}`，实为 `{got}`——"
                         f"规则位置变了，覆盖率要重核")
    for p, rule in sorted(paths.items()):
        if rule not in gl.values():
            fails.append(f"运行期路径 `{p}` 依赖的规则 `{rule}` 不在 `.gitignore` 里了")
        elif not covers(rule, p):
            fails.append(f"规则 `{rule}` 在 git 口径下盖不住 `{p}`——它会被当成待提交文件")
    for p in sorted((ROOT / "bazi").rglob("*")):
        if not p.is_file() or "scratch" in p.parts or "cache" in p.parts:
            continue
        rel = p.relative_to(ROOT / "bazi").as_posix()   # 与登记表同一口径：学科内相对
        if any(part == "logs" for part in p.parts) and rel not in known_paths:
            fails.append(f"`bazi/logs/` 下出现未登记文件 `{rel}`——运行期目录不许有未登记成员")
    if not gl:
        fails.append("`.gitignore` 里一条规则都没读到——0 结果 ≠ 通过")
    return fails


def main() -> int:
    gl = rules(io.open(GI, encoding="utf-8", errors="replace").read())

    if "--selftest" in sys.argv:
        base = judge(gl, KNOWN_PATHS)
        if base:
            print("✗ 正例未过：")
            for f in base:
                print("  ", f)
            return 1
        print(f"  正例：{len(gl)} 条规则｜8 条运行期路径全部被覆盖")
        g1 = {k: v for k, v in gl.items() if v != "scratch/"}
        f1 = judge(g1, KNOWN_PATHS)
        f2 = judge(gl, dict(KNOWN_PATHS, **{"scratch/zz_new.json": "nope/"}))
        g3 = dict(gl); g3[10] = "x/"
        f3 = judge(g3, KNOWN_PATHS)
        g4 = dict(gl); g4[9] = "/logs/"
        f4 = judge(g4, KNOWN_PATHS)
        ok1 = any("不在 `.gitignore` 里了" in x for x in f1)
        ok2 = any("依赖的规则 `nope/`" in x for x in f2)
        ok3 = any("第 10 行应为" in x for x in f3)
        ok4 = any("盖不住" in x or "第 9 行应为" in x for x in f4)
        for label, v in (("①（删一条规则）", ok1), ("②（多出未覆盖路径）", ok2),
                          ("③（规则行号漂移）", ok3), ("④（改成锚定写法）", ok4)):
            print(f"  负例{label}判红={v}")
        ok = all((ok1, ok2, ok3, ok4))
        print(f"[selftest] {'√ 四个负例都判红' if ok else '× 负例自证未过'}")
        return 0 if ok else 1

    fails = judge(gl, KNOWN_PATHS)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    rule_lines = "／".join(map(str, sorted(KNOWN_RULES)))
    print(f"√ 运行期文件全被忽略：{len(KNOWN_PATHS)} 条路径｜规则行 {rule_lines} 在位｜"
          f"`bazi/logs/` 无未登记成员")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
