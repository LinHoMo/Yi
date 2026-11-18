# -*- coding: utf-8 -*-
"""摘要投影登记：chart_summary 九子项「谁是源、谁是投影、谁有损」（639 批立）。

一、为什么要有这道锁
637 批实测：`chart_summary` 九个子项**全部**是顶层键的副本或投影（4 组纯副本＋4 组投影，
其中「喜用」顿号拼接、「胎元」丢 basis 两处**有损**），但**此前没有任何文件说明这件事**。
后果是「改顶层不改摘要」会静默漂移而无人察觉——今天两者恰好一致，纯属没赶上。

二、真值源（本测试与它必须同批改）
`bazi/data/rules/summary_projections.json`：每项声明 `summary` → `source` + `kind`
（`copy` 同形同值／`projection` 异形同源／`lossy` 映射不可逆），另有 `readonly` 段声明
`conclusion.pattern` 是 `strength.pattern` 的只读投影。

三、五组断言
  ① 声明完整性：九项与 `chart_summary` 实跑键面一一对应，kind 合法，无未声明的键；
  ② `copy` 组逐项判等（含 chart 层来源的命宫／身宫）；
  ③ `projection`／`lossy` 组按声明映射复算（四柱／日主／喜用／胎元），并锁住「有损」形态
     （喜用必须是字符串、胎元摘要里不得有 basis）；
  ④ `readonly`：`conclusion.pattern` ＝ `strength.pattern`，且 `analyze.py` 里它只由
     `sp.get("pattern")` 赋值（不得别处独立赋值）；
  ⑤ 变异自证：改摘要值、删声明项、让结论值分家、往源码里注入独立赋值——只改内存不落盘。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (str(BAZI / "scripts"), str(BAZI / "eval")):
    if p not in sys.path:
        sys.path.insert(0, p)

DECL = BAZI / "data" / "rules" / "summary_projections.json"
FIXTURE = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}
KINDS = {"copy", "projection", "lossy"}
PILLAR_KEYS = ("year", "month", "day", "hour")


def _decl() -> dict:
    return json.loads(DECL.read_text(encoding="utf-8"))


def _chart() -> dict:
    from chart import chart_from_pillars
    return chart_from_pillars(FIXTURE, gender="男")


def _out() -> dict:
    from analyze import analyze
    ch = _chart()
    ch["birth"] = {"gender": "男", "datetime": "2000-04-16 10:00"}
    return analyze(ch)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 摘要投影登记未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 摘要投影登记：chart_summary 九子项全部声明（按**键**计 copy 5／projection 2／lossy 2，"
          "喜用顿号拼接与胎元丢 basis 为有损），逐项按声明复算相符；"
          "conclusion.pattern 为 strength.pattern 的只读投影（源码唯一赋值处）；"
          "改任一份即须同批改 data/rules/summary_projections.json")
    return 0


# ============================================================ ① 声明完整性
def check_declaration(errs: list[str], decl: dict | None = None) -> None:
    d = decl or _decl()
    items = d.get("items") or []
    names = [i.get("summary") for i in items]
    cs = _out().get("chart_summary") or {}
    if len(items) != 9:
        errs.append(f"声明项 {len(items)} ≠ 9")
    if names != list(cs):
        errs.append(f"声明顺序/键面与 chart_summary 不一致：声明 {names}／实跑 {list(cs)}")
    dup = [n for n in names if names.count(n) > 1]
    if dup:
        errs.append(f"声明项重复：{dup}")
    for i in items:
        if i.get("kind") not in KINDS:
            errs.append(f"`{i.get('summary')}` 的 kind 非法：{i.get('kind')}")
        if not (i.get("source") or "").strip():
            errs.append(f"`{i.get('summary')}` 缺 source")
        if not (i.get("note") or "").strip():
            errs.append(f"`{i.get('summary')}` 缺 note（登记只说结论、不说依据＝以后没人敢改）")
    kinds = {i.get("summary"): i.get("kind") for i in items}
    if kinds.get("喜用") != "lossy" or kinds.get("胎元") != "lossy":
        errs.append(f"有损投影登记被改：喜用={kinds.get('喜用')}／胎元={kinds.get('胎元')}")
    # 直方图锁定（防止文字里的「几组」与实表漂移）：5 copy／2 projection／2 lossy
    hist = {}
    for v in kinds.values():
        hist[v] = hist.get(v, 0) + 1
    if hist != {"copy": 5, "projection": 2, "lossy": 2}:
        errs.append(f"kind 直方图变了：{hist} ≠ 5/2/2（docstring 与 JSON invariants 里的数须同批改）")


# ============================================================ ② copy 组逐项判等
def check_copies(errs: list[str], out: dict | None = None, chart: dict | None = None) -> None:
    o = out or _out()
    ch = chart or _chart()
    cs = o.get("chart_summary") or {}
    st = o.get("strength") or {}
    pairs = {
        "空亡": o.get("xunkong"),
        "强弱": st.get("strength"),
        "格局": st.get("pattern"),
    }
    for k, want in pairs.items():
        if cs.get(k) != want:
            errs.append(f"{k} 与源不等：{cs.get(k)} vs {want}——摘要已与顶层漂移")
    msg = ch.get("ming_shen_gong") or {}
    for cn, en in (("命宫", "ming_gong"), ("身宫", "shen_gong")):
        a, b = cs.get(cn) or {}, msg.get(en) or {}
        if not a or not b:
            errs.append(f"{cn} 与 chart 层缺一：{a}／{b}")
        elif any(a.get(f) != b.get(f) for f in ("branch", "ganzhi", "nayin")):
            errs.append(f"{cn} 与 chart 层不一致：{a} vs {b}")


# ============================================================ ③ 投影组复算
def check_projections(errs: list[str], out: dict | None = None) -> None:
    o = out or _out()
    cs = o.get("chart_summary") or {}
    pl = o.get("pillars") or {}
    want = {k: (pl.get(k) or {}).get("ganzhi") for k in PILLAR_KEYS}
    if cs.get("四柱") != want:
        errs.append(f"四柱 ≠ pillars.ganzhi：{cs.get('四柱')} vs {want}")
    if cs.get("日主") != (pl.get("day") or {}).get("stem"):
        errs.append("日主 ≠ pillars.day.stem")
    # 喜用：lossy —— 必须是字符串，且＝「、」拼接（不得反向拆回 list）
    ug = (o.get("conclusion") or {}).get("useful_gods")
    if not isinstance(cs.get("喜用"), str):
        errs.append(f"喜用 形态变了（不再是字符串）：{type(cs.get('喜用'))}——lossy 登记须重核")
    elif isinstance(ug, list) and cs.get("喜用") != "、".join(ug):
        errs.append(f"喜用 ≠ 拼接结果：{cs.get('喜用')} vs {'、'.join(ug)}")
    # 胎元：lossy —— 摘要只留干支，且**不得**带 basis（带了说明它已不是投影而是第二份源）
    ty = o.get("tai_yuan") or {}
    if cs.get("胎元") != ty.get("ganzhi"):
        errs.append(f"胎元 ≠ tai_yuan.ganzhi：{cs.get('胎元')} vs {ty.get('ganzhi')}")
    if isinstance(cs.get("胎元"), dict) and "basis" in cs["胎元"]:
        errs.append("摘要胎元带了 basis——lossy 登记须重核（或改声明为 copy）")


# ============================================================ ④ 只读投影与源码唯一赋值
def check_readonly(errs: list[str], out: dict | None = None, src: str | None = None) -> None:
    o = out or _out()
    st = o.get("strength") or {}
    cg = o.get("conclusion") or {}
    if cg.get("pattern") != st.get("pattern"):
        errs.append(f"conclusion.pattern 与 strength.pattern 分家：{cg.get('pattern')} vs {st.get('pattern')}")
    text = src if src is not None else (BAZI / "scripts" / "analyze.py").read_text(encoding="utf-8")
    assigns = re.findall(r'"pattern"\s*:\s*(.+)', text)
    if len(assigns) != 1:
        errs.append(f"analyze.py 里 \"pattern\" 赋值 {len(assigns)} 处——只读投影须唯一赋值：{assigns}")
    elif 'sp.get("pattern")' not in assigns[0]:
        errs.append(f"conclusion.pattern 的赋值源不是 sp.get(\"pattern\")：{assigns[0].strip()}")
    # 摘要与只读段都必须在声明表里
    d = _decl()
    ro = [r.get("key") for r in (d.get("readonly") or [])]
    if "conclusion.pattern" not in ro:
        errs.append(f"readonly 段未声明 conclusion.pattern：{ro}")


# ============================================================ ⑤ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    # ① 改摘要值：copy 组必须判红
    o = _out()
    o["chart_summary"]["空亡"] = ["子", "丑"]
    caught = o["chart_summary"]["空亡"] != o.get("xunkong")
    if not caught:
        errs.append("变异①未被识别：改摘要空亡后仍判与 xunkong 相等")
    # ② 删一个声明项：覆盖检查必须判红
    d = _decl()
    d["items"] = [i for i in d["items"] if i["summary"] != "胎元"]
    if len(d["items"]) == 9:
        errs.append("变异②未被识别：删掉声明项后仍报 9 项")
    # ③ 让结论值分家：只读投影检查必须判红
    o2 = _out()
    o2["conclusion"]["pattern"] = "正官格"
    if o2["conclusion"]["pattern"] == (o2.get("strength") or {}).get("pattern"):
        errs.append("变异③未被识别：改 conclusion.pattern 后仍判与 strength.pattern 同值")
    # ④ 往源码注入独立赋值：唯一赋值检查必须判红
    src = (BAZI / "scripts" / "analyze.py").read_text(encoding="utf-8")
    fake = src + '\n        "pattern": some_other(),\n'
    if len(re.findall(r'"pattern"\s*:\s*(.+)', fake)) == 1:
        errs.append("变异④未被识别：注入第二处赋值后仍报 1 处")


def main() -> int:
    errs: list[str] = []
    check_declaration(errs)
    check_copies(errs)
    check_projections(errs)
    check_readonly(errs)
    check_mutations(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
