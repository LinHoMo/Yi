#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
六爻 SVG 卦盘组件（render 段唯一图形依赖）。

历史：本模块曾是完整可视化引擎（雷达/动变/应期时间线/八宫图/批量对比/历史统计
与 HTML 报告组装）。M3.1 之后报告只从 `scripts/render.py` 出，上述生成器已无
调用方，2026-09-26 收敛为只保留本卦+变卦 SVG 卦盘。

全局审计批次（移动端）：
- 宽屏 `layout="wide"`：本卦左、变卦右，viewBox 700×240（旧口径不变）；
- 窄屏 `layout="narrow"`：本卦上、变卦下，viewBox 340×470——手机上不再把两卦
  并排挤进 300px 而把标注缩到 ~4px；两份图由 CSS media 切换，无需 JS。
- 两份图都带 `role="img"` 与 `<title>/<desc>`，desc 逐爻给文字等价（读屏可用）。
"""
from __future__ import annotations

import html

LINE_WIDTH = 60
LINE_GAP = 12
LINE_HEIGHT = 10
YIN_GAP = 8  # 阴爻中间缺口宽度

_SVG_STYLE = (
    '<style>'
    '.hex-title{font:bold 18px "Noto Serif SC","Songti SC","Microsoft YaHei",serif;fill:#332e26}'
    '.hex-sub{font:17px "Noto Serif SC","Songti SC","Microsoft YaHei",serif;fill:#6b6252}'
    '.yang-line{stroke:#332e26;stroke-width:6;stroke-linecap:round}'
    '.yin-line-l,.yin-line-r{stroke:#332e26;stroke-width:6;stroke-linecap:round}'
    '.moving-marker{fill:#a8402f;font:bold 16px sans-serif}'
    '.world-mark{fill:#a8402f;font:bold 17px sans-serif}'
    '.response-mark{fill:#41586a;font:bold 17px sans-serif}'
    '</style>'
)


def _line_summary(yao: dict, *, hidden: bool = False) -> str:
    """一爻的文字等价（供读屏与 <desc>）：位/六神/六亲/支/世应/空/动。"""
    bits = [f"第{yao.get('position', '?')}爻"]
    for key in ("six_spirit", "six_relation", "earthly_branch"):
        v = yao.get(key)
        if v:
            bits.append(str(v))
    if yao.get("is_world"):
        bits.append("世")
    if yao.get("is_response"):
        bits.append("应")
    if yao.get("is_empty"):
        bits.append("旬空")
    bits.append("动" if yao.get("is_moving") else "暗动" if hidden else "静")
    return " ".join(bits)


def _draw_lines(parts: list[str], lines_l: list[dict], start_x: int, start_y: int,
                *, labels: bool) -> None:
    """画一卦六爻（自下而上）；labels=True 时带世应/六神/六亲/支/空标注。"""
    for i, yao in enumerate(lines_l):
        y_pos = start_y + i * (LINE_HEIGHT + LINE_GAP)
        yang = yao.get("nature") == "yang"
        moving = yao.get("is_moving", False)
        if yang:
            parts.append(f'<line x1="{start_x}" y1="{y_pos}" x2="{start_x+LINE_WIDTH}" y2="{y_pos}" class="yang-line"/>')
        else:
            mid = start_x + LINE_WIDTH / 2
            parts.append(f'<line x1="{start_x}" y1="{y_pos}" x2="{mid-YIN_GAP}" y2="{y_pos}" class="yin-line-l"/>')
            parts.append(f'<line x1="{mid+YIN_GAP}" y1="{y_pos}" x2="{start_x+LINE_WIDTH}" y2="{y_pos}" class="yin-line-r"/>')
        if not labels:
            continue
        if moving:
            symbol = "○" if yang else "×"
            parts.append(f'<text x="{start_x+LINE_WIDTH+14}" y="{y_pos+4}" class="moving-marker">{symbol}</text>')
        label_parts = []
        if yao.get("is_world"):
            label_parts.append('<tspan class="world-mark">世</tspan>')
        if yao.get("is_response"):
            label_parts.append('<tspan class="response-mark">应</tspan>')
        spirit = html.escape(yao.get("six_spirit", ""))
        relation = html.escape(yao.get("six_relation", ""))
        branch = html.escape(yao.get("earthly_branch", ""))
        empty_mark = "(空)" if yao.get("is_empty") else ""
        text_label = f"{spirit}{relation}{branch}{empty_mark}"
        parts.append(
            f'<text x="{start_x+LINE_WIDTH+44}" y="{y_pos+4}" class="hex-sub">{"".join(label_parts)} {text_label}</text>'
        )


def _draw_changed(parts: list[str], lines_l: list[dict], changed: dict,
                  start_x: int, start_y: int) -> None:
    """画变卦：变爻位画变后阴阳＋朱砂框，并以虚线示意本卦原爻。"""
    changed_positions = set(changed.get("changed_lines", []))
    for i, yao in enumerate(lines_l):
        pos = 6 - i  # position 1-6 from bottom
        y_pos = start_y + i * (LINE_HEIGHT + LINE_GAP)
        old_yang = yao.get("nature") == "yang"
        yang = (not old_yang) if pos in changed_positions else old_yang
        if yang:
            parts.append(f'<line x1="{start_x}" y1="{y_pos}" x2="{start_x+LINE_WIDTH}" y2="{y_pos}" class="yang-line"/>')
        else:
            mid = start_x + LINE_WIDTH / 2
            parts.append(f'<line x1="{start_x}" y1="{y_pos}" x2="{mid-YIN_GAP}" y2="{y_pos}" class="yin-line-l"/>')
            parts.append(f'<line x1="{mid+YIN_GAP}" y1="{y_pos}" x2="{start_x+LINE_WIDTH}" y2="{y_pos}" class="yin-line-r"/>')
        if pos in changed_positions:
            parts.append(
                f'<rect x="{start_x-2}" y="{y_pos-8}" width="{LINE_WIDTH+4}" height="20" fill="none" stroke="#a8402f" stroke-width="1.5"/>'
            )
            col = "#b3a88f"
            if old_yang:
                parts.append(f'<line x1="{start_x}" y1="{y_pos-2}" x2="{start_x+LINE_WIDTH}" y2="{y_pos-2}" stroke="{col}" stroke-width="2" stroke-dasharray="4 2"/>')
            else:
                mid = start_x + LINE_WIDTH / 2
                parts.append(f'<line x1="{start_x}" y1="{y_pos-2}" x2="{mid-YIN_GAP}" y2="{y_pos-2}" stroke="{col}" stroke-width="2" stroke-dasharray="4 2"/>')
                parts.append(f'<line x1="{mid+YIN_GAP}" y1="{y_pos-2}" x2="{start_x+LINE_WIDTH}" y2="{y_pos-2}" stroke="{col}" stroke-width="2" stroke-dasharray="4 2"/>')


def generate_hexagram_diagram(result_data, width=700, height=240, layout="wide"):
    """生成本卦 + 变卦卦象图。

    layout="wide"：并排（缺省，宽屏；爻位计算与旧版逐字一致）；
    layout="narrow"：上下叠放，viewBox 340×470，供 ≤720px 视口使用。
    高度缺省 240：六爻自下而上画到 y≈174、动变框到 y≈186，500 会留大片死白。
    """
    orig = result_data.get("original_hexagram", {})
    changed = result_data.get("changed_hexagram")
    orig_name = orig.get("name", "?")
    lines_l = list(reversed(orig.get("yao_lines", [])))

    hidden = (result_data.get("thinking_chain") or {}).get("step3_strength_analysis", {}).get("hidden_movement")
    still = "（无明动，另见暗动）" if hidden else "（静卦无变）"
    title_text = f"卦盘：本卦 {orig_name}" + (f"，变卦 {changed.get('name', '?')}" if changed else still)
    if hidden and changed:
        title_text += "，另见暗动"
    hidden_positions = {row["position"] for row in hidden or [] if isinstance(row, dict) and "position" in row}
    desc_text = "；".join(_line_summary(y, hidden=y.get("position") in hidden_positions)
                         for y in (orig.get("yao_lines", []) or [])) or "无爻线数据"
    if changed:
        desc_text += "。变爻位：" + ("、".join(str(p) for p in (changed.get("changed_lines") or [])) or "无")

    narrow = layout == "narrow"
    if narrow:
        width, height = 340, (470 if changed else 240)
    uid = "n" if narrow else "w"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%"'
        f' role="img" aria-labelledby="hexagram-title-{uid} hexagram-desc-{uid}">',
        f'<title id="hexagram-title-{uid}">{html.escape(title_text)}</title>',
        f'<desc id="hexagram-desc-{uid}">{html.escape(desc_text)}</desc>',
        _SVG_STYLE,
    ]

    title_l = f"本卦：{orig_name}（{orig.get('palace', '?')}宫 {orig.get('generation', '?')}）"
    if hidden:
        title_l += " · 另见暗动"
    if narrow:
        parts.append(f'<text x="170" y="30" text-anchor="middle" class="hex-title">{html.escape(title_l)}</text>')
        _draw_lines(parts, lines_l, 40, 60, labels=True)
        if changed:
            parts.append(f'<text x="170" y="270" text-anchor="middle" class="hex-title">变卦：{html.escape(changed.get("name", "?"))}</text>')
            _draw_changed(parts, lines_l, changed, 40, 300)
    else:
        parts.append(f'<text x="180" y="30" text-anchor="middle" class="hex-title">{html.escape(title_l)}</text>')
        _draw_lines(parts, lines_l, 60, 60, labels=True)
        if changed:
            parts.append(f'<text x="520" y="30" text-anchor="middle" class="hex-title">变卦：{html.escape(changed.get("name", "?"))}</text>')
            _draw_changed(parts, lines_l, changed, 420, 60)

    parts.append("</svg>")
    return "\n".join(parts)
