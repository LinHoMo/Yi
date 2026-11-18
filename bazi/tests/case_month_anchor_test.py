# -*- utf-8 -*-
"""案例库第六族锚：「论X·N月 / 论X·三Y」＝《穷通宝鉴》的章节段，须与盘面三向一致（第六百六十二批）。

为什么需要它：648 例里还有 **52 例**（全属《穷通宝鉴》）的 `location` 写成 `论乙·正月`、`论戊·三春（季节总论）`、
`论甲·冬月`、`论丙·腊月` 这类形态。660 把它们归进「其它自由形态」，实际上结构清楚——只是没有人核过。

判据（逐例，四判）：
  1. **锚 ↔ 日干**：案例日干 ＝ 锚里的干（有 `pillars.day` 用它，只有 `datetime` 就调内核 `ganzhi_calendar` 反算）；
  2. **锚 ↔ 月支**：月式——月名必须换来该月支（正月寅…十二月丑，另有两个书名别称：**冬月＝十一月（子）**、
     **腊月＝十二月（丑）**）；季式——月支落在该季三支内；
  3. **锚 ↔ 书节**：引文在 wikitext 里的每一处命中，所在的「三季段」都必须是「该干 × 该季」
     （10 干 × 4 季 ＝ 40 节，661 批已立同一判据）；
  4. **锚 ↔ 月段（加强，月式专用）**：书里每个月段以粗体月名起头（`'''五月丁火'''`，另有变体 `'''六月之丁'''`），
     全书 **97 处**；该 (干,月) 有月段时，引文必须落在月段行区间内。**一处登记豁免**：`MT509`（戊·七月）
     的月段落原文为素体（「七月戊土，阳气渐入…」无粗体），无从取月段，只按前三判。

负例自证（--selftest，只改内存）：① `MT462` 月名二月→三月 → 月支不符，判红；② `MT544` 冬月→七月 → 月支不符，
判红；③ `MT455`（季式）干 戊→己 → 日干不符，判红。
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

MONS = ["正月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "十二月"]
BRANCH = dict(zip(MONS, "寅卯辰巳午未申酉戌亥子丑"))
SEASON = {"正月": "三春", "二月": "三春", "三月": "三春", "四月": "三夏", "五月": "三夏", "六月": "三夏",
          "七月": "三秋", "八月": "三秋", "九月": "三秋", "十月": "三冬", "十一月": "三冬", "十二月": "三冬"}
SEASON_BRANCH = {"三春": "寅卯辰", "三夏": "巳午未", "三秋": "申酉戌", "三冬": "亥子丑"}
ALIAS = {"冬月": "十一月", "腊月": "十二月"}

SECTION = re.compile(r"^=+\s*(三[春夏秋冬])([甲乙丙丁戊己庚辛壬癸])[木火土金水]\s*=+$")
MONTH_MARK = re.compile(r"^'''(" + "|".join(MONS) + r")(?:之)?([甲乙丙丁戊己庚辛壬癸])(?:[木火土金水])?'''")
LOC_MONTH = re.compile(r"论([甲乙丙丁戊己庚辛壬癸])·([正二三四五六七八九十]+月|冬月|腊月)(（.*）)?")
LOC_SEASON = re.compile(r"论([甲乙丙丁戊己庚辛壬癸])·(三[春夏秋冬])（.*）")
DROP = set("""'{}|[]*_　 ・，。、；：！？「」『』（）()《》—…．\n\r\t""")

# 登记豁免：月级加强不可用（不是「没命中」，是书里没有可比对的月段标记）
MONTH_EXEMPT = {
    "MT509": "戊·七月段落原文为素体（「七月戊土，阳气渐入…」无粗体），书中无该月段标记可用",
}


def _norm(s: str) -> str:
    return "".join(ch for ch in s if ch not in DROP)


def _load():
    lines = WI.read_text(encoding="utf-8", errors="replace").splitlines()
    secs = []
    for i, line in enumerate(lines):
        m = SECTION.match(line.strip())
        if m:
            secs.append((i + 1, m.group(2), m.group(1)))
    marks = []
    for i, line in enumerate(lines):
        m = MONTH_MARK.match(line.strip())
        if m:
            marks.append((i + 1, m.group(1), m.group(2)))
    spans = {}
    for idx, (ln, mon, stem) in enumerate(marks):
        end = marks[idx + 1][0] if idx + 1 < len(marks) else len(lines) + 1
        spans.setdefault((stem, mon), []).append((ln, end))
    cases = []
    for p in sorted(CASES.glob("*.json")):
        obj = json.loads(p.read_text(encoding="utf-8"))
        items = obj if isinstance(obj, list) else (obj.get("cases") or [])
        for c in items:
            if not (isinstance(c, dict) and c.get("id")):
                continue
            if str(c.get("book") or "") != "穷通宝鉴":
                continue
            loc = str(c.get("location") or "").strip()
            mm, ms = LOC_MONTH.fullmatch(loc), LOC_SEASON.fullmatch(loc)
            if not (mm or ms):
                continue
            cases.append({
                "id": c["id"],
                "stem": (mm or ms).group(1),
                "month": ALIAS.get(mm.group(2), mm.group(2)) if mm else None,
                "season": SEASON[ALIAS.get(mm.group(2), mm.group(2))] if mm else ms.group(2),
                "quote": str(c.get("source_quote") or ""),
                "pillars": c.get("pillars") or {},
                "file": p.name,
            })
    return lines, secs, spans, marks, cases


def _sec_of(secs, ln: int):
    best = None
    for s in secs:
        if s[0] <= ln:
            best = s
        else:
            break
    return best


def _day_month(c):
    pl = c["pillars"]
    if pl.get("day"):
        return str(pl["day"]), str(pl.get("month") or "")
    if pl.get("datetime"):
        gz = gc.ganzhi_of(datetime.strptime(str(pl["datetime"]), "%Y-%m-%d %H:%M"))
        return gz.day_ganzhi, gz.month_ganzhi
    return "", ""


def check(lines, secs, spans, marks, cases) -> tuple[list[str], dict]:
    fails = []
    info = {"month": 0, "season": 0, "month_checked": 0, "marks": len(marks), "total": len(cases)}
    if len(secs) != 40:
        fails.append(f"三季段标题应为 40 个，实得 {len(secs)}——0 结果 ≠ 通过")
    if len(marks) < 90:
        fails.append(f"月段标记只剩 {len(marks)} 个（应为 97 上下）——0 结果 ≠ 通过")
    for c in cases:
        q = _norm(c["quote"])
        if not q:
            fails.append(f"{c['id']}：无 source_quote，锚无从回验")
            continue
        hits = [i + 1 for i, line in enumerate(lines) if q in _norm(line)]
        if not hits:
            fails.append(f"{c['id']}：引文在 {WI.name} 里找不到")
            continue
        day_gz, month_gz = _day_month(c)
        if not day_gz:
            fails.append(f"{c['id']}：既无四柱也无 datetime，无法核日干/月支")
            continue
        # 先判盘面（日干／月支）、后判书节：盘面错了就不必再谈「书里哪一节」，
        # 否则改月名会先撞季段那条、看不出真正错在月名（自证时实踩过）。
        if day_gz[:1] != c["stem"]:
            fails.append(f"{c['id']}：日干「{day_gz[:1]}」≠ 锚里的干「{c['stem']}」")
            continue
        mb = month_gz[1:2]
        if c["month"] and mb != BRANCH[c["month"]]:
            fails.append(f"{c['id']}：月支「{mb}」≠ 「{c['month']}」应有之支 {BRANCH[c['month']]}"
                         f"（冬月＝十一月子、腊月＝十二月丑）")
            continue
        secs_hit = {_sec_of(secs, h) for h in hits}
        if not (secs_hit and all(s and s[1] == c["stem"] and s[2] == c["season"] for s in secs_hit)):
            fails.append(f"{c['id']}：锚「论{c['stem']}·{c['month'] or c['season']}」与引文所在季段不符")
            continue
        if c["month"]:
            info["month"] += 1
            if c["id"] in MONTH_EXEMPT:
                continue
            sp = spans.get((c["stem"], c["month"]))
            if sp is not None:
                info["month_checked"] += 1
                if not any(s <= h < e for s, e in sp for h in hits):
                    fails.append(f"{c['id']}：引文不在「{c['month']}{c['stem']}」月段行区间内")
        else:
            info["season"] += 1
            if mb not in SEASON_BRANCH[c["season"]]:
                fails.append(f"{c['id']}：月支「{mb}」不在{c['season']}（{SEASON_BRANCH[c['season']]}）内")
    return fails, info


def selftest(lines, secs, spans, marks, cases) -> int:
    import copy

    fails, info = check(lines, secs, spans, marks, cases)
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

    f1, _ = check(lines, secs, spans, marks, mut("MT462", month="三月", season="三春"))
    ok1 = any("应有之支" in x for x in f1)
    f2, _ = check(lines, secs, spans, marks, mut("MT544", month="七月", season="三秋"))
    ok2 = any("应有之支" in x for x in f2)
    f3, _ = check(lines, secs, spans, marks, mut("MT455", stem="己"))
    ok3 = any("日干" in x for x in f3)
    print(f"  负例①（MT462 二月→三月）判红={bool(f1)}，点名月支={ok1}")
    print(f"  负例②（MT544 冬月→七月）判红={bool(f2)}，点名月支={ok2}")
    print(f"  负例③（MT455 干 戊→己）判红={bool(f3)}，点名日干={ok3}")
    passed = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红且指对位置：' if passed else '× 负例自证未过：'}"
          f"月式 {info['month']}／季式 {info['season']} 例")
    return 0 if passed else 1


def main() -> int:
    lines, secs, spans, marks, cases = _load()
    if "--selftest" in sys.argv:
        return selftest(lines, secs, spans, marks, cases)
    fails, info = check(lines, secs, spans, marks, cases)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    ex = "，登记豁免 " + "、".join(MONTH_EXEMPT) if MONTH_EXEMPT else ""
    print(
        f"√ 「论X·月／季」锚：{info['total']} 例（月式 {info['month']} ＋ 季式 {info['season']}）"
        f"日干／月支／季段三判全过；月段加强检查覆盖 {info['month_checked']} 例"
        f"（书里 {info['marks']} 个月段粗体标记）{ex}；任一判不符即红"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
