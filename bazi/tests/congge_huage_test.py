# -*- coding: utf-8 -*-
"""从格／化格判据引文回验：27 个引文键、29 个「书名＋源L＋引文」组逐条回指（八字科；601 批立）。

**为什么查这一块**

`congrge.py` 是八字最大的判据模块（814 行：从格 `_from_judge`、化格 `hua_judge`、
格局成败 `judge_pattern_cheng_bai`），它的书证全部集中在 `data/verdicts.json` 的两节
（`从格引文`／`化格引文`），由 `_common._CONG`／`_HUA` 取出、拼进 `basis` 印进报告。
599／600 批把 `basis` 的 53 个键核过一遍，但那两节的**引文真值源**不在 `basis` 里——
它们用 `《从象》任注『…』` 这种「书名＋篇名＋直角引号」形态，**没有 `源L`、没有 `「」`**，
门的三要素（`《书名》`＋`源L####`＋`「引文」`）一条都不满足，整节对门不存在。

601 批现场点数（**改前**，32 条引文串展开子字段）：

    逐字可回指 24｜节录未标省略 2｜缩写符 1｜跨行拼接 1｜引擎口径 3｜措辞漂移 1
    带「源L」0 条；门可见锚 0 个；底本归属错 1 处
    （从象·假从两章记在 wikitext 名下，实测只在 dz 阐微本）

**601 批改后（本文件守的状态）**

    27 键／**29 个引文组**／**29 组全部单行逐字命中**
    按底本：滴天髓闡微(dz) 12｜滴天髓(wikitext) 6｜千里命稿 5｜三命通会 6
    引擎口径 3 条已冠「（引擎口径…）」与书证分离；零消费 3 条已就地标注
    `congrge.py` 源L 锚 **1 → 14**（带引文 **0 → 10**）

**两条不改的**

① 判据阈值（from_weight≥4.0、食伤≥3.5／3.0／2.5、主导差<0.8、sheng_fu≥5.0）
   在 24 份底本里**一个数字都没有**——它们是引擎自定的量化口径，不是书证；本文件只
   钉「底本无此数」这个事实，不给它们编出处。
② 假从／真从的灰区（ZC014 等）不属引文层，仍留在 `congrge.py` docstring 的灰区登记里。

对应文档：`bazi/references/bazi_congge_huage.md`。零行为变更：只碰引注字符串与
docstring，不动判据、不动阈值、不动表值。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

SRC = BAZI / "data" / "sources"
VERDICTS = BAZI / "data" / "verdicts.json"
CONGRGE = BAZI / "scripts" / "bazi_factors" / "congrge.py"

# 书名前缀 → 底本文件名。顺序有意义：「滴天髓阐微」必须排在「滴天髓」之前（前缀包含）。
BOOK_OF = (
    ("滴天髓阐微", "ditian_sui_chanwei_dz.dz.txt"),
    ("滴天髓", "di-tian-sui.wikitext.txt"),
    ("千里命稿", "qianli_minggao_dz.dz.txt"),
    ("三命通会", "sanming_tonghui_dz.dz.txt"),
)
GROUPS = ("从格引文", "化格引文")

SEG = re.compile(r"《([^》]+)》|源L(\d+)|「([^」]*)」")
_THREE = re.compile(r"《([^》]+)》|源L(\d+)|「([^」]*)」")

# —— 登记值（改前改后都要能被现场重算，漂了就红）——
N_KEYS = 27          # 两节里非 _meta 的字符串键与 dict 键（verse_source 是路标不计）
N_GROUPS = 29        # 「书名＋源L＋引文」组数
N_BY_BOOK = {
    "ditian_sui_chanwei_dz.dz.txt": 12,
    "di-tian-sui.wikitext.txt": 6,
    "qianli_minggao_dz.dz.txt": 5,
    "sanming_tonghui_dz.dz.txt": 6,
}
ENGINE_ONLY = ("cong_shen_chong", "cong_bu_pan", "yinbi_wuqi")
UNUSED = ("hua_gu_zhen", "hua_hua_shen", "verse_note")
THRESHOLDS = ("4.0", "3.5", "3.0", "2.5", "0.8", "5.0")
N_ANCHORS = 14       # congrge.py 里含「源L」的行数（770 批伤官合杀分支 +1）
N_QUOTED = 10        # 其中锚后紧跟「引文」的条数（770 批伤官合杀分支 +1）

OK_MSG = ("√ 从格／化格引文：27 键／29 组全部单行逐字命中（dz 12·wikitext 6·千里 5·通会 6）；"
          "3 条引擎口径与书证分离；阈值 0 书证已登记；congrge.py 源L 锚 1→14（带引文 0→10）")

_LINES: dict[str, list[str]] = {}


def lines_of(name: str) -> list[str]:
    if name not in _LINES:
        _LINES[name] = (SRC / name).read_text(encoding="utf-8").splitlines()
    return _LINES[name]


def load() -> dict:
    return json.loads(VERDICTS.read_text(encoding="utf-8"))


def book_for(title: str) -> str | None:
    for prefix, fname in BOOK_OF:
        if title.startswith(prefix):
            return fname
    return None


def groups_of(value: str) -> list[tuple[str | None, int | None, str]]:
    """把一个引文串拆成 [(底本, 行号, 引文)]；底本／行号取最近的前置声明。"""
    out: list[tuple[str | None, int | None, str]] = []
    book: str | None = None
    line: int | None = None
    for m in _THREE.finditer(value):
        if m.group(1):
            book = book_for(m.group(1))
        elif m.group(2):
            line = int(m.group(2))
        else:
            out.append((book, line, m.group(3)))
    return out


def collect(data: dict, group: str) -> list[tuple[str, str | None, int | None, str]]:
    """展开一节的（键, 底本, 行号, 引文）；dict 子字段逐条展开。"""
    rows: list[tuple[str, str | None, int | None, str]] = []
    for k, v in data[group].items():
        if k.startswith("_") or k == "verse_source":
            continue
        # dict 值：locator 形如 data/sources/<底本>:<行>，子字段引文沿用该底本/行
        loc_book: str | None = None
        loc_line: int | None = None
        if isinstance(v, dict):
            m = re.search(r"data/sources/([\w\-\.]+?\.txt):(\d+)", v.get("locator") or "")
            if m:
                loc_book, loc_line = m.group(1), int(m.group(2))
        vals: list[str] = []
        if isinstance(v, str):
            vals.append(v)
        elif isinstance(v, list):
            vals += [x for x in v if isinstance(x, str)]
        elif isinstance(v, dict):
            for sub, sv in v.items():
                if sub in ("locator", "note") or not isinstance(sv, str):
                    continue
                vals.append(sv)
        for s in vals:
            got = groups_of(s)
            if not got and loc_book:
                # 三命通会两条：引文是不带「」的整串，行号由 locator 给
                q = re.search(r"「([^」]*)」", s)
                rows.append((k, loc_book, loc_line, q.group(1) if q else s))
                continue
            for book, line, quote in got:
                rows.append((k, book or loc_book, line or loc_line, quote))
    # 专旺五格：行号不在值里，在 _zhuan_wang_meta 里按「格名L####」顺序登记
    meta = data[group].get("_zhuan_wang_meta") or ""
    lines = [int(x) for x in re.findall(r"L(\d+)", meta)]
    keys = ("zhuan_wang_mu", "zhuan_wang_huo", "zhuan_wang_tu",
            "zhuan_wang_jin", "zhuan_wang_shui")
    if len(lines) == len(keys):
        for k, ln in zip(keys, lines):
            rows.append((k, "qianli_minggao_dz.dz.txt", ln, data[group][k]))
    return rows


def all_rows(data: dict) -> list[tuple[str, str | None, int | None, str]]:
    rows: list[tuple[str, str | None, int | None, str]] = []
    for g in GROUPS:
        rows += collect(data, g)
    return rows


def quote_ok(book: str, line: int, quote: str) -> bool:
    """引文（按省略号分段）须全部落在该底本该行的同一行内。"""
    ls = lines_of(book)
    if not (0 < line <= len(ls)):
        return False
    seg = ls[line - 1]
    return all(part in seg for part in quote.split("…"))


def _report(errs: list[str]) -> int:
    if errs:
        print("× 从格／化格引文回验未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 逐条回指
def check_quote_lines(errs: list[str], data: dict | None = None) -> None:
    data = load() if data is None else data
    rows = all_rows(data)
    if len(rows) != N_GROUPS:
        errs.append(f"引文组应 {N_GROUPS} 组，实得 {len(rows)}——引文增删须同步登记")
    for k, book, line, quote in rows:
        if book is None:
            errs.append(f"{k}：引文前没有可解析的《书名》 → 「{quote[:24]}」")
            continue
        if line is None:
            errs.append(f"{k}：引文前没有源L → 「{quote[:24]}」")
            continue
        if not quote_ok(book, line, quote):
            errs.append(f"{k}：源L{line}（{book}）非单行逐字 → 「{quote[:28]}」")


# ============================================================ ② 基数与底本分布
def check_census(errs: list[str], data: dict | None = None) -> None:
    data = load() if data is None else data
    keys = [k for g in GROUPS for k in data[g]
            if not k.startswith("_") and k != "verse_source"]
    if len(keys) != N_KEYS:
        errs.append(f"引文键应 {N_KEYS} 个，实得 {len(keys)}")
    tally: dict[str, int] = {}
    for _k, book, _l, _q in all_rows(data):
        tally[book or "?"] = tally.get(book or "?", 0) + 1
    if tally != N_BY_BOOK:
        errs.append(f"底本分布应 {N_BY_BOOK}，实得 {tally}")


# ============================================================ ③ 引擎口径与书证分离
def check_engine_only(errs: list[str], data: dict | None = None) -> None:
    data = load() if data is None else data
    for g in GROUPS:
        for k in ENGINE_ONLY:
            if k not in data[g]:
                continue
            if "引擎口径" not in data[g][k]:
                errs.append(f"{g}.{k} 是引擎口径陈述，却未冠「（引擎口径…）」——会被读成书证")


# ============================================================ ④ 零消费条目标注
def check_unused(errs: list[str]) -> None:
    data = load()
    blob = ""
    for sub in ("scripts", "core"):
        for p in (BAZI / sub).rglob("*.py"):
            try:
                blob += p.read_text(encoding="utf-8", errors="replace")
            except (FileNotFoundError, PermissionError):
                # 并发全测面下，别的测试的临时探针可能在 rglob 与 read_text 之间被 unlink，
                # 或 Windows 杀软/编辑器瞬时锁文件（781 批 --full 偶发 PermissionError）。
                # 这种瞬时不可读不是本门要看的源码，跳过即可（768 批并发 16 的竞态）。
                continue
    for g in GROUPS:
        for k in UNUSED:
            if k not in data[g]:
                continue
            if f'["{k}"]' in blob:
                errs.append(f"{g}.{k} 已登记为「零消费」，但源码里出现了取值 —— 登记过期，须重核")
            if "零消费" not in data[g][k]:
                errs.append(f"{g}.{k} 零消费但未标注——读者无从知道它不印报告")


# ============================================================ ⑤ 阈值无书证
def check_thresholds(errs: list[str]) -> None:
    """判据阈值是引擎自定，底本里不应出现；出现即说明我漏读了一段量化口径。"""
    for t in THRESHOLDS:
        hit = [(p.name, i + 1) for p in sorted(SRC.glob("*.txt"))
               for i, l in enumerate(p.read_text(encoding="utf-8",
                                                errors="replace").splitlines())
               if t in l]
        if hit:
            errs.append(f"阈值「{t}」在底本里出现（{hit[:2]}）——须回读该段，"
                        f"本批「阈值无书证」的结论作废")


# ============================================================ ⑥ 化格真化：两底本异文
def check_yiwen(errs: list[str]) -> None:
    """同一「真化」条件，滴天髓本与阐微本原注写法不同——如实并列，不调和。"""
    di = lines_of("di-tian-sui.wikitext.txt")[340]          # L341
    dz = lines_of("ditian_sui_chanwei_dz.dz.txt")[5050]     # L5051
    a = "不遇壬癸甲乙庚（印，劫，官）"
    b = "合遇壬、癸、甲、乙、戊，而有一辰字"
    if a not in di:
        errs.append(f"《滴天髓》L341 未见「{a}」——异文甲已漂")
    if b not in dz:
        errs.append(f"《滴天髓闡微》L5051 未见「{b}」——异文乙已漂")
    if a == b:
        errs.append("两条异文被写成了同一句——异文并存的登记失真")
    hua = load()["化格引文"]["hua_zhen"]
    if "不遇壬癸甲乙庚" not in hua:
        errs.append("化格判据未取《滴天髓》侧写法——若改取阐微本「有一辰字」，"
                    "即属判据变更，须单独立批")
    if "一辰字" in hua:
        errs.append("化格判据混入了阐微本「有一辰字」而不自知——两底本条件不同，不可混拼")


# ============================================================ ⑦ 底本归属
def check_attribution(errs: list[str]) -> None:
    """从象／假从两章只在 dz 阐微本；578 批把它们记在 wikitext 名下，601 批更正。"""
    di = "\n".join(lines_of("di-tian-sui.wikitext.txt"))
    dz = "\n".join(lines_of("ditian_sui_chanwei_dz.dz.txt"))
    probes = {
        "从象章标题": "十二  从象",
        "从旺定义": "从旺者，四柱皆比劫",
        "从气定义": "从气者，不论财官",
        "顺局诗": "从儿不管身强弱",
    }
    for name, s in probes.items():
        if s in di:
            errs.append(f"{name}「{s}」竟在《滴天髓》wikitext 里——归属结论须重核")
        if s not in dz:
            errs.append(f"{name}「{s}」不在 dz 阐微本里——底本变了，须重指")
    meta = load()["从格引文"]["_meta"]
    if "wikitext" in meta and "從化論" in meta and "只在" not in meta:
        errs.append("从格引文._meta 仍把从象／从假两章记在 wikitext 名下")


# ============================================================ ⑧ 门可见性
def check_gate_visible(errs: list[str]) -> None:
    src = CONGRGE.read_text(encoding="utf-8")
    n = sum(1 for l in src.splitlines() if "源L" in l)
    q = len(re.findall(r"源L\d+「", src))
    if n != N_ANCHORS:
        errs.append(f"congrge.py 含源L 的行应 {N_ANCHORS}，实得 {n}——锚增删须同步登记")
    if q != N_QUOTED:
        errs.append(f"congrge.py 带引文锚应 {N_QUOTED}，实得 {q}")
    if "L5238" in src:
        errs.append("congrge.py 仍留着错行号 L5238（假化章命例实为源L5247）")


# ============================================================ ⑨ 变异自证
def check_mutations(errs: list[str]) -> None:
    data = load()
    # ① 改一字 → 逐字回指应判红
    bad = json.loads(json.dumps(data))
    bad["从格引文"]["zhen_cong"] = bad["从格引文"]["zhen_cong"].replace(
        "绝无一毫生扶之意", "绝无一毫生扶之心")
    if not _has_red(check_quote_lines, bad):
        errs.append("变异①未被识别：改一字后仍判逐字命中——判据失效")
    # ② 改行号 → 应判红
    bad = json.loads(json.dumps(data))
    bad["从格引文"]["cong_shi"] = bad["从格引文"]["cong_shi"].replace("源L4911", "源L4912")
    if not _has_red(check_quote_lines, bad):
        errs.append("变异②未被识别：行号挪一行后仍判通过")
    # ③ 去掉省略号 → 跨字拼接应判红
    bad = json.loads(json.dumps(data))
    bad["从格引文"]["cong_wang_qiang"] = bad["从格引文"]["cong_wang_qiang"].replace(
        "」；源L4909「", "")
    if not _has_red(check_quote_lines, bad):
        errs.append("变异③未被识别：两条拼接成一条后仍判通过")
    # ④ 抹掉引擎口径标记 → ③ 检查应判红（纯内存，不写真盘）
    bad = json.loads(json.dumps(data))
    bad["从格引文"]["cong_bu_pan"] = bad["从格引文"]["cong_bu_pan"].replace("引擎口径", "书证")
    if not _has_red(check_engine_only, bad):
        errs.append("变异④未被识别：引擎口径标记被抹掉后仍判通过")
    # ⑤ 换书名 → 底本归属应判红
    bad = json.loads(json.dumps(data))
    bad["从格引文"]["cong_qi"] = bad["从格引文"]["cong_qi"].replace(
        "《滴天髓阐微·从象》", "《滴天髓》")
    if not _has_red(check_quote_lines, bad):
        errs.append("变异⑤未被识别：把 dz 章记到 wikitext 名下仍判通过")


def _has_red(fn, data: dict) -> bool:
    e: list[str] = []
    try:
        fn(e, data)
    except TypeError:
        e.append("签名不符")
    return bool(e)


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 二十九组逐条回指", lambda e: check_quote_lines(e)),
        ("② 基数与底本分布", lambda e: check_census(e)),
        ("③ 引擎口径分离", check_engine_only),
        ("④ 零消费标注", check_unused),
        ("⑤ 阈值无书证", check_thresholds),
        ("⑥ 化格真化两底本异文", check_yiwen),
        ("⑦ 从象假从底本归属", check_attribution),
        ("⑧ 门可见性", check_gate_visible),
        ("⑨ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
