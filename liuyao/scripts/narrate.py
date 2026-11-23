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
from kernel_path import load_data_json

# format_reading_output 已弃用：正文主体改由 human_narrative.build_human_narrative 生成


_SHELL = load_data_json("narrative_templates.json", required=("narrate_shell",))["narrate_shell"]
_BOUNDARY_TEXT = _SHELL.get("disclaimer") or ""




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


def _spirit_narrative(chain: dict) -> str:
    """六神临用：把 spirit_adjustment_reasons 转成自然句。

    `spirit_adjustment_reasons` 已由 chain_step5.py 以人话化方式生成，
    如"青龙临用，阳日力增，吉上添吉"。这里只做轻度清洗去量化因子标记。
    """
    reasons = (chain.get("step5_synthesis") or {}).get("spirit_adjustment_reasons") or []
    if not reasons:
        return ""
    cleaned = []
    for r in reasons:
        # 去掉内部的 (x1.3) 量化因子，保留人话描述
        r = re.sub(r"\(x[\d.]+\)", "", r).strip("，；、 ")
        if r:
            cleaned.append(r)
    if not cleaned:
        return ""
    return "。".join(cleaned) + "。"


def _shi_yao_narrative(a: dict) -> str:
    """持世叙述：读 advanced_analysis 已有人话数据，融入正文叙事。

    chain_narrate.analyze_shi_yao_relation 的 scenario_interpretation
    已经自带"X持世——"前缀，general 字段则不带。这里检测避免重复。
    """
    adv = a.get("advanced_analysis") or {}
    syr = adv.get("shi_yao_relation") or {}
    relation = syr.get("relation") or ""
    interp = syr.get("scenario_interpretation") or syr.get("general") or ""
    poem = syr.get("poem") or ""
    if not relation or not interp:
        return ""
    # scenario_interpretation 已以"X持世——"开头则直接用；否则加前缀
    if interp.startswith(f"{relation}持世") or interp.startswith(f"{relation}者"):
        parts = [interp]
    else:
        parts = [f"{relation}持世——{interp}"]
    if poem:
        parts.append(f"古歌诀有云：{poem}")
    return "　　".join(parts)


def _hexagram_body_narrative(chain: dict) -> str:
    """卦身叙述：辅助判断信号。"""
    chain.get("step5_synthesis") or {}
    note = (chain.get("step5_synthesis") or {}).get("hexagram_body_note") or ""
    return note.strip()


def _use_god_basis_narrative(chain: dict) -> str:
    """用神所本标注：推断/消歧/兜底类需如实说明出处。

    已带《增刪卜易》前缀的不需标注（有逐字可回查出处）。
    "推断""消歧""兜底""默认"等来源要在正文中点明"无古籍逐条出处"，
    避免把问题词典推测伪装成古籍定论。
    """
    s2 = chain.get("step2_use_god_identification") or {}
    basis = s2.get("use_god_basis") or ""
    if not basis:
        return ""
    if basis.startswith("《增刪卜易》"):
        return ""  # 有古籍原文引文，不需额外标注推断
    if any(kw in basis for kw in ("推断", "消歧", "兜底", "默认")):
        return f"（推断所本：{basis}）"
    return ""


def _use_god_policy_narrative(chain: dict) -> str:
    """362 批：现代问法政策——用神落在薄底座层时，把「薄在哪、怎么办」说出来。

    只陈述，不改判：用神取值与 verdict 一律不动（step2 的 policy 标记同为只标记）。
    """
    s2 = chain.get("step2_use_god_identification") or {}
    pol = s2.get("use_god_policy") or {}
    if not pol:
        return ""
    if pol.get("kind") == "fallback_shi_yao":
        return f"用神口径提示：{pol.get('why','')}——{pol.get('advice','')}"
    if pol.get("kind") == "thin_single_char_key":
        return f"用神口径提示：{pol.get('why','')}——{pol.get('advice','')}"
    return ""


def _build_narrative_block(a: dict, chain: dict) -> str:
    """构造正文的额外叙事段落，注入到数据展示之前给读者"读卦引导"。"""
    parts = []

    spir = _spirit_narrative(chain)
    if spir:
        parts.append(f"六神方面：{spir}")

    shiy = _shi_yao_narrative(a)
    if shiy:
        parts.append(shiy)

    body_note = _hexagram_body_narrative(chain)
    if body_note:
        parts.append(f"卦身信号：{body_note}")

    use_basis = _use_god_basis_narrative(chain)
    if use_basis:
        parts.append(use_basis)

    use_policy = _use_god_policy_narrative(chain)
    if use_policy:
        parts.append(use_policy)

    if not parts:
        return ""
    return "\n".join(parts) + "\n"


def narrate(a: dict) -> str:
    """analyze JSON → 完整正文（师傅口吻，人话叙述，口径诚实）。

    以 human_narrative 的叙事层为正文主体，替代 format_reading_output
    的原始字段报表结构。保留 六神临用/持世/卦身 三个专项叙事段，
    它们由 _build_narrative_block 生成，插入正文给读者"读卦引导"。

    整体结构：
      1. 专项叙事段（六神临用/持世/卦身/用神所本）
      2. 正文段落（结论→旺衰→病药/星煞→动变→格局→综合）
      3. 应期
      4. 趋避建议
      5. 经典引文
      6. 象判边界声明

    病药/星煞段由 human_narrative 从 analyze 的 bing_yao / shensha_panel
    组装（文案在 data/narrative_templates.json），本层不新增象数结论。
    """
    chain = a.get("thinking_chain") or {}
    # 注意：build_human_narrative 内部需要 reading 段字段与 thinking_chain，
    # 这里传递完整的 a（包含 thinking_chain），避免 _ensure_thinking_chain 抛异常。
    result = dict(a)

    # 1. 构造结构化叙事（human_narrative 提供）
    from narrate_core import build_human_narrative
    narrative = build_human_narrative(result)

    # 2. 专项叙事段：六神临用 / 持世 / 卦身 / 用神所本
    narrative_block = _build_narrative_block(a, chain)

    # 3. 正文段落（human_narrative 已按"结论→旺衰→动变→格局→综合"排列）
    body_paragraphs = list(narrative.get("body") or [])
    # 在结论段（p1）之后插入专项叙事段，让读者先知道核心辅助信号
    if narrative_block and body_paragraphs:
        body_paragraphs = [body_paragraphs[0], narrative_block] + body_paragraphs[1:]
    elif narrative_block:
        body_paragraphs = [narrative_block]

    # 3.5 象段（362 批）：类象/卦爻辞/互体/六神象义/方位——素材型象分析。
    # 与「断」分流：象段只呈现素材，不写吉凶判词，不进评分（CONTRACT §五-bis）。
    # 象层装配失败（analyze 未产 xiang）时本段整体不出，不留空壳。
    xiang_text = ""
    try:
        from xiang import format_xiang_text
        xiang_text = format_xiang_text(a.get("xiang") or {})
    except Exception:  # pragma: no cover - 象段缺失不得拖垮正文
        xiang_text = ""

    # 4. 应期段
    timing_plain = narrative.get("timing_plain") or ""
    timing_section = f"**时间上**：{timing_plain}" if timing_plain else ""

    # 5. 趋避建议
    advice_items = narrative.get("advice") or []
    advice_lines = []
    if advice_items:
        advice_lines = ["**可以这样做**："]
        for i, adv in enumerate(advice_items, 1):
            advice_lines.append(f"{i}. {adv}")

    # 6. 经典引文
    quotes = narrative.get("classical_quotes") or []
    quote_lines = []
    if quotes:
        # 引导句外置 narrative_templates.json#narrate_shell.quote_lead（与 narrate_core 同一出处）
        quote_lines = [_SHELL.get("quote_lead") or "古人类似情境也说过："]
        for q in quotes:
            tag = "（今译）" if q.get("quote_kind") == "paraphrase" else ""
            quote_lines.append(f"- （{q['source']}）{tag}{q['quote']}")

    # 7. 象判边界
    boundary = _BOUNDARY_TEXT

    # 8. 汇总
    parts = []
    for p in body_paragraphs:
        if p:
            parts.append(p)
    if xiang_text:
        parts.append(xiang_text)
    if timing_section:
        parts.append(timing_section)
    if advice_lines:
        parts.append("\n".join(advice_lines))
    if quote_lines:
        parts.append("\n".join(quote_lines))
    if boundary:
        parts.append(boundary)

    text = "\n\n".join(parts)

    # 9. 防御性过滤：确保无内部评分/百分比泄漏到交付正文（SKILL.md）
    return _filter_metric_exposure(text)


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
