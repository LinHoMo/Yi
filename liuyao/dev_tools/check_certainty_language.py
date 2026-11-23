#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成叙述绝对化措辞门（Phase D；集成批接进 liuyao check.py [54]，归快档）。

判据：
  只扫描**生成叙述面**的断语／模板 JSON（`SCAN_FILES`），不扫书源原文
  （`data/sources`、`data/cases`），也不扫证据／候选／台账表。

  判红：生成叙述串里出现绝对化措辞——`必定／必然／一定／注定／绝无可能／百分百／
  肯定／务必／必`（否定语素 不／非／未／无 前缀与 `必须` 除外）。

  显式跳过（字段名白名单，不靠文本相似度猜）：
    A 引文字段：quote／basis／evidence／source_quote／classical_quotes／
      classical_quote／古典引文／忧疑_古典引文／src／quote_yimao／citation／
      anchor／source／source_ref／poem／歌诀／句／补／cross_refs 等；
    B 在册固定断语词条（`RETAINED` 登记表，逐条带所本条目／机械层收录理由）；
    否定／告诫 hedge 与固定成语（`IDIOMS`）。

  逐字引文不误杀：A 字段整串跳过；B 词条在登记表内保留并注明依据。

`--selftest`：内存注入负例自证——①真绝对化叙述判红并点名；②逐字引文放行；
③引文字段里的「必」不判红；④生成叙述里的「通常」放行；⑤在册 B 词条放行；
⑥否定 hedge 放行。任一漏抓／误抓即 rc=1。

实跑只输出扫描面、命中数与单次运行秒数；门禁链由 `check.py` [54] 接线调用（实测 real run 0.007s，快档）。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]

# 生成叙述面扫描清单（叙述模板／断语 JSON）；证据、候选、台账、书源、案例不在此列
SCAN_FILES = [
    ROOT / "data" / "narrative_templates.json",
    ROOT / "data" / "verdicts.json",
    ROOT / "data" / "classical_patterns_data.json",
    ROOT / "data" / "rules" / "domain" / "verdict_texts.json",
    ROOT / "rules" / "registry.json",
]

# A 引文字段名白名单（整串跳过；字段名匹配，不猜相似度）
QUOTE_KEYS = {
    "quote", "basis", "evidence", "source_quote", "classical_quotes",
    "classical_quote", "古典引文", "忧疑_古典引文", "src", "quote_yimao",
    "citation", "anchor", "source", "source_ref", "poem", "歌诀", "句",
    "补", "cross_refs", "provenance_note", "source_note", "verification_note",
    "verification_note_zengshan_2026_10", "quote_in_code",
    "yimao_source_2026_10_07", "gap_detail", "dispute", "source_note_zengshan_2026_10",
    "source_locator", "口径边界", "口径", "note",
}

# B 在册固定断语词条保留表：(文件名, 路径前缀, 理由)。
# 这些词条在机械层 adv_summary／conclusion 收录，实证改写会漂移机械指纹；
# 每条带所本条目（basis／source_ref／今译标注），按 AGENTS §一.3 保留原文。
RETAINED: list[tuple[str, str, str]] = [
    ("data/verdicts.json", "shi_yao_interpretation.",
     "在册六亲持世今译断语词条，句末标所本篇章；机械层 classical_rule 收录"),
    ("data/verdicts.json", "shi_yao_poems.",
     "在册《火珠林》持世歌诀（诗体固定词条）"),
    ("data/verdicts.json", "quote_database.",
     "引文库条目（verbatim／paraphrase 均以 quote 字段承载）"),
    ("data/classical_patterns_data.json", "transformation_patterns.",
     "在册卦变格局 advice 词条；机械层 transformation_pattern.interpretation 收录"),
    ("data/rules/domain/verdict_texts.json",
     "classical_interpretations.officer_tomb_use.text",
     "在册随官入墓断语词条，带 basis「随官入墓」"),
    ("data/rules/domain/verdict_texts.json",
     "step5_verdict_descs.chronic_illness_tight.text",
     "在册久病断语词条，带 basis「久病」"),
    ("data/rules/domain/verdict_texts.json",
     "classical_interpretations.twelve_changsheng.衰.text",
     "固定成语「物极必反」，非对占事的 outcome 断言"),
    ("data/narrative_templates.json", "strength_phrases.yuan_greed_he",
     "固定成语「旺极必衰」比喻，非 outcome 断言"),
    ("data/narrative_templates.json", "pattern_hints.久病逢冲",
     "引号内为古法引文；句内「不必／务必」属告诫 hedge"),
    ("data/narrative_templates.json", "narrate_shell.disclaimer",
     "免责声明 hedge 话术（「不是注定」）"),
    ("data/narrative_templates.json", "narrate_shell.conclusion_grade_note",
     "档位名注记 hedge（「非注定断言」）"),
    ("data/rules/domain/verdict_texts.json", "narrative_hints.timing_window",
     "「不等于窗口内必应」否定 hedge"),
    ("data/narrative_templates.json", "_meta.",
     "元口径注记，不进用户叙述"),
    ("data/narrative_templates.json", "pattern_hints.yigua_yishi.",
     "代占 meta 话术注记（用法说明，非占事断语）"),
]

# 固定成语白名单（整串出现即放行）
IDIOMS = {"物极必反", "旺极必衰", "事出有因"}

# 绝对化措辞词表
_OTHER = ["必定", "必然", "一定", "注定", "绝无可能", "绝无", "百分百", "肯定", "务必"]
TOKEN_RE = re.compile("|".join(re.escape(w) for w in _OTHER)
                      + r"|(?<![不非未无])必(?!须)")

# 否定／告诫上下文短语（出现在同一串内时，该「必」按 hedge 处理）
HEDGE_PHRASES = ("不等于", "不是", "不可", "未必", "不必", "不可一概", "非注定")


def _rel(path: Path) -> str:
    return str(path.relative_to(ROOT)).replace("\\", "/")


def _leaf_key(path: str) -> str:
    return path.split(".")[-1].split("[")[0]


def _is_retained(rel_file: str, path: str) -> tuple[bool, str]:
    for f, prefix, reason in RETAINED:
        if rel_file == f and path.startswith(prefix):
            return True, reason
    return False, ""


def _is_idiom(text: str) -> bool:
    return any(idiom in text for idiom in IDIOMS)


def _has_hedge(text: str, token: str, pos: int) -> bool:
    if token == "必":
        before = text[max(0, pos - 2):pos]
        if any(before.endswith(n) for n in ("不", "非", "未", "无")):
            return True
    return any(phrase in text for phrase in HEDGE_PHRASES)


def scan_string(text: str) -> list[str]:
    """返回串内命中的绝对化 token（已扣除否定／成语上下文）。"""
    hits: list[str] = []
    if not isinstance(text, str) or not text.strip():
        return hits
    if _is_idiom(text):
        # 成语放行；串内若另有独立断语 token 仍继续逐位置判断
        pass
    for m in TOKEN_RE.finditer(text):
        token = m.group(0)
        if _has_hedge(text, token, m.start()):
            continue
        if token == "必" and token in ("物极必反", "旺极必衰"):
            continue
        hits.append(token)
    return hits


def walk(node: object, rel_file: str, path: str, out: list[dict]) -> None:
    if isinstance(node, dict):
        for k, v in node.items():
            walk(v, rel_file, f"{path}.{k}" if path else str(k), out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, rel_file, f"{path}[{i}]", out)
    elif isinstance(node, str):
        leaf = _leaf_key(path)
        if leaf in QUOTE_KEYS:
            return
        retained, _reason = _is_retained(rel_file, path)
        if retained:
            return
        hits = scan_string(node)
        if hits:
            out.append({"file": rel_file, "path": path, "tokens": hits,
                        "snippet": node[:80]})


def real_run() -> list[dict]:
    problems: list[dict] = []
    for f in SCAN_FILES:
        if not f.exists():
            problems.append({"file": _rel(f), "path": "<missing>",
                             "tokens": [], "snippet": "扫描文件缺失"})
            continue
        data = json.loads(f.read_text(encoding="utf-8"))
        walk(data, _rel(f), "", problems)
    return problems


def _selftest_scan_doc(doc: dict, rel_file: str = "selftest.json") -> list[dict]:
    out: list[dict] = []
    walk(doc, rel_file, "", out)
    return out


def selftest() -> int:
    problems: list[str] = []

    # 负例 ①：真绝对化叙述，判红并点名
    bad = {"prose": "此事必定为吉，考试必中，注定可成"}
    red = _selftest_scan_doc(bad)
    if not red:
        problems.append("自证失败：真绝对化叙述没被判红")
    elif not {"必定", "必", "注定"} <= set(red[0]["tokens"]):
        problems.append(f"自证失败：命中 token 点名不全 {red[0]['tokens']}")

    # 正例 ②：逐字引文（basis 字段）放行
    quote_basis = {"basis": "《增删卜易》源L419「占求财妻财持世者必得」"}
    if _selftest_scan_doc(quote_basis):
        problems.append("自证失败：basis 逐字引文被误判")

    # 正例 ③：引文字段里的「必」不判红
    quote_field = {"quote": "古人云「世用临之，事必遭凶」"}
    if _selftest_scan_doc(quote_field):
        problems.append("自证失败：quote 字段内的「必」被误判")

    # 正例 ④：生成叙述里的「通常／偏向」放行
    prose_ok = {"prose": "通常偏向吉，结构上有此信号，宜速备预案"}
    if _selftest_scan_doc(prose_ok):
        problems.append("自证失败：保留表述被误判")

    # 正例 ⑤：在册 B 词条（shi_yao_interpretation）放行
    retained_b = {"shi_yao_interpretation":
                  {"官鬼": {"career": "功名有望，求官必得"}}}
    if _selftest_scan_doc(retained_b, "data/verdicts.json"):
        problems.append("自证失败：在册 B 词条被误判")

    # 正例 ⑥：否定 hedge 放行
    hedge = {"disclaimer": "这不是注定会怎样的预言；不等于窗口内必应"}
    if _selftest_scan_doc(hedge):
        problems.append("自证失败：否定 hedge 被误判")

    if problems:
        print("FAIL：负例自证未通过")
        for p in problems:
            print("  " + p)
        return 1
    print("selftest：绝对化叙述判红／引文放行／引文字段「必」放行／"
          "通常表述放行／在册词条放行／否定 hedge 放行，六项全部符合预期")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="生成叙述绝对化措辞门")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    args = ap.parse_args()

    if args.selftest:
        st = selftest()
        if st != 0:
            return st

    t0 = time.perf_counter()
    problems = real_run()
    elapsed = time.perf_counter() - t0

    print(f"绝对化措辞门：扫描 {len(SCAN_FILES)} 个断语／模板 JSON；"
          f"单次运行 {elapsed:.3f}s")
    if problems:
        print(f"FAIL：{len(problems)} 处生成叙述含绝对化措辞")
        for p in problems:
            print(f"  {p['file']} {p['path']} 命中 {p['tokens']}｜{p['snippet']}")
        return 1
    print("校验不过项: 无（生成叙述面无未豁免绝对化措辞；引文与在册词条已按白名单跳过）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
