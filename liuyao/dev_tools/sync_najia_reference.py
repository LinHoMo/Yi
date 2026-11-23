# -*- coding: utf-8 -*-
"""纳甲地支表参考文档同步器：从内核真源生成 `references/najia_rules.md` 的五张地支表，
并与书源歌诀核对后回填。

真源：`core/yishu_core/symbols.py` 的 `NAJIA_BRANCHES`（inner/outer 均自下而上）。
书源核对：
- 《卜筮全书》源 L480–483 纳甲歌【小注】六支（自下而上，内三＋外三）；
- 《卜筮正宗》源 L229–237 装卦纳甲表（阳卦列序同内核；阴卦两列互换、表内自上而下，
  回填时按逆序与列位还原）。

用法（学科根内）：
  python liuyao/dev_tools/sync_najia_reference.py --check   # 对账，漂移 rc=1
  python liuyao/dev_tools/sync_najia_reference.py --write    # 回填 references/najia_rules.md

禁止手抄表格：五张表的每一格都由内核 `NAJIA_BRANCHES` 派生；书源仅作对账，
书源 OCR 瑕疵（P2：全书 L480 坎外卦「申戊子」之「戊」应为「戌」）登记在
CHANGELOG／回执，不改底本。
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

DISC = Path(__file__).resolve().parents[1]
SCRIPTS = DISC / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from kernel_path import ensure_kernel_on_path  # noqa: E402

ensure_kernel_on_path(__file__)
from yishu_core.symbols import NAJIA_BRANCHES, TRIGRAM_ELEMENTS  # noqa: E402

REF = DISC / "references" / "najia_rules.md"
QUANSHU = DISC / "data" / "sources" / "bushi_quanshu_dz.dz.txt"
ZHENGZONG = DISC / "data" / "sources" / "bushi_zhengzong_dz.dz.txt"

YANG_INNER_COLS = ["乾", "坎", "艮", "震"]
YANG_OUTER_COLS = ["乾", "坎", "艮", "震"]
YIN_INNER_COLS = ["巽", "离", "坤", "兑"]
YIN_OUTER_COLS = ["巽", "离", "坤", "兑"]
QUICK_ROWS = ["乾", "震", "坎", "艮", "巽", "离", "坤", "兑"]

# 书源 OCR 已知瑕疵：位置 (卦, 内外, 序号自下而上) → 书源误字，内核为正解。
KNOWN_OCR = {("坎", "outer", 1): "戊"}


def _cell(trigram: str, which: str, top_mid_bot: int) -> str:
    """top_mid_bot: 2=上,1=中,0=下；内核 list 自下而上。"""
    return NAJIA_BRANCHES[trigram][which][top_mid_bot]


def small_table(cols: list[str], which: str, labels: list[str]) -> list[str]:
    cn = "内" if which == "inner" else "外"
    head = "| 爻位 | " + " | ".join(f"{c}（{cn}卦）" for c in cols) + " |"
    sep = "|------|" + "-----------|" * len(cols)
    rows = [head, sep]
    for label, idx in zip(labels, (2, 1, 0)):
        rows.append("| " + label + " | " + " | ".join(_cell(c, which, idx) for c in cols) + " |")
    return rows


def quick_table() -> list[str]:
    rows = ["| 卦 | 内上(三) | 内中(二) | 内初(一) | 外上(六) | 外中(五) | 外初(四) |",
            "|----|----------|----------|----------|----------|----------|----------|"]
    for t in QUICK_ROWS:
        inner = NAJIA_BRANCHES[t]["inner"]
        outer = NAJIA_BRANCHES[t]["outer"]
        rows.append(
            f"| **{t}**（{TRIGRAM_ELEMENTS[t]}） | {inner[2]} | {inner[1]} | {inner[0]} "
            f"| {outer[2]} | {outer[1]} | {outer[0]} |"
        )
    return rows


def expected_blocks() -> dict[str, list[str]]:
    return {
        "yang_inner": small_table(YANG_INNER_COLS, "inner", ["三爻（上）", "二爻（中）", "初爻（下）"]),
        "yang_outer": small_table(YANG_OUTER_COLS, "outer", ["上爻", "五爻", "四爻"]),
        "yin_inner": small_table(YIN_INNER_COLS, "inner", ["三爻（上）", "二爻（中）", "初爻（下）"]),
        "yin_outer": small_table(YIN_OUTER_COLS, "outer", ["上爻", "五爻", "四爻"]),
        "quick": quick_table(),
    }


# --- 书源对账 ---------------------------------------------------------------

def _normalize(branch: str) -> str:
    return {"戍": "戌"}.get(branch, branch)


def check_quanshu() -> list[str]:
    """全书歌诀【小注】：内三＋外三，自下而上。返回不匹配明细。"""
    text = QUANSHU.read_text(encoding="utf-8").splitlines()
    mismatches: list[str] = []
    for line in text[479:483]:
        for m in re.finditer(r"([乾震坎艮巽离坤兑])[金木水火土][^【]*【([^】]+)】", line):
            trigram, braced = m.group(1), m.group(2)
            src = [_normalize(b) for b in braced]
            kernel = NAJIA_BRANCHES[trigram]["inner"] + NAJIA_BRANCHES[trigram]["outer"]
            for i, (s, k) in enumerate(zip(src, kernel)):
                which = "inner" if i < 3 else "outer"
                pos = i if i < 3 else i - 3
                if s != k:
                    if KNOWN_OCR.get((trigram, which, pos)) == s:
                        continue  # 已登记底本 OCR 瑕疵，不改底本
                    mismatches.append(f"全书 L480-483 {trigram} {which}#{pos+1}: 书源 {s} ≠ 内核 {k}")
    return mismatches


def check_zhengzong() -> list[str]:
    """正宗表：阳卦 col1=内(自下而上) col2=外；阴卦 col1=外(自上而下) col2=内(自上而下)。"""
    text = ZHENGZONG.read_text(encoding="utf-8").splitlines()
    mismatches: list[str] = []
    trigram_order = ["乾", "震", "坎", "艮", "巽", "离", "兑", "坤"]
    for line in text[228:237]:
        m = re.match(r"\s*([乾震坎艮巽离坤兑])[^\t]*\t([^,\n]+),\s*([^,\n]+)\t[^\t]*\t([^,\n]+),\s*([^\n]+)", line)
        if not m:
            continue
        trigram = m.group(1)
        if trigram not in NAJIA_BRANCHES:
            continue
        col1 = [_normalize(b) for b in re.findall(r"[子丑寅卯辰巳午未申酉戌亥]", m.group(2))]
        col2 = [_normalize(b) for b in re.findall(r"[子丑寅卯辰巳午未申酉戌亥]", m.group(4))]
        yin = trigram in ("巽", "离", "坤", "兑")
        if not yin:
            src_inner, src_outer = col1, col2
        else:
            # 阴卦：列位互换，且表内自上而下 → 逆序回内核自下而上
            src_outer, src_inner = list(reversed(col1)), list(reversed(col2))
        kernel_inner = NAJIA_BRANCHES[trigram]["inner"]
        kernel_outer = NAJIA_BRANCHES[trigram]["outer"]
        if src_inner != kernel_inner:
            mismatches.append(f"正宗 L229-237 {trigram} 内: 书源 {src_inner} ≠ 内核 {kernel_inner}")
        if src_outer != kernel_outer:
            mismatches.append(f"正宗 L229-237 {trigram} 外: 书源 {src_outer} ≠ 内核 {kernel_outer}")
    return mismatches


# --- 文档回填 ---------------------------------------------------------------

ANCHORS = {
    "yang_inner": "#### 【乾宫】阳卦 - 内卦从",
    "yang_outer": "#### 【乾宫】阳卦 - 外卦从",
    "yin_inner": "#### 【巽宫】阴卦 - 内卦从",
    "yin_outer": "#### 【巽宫】阴卦 - 外卦从",
    "quick": "### 完整地支分配速查表",
}


def _replace_table(lines: list[str], anchor: str, new_table: list[str]) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(lines):
        out.append(lines[i])
        if anchor in lines[i]:
            # 跳过空行与既有表格块
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                out.append(lines[j])
                j += 1
            table_start = j
            while j < len(lines) and lines[j].lstrip().startswith("|"):
                j += 1
            out.extend(new_table)
            i = j
            continue
        i += 1
    return out


def apply_write(expected: dict[str, list[str]]) -> None:
    lines = REF.read_text(encoding="utf-8").splitlines()
    for key, table in expected.items():
        lines = _replace_table(lines, ANCHORS[key], table)
    REF.write_text("\n".join(lines) + "\n", encoding="utf-8")


def current_blocks() -> dict[str, list[str]]:
    lines = REF.read_text(encoding="utf-8").splitlines()
    blocks: dict[str, list[str]] = {}
    for key, anchor in ANCHORS.items():
        idx = next((i for i, ln in enumerate(lines) if anchor in ln), None)
        if idx is None:
            blocks[key] = []
            continue
        j = idx + 1
        while j < len(lines) and lines[j].strip() == "":
            j += 1
        block = []
        while j < len(lines) and lines[j].lstrip().startswith("|"):
            block.append(lines[j])
            j += 1
        blocks[key] = block
    return blocks


def main() -> int:
    ap = argparse.ArgumentParser(description="纳甲地支表参考文档同步器（内核真源 → 文档）")
    ap.add_argument("--check", action="store_true", help="只对账不写盘（默认）")
    ap.add_argument("--write", action="store_true", help="回填 references/najia_rules.md")
    args = ap.parse_args()

    expected = expected_blocks()
    qs = check_quanshu()
    zz = check_zhengzong()
    if qs or zz:
        print("× 书源对账不匹配：")
        for d in qs + zz:
            print("  " + d)
        return 1
    print("书源对账通过：全书 L480-483、正宗 L229-237 与内核 NAJIA_BRANCHES 一致")

    current = current_blocks()
    drift = [k for k, t in expected.items() if current[k] != t]
    if args.write:
        apply_write(expected)
        print(f"已回填 {REF.relative_to(DISC)}：{len(expected)} 张表")
        return 0
    if drift:
        print(f"× 文档表与内核漂移：{', '.join(drift)}")
        return 1
    print("文档五张表与内核一致")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
