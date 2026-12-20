# -*- coding: utf-8 -*-
"""六爻纳甲·正文叙述（narrate 段）：唯一交付正文（CONTRACT §一）。

只把 analyze JSON 翻译成人话：过滤内部量化暴露、融入六神与持世、自然化凶象措辞；
每个象数判断都出自 analyze 输出，不新增结论。
"""
from __future__ import annotations
import json

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

def _filter_metric_exposure(text: str) -> str:
    """兜底过滤内部量化暴露——口径诚实（对齐 SKILL.md）。

    正常情况下，正文由 human_narrative 生成，不会包含内部评分。
    此函数作为防御性层：若任何路径仍泄漏 format_reading_output 的
    评分明细/百分比，在此做最终拦截。
    """
    # 删除评分明细行
    text = re.sub(r"[ \t]+│? ?评分明细：[^\n]*\n?", "", text)
    # 删除括号内分数（如"平吉（0.58分）"）
    text = re.sub(r"（[\d.]+分）", "", text)
    # 删除评分数字
    text = re.sub(r"（评分 [\d.]+）", "", text)
    # 删除净效应数值
    text = re.sub(r"│ 动变净效应：[+\-][\d.]+（", "│ 动变净效应（", text)
    # 删除综合评分行
    text = re.sub(r"[ \t]*　　?综合评分：[^\n]*\n?", "", text)
    # 删除置信度行（含百分比）
    text = re.sub(r"[ \t]*│? ?置信度：[^\n]*\n?", "", text)
    text = re.sub(r"[ \t]*　　?置信　度：[^\n]*\n?", "", text)
    # 删除格局评分调整
    text = re.sub(r"——评分调整[+\-][\d.]+", "", text)
    # 删除置信度百分比（如 75%）
    text = re.sub(r"\d+%", "", text)
    return text


def _basis(a: dict) -> str:
    """说明本题是明确关系取用、现代类比、词典推断，还是取用未决。"""
    chain = a.get("thinking_chain") or {}
    s2 = chain.get("step2_use_god_identification") or {}
    basis = s2.get("use_god_basis") or ""
    if not basis or s2.get("use_god_policy"):
        return ""
    context = s2.get("question_context") or {}
    if "占父病" in basis and context.get("advice") != "疾病":
        return "所问对象是长辈，按亲属关系取父母爻。"
    if basis.startswith("覆盖规则「") and "无逐字引文" in basis:
        return "取用依据为" + basis.split("「", 1)[1].split("」（消歧层", 1)[0] + "，属推断。"
    if "问题词典推断" in basis:
        focus = (s2.get("question_context") or {}).get("focus") or "题意"
        return f"按{focus}取用，属词典推断，无古籍逐条出处。"
    return "取用依据为" + basis.rstrip("。") + "。"


def brief(a: dict) -> str:
    """DSH 与技能共用的短答。只读本次分析，不起卦、不选另一组应期。"""
    from narrate_core import build_human_narrative
    n = build_human_narrative(a)
    s = a.get("chart_summary") or {}
    tc = a.get("thinking_chain") or {}
    s2 = tc.get("step2_use_god_identification") or {}
    lines = [f"问题：{' '.join(n['question'].split())}", f"{n['reading_label']}。{n['headline']}"]
    ctx = s2.get("question_context") or {}
    window = (a.get("conclusion") or {}).get("应期窗口") or {}
    if n["timing_plain"] and (ctx.get("ask") == "时间" or window.get("所问时段")):
        lines.append(n["timing_plain"])
    if ctx.get("advice") not in ("寻人", "疾病", "胎产"):
        lines.append(n["use_god"]["strength_plain"])
    if not n["limited"]:
        lines.append(n["explain_summary"])
    lines.extend(n["advice"][:1])
    hexagram = s.get("卦名") or n["hexagram"]
    if s.get("变卦"):
        hexagram += "变" + s["变卦"]
    moving = "、".join(map(str, s.get("动爻") or []))
    movement = f"第{moving}爻动" if moving else "无明动"
    hidden = (tc.get("step3_strength_analysis") or {}).get("hidden_movement")
    if hidden:
        movement += "，另见暗动"
    values = [str(y["value"]) for y in (a.get("original_hexagram") or {}).get("yao_lines") or []
              if y.get("value") is not None]
    raw = f" 初至上爻为 {','.join(values)}。" if len(values) == 6 else ""
    lines.append(f"{s.get('时间') or ''} {hexagram}，{movement}。{raw}".strip())
    for warning in a.get("warnings") or []:
        if warning.get("code") in {"ENGINE_REVISION_UNKNOWN", "SOURCES_REVISION_UNKNOWN"}:
            continue  # 技术元数据留在报告附录。
        if warning.get("message"):
            lines.append(warning["message"])
    return "\n".join(line for line in lines if line)


def narrate(a: dict, *, narrative: dict | None = None, details_only: bool = False) -> str:
    """正文与短答共享同一份要点。分节报告已展示结要、应期和建议时只取依据。"""
    from narrate_core import build_human_narrative
    from xiang import format_xiang_text
    from narrate_core import _pos_name
    n = narrative or build_human_narrative(a)
    chain = a.get("thinking_chain") or {}
    s2 = chain.get("step2_use_god_identification") or {}
    parts = []
    if not details_only:
        parts.append(f"**{n['reading_label']}**。{n['headline']}")
        if n["timing_plain"]:
            parts.append("**应期**。" + n["timing_plain"])
    parts.extend(n["body"][1:])
    if not s2.get("use_god_policy") and (s2.get("question_context") or {}).get("advice") != "寻人":
        parts.append(_basis(a))
    if not n["limited"]:
        adv = a.get("advanced_analysis") or {}
        relation = (adv.get("shi_yao_relation") or {}).get("relation")
        facts = [f"{relation}持世"] if relation else []
        spirit = (((a.get("xiang") or {}).get("spirit") or {}).get("use_god") or {}).get("spirit")
        if spirit:
            facts.append(f"用神临{spirit}")
        body = adv.get("hexagram_body") or {}
        positions = "、".join(_pos_name(p) for p in body.get("body_positions") or [])
        if positions:
            facts.append(f"卦身{body.get('body_branch') or ''}在{positions}")
        if facts:
            parts.append("，".join(facts) + "。")
        parts.append(format_xiang_text(a.get("xiang") or {}, compact=True))
        for q in n.get("classical_quotes") or []:
            kind = "今译" if q.get("quote_kind") == "paraphrase" else "原文"
            parts.append(f"{q['source']}{kind}「{q['quote']}」")
    if not details_only and n["advice"]:
        parts.append("**可以这样做**\n\n" + "\n".join(f"- {adv}" for adv in n["advice"]))
    return _filter_metric_exposure("\n\n".join(p for p in parts if p))


class _OnceAction(argparse.Action):
    """单值旗标只接受一次：重复给出即报错 rc=2（parser.error），不再静默取后者。"""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = getattr(parser, "_once_seen", None)
        if seen is None:
            seen = set()
            parser._once_seen = seen
        if self.dest in seen:
            parser.error(f"参数 {option_string or self.dest} 重复指定：该参数只能给出一次")
        seen.add(self.dest)
        setattr(namespace, self.dest, values)


def _fail(msg: str) -> int:
    print(f"× {msg}", file=sys.stderr)
    return 2


def main() -> int:
    # 实测缺陷：本 CLI 在 GBK/cp936 控制台下把中文写成 **GBK 字节**
    # （stdout 首两字节 `0xbe 0xcd`，UTF-8 解码直接失败），门户与任何 UTF-8 消费方拿到的就是乱码。
    # 这里显式要求 UTF-8，与内核 `yishu_core.runtime.force_utf8_stdio` 同效；
    # 写在 main 内是刻意的——不依赖 import 顺序，也不改动任何算法与措辞。
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # 极老的/被替换的 stdout：不因此让解读本身失败
        pass
    ap = argparse.ArgumentParser(description="六爻纳甲解读（narrate 段）")
    ap.add_argument("analyze_json", nargs="?", help="analyze 输出的 JSON 文件（缺省跑演示）")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction, help="写出解读文本")
    args = ap.parse_args()

    if args.analyze_json:
        try:
            a = json.loads(Path(args.analyze_json).read_text(encoding="utf-8"))
        except FileNotFoundError:
            return _fail(f"输入文件不存在或读不到：{args.analyze_json}；请先跑 analyze 段产出该文件，或核对路径")
        except json.JSONDecodeError as exc:
            return _fail(f"输入 JSON 解析失败：{args.analyze_json}（{exc.msg}，行 {exc.lineno}）；"
                         "该文件可能不是 analyze 段产物")
        except OSError as exc:
            return _fail(f"读取输入失败：{args.analyze_json}：{exc.strerror or exc}；请核对文件权限与路径")
    else:
        from analyze import analyze as _analyze
        from chart import chart as _chart
        a = _analyze(_chart("coin", "占当前所问之事", seed=42))

    text = narrate(a)
    try:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            print(text)
    except OSError as exc:
        return _fail(f"写出失败：{args.out}：{exc.strerror or exc}；目标目录只读或不可写时，请改用 -o 指定可写路径")
    return 0


if __name__ == "__main__":
    sys.exit(main())
