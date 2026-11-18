# -*- coding: utf-8 -*-
"""八字 `verdicts.json` 的 `text` 字段逐字回验门（第五百七十八批）。

为什么补这个门：465 批的 `check_rule_registry.check_verdicts_quotes` 只回验
`quote/full_quote/cond_quote/verse_quote` 四个字段名，**不含 `text`**。于是
「格局提纲」与「格局顺逆」这三条 narrate 实际会印出的书源句长期在门的盲区里：
578 批逐字核对《子平真诠评注》底本 L121 时实抓到两类问题——
  ① `_meta.说明` 与「格局成败引文._meta」两处**假声明**：前者称《子平真诠》
     「原书全文未入库，不标 offset」，而评注本底本明明在库、且有 36 例 ZP 案例
     以它为书源（AGENTS.md §六.2／§六.3）；后者称「值=书源句逐字」，实测 15 条
     里只有 4 条是逐字连续子串（三态分类见 references/bazi_ziping_zhenquan.md §三）。
  ② `逆用.text` 作「煞伤劫刃，**此**用神之不善…」，在库底本无「此」字。按 561 批
     异说并存口径**保留输出**（改字会动 golden 措辞指纹，其期望值钉在六爻
     readout_ledger，改它属跨科写），登记为「异文」；本门要求底本原句逐字命中、
     保留理由齐备、且输出与底本只差 ≤1 字，防止借异文名义塞任意改写。
本门把这两类都变成机械判据，不改共享件（devkit/shared 的 [12] 门跨科共用），
只在八字侧新增 ondemand 轻门，CI 直呼。

    python bazi/dev_tools/check_verdict_text.py             # 真盘全量
    python bazi/dev_tools/check_verdict_text.py --selftest  # 负例自证（纯内存夹具）

自检夹具只走内存（不写真盘，AGENTS.md §四.8）。
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
VERDICTS = ROOT / "data" / "verdicts.json"
SRC = ROOT / "data" / "sources"
TARGET = "data/sources/ziping_zhenquan_pingzhu_dz.dz.txt"
# 每条引文的特征起首：防止「逐字命中同一行」却被换成隔壁那半句（顺用↔逆用串位）
ANCHOR = {"格局提纲": "八字用神", "格局顺逆.顺用": "财官印食",
          "格局顺逆.逆用": "煞伤劫刃"}
LOC = re.compile(r"(data/sources/[\w\-\.]+\.(?:dz|wikitext)\.txt):(\d+)")
DROP = re.compile(r"[\s\W_]+")
FOLD = str.maketrans({"闡": "阐", "淵": "渊", "評": "评", "註": "注"})


def norm(s) -> str:
    return DROP.sub("", str(s))


def _one_char_variant(out: str, src: str) -> bool:
    """输出与底本原句只差 ≤1 字的插入/删除/替换（防借「异文」塞任意改写）。"""
    if out == src:
        return False
    if abs(len(out) - len(src)) > 1:
        return False
    if len(out) == len(src):
        return sum(a != b for a, b in zip(out, src)) <= 1
    long_, short_ = (out, src) if len(out) > len(src) else (src, out)
    return any(long_[:i] + long_[i + 1:] == short_ for i in range(len(long_)))


def fold_title(s: str) -> str:
    return "".join(s.split()).translate(FOLD)


def verify(doc: dict, lines_of=None) -> tuple[list[str], list[str]]:
    """→ (判红明细, 已验条目名)。lines_of(f) 可注入夹具底本行列表。"""
    problems: list[str] = []
    checked: list[str] = []

    def get_lines(f: str):
        if lines_of is not None:
            return lines_of(f)
        p = ROOT / f
        return p.read_text(encoding="utf-8", errors="replace").splitlines() if p.exists() else None

    # ① 三条 text 回验：逐字命中，或按「异文」登记只差一字的通行本句
    targets = [("格局提纲", doc.get("格局提纲"))]
    for side in ("顺用", "逆用"):
        targets.append((f"格局顺逆.{side}", (doc.get("格局顺逆") or {}).get(side)))
    for name, e in targets:
        if not isinstance(e, dict):
            problems.append(f"{name} 缺失或不是对象")
            continue
        text, loc, src = e.get("text"), str(e.get("locator") or ""), str(e.get("所本") or "")
        if not text or not loc or not src:
            problems.append(f"{name} 缺 text／locator／所本 之一（三者都是逐字声明的要件）")
            continue
        m = LOC.fullmatch(loc)
        if not m:
            problems.append(f"{name}.locator 格式不合法：{loc!r}")
            continue
        f, n = m.group(1), int(m.group(2))
        L = get_lines(f)
        if L is None:
            problems.append(f"{name}.locator 指向不存在的底本 {f}")
            continue
        if not (1 <= n <= len(L)):
            problems.append(f"{name}.locator 行号 L{n} 超出底本（共 {len(L)} 行）")
            continue
        line = norm(L[n - 1])
        if norm(ANCHOR.get(name, "")) and norm(ANCHOR[name]) not in norm(text):
            problems.append(f"{name}.text 缺本条特征起首「{ANCHOR[name]}」"
                            "（同行的另一半句也算逐字命中，须防顺用/逆用串位）")
            continue
        if norm(text) in line:
            kind = "逐字"
        else:
            var = e.get("异文") or {}
            original = str(var.get("底本原句") or "")
            reason = str(var.get("保留理由") or "")
            if not (isinstance(var, dict) and original and reason
                    and norm(original) in line and _one_char_variant(norm(text), norm(original))):
                problems.append(
                    f"{name}.text 非所署行逐字子串，且「异文」登记不成立"
                    "（须：底本原句逐字命中该行、保留理由非空、与输出只差≤1 字）"
                    f" → {text[:30]!r}")
                continue
            kind = "异文（只差一字，已登记）"
        # ② 书名与 provenance 对齐（572 批「引文张冠李戴」的机械防线）
        # 按 provenance 的 source_file 反查，不按文件名猜后缀（dz/wikitext 两种后缀都可能在册）
        title = ""
        for meta_path in SRC.glob("*.provenance.json"):
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if (meta.get("source_file") or "").endswith(Path(f).name):
                title = fold_title(meta.get("title") or "")
                break
        book = re.findall(r"《([^》]{2,16})》", src)
        claimed = fold_title(book[0].split("·")[0]) if book else ""
        if not title or not claimed or not (claimed in title or title in claimed):
            problems.append(f"{name}.所本 书名「{claimed}」与底本 provenance「{title}」不符"
                            "（防跨书张冠李戴）")
            continue
        checked.append(f"{name}〔{kind}〕")

    # ③ 假事实防线：底本在盘时不得再声称「原书全文未入库」
    meta = str((doc.get("_meta") or {}).get("说明") or "")
    if get_lines(TARGET) is not None and ("原书全文未入库" in meta or "全文未入库" in meta):
        problems.append("_meta.说明 仍声称《子平真诠》「原书全文未入库」，"
                        f"而 {TARGET} 在盘——假事实（AGENTS.md §六.2）")
    # ④ 口径防线：判据短语不得整支自称逐字
    cb_meta = str((doc.get("格局成败引文") or {}).get("_meta") or "")
    if "值=书源句逐字" in cb_meta:
        problems.append("格局成败引文._meta 仍写「值=书源句逐字」——该分支含节录拼接与"
                        "概述改写，须按三态分类如实登记（AGENTS.md §二 引文条）")
    return problems, checked


def selftest() -> int:
    doc = json.loads(VERDICTS.read_text(encoding="utf-8"))
    lines = (ROOT / TARGET).read_text(encoding="utf-8", errors="replace").splitlines()

    def lines_of(f):
        return lines if f == TARGET else None

    ok, got = verify(doc, lines_of)
    if ok or len(got) != 3:
        print(f"FAIL selftest：真盘本应 3 条全绿，实得判红 {ok}／已验 {got}")
        return 1
    cases = []
    d = copy.deepcopy(doc); d["格局顺逆"]["顺用"]["text"] = "财官印食，此用神之善而顺用者也焉"
    cases.append(("改字（无准照录的条目）", d))
    d = copy.deepcopy(doc); d["格局顺逆"]["顺用"]["locator"] = TARGET + ":999999"
    cases.append(("行号越界", d))
    d = copy.deepcopy(doc); d["格局提纲"]["locator"] = "data/sources/__no_such__.dz.txt:1"
    cases.append(("底本不存在", d))
    d = copy.deepcopy(doc); d["格局顺逆"]["逆用"].pop("locator", None)
    cases.append(("删 locator", d))
    d = copy.deepcopy(doc); d["格局提纲"]["所本"] = "《三命通会·论用神》"
    cases.append(("所本张冠李戴", d))
    d = copy.deepcopy(doc); d["格局顺逆"]["逆用"].pop("异文", None)
    cases.append(("删异文登记", d))
    d = copy.deepcopy(doc); d["格局顺逆"]["逆用"]["text"] = "财官印食此用神之善而顺用之者也"
    cases.append(("同行隔壁半句串位", d))
    d = copy.deepcopy(doc); d["格局顺逆"]["逆用"]["text"] = "煞伤劫刃，此用神之不善而逆用之者也，然而另有别说"
    cases.append(("借异文塞长改写", d))
    d = copy.deepcopy(doc); d["_meta"]["说明"] += "（原书全文未入库）"
    cases.append(("复活假事实", d))
    d = copy.deepcopy(doc); d["格局成败引文"]["_meta"] = "值=书源句逐字"
    cases.append(("复活假口径", d))
    bad = []
    for label, mutated in cases:
        p, _ = verify(mutated, lines_of)
        if not p:
            bad.append(label)
    if bad:
        print("FAIL selftest：以下负例未被抓到 → " + "、".join(bad))
        return 1
    print(f"SELFTEST OK：真盘 3/3 绿；10 类负例（改字/越界/缺底本/删 locator/"
          "张冠李戴/删异文/同行串位/借异文塞长改写/假事实/假口径）全部判红")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="八字 verdicts.json text 字段逐字回验")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    doc = json.loads(VERDICTS.read_text(encoding="utf-8"))
    problems, checked = verify(doc)
    print(f"格局层 text 回验：{len(checked)}/3 条（{TARGET}:121）｜判红 {len(problems)} 条")
    for c in checked:
        print("  √", c)
    for p in problems:
        print("  ×", p)
    if len(checked) < 3:
        print("× 不足 3 条被真正检视——0 结果不冒充通过")
        return 1
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
