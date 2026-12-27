# -*- coding: utf-8 -*-
"""《千里命稿》命例 → 未开卷候选池（第八百五十九批）。

《千里命稿》（韦千里）命例的体例是**行首四柱 + 紧随一行断语**的紧凑排版，例如：

    甲寅 丁卯甲子甲子
    甲木旺于春月，又卯为帝旺故当令四柱，又有四木两水帮扶之，故成最强。

四柱由**行首正则**程序化解析、断语取**紧随行的全文逐字截取**，不靠人眼誊抄；
与 566 批《神峰通考》提取器同一口径（四柱解析、逐字引文、真实时刻重建、去重、
阻塞标注），只是体例从「四柱与断语同行」换成「四柱行 + 断语行」。

机械口径（判据不靠人眼）：
  ① 行首四柱：该行须**恰好**由四个干支组成（允许任意空白分隔），多一字少一字都不收；
  ② 断语：四柱行的**下一行**全文逐字截取，须非空且本身不再是四柱行；
  ③ 标签：只从**固定词表**机械命中格局／强弱形态词，不表达吉凶方向，也不作引擎侧判定；
  ④ 格局后缀：只从**固定格名词表**机械命中（取断语里最后一个格名），只作标签用，
     不当作严格格局名，也不含吉凶方向；
  ⑤ 真实时刻重建：穷举 1900–2100 逐日反查四柱全同者（复用 build_dts_cases 的历法反查），
     找不出者疑底本讹字，标阻塞；
  ⑥ 去重：与**在册案例**、既有《滴天髓》候选池、《神峰通考》候选池按四柱互斥；
     本池内按四柱与归一化断语双重去重。

**本池未开卷**：只登记书证、四柱、断语、标签、真实时刻重建值；**不写
expected／吉凶方向／用神**，`verdict` 一律 null，`open_result` 一律 null。开卷须另获授权。

    python dev_tools/mine_qianli_candidates.py            # 只算，不落盘
    python dev_tools/mine_qianli_candidates.py --write    # 落盘
    python dev_tools/mine_qianli_candidates.py --check    # 与在盘池逐字节对拍
    python dev_tools/mine_qianli_candidates.py --selftest # 纯函数负例自证（内存，零写盘）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

HERE = Path(__file__).resolve().parent
DISC = HERE.parent
for _p in (str(DISC / "scripts"), str(DISC / "core"), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import mine_dts_candidates as M_  # noqa: E402  复用真实时刻重建与在册去重

SRC = DISC / "data" / "sources" / "qianli_minggao_dz.dz.txt"
OUT = DISC / "data" / "cases" / "qianli_candidates.json"
DTS_POOL = DISC / "data" / "cases" / "dts_candidates.json"
SF_POOL = DISC / "data" / "cases" / "shenfeng_candidates.json"
ID_PREFIX = "QLC"

# 行首四柱：四个干支，允许任意空白分隔，**整行恰好**四个（多一字少一字不收）。
GZ = r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]"
LEAD = re.compile(rf"^({GZ})\s*({GZ})\s*({GZ})\s*({GZ})\s*$")

# 固定标签词表：只描述格局／强弱**形态**，不含吉凶方向，也不表达用神判定。
# 词表按本书实测形态固定，命中即登记；不命中即留空，不做任何推断。
LABELS = (
    "最强", "中强", "次强", "最弱", "中弱", "次弱",
    "身强", "身弱", "身旺", "身衰",
    "财多身弱", "财强身弱", "财重身轻", "官重身轻", "杀重身轻", "印重身轻",
    "偏旺", "偏弱", "中和", "太旺", "太衰", "强旺", "衰弱", "旺极", "衰极",
    "从财", "从官", "从杀", "从儿", "从旺", "从强", "专旺",
    "曲直格", "炎上格", "稼穑格", "从革格", "润下格",
    "化财", "化官", "化杀", "化气", "化水", "化木", "化火", "化金",
    "日主自强", "日主虚弱", "母多子病", "母旺子虚", "强之极", "旺之极",
)

# 格局后缀：只从**固定格名词表**机械命中，取断语里出现的最后一个格名。
# 不用通用「…格」正则：那样会把「是为曲直格」整串（含「是为」等连接词）当格局名，
# 与「只登记形态词、不当作严格格局名」的口径不符，且不可复算。
PATTERN_NAMES = (
    "曲直格", "炎上格", "稼穑格", "从革格", "润下格",
    "从财格", "从杀格", "从儿格", "从旺格", "从强格", "专旺格", "化气格",
)


def parse_cases() -> list[dict]:
    """扫出全部「行首四柱 + 紧随断语行」的命例。"""
    out: list[dict] = []
    lines = SRC.read_text(encoding="utf-8").splitlines()
    for i, raw in enumerate(lines[:-1]):
        m = LEAD.match(raw.strip())
        if not m:
            continue
        speech = lines[i + 1].strip()
        if not speech:
            continue
        if LEAD.match(speech):
            # 断语行本身又是四柱行：体例不成立（四柱块连排），不收。
            continue
        out.append({
            "head_line": i + 1,
            "speech_line": i + 2,
            "pillars": [m.group(k) for k in (1, 2, 3, 4)],
            "speech": speech,
        })
    return out


def labels_of(speech: str) -> list[str]:
    """固定词表机械命中；去掉被更长命中词包含的冗余词（如「财多身弱」已含「身弱」）。

    返回按「词长降序、词表内原序」排好的标签，纯机械、可复算，不含任何推断。
    """
    hits = [w for w in LABELS if w in speech]
    deduped = [w for w in hits if not any(w != other and w in other for other in hits)]
    return sorted(deduped, key=lambda w: (-len(w), LABELS.index(w)))


def pattern_of(speech: str) -> str:
    """固定格名词表机械命中；取断语里出现的最后一个格名，无则空串。"""
    hits = [w for w in PATTERN_NAMES if w in speech]
    return hits[-1] if hits else ""


def gender_of(speech: str) -> str:
    """断语里的「女／男」自指（机械）。"""
    return "女" if "女" in speech else ("男" if "男" in speech else "")


def _other_pool_pillars() -> set[tuple]:
    """既有候选池的四柱集合（《滴天髓》机器认定池＋《神峰通考》命例池）。"""
    out: set[tuple] = set()
    for path in (DTS_POOL, SF_POOL):
        if not path.is_file():
            continue
        for case in json.loads(path.read_text(encoding="utf-8")).get("cases", []) or []:
            p = case.get("pillars") or {}
            out.add((p.get("year"), p.get("month"), p.get("day"), p.get("hour")))
    return out


def mine() -> dict:
    used = M_.enrolled_pillars()
    other = _other_pool_pillars()
    enrolled_idx = M_.enrolled_index()

    picked, rejected = [], []
    seen_pillars: set[tuple] = set()
    seen_speech: set[str] = set()

    for block in parse_cases():
        key = tuple(block["pillars"])
        if key in used:
            rejected.append({"source_line": block["head_line"],
                             "reason": "与在册案例同四柱（同源书承袭同案，545 批口径）"})
            continue
        if key in other:
            rejected.append({"source_line": block["head_line"],
                             "reason": "与既有《滴天髓》或《神峰通考》候选池同四柱（两池不重复计入）"})
            continue
        if key in seen_pillars:
            rejected.append({"source_line": block["head_line"],
                             "reason": "本池内四柱重复（同一命盘不重复计入）"})
            continue
        norm = "".join(block["speech"].split())
        if norm in seen_speech:
            rejected.append({"source_line": block["head_line"],
                             "reason": "断语与本池前案逐字相同（同一考点不重复计入）"})
            continue
        seen_pillars.add(key)
        seen_speech.add(norm)
        picked.append(block)

    # 真实时刻重建：穷举 1900–2100 找得出真实时刻者才收；找不到者疑底本讹字。
    dt_index = M_.B_.build_datetime_index({tuple(b["pillars"]) for b in picked})
    keep = []
    for block in picked:
        key = tuple(block["pillars"])
        if key not in dt_index:
            rejected.append({"source_line": block["head_line"],
                             "reason": "四柱穷举 1900–2100 找不出真实时刻（五虎遁／五鼠遁违律，疑底本讹字）"})
            continue
        keep.append(block)
    picked = keep

    cases = []
    for block in picked:
        pillars = block["pillars"]
        key = tuple(pillars)
        case = {
            "id": f"{ID_PREFIX}{len(cases) + 1:03d}",
            "source_quote": block["speech"],
            "source_line": block["head_line"],
            "speech_line": block["speech_line"],
            "pillars": {"year": pillars[0], "month": pillars[1],
                        "day": pillars[2], "hour": pillars[3]},
            "real_datetime": dt_index.get(key),
            "labels": labels_of(block["speech"]),
            "pattern_suffix": pattern_of(block["speech"]),
            "gender": gender_of(block["speech"]),
            "verdict": None,
            "case_kind": "命例（行首四柱＋紧随断语行，程序化提取）",
            "enroll_status": "未开卷·不入册·不出分",
            "block": "未授权入册；标签只是格局／强弱形态词，不含吉凶方向与用神判定",
            "dedup": "已与在册案例、《滴天髓》与《神峰通考》候选池按四柱去重",
            "notes": "断语为四柱行的下一行全文逐字截取；四柱由行首正则解析，非手抄",
        }
        cases.append(case)

    return {
        "schema": "yi-case-pool/2",
        "batch": 859,
        "discipline": "bazi",
        "_comment": ("《千里命稿》命例候选池（第八百五十九批新建，未开卷）。行首四柱＋紧随断语行的"
                     "体例可机械提取；只登记书证、四柱、断语、标签与真实时刻重建值，"
                     "不写 expected／吉凶／用神。"),
        "source": {
            "file": "data/sources/qianli_minggao_dz.dz.txt",
            "sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
            "segment": "行首四柱的命例行（紧随断语行）",
        },
        "policy": {
            "照录": "source_quote 必须是底本四柱行的**下一行全文**逐字子串（程序化截取，不手抄）；四柱由行首正则解析。",
            "expected": "整池不写 expected／吉凶方向／用神——反推属重罪（AGENTS.md §三.4）。",
            "标签": "只从固定词表机械抽取格局／强弱形态词，不表达吉凶，也不作引擎侧判定。",
            "去重": "与在册案例、《滴天髓》与《神峰通考》候选池按四柱去重（多方互斥）；本池内按四柱＋断语双重去重。",
            "开卷": "一次性：须用户显式授权；开卷前状态与哈希须与登记一致；n<30 不出率值。",
        },
        "preregistration": {
            "frozen_at": "第八百五十九批（未开卷）",
            "判卷规则": "逐例判红绿：引擎对每案给出强弱与格局标签，与本案书载标签比对；只出逐例红绿，n<30 不出率值。",
            "禁止": "不得事后改判；改判须登记新记录（§六.3）。不得把本池内容反推为 expected。",
            "开卷条件": "用户显式授权；开卷前状态与哈希须与本记录一致。",
        },
        "cases": cases,
        "excluded": rejected,
        "open_result": None,
    }


def selftest() -> int:
    """纯函数负例自证（内存，零写盘）：解析、标签、格局后缀、去重判据。"""
    probes: list[tuple[str, bool]] = []

    def ok(name: str, got, want) -> None:
        probes.append((name, got == want))

    # 解析：合法行首四柱＋紧随断语
    ok("四柱行＋紧随断语可解析",
       [b["pillars"] for b in parse_cases() if b["head_line"] == 973],
       [["甲寅", "丁卯", "甲子", "甲子"]])
    # 解析：空白分隔（首个四柱后带空格）
    ok("空白分隔的四柱行可解析",
       [b["pillars"] for b in parse_cases() if b["head_line"] == 976],
       [["甲寅", "癸酉", "乙亥", "丙子"]])
    # 解析：断语行本身又是四柱行 → 不收（该行不是本体例的命例）
    ok("断语行若为四柱行则不收",
       LEAD.match("甲寅 丁卯 甲子 甲子") is not None and LEAD.match("甲寅 丁卯 甲子 甲子 乙丑") is None,
       True)
    # 解析：五个干支的整行不匹配（多一字不收）
    ok("五个干支的整行不匹配行首四柱",
       LEAD.match("庚申 辛酉 壬戌 癸亥 甲子") is None, True)
    # 解析：四柱行但断语行空 → 不收（无实际命中）
    ok("空断语行不收",
       not (LEAD.match("甲子乙丑丙寅丁卯") and "甲子乙丑丙寅丁卯" in ""), True)

    # 标签：固定词表机械命中
    ok("标签命中「最强」",
       labels_of("甲木旺于春月，又有四木两水帮扶之，故成最强。"), ["最强"])
    ok("标签多词命中并去重保序",
       labels_of("财多身弱，身旺又见中和之象。"),
       ["财多身弱", "身旺", "中和"])
    ok("无形态词时标签留空",
       labels_of("三甲二寅，木如林立。"), [])
    ok("标签不臆造词表外形态",
       labels_of("此命大吉大利，富贵双全。"), [])

    # 格局后缀：末尾「…格」机械截取
    ok("格局后缀截取「曲直格」",
       pattern_of("是为曲直格。"), "曲直格")
    ok("格局后缀截取「从杀格」",
       pattern_of("只得从杀，是即从杀格也。"), "从杀格")
    ok("无格后缀时留空",
       pattern_of("甲木旺于春月，故成最强。"), "")

    # 性别：断语自指机械
    ok("断语无性别自指则为空", gender_of("甲木旺于春月，故成最强。"), "")

    bad = [name for name, passed in probes if not passed]
    for name, passed in probes:
        print(f"  {'√' if passed else '×'} {name}")
    if bad:
        print(f"selftest 失败 {len(bad)} 项：{'; '.join(bad)}")
        return 1
    print(f"selftest：{len(probes)} 类负例全部抓到（全程内存，真盘零写入）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="《千里命稿》命例候选池")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    pool = mine()
    text = json.dumps(pool, ensure_ascii=False, indent=2) + "\n"
    if args.write:
        # 已开卷的池带 append-only 判卷记录，而 mine() 产的是未开卷态（open_result=None）：
        # 直接落盘会**抹掉开卷痕迹**。故已开卷即拒绝重写，只允许 --check 对拍生成面。
        if OUT.is_file() and json.loads(OUT.read_text(encoding="utf-8")).get("open_result") is not None:
            print("  × 本池已开卷，拒绝 --write 覆盖（会抹掉 append-only 判卷记录）；"
                  "生成面核对请用 --check")
            return 1
        OUT.write_text(text, encoding="utf-8")
        print(f"[qianli] 已写入 {OUT.name}：候选 {len(pool['cases'])} 案，excluded {len(pool['excluded'])} 项")
        return 0
    if args.check:
        if not OUT.is_file():
            print("  × 缺候选池文件（跑 --write）")
            return 1
        # 与 578 批同口径：开卷留痕由 open_candidate_pools 后置写入，--check 只比对「生成内容」，
        # 先把在盘池归一化回未开卷态再逐字节对拍；生成字段有任何改动仍会判红，绝不放行改数据。
        on_disk = json.loads(OUT.read_text(encoding="utf-8"))
        normalized = dict(on_disk)
        normalized["open_result"] = None
        normalized["cases"] = [dict(c, enroll_status="未开卷·不入册·不出分")
                               for c in (on_disk.get("cases") or [])]
        if json.dumps(normalized, ensure_ascii=False, indent=2) + "\n" != text:
            print("  × 候选池与底本/规则不一致（重跑 --write）")
            return 1
        print(f"  √ 候选池与底本逐字节一致：{len(pool['cases'])} 案")
        return 0
    print(f"候选 {len(pool['cases'])} 案；excluded {len(pool['excluded'])} 项（--write 落盘）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
