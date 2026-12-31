"""合成穷举六爻动静组合，量化默认引擎的条件方差与主断互换。"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import fmean, pvariance
import sys
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
QUESTION = "客户会回款吗"
DATES = ("2026-06-14 12:00", "2026-06-15 12:00")
CAP_RULE = "liuyao.yongshen_ke_yougen_chongjie"
MASKS = range(64)
LIMITS = ("本卦等权，卦内六个动静位独立等权。主断的未定与受限端点不参加方向比较。"
          "配对共享端点。结果仅描述这两个时点和同一问法的程序响应，不代表现实频率、命中率或因果效应。")


class Point(NamedTuple):
    score: float
    sign: int | None = None
    capped: bool = False
    restrained: bool = False


def require(ok, message):
    if not ok:
        raise ValueError(message)


def effects(groups):
    """先按本卦求各方差贡献，再将等权平均贡献除以等权平均组内总体方差。"""
    require(len(groups) == 64, "本卦数须为 64")
    for name, grid in groups.items():
        require(grid.keys() == set(MASKS), f"{name} 动静掩码缺格或越界")
        require(all(type(p.score) in (float, int) and math.isfinite(p.score) for p in grid.values()),
                f"{name} 得分缺失或非有限数")
    variance = fmean(pvariance(p.score for p in grid.values()) for grid in groups.values())
    lines = []
    for i in range(6):
        # 每个本卦内先平均静动差再平方，避免不同本卦的正负差互相抵消。
        bit = 1 << i
        first, total = [], []
        comparable = changed = reversed_count = 0
        for grid in groups.values():
            diffs = []
            for mask in MASKS:
                if mask & bit:
                    continue
                a, b = grid[mask], grid[mask | bit]
                diffs.append(b.score - a.score)
                if a.sign is not None and b.sign is not None:
                    comparable += 1
                    changed += a.sign != b.sign
                    reversed_count += a.sign * b.sign == -1
            # 成对覆盖其余五位的全部组合，配对差的均值即动、静两组均值之差。
            first.append(fmean(diffs)**2 / 4)
            total.append(fmean(x*x for x in diffs) / 4)
        main, whole = fmean(first), fmean(total)
        lines.append(dict(position=i+1, pairs=64*32, comparable=comparable, changed=changed,
                          reversed=reversed_count, first_variance=main, total_variance=whole,
                          first=main/variance if variance else None,
                          total=whole/variance if variance else None))
    first_sum = math.fsum(r["first"] for r in lines) if variance else None
    total_sum = math.fsum(r["total"] for r in lines) if variance else None
    if variance:
        require(first_sum <= 1 + 1e-12 and total_sum >= 1 - 1e-12, "条件方差分解不符")
    counts = {k: sum(row[k] for row in lines) for k in ("pairs", "comparable", "changed", "reversed")}
    points = [p for group in groups.values() for p in group.values()]
    return dict(charts=len(points), groups=len(groups), variance=variance, lines=lines, **counts,
                first_sum=first_sum, total_sum=total_sum,
                interaction=max(0.0, 1-first_sum) if variance else None,
                capped=sum(p.capped for p in points), all_restrained=sum(p.restrained for p in points),
                capped_all_restrained=sum(p.capped and p.restrained for p in points))


def sign(answer):
    value = answer["conclusion"]["方向"]
    if value in (None, "", "未定", "不适用") or any(r["stage"] == "限制" for r in answer["rule_trace"]):
        return None
    return 1 if "吉" in value else -1 if "凶" in value or value == "平/不利" else 0


def guard(event, args):
    if event == "open" and isinstance(args[0], (str, bytes)):
        # 按目录分量检查，兼容相对路径、两种分隔符与字节路径。
        parts = os.fsdecode(args[0]).casefold().replace("\\", "/").split("/")
        if {"cases", "feedback", "logs", "out"}.intersection(parts) or parts[-1].startswith("case_library."):
            raise RuntimeError("合成研究禁止读取案例或实际记录")


def run(instant):
    sys.dont_write_bytecode = True
    sys.addaudithook(guard)
    sys.path.insert(0, str(ROOT / "liuyao/scripts"))
    from chart import chart
    from analyze import analyze, DEFAULT_PROFILE
    import rule_engine

    rule_file = Path(rule_engine.__file__)
    digest = hashlib.sha256(rule_file.read_bytes()).hexdigest()
    groups = {}
    for original in MASKS:
        grid = {}
        for mask in MASKS:
            # 位 0 为初爻。阳静 7 → 阳动 9，阴静 8 → 阴动 6。
            digits = [("79" if original & (1 << i) else "86")[(mask >> i) & 1] for i in range(6)]
            c = chart("manual", QUESTION, yao=",".join(digits), datetime_str=instant)
            name = c["original_hexagram"]["name"]
            if mask == 0:
                require(name not in groups, "本卦重复")
                groups[name] = grid
            require(groups.get(name) is grid, "动静翻转改变了本卦")
            answer = analyze(c)
            require(answer["profile"]["id"] == DEFAULT_PROFILE, "默认口径不符")
            chain = answer["thinking_chain"]
            details = chain["step4_change_analysis"]["details"]
            require(sorted(r["position"] for r in details) == [i+1 for i in range(6) if mask & (1 << i)],
                    "动爻位置与掩码不符")
            attackers = [r for r in details if r["line_role"] == "忌神"]
            restrained = bool(attackers) and all(r.get("ji_restraint") for r in attackers)
            changed = chain["step5_synthesis"].get("verdict_change") or {}
            grid[mask] = Point(answer["conclusion"]["最终得分"], sign(answer),
                               changed.get("rule_id") == CAP_RULE, restrained)
    require(hashlib.sha256(rule_file.read_bytes()).hexdigest() == digest, "运行期间规则实现有变")
    return dict(instant=instant, profile=DEFAULT_PROFILE, rule_engine_sha256=digest, **effects(groups))


def selftest():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as temp:
        for folder in ("logs", "out", "feedback", "cases"):
            probe = Path(temp) / folder / "_no_such_probe"
            for path in (str(probe), os.fsencode(probe)):
                try:
                    guard("open", (path,))
                except RuntimeError:
                    continue
                raise ValueError("未拦截非合成资料")
        guard("open", (str(Path(temp) / "catalogs" / "rules.json"),))
    def grid(fn):
        return {g: {m: Point(fn(g, m)) for m in MASKS} for g in MASKS}

    # 半数本卦的初爻取反，另置本卦偏移，检验先按本卦计算条件效应。
    add = effects(grid(lambda g, m: 10*g + (-1)**g*(m & 1) + (m & 2)))
    require(add["variance"] == 1.25 and add["interaction"] == 0 and
            all([r[k] for r in add["lines"]] == [0.2, 0.8, 0, 0, 0, 0] for k in ("first", "total")),
            "纯加性校验失败")
    xor = effects(grid(lambda g, m: (m & 1) ^ ((m >> 1) & 1)))
    require(xor["variance"] == 0.25 and xor["interaction"] == 1 and
            [r["total"] for r in xor["lines"]] == [1, 1, 0, 0, 0, 0], "纯交互校验失败")
    flat = grid(lambda g, m: g)
    z = effects(flat)
    require(z["variance"] == 0 and z["interaction"] is None and
            all(r["first"] is r["total"] is None for r in z["lines"]), "零方差校验失败")
    flat[0].pop(1)
    try:
        effects(flat)
    except ValueError as exc:
        require("缺格" in str(exc), "未定位缺格")
    else:
        raise ValueError("缺格未被拒绝")
    return {"selftest": "ok", "checks": ["纯加性", "纯交互", "零方差", "缺格拒绝"]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--selftest", action="store_true", help="仅运行内存正反例，不载入引擎")
    ap.add_argument("--json", action="store_true", help="输出机器可读结果")
    args = ap.parse_args()
    if args.selftest:
        result = selftest()
        print(json.dumps(result, ensure_ascii=False) if args.json else "通过 " + "、".join(result["checks"]))
        return 0
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(run, DATES))
    require(len({r["rule_engine_sha256"] for r in rows}) == 1, "两时点规则实现不一致")
    if args.json:
        print(json.dumps(dict(question=QUESTION, rule_id=CAP_RULE, results=rows, limits=LIMITS),
                         ensure_ascii=False, allow_nan=False))
        return 0
    print(QUESTION, LIMITS)
    for row in rows:
        print(row["instant"], row["profile"], row["charts"], "盘，本卦内平均总体方差", row["variance"])
        print("爻位 一阶 总效应 方向变化 吉凶互换 可比配对")
        for line in row["lines"]:
            print(*(line[k] for k in ("position", "first", "total", "changed", "reversed", "comparable")))
        print("一阶和", row["first_sum"], "总效应和", row["total_sum"], "二阶及以上交互份额", row["interaction"])
        print("主断方向变化", row["changed"], "其中吉凶互换", row["reversed"], "可比", row["comparable"], "/", row["pairs"])
        print("动克有根待冲解实际改判", row["capped"], "盘。明动忌神全受制", row["all_restrained"],
              "盘，其中仍由该规则改判", row["capped_all_restrained"], "盘")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    raise SystemExit(main())
