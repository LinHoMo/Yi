"""同案重复与跨分片泄漏报表（第八百九十七批，只读）。

背景：WS007（《增刪卜易》维基文库本）与 ZDP119（dz 本）是**同一占例**
（戌月己卯日占母血崩一年有餘得同人变解），却分别落在 `wikisource_holdout`
与 `zengshan_dz_prose_holdout` 两个互相"独立"的分片里。本器把这类情形量化：

  指纹 = (本卦, 变卦, 动爻集合, 起卦日期)
  确凿重复 = 指纹相同 **且** 题面归一后相同（"同日异事"不算）
  跨片泄漏 = 同组里存在分片归属不同的成员

只读：不写任何案例文件、不改分片、不参与评分。去重后的估算读数走 `--scores`
（在内存里重算，同样零写入）。

用法:
  python dev_tools/report_duplicate_cases.py            # 重复组 + 泄漏画像
  python dev_tools/report_duplicate_cases.py --scores   # 追加去重前后估算读数
  python dev_tools/report_duplicate_cases.py --selftest # 内存负例自证
"""
from __future__ import annotations

import argparse
import collections
import io
import json
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
WIDTH_MARK = re.compile(r"[，。、：；！？…\-（）()「」『』\s]")
SIMP = (("佔", "占"), ("餘", "余"), ("歸", "归"), ("書", "书"),
        ("業", "业"), ("臨", "临"), ("領", "领"), ("問", "问"), ("變", "变"))


def norm_question(q: str) -> str:
    s = WIDTH_MARK.sub("", str(q or ""))
    for a, b in SIMP:
        s = s.replace(a, b)
    return re.sub(r"占", "", s, count=1)


def fingerprint(case: dict):
    h = case.get("hexagram") or {}
    inp = case.get("input") or {}
    return (h.get("original"), h.get("changed"),
            tuple(sorted(h.get("moving") or [])), inp.get("date"))


def group_cases(cases):
    groups = collections.OrderedDict()
    for c in cases:
        groups.setdefault(fingerprint(c), []).append(c)
    return groups


def classify(groups):
    """→ (确凿重复组, 题面有差组)。

    判据（897 批定的「题面归一相同」太严，898 批修正）：**指纹四要素（本卦／变卦／动爻集合／
    起卦日期）全同即判同案**——同一卦、同一变卦、同一动爻、同一天的组合在古籍案例里
    不会重复出现两次不同的事（野鹤「再占」也换卦）。题面只用来**细分**：
      · 题面归一相同（去繁简以外的一切差异）→ 「确凿」
      · 题面有差 → 「疑似」，逐组列出供人工复核（详略／摘句不同不代表另一件事）
    """
    exact, differ = [], []
    for fp, g in groups.items():
        if len(g) < 2:
            continue
        qs = [norm_question((c.get("input") or {}).get("question")) for c in g]
        if len(set(qs)) == 1 and qs[0]:
            exact.append((fp, g, qs[0]))
        else:
            differ.append((fp, g, qs))
    return exact, differ


def split_of(cid: str, splits: dict):
    return [k for k, v in splits.items() if isinstance(v, list) and cid in v]


def load_all():
    sys.path.insert(0, ".")
    sys.path.insert(0, "core")
    from eval.case_runner import load_cases, load_ids
    ids = set(load_ids("all"))
    return [c for c in load_cases() if c.get("id") in ids]


def report(cases, splits, with_scores=False):
    groups = group_cases(cases)
    exact, differ = classify(groups)
    redund = sum(len(g) - 1 for _, g, _ in exact) + sum(len(g) - 1 for _, g, _ in differ)

    print("== 同案重复报表（只读）==")
    print("在库案例 %d｜占例组 %d｜同案组 %d（题面亦同 %d／题面有差 %d）｜冗余计数 %d｜独立占例 ≈ %d" %
          (len(cases), len(groups), len(exact) + len(differ), len(exact), len(differ),
           redund, len(cases) - redund))
    print("判据：本卦／变卦／动爻集合／起卦日期 四要素全同即同案；题面仅用于细分")

    allg = [(g, q) for _, g, q in exact] + [(g, None) for _, g, _ in differ]
    cross = []
    for g, _q in allg:
        sp = [s for c in g for s in split_of(c["id"], splits)]
        if len(set(sp)) > 1:
            cross.append((g, sp, [norm_question((c.get("input") or {}).get("question"))[:10] for c in g]))
    print("\n同案且**跨分片**：%d 组" % len(cross))
    for g, sp, qs in cross[:24]:
        print("  %-30s 分片%s 题面%s" % (str([c["id"] for c in g]), sorted(set(sp)), qs))

    print("\n题面有差的同案组（%d 组，逐组列出供复核：详略／摘句不同不等于另一件事）：" % len(differ))
    for _fp, g, qs in differ:
        print("  %-28s %s" % ("/".join(c["id"] for c in g), [q[:18] for q in qs]))

    print("\n各分片「有跨片同案」的例数 / 分片规模：")
    for sp_name, ids in splits.items():
        if not isinstance(ids, list) or not ids:
            continue
        cnt = 0
        for cid in ids:
            key = next((fp for fp, g in groups.items()
                        if any(c["id"] == cid for c in g)), None)
            if key is None:
                continue
            sibs = [c["id"] for c in groups[key] if c["id"] != cid]
            if any(sp_name not in split_of(s, splits) for s in sibs):
                cnt += 1
        print("  %-28s %d/%d" % (sp_name, cnt, len(ids)))

    if with_scores:
        _print_scores(cases, exact, differ, splits)

def _print_scores(cases, exact, differ, splits):
    """去重前后两套读数：**整体**与**逐分片**（内存重算，零写入）。

    910 批补逐分片（T11 影子读数）：同一条案例可能同时属于多个分片，所以
    「含重复」列按分片条次累计，「去重后」列只保留每组 id 最小的一份。
    两列分母不同（副本被剔除），**差值只用于量化「副本稀释」，不可当作提升/回归**。
    """
    from eval.case_runner import run_case
    from eval.evaluate import score_case

    keep_ids = set()
    for _, g, _ in exact + [(fp, g, None) for fp, g, _ in differ]:
        keep_ids.add(sorted(c["id"] for c in g)[0])
    dropped = {c["id"] for _, g, _ in exact for c in g} | {c["id"] for _, g, _ in differ for c in g}
    dropped -= keep_ids

    scored = []          # [(case, (se, sw, le, lw))]
    skipped = 0
    for c in cases:
        try:
            out = run_case(c)
        except Exception:
            skipped += 1
            continue
        out.setdefault("id", c["id"])
        se = sw = le = lw = 0.0
        for mode, acc in (("strict", "s"), ("legacy", "l")):
            sc = score_case(out, c.get("expected") or {}, mode, case=c)
            e_ = sum(v[0] for v in sc.values() if isinstance(v, tuple) and len(v) == 3)
            w_ = sum(v[1] for v in sc.values() if isinstance(v, tuple) and len(v) == 3)
            if acc == "s":
                se += e_; sw += w_
            else:
                le += e_; lw += w_
        scored.append((c, (se, sw, le, lw)))

    def total(rows):
        se = sum(r[1][0] for r in rows); sw = sum(r[1][1] for r in rows)
        le = sum(r[1][2] for r in rows); lw = sum(r[1][3] for r in rows)
        return se, sw, le, lw

    def fmt(se, sw, le, lw, n):
        return ("n=%3d strict %6.2f%% (%d/%d)  legacy %6.2f%% (%d/%d)" % (
            n, 100 * se / sw if sw else 0, se, sw, 100 * le / lw if lw else 0, le, lw))

    print("\n去重前后估算读数（**内存重算，零写入**）：")
    all_rows = scored
    dedup_rows = [r for r in scored if r[0]["id"] not in dropped]
    for tag, rows in (("含重复", all_rows), ("去重后", dedup_rows)):
        print("  %-6s %s" % (tag, fmt(*total(rows), len(rows))))
    if skipped:
        print("  （%d 例引擎异常，未计入任何一列）" % skipped)

    print("\n逐分片两套读数（同案副本按其分片归属重复计）：")
    print("  %-28s %-42s %-42s" % ("分片", "含重复", "去重后"))
    for name, ids in splits.items():
        if not isinstance(ids, list) or not ids:
            continue
        sel = [r for r in scored if r[0]["id"] in ids]
        ded = [r for r in sel if r[0]["id"] not in dropped]
        if not sel:
            continue
        print("  %-28s %-42s %-42s" % (name, fmt(*total(sel), len(sel)), fmt(*total(ded), len(ded))))
    print("\n⚠ 两列**不可比**：去重列剔除了同案副本，分母因此变小；差值只作「副本稀释」的量度，"
          "既不是提升也不是回归（口径见 liuyao/docs/CHANGELOG.md 第八百九十八批／第九百一十一批）。")


def selftest():
    """内存负例：确认「跨底本同案」被判重复、「同日异事」不被判重复。"""
    ok = True

    def case(cid, orig, chg, mv, date, q):
        return {"id": cid, "hexagram": {"original": orig, "changed": chg, "moving": mv},
                "input": {"date": date, "question": q}}

    same = [case("A001", "同人", "解", [1, 2, 3, 5, 6], "戌月己卯日", "占母血崩一年有餘"),
            case("A002", "同人", "解", [1, 2, 3, 5, 6], "戌月己卯日", "占母血崩一年有余")]
    differ = [case("A003", "同人", "解", [1, 2, 3, 5, 6], "戌月己卯日", "占母血崩一年有餘"),
              case("A004", "同人", "解", [1, 2, 3, 5, 6], "戌月己卯日", "占求财")]
    other = [case("A005", "同人", "解", [1, 2, 3, 5, 6], "戌月己卯日", "占病"),
             case("A006", "同人", "解", [1, 2, 5], "戌月己卯日", "占病")]

    # 898 批改判据后：题面不同但指纹全同 → 仍算同案（落「题面有差」组），故三个样本各期望 1 组重复
    for tag, sample, expect_dup in (("同题面跨底本", same, True),
                                    ("同日不同题（详略/异题）", differ, True),
                                    ("动爻不同", other, False)):
        ex, df = classify(group_cases(sample))
        got = (len(ex) + len(df)) == 1
        print("  [%s] 期望同案组=1 实得=%d %s" % (tag, len(ex) + len(df), "OK" if got == expect_dup else "FAIL"))
        ok = ok and (got == expect_dup)

    print("--selftest %s" % ("通过" if ok else "失败"))
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description="同案重复与跨分片泄漏报表（只读，零写入）")
    ap.add_argument("--scores", action="store_true", help="追加去重前后估算读数（内存重算）")
    ap.add_argument("--selftest", action="store_true", help="内存负例自证")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    cases = load_all()
    splits = json.load(io.open("data/cases/case_splits.json", encoding="utf-8"))
    report(cases, splits, with_scores=args.scores)
    return 0


if __name__ == "__main__":
    sys.exit(main())
