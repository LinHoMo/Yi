# -*- coding: utf-8 -*-
"""六爻纳甲·报告渲染（render 段）—— analyze JSON → 报告。

单一出口（M3.1）：同一份 analyze JSON 出 Markdown 或单文件 HTML。
HTML = 排盘（SVG 真卦盘：爻线/六亲/六神/世应/空破/动变标记）＋ 结要卡
＋ narrate 正文（复用正文生成，不另行断卦）＋ 判据所本，骨架走 core/report。
两套并行生成器（visualization.build_html_report / build_html_report.py）
已删除，报告产物只此一个出口（grep "<!DOCTYPE" 仅剩内核 kit）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

try:  # 实测本 CLI 在 GBK 控制台输出的是 GBK 字节（首字节 `# \xc1\xf9\xd8\xb3`＝「六爻」），UTF-8 消费方必乱码
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

_ks_d = os.path.dirname(os.path.abspath(__file__))
if _ks_d not in sys.path:
    sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ks_ensure, disc_path  # noqa: E402

_ks_ensure(__file__)

from narrate import brief, narrate, research, answer_line  # noqa: E402
from narrate_core import build_human_narrative  # noqa: E402

_CSS_PATH = disc_path("assets", "report.css")
# 章节序号汉字（报告按实际出现的可选节顺延编号）
_CN = "一二三四五六七八九十"


def _profile_brief(a: dict) -> tuple[str, str]:
    """人类视图口径：profile.id 与 source（default/explicit）；旧 JSON 无 profile 时如实标注。"""
    prof = a.get("profile") or {}
    return prof.get("id") or "未携带", prof.get("source") or "未知"


def _meta_facts(a: dict, headline: str) -> tuple[list[tuple[str, str]], list[dict]]:
    """口径版本与结构化告警（只读 analyze 元数据，不重算）。

    全局审计批次：`warnings`／`lineage` 此前算出来了但报告两路都不显示——
    版本取不到、口径有告警时读者看不到任何提示。呈现层只搬运，不新增判断。
    """
    lin = a.get("lineage") or {}
    pid, psrc = _profile_brief(a)
    rows = [("口径", f"{pid}（来源：{psrc}）")]
    for label, key in (("引擎版本", "engine_revision"),
                       ("规则集版本", "rule_set_version"),
                       ("书源版本", "sources_revision")):
        val = lin.get(key) or a.get(key)
        if val:
            rows.append((label, str(val)))
    warns = []
    for w in a.get("warnings") or []:
        if not isinstance(w, dict):
            continue
        if w.get("code") == "HEXAGRAM_CLASS_CONFLICT" and w.get("message") and w["message"] in headline:
            w = {**w, "message": "合冲依据见结要。"}
        warns.append(w)
    return rows, warns


def _summary_block(a: dict, narrative: dict) -> list[str]:
    s = a.get("divination_time") or {}
    oh = a.get("original_hexagram") or {}
    lines = []
    if a.get("question"):
        lines.append(f"- **问**：{a['question']}")
    lines.append(f"- **答**：{answer_line(narrative)}")
    if narrative["plain_reason"]:
        lines.append("- " + narrative["plain_reason"])
    if narrative["timing_plain"]:
        lines.append("- **应期**。" + narrative["timing_plain"])
    if narrative["advice"]:
        lines += ["", "## 趋避建议", ""]
        lines.extend("- " + adv for adv in narrative["advice"])
    lines += ["", "## 二、卦盘与推演", ""]
    if s.get("datetime"):
        lines.append(f"- **起卦时刻**：{s['datetime']}")
    if s.get("time_basis") and s["time_basis"] != "assumed_asia_shanghai":
        lines.append(f"- **时区口径**：{s['time_basis']}")
    if oh.get("name"):
        lines.append(f"- **本卦**：{oh['name']}"
                     + (f"（{oh.get('palace') or ''}宫）" if oh.get("palace") else ""))
    ch = a.get("changed_hexagram") or {}
    if ch.get("name"):
        hidden = ((a.get("thinking_chain") or {}).get("step3_strength_analysis") or {}).get("hidden_movement")
        lines.append(f"- **变卦**：{ch['name']}" + ("，另见暗动" if hidden else ""))
    return lines


def render(a: dict, fmt: str = "md") -> str:
    """analyze JSON → 报告（fmt=md 纯文本 / fmt=html 单文件 HTML）。"""
    if fmt == "html":
        return render_html(a)
    con = a.get("conclusion") or {}
    lines = ["# 六爻纳甲占报告", ""]
    lines += ["## 一、结要", ""]
    narrative = build_human_narrative(a)
    lines += _summary_block(a, narrative)
    lines.append("")
    lines.append(narrate(a, narrative=narrative, details_only=True))
    lines += ["", "## 三、判据所本", ""]
    if con.get("所本"):
        lines += [f"{con['所本']}。", ""]
    lines.append(research(a))
    rows, warns = _meta_facts(a, narrative["headline"])
    if rows or warns:
        lines += ["", "## 附：口径与告警", ""]
        for label, val in rows:
            lines.append(f"- **{label}**：{val}")
        if warns:
            lines.append("")
            for w in warns:
                lines.append(f"- [{w.get('severity', '')}] {w.get('code', '')}："
                             f"{w.get('message', '')}")
        lines.append("")
    return "\n".join(lines) + "\n"


def render_html(a: dict) -> str:
    """analyze JSON → 单文件 HTML 报告（render 段唯一 HTML 出口）。"""
    from yishu_core.report.html import render_page, escape, md_to_html
    from visualization import generate_hexagram_diagram

    con = a.get("conclusion") or {}
    s = a.get("divination_time") or {}
    oh = a.get("original_hexagram") or {}
    ch = a.get("changed_hexagram") or {}
    question = str(a.get("question") or "占当前所问之事")

    meta = []
    if s.get("datetime"):
        meta.append(f'<span class="meta-item">{escape(s["datetime"])}</span>')
    if s.get("time_basis") and s["time_basis"] != "assumed_asia_shanghai":
        meta.append(f'<span class="meta-item">{escape(s["time_basis"])}</span>')
    meta.append(
        f'<span class="meta-item">{escape(oh.get("name") or "?")}'
        + (f'（{escape(oh.get("palace") or "")}宫·{escape(oh.get("generation") or "")}）' if oh.get("palace") else "")
        + (f' → {escape(ch.get("name") or "")}' if ch.get("name") else "")
        + "</span>"
    )
    empty = a.get("empty_branches") or []
    sub = (f'上{escape(oh.get("upper_trigram") or "")} 下{escape(oh.get("lower_trigram") or "")}'
           + f" ｜ 旬空{escape('、'.join(empty)) if empty else '无'}"
           + (f" ｜ 动爻：{'、'.join(str(y.get('position')) for y in (oh.get('yao_lines') or []) if y.get('is_moving'))}"
              if any(y.get("is_moving") for y in (oh.get("yao_lines") or [])) else ""))

    # 结要卡
    narrative = build_human_narrative(a)
    verdict = narrative["reading_label"]
    advice_html = ""
    if narrative["advice"]:
        items = "".join(f"<li>{escape(t)}</li>" for t in narrative["advice"])
        advice_html = f'<h3>趋避建议</h3><ul class="advice-list">{items}</ul>'
    info_rows = []
    show_god = not (a.get("thinking_chain") or {}).get("step2_use_god_identification", {}).get("use_god_policy")
    for label, key in (("用神", "用神"), ("用神爻", "用神爻"), ("旺衰", "旺衰")) if show_god else ():
        v = (a.get("chart_summary") or {}).get(key) or con.get(key)
        if v:
            info_rows.append(f'<div class="info-row"><span class="info-label">{label}</span>'
                             f'<span class="info-value">{escape(v)}</span></div>')
    yingqi = narrative["timing_plain"]
    timing_html = ""
    if yingqi:
        items = "<li>" + escape(yingqi) + "</li>"
        timing_html = (f'<div class="card card-timing"><h3>应期</h3><ul>{items}</ul></div>')

    body = (
        f"""
<header class="report-header">
    <div class="header-inner">
        <div class="seal">易</div>
        <h1>六爻纳甲占报告</h1>
        <div class="header-meta">
            <span class="meta-item meta-question">问：{escape(question)}</span>
        </div>
        <div class="header-rule"></div>
    </div>
</header>

<main class="report-body">

    <section class="card card-verdict">
        <h2>一、结要</h2>
        <div class="verdict-headline">{escape(answer_line(narrative))}</div>
        <div class="body-text">{escape(narrative["plain_reason"])}</div>
        {timing_html}
        {advice_html}
    </section>

    <section class="card hexagram-section">
        <h2>二、卦盘</h2>
        <div class="header-meta">{''.join(meta)}</div>
        <div class="header-sub">{sub}</div>
        <div class="info-grid">{''.join(info_rows)}</div>
        <div class="svg-container">
            <div class="svg-wide">{generate_hexagram_diagram(a)}</div>
            <div class="svg-narrow">{generate_hexagram_diagram(a, layout="narrow")}</div>
        </div>
    </section>

    <section class="card">
        <h2>三、推演过程</h2>
        <div class="body-text">{md_to_html(narrate(a, narrative=narrative, details_only=True))}</div>
    </section>
"""
    )
    sec_no = 3
    # 方位层（#23）：advanced_analysis.fangwei 的候选方位必须可见。parity 门此前只盯
    # 趋避／应期／所本三节，advanced_analysis 的子节掉出 HTML 都查不到——属「算出来了但看不到」。
    fw = ((a.get("advanced_analysis") or {}).get("fangwei") or {})
    if fw.get("applicable") and verdict not in ("健康问题", "寻人"):
        sec_no += 1
        rows = [f"{c.get('why') or ''}：{c.get('direction') or ''}"
                f"（{c.get('branch') or ''}，{c.get('strength') or ''}）"
                for c in (fw.get("candidates") or [])]
        if fw.get("ji_fang"):
            rows.append("吉方候选：" + "、".join(fw["ji_fang"])
                        + ("（同档并列，不代书择一）" if fw.get("tie") else ""))
        for y in fw.get("yan_yi") or []:
            rows.append(f"延医{y.get('档') or ''}：{y.get('direction') or ''}（{y.get('branch') or ''}）")
        if fw.get("yan_yi_note"):
            rows.append(str(fw["yan_yi_note"]))
        lis = "".join(f"<li>{escape(r)}</li>" for r in rows)
        body += (f'    <section class="card"><h2>{_CN[sec_no - 1]}、方位参考</h2>'
                 f'<ul class="advice-list">{lis}</ul></section>\n')
    sec_no += 1
    basis = escape(con["所本"]) + "。" if con.get("所本") else ""
    body += (f'    <section class="card card-appendix"><h2>{_CN[sec_no - 1]}、判据所本</h2>'
             f'<div class="judgment-text">{basis}</div>'
             f'<div class="body-text">{md_to_html(research(a))}</div></section>\n')
    meta_rows, meta_warns = _meta_facts(a, narrative["headline"])
    if meta_rows or meta_warns:
        sec_no += 1
        rows_html = "".join(
            f'<div class="info-row"><span class="info-label">{escape(label)}</span>'
            f'<span class="info-value">{escape(val)}</span></div>'
            for label, val in meta_rows)
        warn_html = ""
        if meta_warns:
            items = "".join(
                f"<li>[{escape(w.get('severity', ''))}] {escape(w.get('code', ''))}："
                f"{escape(w.get('message', ''))}</li>" for w in meta_warns)
            warn_html = f'<ul class="advice-list">{items}</ul>'
        body += (f'    <section class="card card-appendix"><h2>{_CN[sec_no - 1]}、口径与告警</h2>'
                 f'<div class="info-grid">{rows_html}</div>{warn_html}</section>\n')
    body += "</main>\n"
    css = _CSS_PATH.read_text(encoding="utf-8") if _CSS_PATH.exists() else ""
    return render_page(
        title=f"六爻纳甲占报告 · {question}",
        body=body,
        css=css,
        footer="",
        container=False,
    )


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
    ap = argparse.ArgumentParser(description="六爻纳甲报告渲染（render 段单一出口）")
    ap.add_argument("analyze_json", nargs="?", help="analyze 输出的 JSON 文件（缺省跑演示）")
    ap.add_argument("-f", "--fmt", choices=["md", "html"], default="md", action=_OnceAction,
                    help="输出格式（缺省 md）")
    ap.add_argument("--print-brief", action="store_true", help="写报告的同时把解读要点输出到终端")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction, help="写出报告文件")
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

    text = render(a, fmt=args.fmt)
    try:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
            if args.print_brief:
                print(brief(a))
        else:
            print(text)
    except OSError as exc:
        return _fail(f"写出失败：{args.out}：{exc.strerror or exc}；目标目录只读或不可写时，请改用 -o 指定可写路径")
    return 0


if __name__ == "__main__":
    sys.exit(main())
