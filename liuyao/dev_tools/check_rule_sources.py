"""压档规则书源指针可解析（六爻）。681 批。

背景：`rules/registry.json` 的 21 条 cap 规则各带 `source.locator`，其中两条
曾是坏指针——`shi_huitou_sheng_yuepo` 指到 L222（六十四卦宫表）、`shi_hua_ke_wang`
写成「zengshan_buyi_dz.dz.txt:谒贵章」（章名而非行号，机械不可解析）。坏指针
不改变判向，所以分数、七片、金标准全绿也发现不了它——只有逐条回读底本才会露。

本门判据（全部为正面断言）：
1. 每条规则必须有 `source.book` 与 `source.locator`；
2. locator 形如 `<文件>:<行号>`，行号为十进制整数；
3. 文件必须存在于 `data/sources/`；
4. 行号必须在 `1..总行数` 之内，且该行非空（防空行指针）。

**能力边界（照实写）**：本门只能拦「章名／缺字段／文件不存在／行号越界／空行」五类
**形式坏**，拦不住**语义坏**——比如把指针落在 `:222`（L222 恰好是六十四卦宫表：行
存在、非空、格式正确）。语义坏只能由人工逐条回读底本抓，681 批就是这样读出来并
修了两条（见 `docs/CHANGELOG.md` 同批）。
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "rules" / "registry.json"
SOURCES = ROOT / "data" / "sources"
LOC = re.compile(r"^(?P<fn>[^:]+\.[A-Za-z0-9]+):(?P<ln>\d+)$")


def check_registry(path: Path = REGISTRY, sources: Path = SOURCES) -> list[str]:
    problems: list[str] = []
    doc = json.loads(path.read_text(encoding="utf-8"))
    rules = doc.get("rules") or []
    if not rules:
        return ["registry.json 里 rules 为空——不是「无需校验」，是读错了文件"]
    for r in rules:
        rid = r.get("rule_id") or "<无 rule_id>"
        s = r.get("source") or {}
        book, loc = s.get("book"), s.get("locator")
        if not book:
            problems.append(f"{rid}：缺 source.book")
        if not loc:
            problems.append(f"{rid}：缺 source.locator")
            continue
        m = LOC.match(str(loc))
        if not m:
            problems.append(f"{rid}：locator 不可解析（须写 <文件>:<行号>）：{loc}")
            continue
        f = sources / m.group("fn")
        if not f.exists():
            problems.append(f"{rid}：书源文件不存在 {m.group('fn')}")
            continue
        text = io.open(f, encoding="utf-8").read().splitlines()
        n = int(m.group("ln"))
        if not (1 <= n <= len(text)):
            problems.append(f"{rid}：行号越界 {n}（文件共 {len(text)} 行）")
            continue
        if not text[n - 1].strip():
            problems.append(f"{rid}：第 {n} 行是空行，指针落空")
    return problems


def main(argv=None) -> int:
    # [20] CLI 编码红线：中文入口自带 UTF-8 守卫（cp936 控制台下产物须可读）
    for _s in (sys.stdout, sys.stderr):
        try:
            _s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="压档规则书源指针可解析（[48]）")
    ap.add_argument("--selftest", action="store_true", help="负例自证：坏指针必须被判红")
    a = ap.parse_args(argv)
    if a.selftest:
        # 三类坏指针各造一个临时 registry 副本，实跑检查函数（不放宽到只看正则）
        import tempfile
        base = json.loads(REGISTRY.read_text(encoding="utf-8"))
        rules = base.get("rules") or []
        if not rules:
            print("selftest：registry 无规则，无法自证")
            return 1
        cases = [
            ("章名而非行号", "zengshan_buyi_dz.dz.txt:谒贵章"),
            ("行号越界", "zengshan_buyi_dz.dz.txt:999999"),
            ("文件不存在", "__no_such_source.txt:1"),
        ]
        ok = True
        with tempfile.TemporaryDirectory() as td:
            for label, loc in cases:
                probe = dict(rules[0])
                probe["source"] = {"book": "增删卜易", "locator": loc}
                tmp = dict(base)
                tmp["rules"] = [probe]
                p = Path(td) / "registry.json"
                io.open(p, "w", encoding="utf-8", newline="\n").write(
                    json.dumps(tmp, ensure_ascii=False))
                got = check_registry(p, SOURCES)
                if not got:
                    print(f"selftest：{label} 未被判红（门失效）")
                    ok = False
        if not ok:
            return 1
        print(f"√ selftest：三类坏指针全部判红（{len(cases)}/{len(cases)}）")
        return 0
    problems = check_registry()
    if problems:
        print(f"× 压档规则书源指针不可解析 {len(problems)} 条：")
        for p in problems:
            print("  ·", p)
        return 1
    n = len(json.loads(REGISTRY.read_text(encoding="utf-8")).get("rules") or [])
    print(f"√ 压档规则书源指针：{n} 条全部可解析且行号在界内")
    return 0


if __name__ == "__main__":
    sys.exit(main())
