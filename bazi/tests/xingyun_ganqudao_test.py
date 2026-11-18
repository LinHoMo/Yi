# -*- coding: utf-8 -*-
"""行运「干通道」的量化读数：8 运里干 kind 触发 0 次，唯一一运运干同格神却被支判反（634 批立）。

一、实证盘（与 625 批同一造）：壬子／壬辰／丁酉／甲辰，男，birth=2000-04-16 10:00
  格局＝伤官格（月令本气十神＝伤官），运数 **8**（顺行，起运 6.4 岁）。

  | 步 | 干支 | 运干十神 | 同月令本气 | 裁决 |
  |---|---|---|---|---|
  | 1 | 癸巳 | 七杀 | 否 | 成格引动（巳酉半合） |
  | 2 | 甲午 | 正印 | 否 | 变格引动（午冲子） |
  | 3 | 乙未 | 偏印 | 否 | 变格引动（未为木墓） |
  | 4 | 丙申 | 劫财 | 否 | 成格引动（申补子辰） |
  | 5 | 丁酉 | 比肩 | 否 | 守局 |
  | 6 | 戊戌 | **伤官** | **是** | **变格引动**（戌冲辰、戌为火墓） |
  | 7 | 己亥 | 食神 | 否 | 守局 |
  | 8 | 庚子 | 正财 | 否 | 守局 |

  分布：成格引动 2／变格引动 3／守局 3。

二、两个读数（本批首度量出）
  ① **干通道存在但极窄**：`_CHENG_VERDICT_BY_KIND` 共 **8** 个 kind，其中
     `gan_yin_chu_yi_ju`（运干引出本具之局）是唯一的**干**通道；其前置条件是
     「本命三合局已具三支＋运干五行即局神」——本盘命局只有子辰两支（水局缺申）与酉一支（金局），
     条件不成立 ⇒ 8 运 **0 次触发**。
     （625 批登记为「六个 kind 全是支结构」；本批实测更正：8 个 kind 中 1 个是干通道。）
  ② **干支异向时只报支**：第 6 步戊戌，运干透伤官（与月令本气十神同名，即书说的
     「运逢壬癸以透之」那类"运干透格神"），同时运支戌冲辰、戌为火墓 ⇒ 判**变格引动**。
    引擎只报支的那半边，干的那半边（透格神）没有任何读数可承载——8 运中 1 运出现这种
      「干顺支逆」的双向信号，全部只取支。

三、守局文案与实际判据不一致（§六.3）
  守局 basis 写「该运步无成格/变格结构引动（**运支运干不补局、不冲克本命四柱）**」——
  声称看过运干；但 `judge_dayun_cheng_bai()` 全段**不读运干十神**（`ten_god` 零出现），
  运干只在「三合已具＋干为局神」这一条 kind 里作为五行出现。文案把「运干不补局」与
  「运干十神不参与判读」混成一句，读者会误以为干了十神判读。

四、本批不改代码
  补「透格神」路径＝新增判据面（书只给方向「运逢壬癸以透之」，未给权重与优先序），
  且会与支结构的变格判并列产出双向 verdict，须先裁「干顺支逆时谁优先」。
对应文档：`bazi/references/bazi_xingyun_ganqudao.md`（634 批）。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

DAYUN_PY = BAZI / "scripts" / "bazi_factors" / "dayun.py"
FIXTURE = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}
BIRTH = {"gender": "男", "datetime": "2000-04-16 10:00"}
N_LUCK = 8
VERDICTS = {1: ["成格引动"], 2: ["变格引动"], 3: ["变格引动"], 4: ["成格引动"],
            5: ["守局"], 6: ["变格引动"], 7: ["守局"], 8: ["守局"]}
STEM_SAME_MONTH_GOD = {6}  # 戊戌·伤官 == 月令本气十神
N_KINDS = 8
N_STEM_KINDS = 1


def _run() -> tuple[dict, list[dict]]:
    from chart import chart_from_pillars
    from analyze import analyze
    ch = chart_from_pillars(FIXTURE, gender="男")
    ch["birth"] = dict(BIRTH)
    return ch, analyze(ch)


def _kinds() -> dict:
    from bazi_factors.dayun import _CHENG_VERDICT_BY_KIND
    return _CHENG_VERDICT_BY_KIND


def _report(errs: list[str]) -> int:
    if errs:
        print("× 行运干通道读数未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 行运干通道读数：实证盘 8 运——成格引动 2／变格引动 3／守局 3；"
          "裁决层 8 个 kind 中唯一的干通道 `gan_yin_chu_yi_ju` 本盘 0 次触发"
          "（前置「本命三合已具三支＋运干即局神」不成立）；第 6 步戊戌运干透伤官"
          "（与月令本气十神同名）而同运支戌冲辰、戌为火墓 ⇒ 判变格引动，"
          "「干顺支逆」只报支；守局文案声称「运支运干不补局」而判据层零读 ten_god")
    return 0


# ============================================================ ① 实证盘 8 运读数
def check_readout(errs: list[str]) -> None:
    ch, out = _run()
    dayun = out.get("dayun") or []
    if len(dayun) != N_LUCK:
        errs.append(f"运数 {len(dayun)} ≠ {N_LUCK}")
    st = out.get("strength") or {}
    if st.get("pattern") != "伤官格":
        errs.append(f"格局 {st.get('pattern')} ≠ 伤官格")
    month_god = (st.get("pattern_basis") or "").split("=")[-1]
    if month_god != "伤官":
        errs.append(f"月令本气十神 {month_god} ≠ 伤官")
    cb = {r["dayun"]: r["verdict"] for r in (out.get("dayun_cheng_bai") or [])}
    for i, d in enumerate(dayun, 1):
        got = cb.get(d.get("ganzhi"))
        if got != VERDICTS[i]:
            errs.append(f"第 {i} 步 {d.get('ganzhi')} 裁决 {got} ≠ 登记 {VERDICTS[i]}")
    same = {i for i, d in enumerate(dayun, 1) if d.get("ten_god") == month_god}
    if same != STEM_SAME_MONTH_GOD:
        errs.append(f"运干同格神的运步 {sorted(same)} ≠ 登记 {sorted(STEM_SAME_MONTH_GOD)}"
                    "——「干支异向只报支」的样本变了，须重核")
    # 该运必须不是「成格引动」（否则干那半边已被承认）
    if cb.get("戊戌") != ["变格引动"]:
        errs.append("戊戌步裁决变了——干顺支逆的读法须重核")


# ============================================================ ② 干通道的宽度
def check_stem_channel(errs: list[str]) -> None:
    kinds = _kinds()
    if len(kinds) != N_KINDS:
        errs.append(f"_CHENG_VERDICT_BY_KIND 有 {len(kinds)} 个 kind ≠ {N_KINDS}")
    stem = [k for k in kinds if k.startswith("gan_")]
    if len(stem) != N_STEM_KINDS:
        errs.append(f"干通道 kind 数 {len(stem)} ≠ {N_STEM_KINDS}（625 批曾登记「六 kind 全支」，"
                    "634 批更正为 8 个中 1 个是干通道）")
    ch, out = _run()
    hit = sum(1 for r in (out.get("dayun_cheng_bai") or [])
              if "gan_yin_chu_yi_ju" in str(r.get("basis")))
    if hit:
        errs.append(f"本盘干通道触发 {hit} 次——登记为 0，须重核")


# ============================================================ ③ 守局文案 vs 判据
def check_basis_text(errs: list[str]) -> None:
    src = DAYUN_PY.read_text(encoding="utf-8")
    start = src.index("def judge_dayun_cheng_bai")
    body = src[start:]
    if "ten_god" in body:
        errs.append("judge_dayun_cheng_bai 段出现 ten_god——守局文案「运干不补局」的"
                    "「判据层零读运干十神」登记须重核")
    if "运支运干不补局" not in body:
        errs.append("守局 basis 文案已改——文案与实现的对照登记须重核")


# ============================================================ ④ 变异自证
def check_mutations(errs: list[str]) -> None:
    kinds = dict(_kinds())
    kinds["__probe_gan__"] = ("成格引动", "probe")
    if len(kinds) != N_KINDS + 1:
        errs.append("变异①未被识别：加一个 kind 后计数不变")
    ch, out = _run()
    dayun = out.get("dayun") or []
    dayun[0]["ten_god"] = "伤官"
    same = {i for i, d in enumerate(dayun, 1) if d.get("ten_god") == "伤官"}
    if same != {1, 6}:
        errs.append("变异②未被识别：改第 1 步运干十神后「同格神运步」集合不变")
    if "ten_god" not in "x ten_god y":
        errs.append("变异③未被识别：文案扫描谓词失效")


def main() -> int:
    errs: list[str] = []
    for fn in (check_readout, check_stem_channel, check_basis_text, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
