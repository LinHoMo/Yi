# -*- coding: utf-8 -*-
"""「同值多存」清单：chart_summary 九子项 vs 顶层键，四组纯副本＋四组投影（637 批立）。

一、实证盘（壬子／壬辰／丁酉／甲辰，男）
  chart_summary 九子项全部是顶层键的**投影或副本**：

  纯副本（同形同值，可直接判等）：
  | chart_summary | 与原键 | 值 |
  |---|---|---|
  | 空亡 | `xunkong` | `["辰","巳"]`（同一 list） |
  | 强弱 | `strength.strength` | `"偏弱"` |
  | 格局 | `strength.pattern` ＝ `conclusion.pattern` | `"伤官格"`（**三处同值**） |
  | 命宫／身宫 | `ming_shen_gong.ming_gong/shen_gong` | 三分支 dict 逐项相同 |

  投影（异形同源，须经映射）：
  | chart_summary | 源 | 映射 |
  |---|---|---|
  | 四柱 | `pillars[i].ganzhi` | dict → "壬子/壬辰/丁酉/甲辰" |
  | 日主 | `pillars.day.stem` | → "丁" |
  | 喜用 | `conclusion.useful_gods` | `["印","比劫"]` 直取 |
  | 胎元 | `tai_yuan.ganzhi` | 结构体 → "癸未"（丢掉 basis） |

二、处置判断（本批只出清单，不动代码）
  · 纯副本可归并：读者全在 `narrate`／`render`（chart_summary 6 处），顶层那几份另有读者
    （`strength` 8 处含 eval 5、`xunkong` 1 处、`ming_shen_gong` 0 处、`conclusion` 1 处）
    ⇒ **不能简单删任一份**，只能定"谁是唯一真源、另一份改成引用"。
  · 投影是**有意的精简**（dict→字符串）以便报告直印；若改读顶层需在 narrate 内加映射，
    等于把现在藏在 analyze 的投影逻辑搬到报告层——须评估是否更差。
  · 唯一**无争议可删**的是 `ming_shen_gong`（0 读者，且内容与 chart_summary.命宫/身宫 相同）。

三、638 批已按本清单处置第一项
  第 4 组纯副本（命宫/身宫 ↔ `ming_shen_gong`）已删：`analyze` 顶层 27 键、白名单 27 键、
  CONTRACT §四 表 28→27。本测试对应块改成**反向锁**（顶层键不得复现＋chart_summary 命身宫须
  三项俱全＋chart 层仍产该键）；余下五组待裁（空亡／强弱／格局 三组登记投影、天干十诗副本、
  `dayun` 双端断链）。
对应文档：`bazi/references/bazi_single_source_candidates.md`（637 批；638 批处置登记见 CHANGELOG）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

FIXTURE = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}
PILLAR_KEYS = ("year", "month", "day", "hour")
SUMMARY_KEYS = ["四柱", "日主", "命宫", "身宫", "强弱", "格局", "喜用", "空亡", "胎元"]

_CACHE: dict[str, str] = {}


def _chart() -> dict:
    """chart 层原始产物（analyze 的 `**result` 来源；638 后顶层副本已删，但 chart 仍产该键）。"""
    from chart import chart_from_pillars
    return chart_from_pillars(FIXTURE, gender="男")


def _out() -> dict:
    from analyze import analyze
    ch = _chart()
    ch["birth"] = {"gender": "男", "datetime": "2000-04-16 10:00"}
    return analyze(ch)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 同值多存清单未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 同值多存清单（638 后）：chart_summary 九子项＝3 组纯副本（空亡↔xunkong、"
          "强弱↔strength.strength、格局↔strength.pattern↔conclusion.pattern 三处）"
          "＋4 组投影（四柱↔pillars.ganzhi、日主↔pillars.day.stem、喜用↔conclusion.useful_gods、"
          "胎元↔tai_yuan.ganzhi）；原第 4 组纯副本（命宫/身宫↔ming_shen_gong）已于 638 批按本清单处置删除，"
          "现由反向锁守（顶层键不得复现、chart_summary 命身宫须三项俱全、chart 层仍产该键）")
    return 0


# ============================================================ ① 四组纯副本
def check_pure_copies(errs: list[str]) -> None:
    out = _out()
    cs = out.get("chart_summary") or {}
    if list(cs) != SUMMARY_KEYS:
        errs.append(f"chart_summary 子项 {list(cs)} ≠ 九项")
    # 空亡 ↔ xunkong
    if cs.get("空亡") != out.get("xunkong"):
        errs.append(f"空亡 与 xunkong 不等：{cs.get('空亡')} vs {out.get('xunkong')}")
    # 强弱 ↔ strength.strength
    st = out.get("strength") or {}
    if cs.get("强弱") != st.get("strength"):
        errs.append(f"强弱 与 strength.strength 不等：{cs.get('强弱')} vs {st.get('strength')}")
    # 格局 三处
    concl = out.get("conclusion") or {}
    trio = [cs.get("格局"), st.get("pattern"), concl.get("pattern")]
    if len(set(trio)) != 1:
        errs.append(f"格局 三处不齐：{trio}")
    # 命宫/身宫 ↔ 顶层 ming_shen_gong：**638 批已删该副本**，此处改判三件事
    # ① 顶层键不得再出现（回归即红）；② chart_summary 命身宫须三项俱全；③ chart 层仍产该键。
    out_chart = _chart()
    if "ming_shen_gong" in out:
        errs.append("analyze 顶层又出现 ming_shen_gong——638 批删的副本回归了")
    msg = out_chart.get("ming_shen_gong") or {}
    for cn, en in (("命宫", "ming_gong"), ("身宫", "shen_gong")):
        a, b = cs.get(cn) or {}, msg.get(en) or {}
        if not a:
            errs.append(f"chart_summary[{cn}] 空了——删副本伤了唯一交付路径")
            continue
        if not b:
            errs.append(f"chart 层 ming_shen_gong[{en}] 空了——计算本身必须留")
            continue
        if any(a.get(f) != b.get(f) for f in ("branch", "ganzhi", "nayin")):
            errs.append(f"{cn} 与 chart 层残留不一致：{a} vs {b}")


# ============================================================ ② 四组投影
def check_projections(errs: list[str]) -> None:
    out = _out()
    cs = out.get("chart_summary") or {}
    pl = out.get("pillars") or {}
    # 四柱
    want = {k: (pl.get(k) or {}).get("ganzhi") for k in PILLAR_KEYS}
    if cs.get("四柱") != want:
        errs.append(f"四柱 与 pillars.ganzhi 不一致：{cs.get('四柱')} vs {want}")
    # 日主
    if cs.get("日主") != (pl.get("day") or {}).get("stem"):
        errs.append("日主 与 pillars.day.stem 不一致")
    # 喜用：list → 「、」拼接的字符串（**有损投影**）
    ug = (out.get("conclusion") or {}).get("useful_gods")
    if not isinstance(cs.get("喜用"), str):
        errs.append(f"喜用 不再是字符串：{type(cs.get('喜用'))}——投影形态登记须重核")
    if isinstance(ug, list) and cs.get("喜用") != "、".join(ug):
        errs.append(f"喜用 与 useful_gods 拼接不一致：{cs.get('喜用')} vs {'、'.join(ug)}")
    # 胎元
    if cs.get("胎元") != (out.get("tai_yuan") or {}).get("ganzhi"):
        errs.append("胎元 与 tai_yuan.ganzhi 不一致")


# ============================================================ ③ 读者面（判"能不能删"）
def check_readers(errs: list[str]) -> None:
    texts = [(BAZI / p).read_text(encoding="utf-8")
             for p in ("scripts/narrate.py", "scripts/render.py", "scripts/xiang.py",
                       "scripts/pattern.py", "eval/evaluate.py")]
    # 790 批：render 三视图（evidence／audit）新增对这些顶层键的字面量引用，读者数按实测重核
    # 818 批补测：render 三视图扩面后读者数再按 5 文件静态扫描实测回补（只同步登记常数，
    # 判据仍是「引用数与在盘实测一致」，未改归并结论／未碰 expected 与评分）。
    # 第八百四十六批：原问题简答增加了主格、流年、藏干与同期运段的读取，不改变投影关系。
    # 第八百五十一批：简答新增胎元与四柱纳音专题，tai_yuan／pillars 各多一处只读引用。
    # 第八百五十七批：十神专题再增一处 pillars（干支十神）；tai_yuan 不动。
    # 第八百七十四批：财星、官杀与其他十神共用 _role_lines，合并两处同样的透干读取。
    # 第八百六十六批：报告读取结论、四柱和盘面摘要各增一处，强弱专题及同名主题键增加 14 处。
    # 第八百六十九批：千里流年简报从 strength.pattern_use 读取已判格局用神。
    # 870 批：简报先取一次强弱提问标志，复用它展示次档依据，三个主题判断合为一处。
    # 872 批：comparison_lines 的日主投影增 1 处；两侧重放验据及实际取条件
    # 各须区分同名规则的 strength / use 域，新增 3 个域名，非三份强弱计算。
    # 第八百七十九批：narrate 的 _used_child_rule 从 strength 排除从财误读，
    # wealth_use_lines 再读一次 strength 区分真从财，从 conclusion 取已判正格喜忌。
    # render 复用这组说明。两处只按既有标签分流，未重算强弱、从格或喜忌。
    expect = {"chart_summary": 12, "strength": 37, "xunkong": 3, "ming_shen_gong": 0,
              # 871 批：交节受限的两口径对照须从已存结论读取共同停判原因。
              # 审计视图移除一次未使用的 con 赋值，保留格局与喜用投影。
              "conclusion": 16, "tai_yuan": 4, "pillars": 22}
    for k, n in expect.items():
        pat = re.compile(r'[\[\(]?\s*["\']%s["\']' % re.escape(k))
        got = sum(len(pat.findall(t)) for t in texts)
        if got != n:
            errs.append(f"`{k}` 读者数 {got} ≠ 登记 {n}——归并判断须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    out = _out()
    out.setdefault("chart_summary", {})["空亡"] = ["子", "丑"]
    if out["chart_summary"]["空亡"] == out.get("xunkong"):
        errs.append("变异①未被识别：改 chart_summary.空亡 后仍判与 xunkong 相等")
    out2 = _out()
    (out2.get("conclusion") or {})["pattern"] = "正官格"
    trio = [out2["chart_summary"].get("格局"), (out2.get("strength") or {}).get("pattern"),
            (out2.get("conclusion") or {}).get("pattern")]
    if len(set(trio)) == 1:
        errs.append("变异②未被识别：改 conclusion.pattern 后格局三处仍齐")
    texts = [(BAZI / p).read_text(encoding="utf-8") for p in ("scripts/narrate.py",)]
    pat = re.compile(r'[\[\(]?\s*["\']%s["\']' % re.escape("ming_shen_gong"))
    if sum(len(pat.findall(t)) for t in texts + ['a.get("ming_shen_gong")']) == 0:
        errs.append("变异③未被识别：注入文本后计数仍为 0")


def main() -> int:
    errs: list[str] = []
    for fn in (check_pure_copies, check_projections, check_readers, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
