# -*- coding: utf-8 -*-
"""引文真值源全表台账：`verdicts.json` 九节 69 条逐条判定可回指性（八字科；605 批立）。

**为什么做这张台账**

`data/verdicts.json` 是本科**引文的唯一真值源**（AGENTS.md §三：断语/引文进 data，
代码只留算法）。601／603／604 三批已把「从格／化格」「病药」「格局成败救应」三节
逐条回验并补上行号，但**没人系统看过整张表**：哪些条目对门可见、哪些行号登记在别处、
哪些根本不是书证引文——全靠人记。

本批把整表**按门自己的口径**判定一遍（复用 `check_rule_registry` 的 `norm`／
`_corpora_for_book`／`_seg_hit`，不自己重写一套），结果冻进本文件：

    A 可回指     25  值内《书名》源L####「引文」三要素齐备，且引文在该行邻域逐字命中
    E locator    16  dict 值自带 quote ＋ locator（路径:行号）⇒ 由 check_verdicts_quotes 守
    F 行号在他处 9  值本身是底本逐字引文，行号登记在**本节别处**（_meta／verse_source／locator 键）
    B 指针       9  值里只有书名／行号，没有引文（所本／verse_source 等路标）
    D 非引文     10  引擎的今译／口径陈述／标签／说明——**不是引文**
    T 待办        0  值是底本逐字引文，却全节找不到对应行号 ⇒ 引文存在但不可回验

**T 待办 = 0**：整张表没有「引文在库里却查不到行号」的条目。

台账不是一次性快照：测试每次**现场重算**整表并与冻版逐格比对，任何一条值改了状态
（可回指↔非引文、待办出现、行号漂移）都会当场判红。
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
for _p in (str(BAZI / "dev_tools"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import check_rule_registry as GATE  # noqa: E402

VERDICTS = BAZI / "data" / "verdicts.json"
SRC = BAZI / "data" / "sources"

ANCHOR = re.compile(r"源\s*L\s*(\d+)")
QUOTE = re.compile(r"「([^」]{4,200})」")
BOOK = re.compile(r"《([^》]{2,24})》")
LOCATOR = re.compile(r"^data/sources/([\w\-\.]+\.txt):(\d+)$")

# —— 冻版台账（现场重算后逐格比对；改动值即判红）——
LEDGER = {
    "格局提纲": {
        "text": "F 行号在他处",
        "所本": "B 指针",
        "locator": "B 指针"
    },
    "格局顺逆": {
        "顺用": "E locator",
        "逆用": "E locator"
    },
    "不适用": {
        "建禄格": "B 指针",
        "杂气格": "B 指针"
    },
    "格局成败引文": {
        "sha_ren_yin_po": "D 非引文",
        "shang_pei_sha_yin": "D 非引文",
        "shang_jin_shui_yao_jian_guan": "A 可回指",
        "cai_po_shenruo_guan": "A 可回指",
        "cai_cheng_guan_shi": "D 非引文",
        "cai_jiu_sha": "D 非引文",
        "cai_po_sha": "A 可回指",
        "cai_jiu_shi_hua": "A 可回指",
        "cai_po_bi": "A 可回指",
        "cheng_wu_ji": "D 非引文",
        "yin_jiu_he_cai": "A 可回指",
        "jianlu_jiu_he_shang": "A 可回指",
        "cheng_structure": "D 非引文",
        "jiu_cheng": "A 可回指",
        "po_no_jiu": "D 非引文",
        "zheng_guan_chun_yi_sanming": "E locator",
        "pian_guan_zhi_hua_sanming": "E locator",
        "ge_cheng_bai_sanming": "E locator"
    },
    "化格引文": {
        "verse": "F 行号在他处",
        "verse_source": "B 指针",
        "hua_zhen": "A 可回指",
        "hua_tong_ling": "A 可回指",
        "hua_jia": "A 可回指",
        "hua_bu": "A 可回指",
        "hua_gu_zhen": "A 可回指",
        "hua_hua_shen": "A 可回指"
    },
    "从格引文": {
        "cong_wang_qiang": "A 可回指",
        "cong_qi": "A 可回指",
        "cong_shi": "A 可回指",
        "cong_er": "A 可回指",
        "zhuan_wang_mu": "F 行号在他处",
        "zhuan_wang_huo": "F 行号在他处",
        "zhuan_wang_tu": "F 行号在他处",
        "zhuan_wang_jin": "F 行号在他处",
        "zhuan_wang_shui": "F 行号在他处",
        "zhen_cong": "A 可回指",
        "jia_cong": "A 可回指",
        "cong_shen_chong": "D 非引文",
        "sheng_fu_jue_wu": "A 可回指",
        "yinbi_wuqi": "A 可回指",
        "zhong_you_yin_bi": "A 可回指",
        "cong_bu_pan": "D 非引文",
        "verse": "F 行号在他处",
        "verse_source": "B 指针",
        "verse_note": "A 可回指",
        "cong_sha_sanming": "E locator",
        "cong_cai_sanming": "E locator"
    },
    "病药引文": {
        "label": "D 非引文",
        "thesis": "F 行号在他处",
        "所本": "B 指针",
        "note": "A 可回指"
    },
    "滴天髓任注本": {
        "用神总法": "E locator",
        "月令提纲": "E locator",
        "八格": "E locator",
        "两气成象": "E locator",
        "清浊": "E locator",
        "寒暖": "E locator",
        "燥湿": "E locator",
        "verification_note": "B 指针"
    },
    "看命口诀": {
        "月令为命": "E locator",
        "神煞以五行为本": "E locator",
        "verification_note": "B 指针"
    }
}

TALLY = {
    "A 可回指": 25,
    "E locator": 16,
    "F 行号在他处": 9,
    "B 指针": 9,
    "D 非引文": 10,
    "T 待办": 0
}

TOTAL = 69

_CACHE: dict[str, list[str]] = {}


def lines_of(name: str) -> list[str]:
    if name not in _CACHE:
        _CACHE[name] = (SRC / name).read_text(encoding="utf-8", errors="replace").splitlines()
    return _CACHE[name]


def books_of(book: str) -> list[str]:
    """书名 → 候选底本（照抄门 `_corpora_for_book`：同名多本全收）。"""
    return [p.name for p in GATE._corpora_for_book(book)]


def hit(files: list[str], ln: int, quote: str) -> bool:
    """引文是否落在该行邻域（窗口 L(n-1)..L(n+3)，段段命中）。"""
    nq = GATE.norm(quote)
    if not nq:
        return False
    for fn in files:
        ls = lines_of(fn)
        if not (0 < ln <= len(ls)):
            continue
        win = "".join(GATE.norm(x) for x in ls[max(0, ln - 2):ln + 3])
        if GATE._seg_hit(quote, win):
            return True
    return False


def anchors_in(text: str) -> list[tuple[list[str], int]]:
    out = []
    for m in ANCHOR.finditer(text):
        bms = BOOK.findall(text[max(0, m.start() - 40):m.start()])
        out.append((list(reversed(bms)), int(m.group(1))))
    return out


def is_real_quote(q: str) -> bool:
    """是不是书证引文（而不是「论建禄月劫」这类**篇名**）。"""
    q = q.strip()
    if len(q) < 8:
        return False
    if any(t in q for t in ("论", "说", "章", "篇", "诀", "歌", "卷")) and len(q) < 14:
        return False
    return True


def entry_quotes(v) -> list[str]:
    if isinstance(v, dict):
        return [v.get("quote", "")] if v.get("quote") else []
    if isinstance(v, list):
        return [x for x in v if isinstance(x, str)]
    if not isinstance(v, str):
        return []
    qs = QUOTE.findall(v)
    if qs:
        return qs
    s = re.sub(r"（[^）]*）\s*$", "", v).strip()
    return [s] if len(s) >= 4 else []


def quote_in_any_book(q: str) -> bool:
    n = GATE.norm(q)
    if len(n) < 4:
        return False
    for p in SRC.glob("*.txt"):
        if n in GATE.norm(p.read_text(encoding="utf-8", errors="replace")):
            return True
    return False


def declared_lines(body: dict) -> list[tuple[list[str], int]]:
    """本节声明的（候选底本, 行号）：源L 锚 ＋ locator 键 ＋ dict 的 locator ＋ 路径＋裸行号。"""
    out: list[tuple[list[str], int]] = []
    for k, v in body.items():
        if isinstance(v, str):
            for (bms, ln) in anchors_in(v):
                if bms:
                    out.append((books_of(bms[0]), ln))
            m = LOCATOR.match(v.strip())
            if m and (SRC / m.group(1)).exists():
                out.append(([m.group(1)], int(m.group(2))))
            pm = re.search(r"data/sources/([\w\-\.]+\.txt)", v)
            if pm and (SRC / pm.group(1)).exists():
                for lm in re.finditer(r"(?<![A-Za-z0-9_])L(\d{1,5})", v):
                    out.append(([pm.group(1)], int(lm.group(1))))
        elif isinstance(v, dict):
            m = LOCATOR.match(str(v.get("locator") or "").strip())
            if m and (SRC / m.group(1)).exists():
                out.append(([m.group(1)], int(m.group(2))))
    return out


def classify_section(body: dict) -> dict[str, str]:
    lines = declared_lines(body)
    out: dict[str, str] = {}
    for k, v in body.items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and v.get("locator"):
            out[k] = "E locator"
            continue
        quotes = entry_quotes(v)
        own = False
        if isinstance(v, str):
            for (bms, ln) in anchors_in(v):
                qs = QUOTE.findall(v)
                if bms and qs and hit(books_of(bms[0]), ln, qs[0]):
                    own = True
                    break
        if own:
            out[k] = "A 可回指"
            continue
        found = False
        for q in quotes:
            if not is_real_quote(q):
                continue
            for (files, ln) in lines:
                if hit(files, ln, q):
                    found = True
                    break
            if found:
                break
        if found:
            out[k] = "F 行号在他处"
        elif any(is_real_quote(q) and quote_in_any_book(q) for q in quotes):
            out[k] = "T 待办"
        else:
            txt = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
            if BOOK.search(txt) or ANCHOR.search(txt) or LOCATOR.match(txt.strip()):
                out[k] = "B 指针"
            else:
                out[k] = "D 非引文"
    return out


def ledger_now(doc: dict) -> dict[str, dict[str, str]]:
    out = {}
    for sec, body in doc.items():
        if sec == "_meta" or not isinstance(body, dict):
            continue
        out[sec] = classify_section(body)
    return out


def _report(errs: list[str]) -> int:
    if errs:
        print("× 引文真值源台账核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 引文真值源台账：九节 %d 条逐格相符（A 可回指 %d／E locator %d／F 行号在他处 %d／"
          "B 指针 %d／D 非引文 %d），T 待办 %d"
          % (TOTAL, TALLY["A 可回指"], TALLY["E locator"], TALLY["F 行号在他处"],
             TALLY["B 指针"], TALLY["D 非引文"], TALLY["T 待办"]))
    return 0


# ============================================================ ① 整表逐格比对
def check_ledger(errs: list[str], doc: dict | None = None) -> None:
    doc = json.loads(VERDICTS.read_text(encoding="utf-8")) if doc is None else doc
    now = ledger_now(doc)
    if set(now) != set(LEDGER):
        errs.append(f"节的集合变了：多 {set(now) - set(LEDGER)}／少 {set(LEDGER) - set(now)}")
    for sec, st in LEDGER.items():
        cur = now.get(sec, {})
        for k, v in st.items():
            if k not in cur:
                errs.append(f"{sec}.{k}：条目不见了")
            elif cur[k] != v:
                errs.append(f"{sec}.{k}：状态 {cur[k]} ≠ 登记 {v}")
        for k in cur:
            if k not in st:
                errs.append(f"{sec}.{k}：新增条目未登记（状态 {cur[k]}）")


# ============================================================ ② 待办必须为零
def check_no_todo(errs: list[str]) -> None:
    doc = json.loads(VERDICTS.read_text(encoding="utf-8"))
    now = ledger_now(doc)
    todo = [f"{s}.{k}" for s, st in now.items() for k, v in st.items() if v == "T 待办"]
    if todo:
        errs.append(f"出现 T 待办（引文在库里却查不到行号）：{todo}")


# ============================================================ ③ 计数与登记一致
def check_counts(errs: list[str]) -> None:
    doc = json.loads(VERDICTS.read_text(encoding="utf-8"))
    now = ledger_now(doc)
    tally: dict[str, int] = {}
    total = 0
    for st in now.values():
        total += len(st)
        for v in st.values():
            tally[v] = tally.get(v, 0) + 1
    if total != TOTAL:
        errs.append(f"总条数应 {69}，实得 {total}")
    for k, want in TALLY.items():
        if tally.get(k, 0) != want:
            errs.append(f"{k} 应 {want}，实得 {tally.get(k, 0)}")


# ============================================================ ④ A 类逐条再验
def check_a_class(errs: list[str]) -> None:
    """A 类必须**当场**在所署行号命中（台账不是快照，是现场判定）。"""
    doc = json.loads(VERDICTS.read_text(encoding="utf-8"))
    now = ledger_now(doc)
    for sec, st in now.items():
        body = doc[sec]
        for k, v in st.items():
            if v != "A 可回指":
                continue
            raw = body[k]
            ok = False
            for (bms, ln) in anchors_in(raw):
                qs = QUOTE.findall(raw)
                if bms and qs and hit(books_of(bms[0]), ln, qs[0]):
                    ok = True
                    break
            if not ok:
                errs.append(f"{sec}.{k}：标 A 可回指，但现场已命中不了")


# ============================================================ ⑤ 变异自证
def check_mutations(errs: list[str]) -> None:
    doc = json.loads(VERDICTS.read_text(encoding="utf-8"))
    e: list[str] = []
    bad = json.loads(json.dumps(doc))
    bad["从格引文"]["cong_qi"] = "《神峰通考·从象》源L4910「从气者气势在木火／金水」"
    check_ledger(e, bad)
    if not e:
        errs.append("变异①未被识别：把一条引文改成另一书的行号仍判通过")
    e = []
    bad = json.loads(json.dumps(doc))
    bad["格局成败引文"]["cheng_structure"] = "《子平真诠评注》源L136「食神生财，或食带煞而无财」"
    check_ledger(e, bad)
    if not e:
        errs.append("变异②未被识别：把概述改写成引文仍判通过")
    e = []
    bad = json.loads(json.dumps(doc))
    bad["病药引文"]["new_key"] = "《滴天髓阐微》源L4906「绝无一毫生扶之意」"
    check_ledger(e, bad)
    if not e:
        errs.append("变异③未被识别：新增条目未登记仍判通过")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 整表逐格比对", check_ledger),
        ("② 待办必须为零", check_no_todo),
        ("③ 计数与登记一致", check_counts),
        ("④ A 类当场再验", check_a_class),
        ("⑤ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
