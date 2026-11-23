# -*- coding: utf-8 -*-
"""双科 Skill 路由：description 互斥断言 + 确定性规则匹配（第八百零九批）。

本模块是 `devkit/fixtures/skill_routing_matrix.json` 的唯一解析/匹配实现，
测试与 CLI 入口共用，不接 LLM、不做语义推断。

规则（确定性）：
  1. 抽两科 `SKILL.md` frontmatter 的 `description`；
  2. 六爻专属域词只允许出现在六爻 description，八字专属域词只允许出现在八字
     description；两 description 同时出现的词必须在显式白名单中性词内（逐词带理由）；
  3. 夹具句按域词命中数比较：一侧命中多 → 该科；相等（含 0:0）→ `ask` 追问；
     白名单中性词不计入命中数。

口径边界：本匹配只做入口分流建议，不解读卦象/命局；凶吉措辞约束见两科 SKILL.md
铁律三。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MATRIX_PATH = Path(__file__).resolve().parent / "skill_routing_matrix.json"
BAZI_SKILL = ROOT / "bazi" / "SKILL.md"
LIUYAO_SKILL = ROOT / "liuyao" / "SKILL.md"

SKILLS = ("bazi", "liuyao", "ask")
_FRONTMATTER_RE = re.compile(r"^---\n(.*?)\n---\n", re.S)


def load_matrix(path: Path | str | None = None) -> dict:
    """读夹具矩阵 JSON。"""
    p = Path(path) if path else MATRIX_PATH
    return json.loads(p.read_text(encoding="utf-8"))


def frontmatter_description(skill_text: str) -> str:
    """从 SKILL.md 文本抽 YAML frontmatter 的 `description` 行（纯文本解析，不引 YAML 库）。"""
    m = _FRONTMATTER_RE.match(skill_text)
    if not m:
        return ""
    dm = re.search(r"description:\s*(.*)", m.group(1))
    return dm.group(1).strip() if dm else ""


def _whitelist_terms(matrix: dict) -> set[str]:
    return {w["term"] for w in matrix.get("whitelist_neutral", [])}


def check_description_mutex(bazi_desc: str, liuyao_desc: str, matrix: dict) -> list[str]:
    """description 互斥断言，返回问题清单（空 = 通过）。"""
    problems: list[str] = []
    terms = matrix.get("domain_terms", {})
    ly_terms = terms.get("liuyao", [])
    bz_terms = terms.get("bazi", [])
    whitelist = _whitelist_terms(matrix)

    for t in ly_terms:
        if t in bazi_desc:
            problems.append(f"六爻专属词「{t}」出现在八字 description")
    for t in bz_terms:
        if t in liuyao_desc:
            problems.append(f"八字专属词「{t}」出现在六爻 description")

    # 两 description 同时出现的在册词，必须登记进白名单并写明理由。
    registered = [("liuyao", t) for t in ly_terms] + [("bazi", t) for t in bz_terms]
    for side, t in registered:
        if t in bazi_desc and t in liuyao_desc and t not in whitelist:
            problems.append(f"共享词「{t}」未登记进 whitelist_neutral（须逐词写理由）")

    # 白名单词本身必须带非空理由。
    for w in matrix.get("whitelist_neutral", []):
        if not w.get("term") or not str(w.get("reason", "")).strip():
            problems.append("白名单中性词缺 term 或 reason：%r" % (w,))
    return problems


def match_utterance(utterance: str, matrix: dict) -> dict:
    """确定性规则匹配。返回判定结果与逐词命中痕迹（供测试/回执对账）。"""
    terms = matrix.get("domain_terms", {})
    whitelist = _whitelist_terms(matrix)
    ly_hits = [t for t in terms.get("liuyao", []) if t in utterance and t not in whitelist]
    bz_hits = [t for t in terms.get("bazi", []) if t in utterance and t not in whitelist]
    if len(ly_hits) > len(bz_hits):
        skill = "liuyao"
    elif len(bz_hits) > len(ly_hits):
        skill = "bazi"
    else:
        skill = "ask"
    return {
        "skill": skill,
        "scores": {"liuyao": len(ly_hits), "bazi": len(bz_hits)},
        "matched_terms": {"liuyao": ly_hits, "bazi": bz_hits},
    }


def validate_fixtures(matrix: dict) -> list[str]:
    """夹具表结构 + 理由 + 判定一致性校验，返回问题清单（空 = 通过）。"""
    problems: list[str] = []
    terms = matrix.get("domain_terms", {})
    ly, bz = terms.get("liuyao", []), terms.get("bazi", [])

    overlap = sorted(set(ly) & set(bz))
    if overlap:
        problems.append(f"专属词表不得相交（共享词应进白名单）：{overlap}")

    fixtures = matrix.get("fixtures", [])
    if len(fixtures) < 12:
        problems.append(f"夹具不足 12 条（现 {len(fixtures)} 条）")
    asks = [f for f in fixtures if f.get("expected_skill") == "ask"]
    if len(asks) < 2:
        problems.append(f"歧义（ask）夹具不足 2 条（现 {len(asks)} 条）")

    for i, f in enumerate(fixtures):
        uid = f"fixtures[{i}]"
        utterance = f.get("utterance")
        if not isinstance(utterance, str) or not utterance.strip():
            problems.append(f"{uid} 缺 utterance")
            continue
        expected = f.get("expected_skill")
        if expected not in SKILLS:
            problems.append(f"{uid} expected_skill 非法：{expected!r}")
        reason = f.get("reason")
        if not isinstance(reason, str) or not reason.strip():
            problems.append(f"{uid}（{utterance[:20]}）缺 reason 字段")
            continue
        if expected in ("bazi", "liuyao"):
            got = match_utterance(utterance, matrix)
            if got["skill"] != expected:
                problems.append(
                    f"{uid} 判定不一致：句「{utterance}」期望 {expected}，"
                    f"规则判 {got['skill']}（命中 {got['matched_terms']}）")
    return problems


def _print_report(matrix: dict) -> list[str]:
    bazi_desc = frontmatter_description(BAZI_SKILL.read_text(encoding="utf-8"))
    liuyao_desc = frontmatter_description(LIUYAO_SKILL.read_text(encoding="utf-8"))
    lines: list[str] = []
    mutex = check_description_mutex(bazi_desc, liuyao_desc, matrix)
    lines.append("== description 互斥 ==")
    lines.append("  八字 description：" + (bazi_desc[:60] + "…" if len(bazi_desc) > 60 else bazi_desc))
    lines.append("  六爻 description：" + (liuyao_desc[:60] + "…" if len(liuyao_desc) > 60 else liuyao_desc))
    lines.append("  互斥问题：" + ("无" if not mutex else "; ".join(mutex)))
    lines.append("")
    lines.append("== 夹具逐条判定 ==")
    for i, f in enumerate(matrix.get("fixtures", [])):
        r = match_utterance(f["utterance"], matrix)
        mark = "√" if r["skill"] == f["expected_skill"] else "×"
        lines.append(
            f"  {mark} [{i:02d}] 期望={f['expected_skill']:<7s} 判定={r['skill']:<7s} "
            f"比分={r['scores']} 命中={r['matched_terms']}")
        lines.append(f"       句：{f['utterance']}")
        lines.append(f"       理由：{f['reason']}")
    problems = validate_fixtures(matrix) + mutex
    lines.append("")
    lines.append("== 结论 ==")
    lines.append("  " + ("全部通过" if not problems else "；".join(problems)))
    return lines


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Skill 路由互斥夹具：description 断言 + 夹具规则匹配对账")
    ap.add_argument("--matrix", type=Path, help="夹具 JSON 路径（默认随模块同目录）")
    args = ap.parse_args()
    matrix = load_matrix(args.matrix)
    for line in _print_report(matrix):
        print(line)
    problems = validate_fixtures(matrix) + check_description_mutex(
        frontmatter_description(BAZI_SKILL.read_text(encoding="utf-8")),
        frontmatter_description(LIUYAO_SKILL.read_text(encoding="utf-8")),
        matrix)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
