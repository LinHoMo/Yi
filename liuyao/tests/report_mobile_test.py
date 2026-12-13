# -*- coding: utf-8 -*-
"""报告移动端与可访问性静态回归（不依赖浏览器）。

背景（全局审计批次）：六爻 HTML 报告在窄屏上有三处硬伤——问句 `white-space:nowrap`
横向溢出、卦盘 SVG 等比缩到手机上标注只剩 ~4px、次要文字对比度 3.1–3.6 低于 AA 的 4.5；
卦盘没有读屏名称；`warnings`／`lineage` 算出来了但报告不显示。

本门用静态判据守住修复（真实视口验收另做人工/浏览器实测）：
  ① 次要文字色对四种纸色底的对比度 ≥4.5；
  ② 问句用可换行类，且窄屏 media 段取消 nowrap；
  ③ SVG 有 role="img" 与 <title>/<desc>，CSS 给 min-width（不靠缩小字号适配）；
  ④ 有 viewport meta；
  ⑤ 告警与版本信息在 md 与 html 两路都出现；
  ⑥ 内核 markdown 标题转义（注入面）。

原生 pytest 风格（无 main()）；不进 bridge_test.py 注册表。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

_DISC = Path(__file__).resolve().parents[1]
for _p in (_DISC / "scripts", _DISC / "core"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from chart import chart  # noqa: E402
from analyze import analyze  # noqa: E402
from render import render, render_html  # noqa: E402
from visualization import generate_hexagram_diagram  # noqa: E402
from yishu_core.report.html import md_to_html  # noqa: E402

CSS = (_DISC / "assets" / "report.css").read_text(encoding="utf-8")
PAPER_BACKGROUNDS = ("#efe7d5", "#faf6ec", "#fdfaf2", "#f6f2e7", "#f4ecd9")


def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    chans = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    chans = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in chans]
    return 0.2126 * chans[0] + 0.7152 * chans[1] + 0.0722 * chans[2]


def _contrast(fg: str, bg: str) -> float:
    a, b = _lum(fg), _lum(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def _token(name: str) -> str:
    m = re.search(r"--%s:\s*(#[0-9a-fA-F]{6})" % re.escape(name), CSS)
    assert m, f"CSS 缺 --{name} token"
    return m.group(1)


@pytest.mark.parametrize("token", ["ink-light", "gold"])
def test_secondary_text_contrast_meets_aa(token):
    fg = _token(token)
    for bg in PAPER_BACKGROUNDS:
        assert _contrast(fg, bg) >= 4.5, f"--{token} {fg} 对 {bg} 只有 {_contrast(fg, bg):.2f}"


def test_question_can_wrap():
    assert ".meta-question" in CSS
    block = CSS.split(".meta-question", 1)[1].split("}", 1)[0]
    assert "white-space: normal" in block
    assert "overflow-wrap: anywhere" in block


def _media_blocks(css: str, query: str) -> list[str]:
    """取所有匹配 query 的 media 块正文（花括号配平；本 CSS 有两段同断点规则）。"""
    out, pos = [], 0
    while True:
        i = css.find(query, pos)
        if i < 0:
            return out
        start = css.index("{", i)
        depth, j = 0, start
        while j < len(css):
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        else:
            raise AssertionError("media 块花括号不配平")
        out.append(css[start + 1:j])
        pos = j


def _media_block(css: str, query: str) -> str:
    blocks = _media_blocks(css, query)
    assert blocks, f"CSS 缺 {query} 段"
    return "\n".join(blocks)


def test_narrow_media_relaxes_nowrap():
    block = _media_block(CSS, "@media (max-width: 720px)")
    m = re.search(r"\.meta-item\s*\{([^}]*)\}", block)
    assert m, "窄屏 media 段没有 .meta-item 覆写"
    assert "white-space: normal" in m.group(1)
    assert "overflow-wrap: anywhere" in m.group(1)


def test_svg_has_min_width_not_shrink_to_fit():
    block = CSS.split(".svg-container svg", 1)[1].split("}", 1)[0]
    assert "min-width" in block, "卦盘没有最小宽度＝手机上继续把字缩没"


def test_narrow_layout_stacks_hexagrams():
    """窄屏另有上下叠放的卦盘，且由 media 切换（不靠 JS）。"""
    doc = analyze(chart("manual", "问一件具体的事", yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    wide = generate_hexagram_diagram(doc)
    narrow = generate_hexagram_diagram(doc, layout="narrow")
    assert 'viewBox="0 0 700 240"' in wide
    assert 'viewBox="0 0 340 470"' in narrow
    # 两份图的无障碍 id 不得相撞
    assert 'hexagram-title-w' in wide and 'hexagram-title-n' in narrow
    html = render_html(doc)
    assert 'class="svg-wide"' in html and 'class="svg-narrow"' in html
    assert ".svg-narrow { display: none; }" in CSS
    media = _media_block(CSS, "@media (max-width: 720px)")
    assert ".svg-wide { display: none; }" in media
    assert ".svg-narrow { display: block; }" in media


def test_svg_has_accessible_name_and_description():
    doc = analyze(chart("manual", "问一件具体的事", yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    svg = generate_hexagram_diagram(doc)
    assert 'role="img"' in svg
    assert "<title" in svg and "<desc" in svg
    assert "aria-labelledby" in svg
    # desc 要给出逐爻文字等价，而不是空壳
    desc = svg.split("<desc", 1)[1].split("</desc>", 1)[0]
    assert "第1爻" in desc and "第6爻" in desc


def test_html_has_viewport_meta():
    doc = analyze(chart("manual", "问一件具体的事", yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    html = render_html(doc)
    assert 'name="viewport"' in html
    assert 'lang="zh-CN"' in html


def test_long_question_uses_wrappable_class():
    long_q = "问" * 120
    doc = analyze(chart("manual", long_q, yao="7,8,9,7,6,8",
                        datetime_str="2023-06-15 10:00"))
    html = render_html(doc)
    assert 'class="meta-item meta-question"' in html


def test_warnings_and_lineage_visible_in_both_formats():
    doc = analyze(chart("manual", "问一件事", yao="7,8,9,7,6,8",
                        datetime_str="2023-11-05 01:30", tz="America/New_York"))
    assert any(w["code"] == "dst_wall_ambiguous" for w in doc["warnings"])
    md = render(doc, fmt="md")
    html = render_html(doc)
    for text in (md, html):
        assert "dst_wall_ambiguous" in text
        assert doc["lineage"]["rule_set_version"] in text


def test_markdown_heading_is_escaped():
    out = md_to_html("## <img src=x onerror=alert(1)> & 标题")
    assert "<img" not in out
    assert "&lt;img" in out and "&amp;" in out
