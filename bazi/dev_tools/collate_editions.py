# -*- coding: utf-8 -*-
"""版本对勘内核（共享真源）：归一化 + k-gram 覆盖率 + 分歧段提取。

为什么要有它（六爻第九百四十三批／八字第八百一十七批）：版本择优的前提是「两条转录链到底同不同」，
而 499 批的旧器 `cross_version_collate.py` 用「dz 每 40 字取窗、到 wiki 里逐字 find」当尺子，
本批实测它有三处会**静默给错数**：

  1) **`{|` 维基表格被当成 `{{` 模板**。旧归一见 `{` 就找最近的 `}}`，把 `{| class="wikitable"`
     起的整张表连同表后正文一起吞掉——《穷通宝鉴》36,770 字只归一出 10,810 字，
     命中率因此被压到 21.6%（假读数，不是版本差异）。
  2) **注释模板被整段丢弃**。旧归一除了 `{{SK notes|X}}` 一律丢弃模板内容，
     而《滴天髓阐微》维基本的 `{{*|原注…}}` 与 `{{annotate|任氏曰…}}` 共 265 处，
     正是该书正文的注文；dz 本同一段注文是裸文，于是「一边有、一边被删」，
     命中率被压到 54.0%（同为假读数）。
  3) **定步长窗口对插入不鲁棒**。40 字窗口内只要插进一个小标题或一个顿号就整窗不中，
     而覆盖率不该因为「多了一行章节名」掉下来。

本器改用**单向 k-gram 覆盖率**：把参照本的全部 k 字片段做成集合，再问底本「有多少字
落在某个能在参照本里逐字找到的 k 字片段上」。插入／替换只影响 k 字邻域，不影响全文；
底本独有的段落（真缺段、异文）才会成片不被覆盖，并被提取成**分歧段**供人工校勘。

口径纪律：
  · `coverage` 的分母恒是**底本字数**，不随参照本长度变动——「底本有多少能被参照本印证」；
  · 归一化丢掉的模板**必须计数**（`dropped_templates`），不静默丢字（§四.8 同族）；
  · 底本为空直接 ValueError，不返回 0.0 冒充「覆盖率 0」；
  · 覆盖率**不是**「版本优劣分」，它只回答「能不能互相印证」。择优还要看同源纯度与完整性，
    见两科 `data/sources/edition_register.json` 的 `policy`。

    python collate_editions.py --base A --ref B [--t2s 表.json] [--json] [--top 8]
    python collate_editions.py --selftest
"""
from __future__ import annotations

import argparse
import json
import sys
import unicodedata
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_K = 20
# 内容型模板：花括号里装的是正文（原注／任氏曰／夹注／PUA 缺字标记），取 `|` 之后的部分保留。
CONTENT_TPLS = ("*", "annotate", "SK notes", "PUA")
# 分歧段最短长度（短于此的多为标点／单字异文，不单独列段，但仍计入 uncovered）。
MIN_GAP = 8
# 爻画与标点噪声：两条转录链的标点体系常常不同（维基《增刪卜易》用 `﹐﹕﹖` 小形标点、
# 殆知阁用全角 `，：？`；爻画一边 `′″`、一边 `⚊⚋ㄨ`）。标点一不同，20 字片段几乎必含标点，
# 覆盖率会被压到个位数——那不是版本差异，是标点差异。故归一阶段一律剥标点与爻画，
# 只比汉字与数字（口径：覆盖率衡量「文字是否相同」，不衡量「断句是否相同」）。
NOISE = set("⚊⚋ㄨ○●′″‘’“”") | {"="}   # "=" 是维基标题标记，不算正文字符
# 繁简转换必须让路的字：`乾` 在 zh-hans 里折成 `干`（乾燥义），可卦名「乾為天／乾坤」折了就不是卦名。
# 两侧同样保护，比较仍公平，但卦名不会被毁（六爻底本里 `乾` 是卦面 token，不是错字）。
HANS_PROTECT = "乾"


def _zhconv_available() -> bool:
    try:
        import zhconv  # noqa: F401
        return True
    except ImportError:
        return False


def to_hans(text: str) -> str | None:
    """繁→简（MediaWiki 转换表，经 zhconv）。缺库时返回 None，由调用方显式披露。"""
    try:
        import zhconv
    except ImportError:
        return None
    return zhconv.convert(text, "zh-hans")


def normalize(text: str, t2s: dict[str, str] | None = None,
              hans: bool = True) -> tuple[str, dict]:
    """把维基/dz 文本归成可比串，并返回「丢掉了什么」的统计。

    t2s: 繁→简映射（每科自己的表；不传则不做繁简归一）。
    hans: 是否先用 zhconv 折成简体。两条转录链常常一边简体一边繁體
          （本批实测《增刪卜易》dz 简体／维基繁體），只用仓内 1308 条表归不一，
          覆盖率会被字形差异压成个位数——那不是版本差异。
    """
    stats = {"dropped_templates": 0, "content_templates": 0, "tables": 0,
             "tags": 0, "comments": 0, "links": 0}
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        # 注释 <!-- ... -->
        if text.startswith("<!--", i):
            j = text.find("-->", i + 4)
            stats["comments"] += 1
            i = n if j < 0 else j + 3
            continue
        # 标签 <tag ...> / </tag>
        if ch == "<":
            j = text.find(">", i + 1)
            stats["tags"] += 1
            i = n if j < 0 else j + 1
            continue
        # 模板 {{...}}
        if text.startswith("{{", i):
            j = text.find("}}", i + 2)
            if j < 0:
                stats["dropped_templates"] += 1
                i = n
                continue
            body = text[i + 2:j]
            name, sep, payload = body.partition("|")
            if sep and name.strip() in CONTENT_TPLS:
                out.append(payload)
                stats["content_templates"] += 1
            else:
                stats["dropped_templates"] += 1
            i = j + 2
            continue
        # 维基表格 {| ... |}：只剥标记，正文（单元格文字）保留
        if text.startswith("{|", i):
            j = text.find("|}", i + 2)
            block = text[i + 2:(n if j < 0 else j)]
            stats["tables"] += 1
            for line in block.splitlines():
                s = line.strip()
                if not s or s.startswith("|-") or s.startswith("|+"):
                    continue
                if s[0] in "|!":
                    s = s.lstrip("|!").strip()
                if s:
                    out.append(s)
            i = n if j < 0 else j + 2
            continue
        # 内链 [[页面|显示]] / [[页面]]
        if text.startswith("[[", i):
            j = text.find("]]", i + 2)
            if j < 0:
                i += 2
                continue
            inner = text[i + 2:j]
            out.append(inner.partition("|")[2] or inner)
            stats["links"] += 1
            i = j + 2
            continue
        # 语言变体标记 -{...}- ：留内容，去标记
        if text.startswith("-{", i):
            j = text.find("}-", i + 2)
            if j < 0:
                i += 2
                continue
            out.append(text[i + 2:j])
            i = j + 2
            continue
        if ch.isspace() or ch in NOISE or unicodedata.category(ch).startswith("P"):
            i += 1
            continue
        out.append(ch)
        i += 1
    joined = "".join(out)
    # 模板 payload 是整段 append 进来的，没有逐字过上面的噪声分支——统一在这里再过一遍，
    # 否则「注文里的标点被保留、正文里的被剥掉」会让两本在注文段落系统性失配
    # （本批实测：漏这一步会把《滴天髓阐微》从 99% 压到 59%，而原因全在标点）。
    joined = "".join(ch for ch in joined
                     if not (ch.isspace() or ch in NOISE
                             or unicodedata.category(ch).startswith("P")))
    if hans:
        guard = ""   # 私用区占位，转换后原样还原
        masked = "".join(guard if ch in HANS_PROTECT else ch for ch in joined)
        folded = to_hans(masked)
        if folded is not None:
            joined = folded.replace(guard, HANS_PROTECT[0] if len(HANS_PROTECT) == 1 else "")
            stats["zhconv"] = True
        else:
            stats["zhconv"] = False
    if t2s:
        joined = joined.translate(str.maketrans(t2s))
    return joined, stats


def coverage(base: str, ref: str, k: int = DEFAULT_K) -> dict:
    """底本中落在「参照本也有的 k 字片段」里的字数占比，并给出分歧段。"""
    if not base:
        raise ValueError("底本归一后为空：不返回 0.0 冒充覆盖率（先查归一化或底本是否空文件）")
    if len(base) < k or len(ref) < k:
        return {"coverage": 0.0, "base_chars": len(base), "ref_chars": len(ref),
                "covered": 0, "gaps": [], "note": "任一侧短于 k 字，覆盖率无意义"}
    ref_grams = {ref[j:j + k] for j in range(len(ref) - k + 1)}
    covered = bytearray(len(base))
    hit = 0
    for j in range(len(base) - k + 1):
        if base[j:j + k] in ref_grams:
            hit += 1
            covered[j:j + k] = b"\x01" * k
    total = sum(covered)
    gaps = []
    j = 0
    while j < len(base):
        if covered[j]:
            j += 1
            continue
        s = j
        while j < len(base) and not covered[j]:
            j += 1
        if j - s >= MIN_GAP:
            gaps.append({"base_start": s, "length": j - s,
                         "text": base[s:j][:60]})
    return {"coverage": round(total / len(base), 4), "base_chars": len(base),
            "ref_chars": len(ref), "covered": total, "k": k,
            "grams_hit": hit, "grams_total": len(base) - k + 1,
            "gap_count": len(gaps), "gaps": gaps}


def char_overlap(base: str, ref: str) -> float:
    """底本用字有多少能在参照本里找到（集合面）。用来区分「字形不同」与「内容不同」。"""
    if not base:
        raise ValueError("底本为空")
    bset, rset = set(base), set(ref)
    return round(len(bset & rset) / len(bset), 4)


def interpret(base_cov: float, ref_cov: float, char_ov: float,
              base_chars: int = 0, ref_chars: int = 0) -> str:
    """把两个方向的覆盖率翻成一句可核的话。阈值是**登记口径**，不是版本学定理：

    同本 ≥95% 双达标；85%–95% 记「局部异文」；单向 ≥95% 而另一向仍 ≥85% 记「一方更短/转写不全」；
    单向 ≥85% 而另一向低于 85% 记「一方为节录或异文密集」（方向指向覆盖不全的那一侧）；
    更悬殊才记「异本」。任何标签都必须连同两个方向的百分比一起读——标签只做分诊，不做结论。
    """
    if base_chars and ref_chars:
        ratio = min(base_chars, ref_chars) / max(base_chars, ref_chars)
        if ratio < 0.5:
            return (f"篇幅悬殊（1:{max(base_chars, ref_chars) / max(min(base_chars, ref_chars), 1):.1f}）："
                    "参照本不足以校勘，覆盖率不可解释")
    if base_cov >= 0.95 and ref_cov >= 0.95:
        return "同本：双向覆盖率均 ≥95%，可互为印证"
    if base_cov >= 0.95 and ref_cov >= 0.85:
        return "参照本更短或转写不全：底本覆盖它，它覆盖不了底本"
    if ref_cov >= 0.95 and base_cov >= 0.85:
        return "底本更短或转写不全：参照本覆盖它，它覆盖不了参照本"
    if base_cov >= 0.85 and ref_cov >= 0.85:
        return "同本·局部异文：双向覆盖率 85%–95%，差异处须逐段核"
    if ref_cov >= 0.85:
        return ("参照本为节录或异文密集：它能被底本覆盖，它覆盖不了底本"
                f"（缺 {100 - base_cov * 100:.1f}%），差异处只能回底本核")
    if base_cov >= 0.85:
        return ("底本为节录或异文密集：它能被参照本覆盖，它覆盖不了参照本"
                f"（缺 {100 - ref_cov * 100:.1f}%）")
    if char_ov < 0.95:
        return f"异本或大段异文：两向覆盖率均低，用字重叠仅 {char_ov * 100:.1f}%（疑异体/转写体系不同）"
    return "异本或大段异文：两向覆盖率均低，须逐段校勘"


def collate(base_path: Path, ref_path: Path, t2s: dict | None = None, k: int = DEFAULT_K) -> dict:
    bt = base_path.read_text(encoding="utf-8", errors="replace")
    rt = ref_path.read_text(encoding="utf-8", errors="replace")
    b, bs = normalize(bt, t2s)
    r, rs = normalize(rt, t2s)
    res = coverage(b, r, k)
    back = coverage(r, b, k)
    ov = char_overlap(b, r)
    res.update({"base_file": base_path.name, "ref_file": ref_path.name,
                "base_coverage": res["coverage"],
                "ref_coverage": back["coverage"],
                "ref_gap_count": back["gap_count"],
                "char_overlap": ov,
                "verdict": interpret(res["coverage"], back["coverage"], ov,
                                     len(b), len(r)),
                "base_norm_stats": bs, "ref_norm_stats": rs})
    return res


def _selftest() -> int:
    """负例自证：每一条都必须能被抓出来（全绿的新器先怀疑、再证明，§四.8）。"""
    fails: list[str] = []

    def chk(cond: bool, msg: str) -> None:
        if not cond:
            fails.append(msg)

    body = "甲乙丙丁戊己庚辛壬癸" * 8
    # 1 同文 → 1.0
    chk(coverage(body, body)["coverage"] == 1.0, "同文覆盖率应恰为 1.0")
    # 2 参照本插入章节名：底本覆盖率不得下降（旧窗口法会掉）
    chk(coverage(body, "某章标题" + body)["coverage"] == 1.0, "参照本插入标题不应降低底本覆盖率")
    # 3 底本单字异文：只影响 k 字邻域
    mut = body[:40] + "错" + body[41:]
    chk(coverage(mut, body)["coverage"] > 0.97, "单字异文不应把覆盖率打到 0.97 以下")
    # 4 `{|` 表格不得吞掉其后正文（旧器的真 bug）
    normed, st = normalize("表前\n{| class=\"wikitable\"\n|时日月年\n|-\n|甲子\n|}\n表后正文")
    chk("表后正文" in normed, "`{|` 表格吞掉了表后正文")
    chk(st["tables"] == 1, "`{|` 表格未计数")
    # 5 内容型模板要保留（旧器会整段丢注文）
    normed, st = normalize("正文{{annotate|任氏曰：注解在此}}尾")
    chk("注解在此" in normed, "annotate 模板内容被丢弃")
    chk(st["content_templates"] == 1, "annotate 模板未按内容型计入")
    # 6 非内容模板丢弃但必须计数，不静默
    normed, st = normalize("正文{{header|title=某}}尾")
    chk("某" not in normed, "header 模板不应进正文")
    chk(st["dropped_templates"] == 1, "丢弃的模板未计数（静默丢字）")
    # 7 完全不同两文 → 覆盖率低
    other = "子丑寅卯辰巳午未申酉戌亥" * 8
    chk(coverage(body, other)["coverage"] < 0.05, "完全不同的两文覆盖率不应偏高")
    # 8 底本为空要报错，不返回 0.0
    try:
        coverage("", body)
        fails.append("空底本未报错")
    except ValueError:
        pass
    # 9 注释与内链
    normed, st = normalize("<!-- 注释 -->甲[[頁面|乙]]丙")
    chk("注释" not in normed and "乙" in normed and st["links"] == 1, "注释/内链归一错")
    # 10 分歧段要能定位到底本位置
    r = coverage(body + "这段文字只在底本里出现且足够长以便列段", body)
    chk(r["gap_count"] >= 1 and r["gaps"][0]["base_start"] >= len(body), "底本独有段未列为分歧段")
    # 11 繁简表生效
    normed, _ = normalize("東方甲乙", {"東": "东"})
    chk(normed.startswith("东方"), "t2s 表未生效")
    # 12 字形面不重叠时不得硬给版本判断
    trad = "增刪卜易野鶴老人著" * 4
    chk("用字重叠" in interpret(0.05, 0.05, char_overlap(body, trad), 200, 200),
        "字形不重叠（繁简）时未在判定里披露用字重叠率")
    # 13 节本判定方向要正确（用非周期串：周期串的任意后缀仍能覆盖全文，测不出方向）
    #    abridged 取 2/3 长：太短会先撞上「篇幅悬殊」分支，测不到要测的那一条。
    longbody = "".join(chr(0x4E00 + i) for i in range(300))
    abridged = longbody[:200]
    c1, c2 = coverage(longbody, abridged)["coverage"], coverage(abridged, longbody)["coverage"]
    label = interpret(c1, c2, 1.0, len(longbody), len(abridged))
    chk(c1 < 0.85 <= c2 and "节录" in label and "参照本" in label,
        f"节本方向判定错：c1={c1:.3f} c2={c2:.3f} label={label}")
    # 14 篇幅悬殊不得硬判「异本」
    chk("篇幅悬殊" in interpret(0.0, 0.0, 0.096, 68174, 737), "篇幅悬殊未单列判定")
    # 15 乾不得被折成干
    n2, _ = normalize("乾為天", {})
    chk("乾" in n2, "乾被繁简转换折成干，卦名被毁")

    if fails:
        print("× collate_editions selftest：" + "；".join(fails))
        return 1
    print("√ collate_editions selftest：15 项（同文/插入/异文/表格/内容模板/丢弃计数/异本/空底本/注释内链/分歧段/t2s/字形面/节本方向/篇幅悬殊/乾字保护）全过")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="版本对勘：k-gram 覆盖率与分歧段（共享内核）")
    ap.add_argument("--base", help="底本文件（覆盖率分母）")
    ap.add_argument("--ref", help="参照本文件")
    ap.add_argument("--t2s", help="繁简归一表 JSON（可选）")
    ap.add_argument("--k", type=int, default=DEFAULT_K)
    ap.add_argument("--top", type=int, default=5, help="打印前 N 个分歧段")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return _selftest()
    if not args.base or not args.ref:
        ap.error("需要 --base 与 --ref（或 --selftest）")

    t2s = None
    if args.t2s:
        t2s = json.loads(Path(args.t2s).read_text(encoding="utf-8"))
    res = collate(Path(args.base), Path(args.ref), t2s, args.k)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0
    print(f"{res['base_file']} vs {res['ref_file']}：底本 {res['base_chars']} 字／参照本 "
          f"{res['ref_chars']} 字，正向覆盖率 {res['base_coverage'] * 100:.1f}%／"
          f"反向 {res['ref_coverage'] * 100:.1f}%，用字重叠 {res['char_overlap'] * 100:.1f}%"
          f"（k={res['k']}），分歧段 {res['gap_count']} 段")
    print(f"  判定：{res['verdict']}")
    for g in res["gaps"][:args.top]:
        print(f"  · 底本@{g['base_start']}（{g['length']} 字）{g['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
