# -*- utf-8 -*-
"""案例库第五族锚：「论X（三Y）」＝《穷通宝鉴》的三季段章节，且须与案例四柱三向一致（第六百六十一批）。

为什么需要它：648 例里有 **59 例**的 `location` 写成 `论甲（三春）` 这种形态（全属《穷通宝鉴》）。
此前**没有任何门**核过它：既没核这把锚指向书里哪一节，也没核它与案例四柱对不对得上。
本批实测发现 **8 例季段错标**（`论戊（三冬）` 等，引文其实在「三春戊土」「三夏甲木」「三秋乙木」节内），已逐例改到引文实际所在节。

判据（59 例，三向同时成立）：
  1. **锚 ↔ 书**：把 `source_quote` 归一后在《穷通宝鉴》wikitext 里全量定位，
     每一处命中所在的「三季段」标题（`=== 三春甲木 ===` 这种，全书 40 个＝10 干 × 4 季）
     都必须是 `论<干>（三<季>）` 里写的那一格；
  2. **锚 ↔ 日干**：案例四柱的日干必须等于锚里的干（有 `pillars.day` 就用它，只有 `datetime` 就用内核
     `ganzhi_calendar.ganzhi_of()` 反算——机械运算归代码）；
  3. **锚 ↔ 月支**：月支必须落在该季的三支内（春寅卯辰／夏巳午未／秋申酉戌／冬亥子丑），
     月令≠月支的老坑按「正月建寅」口径处理。

负例自证（--selftest，只改内存）：① 把 `MT001` 的季段改成「三夏」→ 锚与书节不符，判红；
② 把 `MT001` 的 datetime 挪到 6 月 → 月支不在该季，判红；③ 把 `MT017`（书中带明写四柱）的月支
从「壬辰」改成「壬戌」→ 月支不在该季，判红。
"""
from __future__ import annotations

import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DISC / "core"))
from yishu_core import ganzhi_calendar as gc  # noqa: E402

WI = DISC / "data" / "sources" / "qiong-tong-bao-jian.wikitext.txt"
CASES = DISC / "data" / "cases"

SEASON_OF = {"三春": "寅卯辰", "三夏": "巳午未", "三秋": "申酉戌", "三冬": "亥子丑"}
LOC = re.compile(r"论([甲乙丙丁戊己庚辛壬癸])（(三[春夏秋冬])）")
SECTION = re.compile(r"^=+\s*(三[春夏秋冬])([甲乙丙丁戊己庚辛壬癸])[木火土金水]\s*=+$")
DROP = set("""'{}|[]*_　 ・，。、；：！？「」『』（）()《》—…．.\n\r\t""")


def _norm(s: str) -> str:
    return "".join(ch for ch in s if ch not in DROP)


def _load():
    lines = WI.read_text(encoding="utf-8", errors="replace").splitlines()
    secs = []
    for i, line in enumerate(lines):
        m = SECTION.match(line.strip())
        if m:
            secs.append((i + 1, m.group(2), m.group(1)))      # (行号, 干, 三季段)
    cases = []
    for p in sorted(CASES.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        items = obj if isinstance(obj, list) else (obj.get("cases") or [])
        for c in items:
            if not (isinstance(c, dict) and c.get("id")):
                continue
            loc = str(c.get("location") or "").strip()
            m = LOC.fullmatch(loc)
            if m:
                cases.append({"id": c["id"], "stem": m.group(1), "season": m.group(2),
                              "quote": str(c.get("source_quote") or ""),
                              "pillars": c.get("pillars") or {}, "file": p.name})
    return lines, secs, cases


def _sec_of(secs, ln: int):
    best = None
    for s in secs:
        if s[0] <= ln:
            best = s
        else:
            break
    return best


def check(lines, secs, cases) -> tuple[list[str], dict]:
    fails = []
    info = {"total": len(cases), "sections": len(secs), "fixed_hint": 0}
    if len(secs) != 40:
        fails.append(f"三季段标题应为 40 个（10 干 × 4 季），实得 {len(secs)}——0 结果 ≠ 通过")
    for c in cases:
        q = _norm(c["quote"])
        if not q:
            fails.append(f"{c['id']}：无 source_quote，无法证明锚指向哪一节")
            continue
        hits = [i + 1 for i, line in enumerate(lines) if q in _norm(line)]
        if not hits:
            fails.append(f"{c['id']}：引文在 {WI.name} 里找不到，锚无从回验")
            continue
        ss = {_sec_of(secs, h) for h in hits}
        wrong = [(s[1], s[2]) for s in ss if not (s and s[1] == c["stem"] and s[2] == c["season"])]
        if wrong or any(s is None for s in ss):
            fails.append(f"{c['id']}：锚「论{c['stem']}（{c['season']}）」与引文所在节 {wrong or '节外'} 不符")
            info["fixed_hint"] += 1
            continue
        pl = c["pillars"]
        if pl.get("day"):
            day_gz, month_gz = str(pl["day"]), str(pl.get("month") or "")
        elif pl.get("datetime"):
            gz = gc.ganzhi_of(datetime.strptime(str(pl["datetime"]), "%Y-%m-%d %H:%M"))
            day_gz, month_gz = gz.day_ganzhi, gz.month_ganzhi
        else:
            fails.append(f"{c['id']}：既无四柱也无 datetime，无法核日干/月支")
            continue
        if day_gz[:1] != c["stem"]:
            fails.append(f"{c['id']}：日干「{day_gz[:1]}」≠ 锚里的干「{c['stem']}」")
            continue
        if not month_gz or month_gz[1:2] not in SEASON_OF[c["season"]]:
            fails.append(f"{c['id']}：月支「{month_gz[1:2] or '空'}」不在{c['season']}"
                         f"（{SEASON_OF[c['season']]}）内——锚与盘面脱节")
    return fails, info


def selftest(lines, secs, cases) -> int:
    import copy

    fails, info = check(lines, secs, cases)
    if fails:
        print("✗ 正例未过，先修在盘数据")
        for f in fails:
            print("  ", f)
        return 1

    def mut(cid, **kw):
        cs = copy.deepcopy(cases)
        for c in cs:
            if c["id"] == cid:
                c.update(kw)
                return cs
        raise KeyError(cid)

    cs1 = mut("MT001", season="三夏")
    f1, _ = check(lines, secs, cs1)
    ok1 = any("引文所在节" in x for x in f1)

    # 1984-06-09 的日干仍为甲（甲戌日、庚午月），故只会撞「月支不在该季」这一条
    cs2 = mut("MT001", pillars={"datetime": "1984-06-09 10:00"})
    f2, _ = check(lines, secs, cs2)
    ok2 = any("不在三春" in x for x in f2)

    cs3 = mut("MT017", pillars={"year": "辛卯", "month": "壬戌", "day": "癸未", "hour": "丙辰"})
    f3, _ = check(lines, secs, cs3)
    ok3 = any("不在三春" in x for x in f3)

    print(f"  负例①（MT001 季段改成三夏）判红={bool(f1)}，点名书节={ok1}")
    print(f"  负例②（MT001 盘改 6 月）判红={bool(f2)}，点名月支={ok2}")
    print(f"  负例③（MT017 月支辰→戌）判红={bool(f3)}，点名月支={ok3}")
    passed = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红且指对位置：' if passed else '× 负例自证未过：'}"
          f"{info['total']} 例三向一致")
    return 0 if passed else 1


def main() -> int:
    lines, secs, cases = _load()
    if "--selftest" in sys.argv:
        return selftest(lines, secs, cases)
    fails, info = check(lines, secs, cases)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(
        f"√ 「论X（三Y）」锚：{info['total']} 例全部三向一致——锚写的干/季 ＝ 引文在"
        f"《穷通宝鉴》{info['sections']} 个三季段里的所在节 ＝ 案例日干/月支所在季；"
        f"锚与书节不符、或盘面生月不在该季，即判红"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
