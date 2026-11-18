# -*- coding: utf-8 -*-
"""650 批：`dayun` 双端断链的三处断点 + 「接上也是自证」的实证（只读，不改评分）。

一、断链是什么（633 批立、650 批取证）
  数据端：`data/cases/bazi_dayun_cases.json` 12 例，`expected` 顶层只有 `dayun` 与 `pillars`，
      方向和运序写在嵌套的 `expected.dayun.排法`（中文长串「顺行（自月柱丁巳）」）与 `运序` 里。
  评分端：`eval/evaluate.py` 读的是 `expected.dayun_direction` 与 `expected.dayun_start_age`（顶层），
      方向按 `got == x_dir` 硬比。
  ⇒ 三处断点：① 该语料**不在评分装载里**（只作门禁 [18] 的见证语料）；
      ② **路径与形态**不同（嵌套对象 vs 顶层标量）；③ **词汇**不同（引擎 forward／backward，书顺行／逆行）。

二、为什么接上也白搭
  `dayun_direction` 由「年干阴阳 × 性别」定义唯一确定；书里那 12 例的「顺行／逆行」正是按这条律写的
  （归一后 12/12 一致）。接进评分＝拿定义式回填期望＝自证（AGENTS §三.4），不是验证。
  起运一侧更硬：12 例里只有 1 例含「起运」字面、0 例带岁数——起运子项根本无料可评。
"""
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))
sys.path.insert(0, str(ROOT / "bazi" / "core"))
sys.path.insert(0, str(ROOT / "bazi" / "eval"))

from yishu_core.ming_tables import dayun_direction   # noqa: E402
import evaluate                                       # noqa: E402

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DY_PATH = ROOT / "bazi" / "data" / "cases" / "bazi_dayun_cases.json"
EVAL_SRC = ROOT / "bazi" / "eval" / "evaluate.py"

CN2EN = {"顺行": "forward", "逆行": "backward"}
WANT_DAYUN_KEYS = {"排法", "运序", "书判", "卒", "流年", "成格变格"}


def book_dir(case: dict) -> str:
    m = re.search(r"(顺行|逆行)", (case["expected"]["dayun"].get("排法") or ""))
    return m.group(1) if m else ""


def year_stem(case: dict) -> str:
    pil = case["expected"].get("pillars") or {}
    return (pil.get("year") or (case.get("pillars_raw") or "")[:2])[0]


def gender_of(case: dict) -> str:
    return "男" if "男" in (case.get("gender") or "") else "女"


def main() -> int:
    errs: list[str] = []
    dy = json.loads(io.open(DY_PATH, encoding="utf-8").read())
    cases = dy["cases"]
    ev = EVAL_SRC.read_text(encoding="utf-8")

    # ------------------------------------------------ ① 数据端形态
    if len(cases) != 12:
        errs.append(f"dayun 语料 {len(cases)} 例，锁数 12")
    if sorted(c["id"] for c in cases) != [f"DY{i:03d}" for i in range(1, 13)]:
        errs.append("dayun 语料 id 须为 DY001…DY012")
    for c in cases:
        if not ({"dayun", "pillars"} >= set(c["expected"])) or "dayun" not in c["expected"]:
            errs.append(f"{c['id']}：expected 顶层键为 {sorted(c['expected'])}，只许 dayun（±pillars）")
        if not set(c["expected"]["dayun"]) <= WANT_DAYUN_KEYS:
            errs.append(f"{c['id']}：expected.dayun 出现锁外键 {sorted(set(c['expected']['dayun'])-WANT_DAYUN_KEYS)}")
        if book_dir(c) not in CN2EN:
            errs.append(f"{c['id']}：排法里读不出顺行／逆行")

    # ------------------------------------------------ ② 装载断链
    if "dayun" in evaluate.CASES_PATH.name or "dayun" in evaluate.EXTERNAL_PATH.name:
        errs.append("评分装载路径里出现 dayun 语料——本维不再是 N/A，须同批声明口径变更")
    cls = evaluate.load_cases()
    ext = evaluate.load_external_store()
    ext_ids = (ext.get("splits") or {}).get("external_holdout") or []
    scored_ids = {c.get("id") for c in cls} | set(ext_ids)
    if any(str(i).startswith("DY") for i in scored_ids):
        errs.append("评分集里出现 DY 前缀例——装载断链已被悄悄接上")
    n_dir = sum(1 for c in cls if (c.get("expected") or {}).get("dayun_direction"))
    if n_dir != 0:
        errs.append(f"classical 里有 {n_dir} 例带 dayun_direction，锁 0（365 批关账口径）")

    # ------------------------------------------------ ③ 词汇断链
    vals = {dayun_direction(ys, g) for ys in "甲乙丙丁戊己庚辛壬癸" for g in ("男", "女")}
    if vals != {"forward", "backward"}:
        errs.append(f"dayun_direction 返回集合 {vals}，锁 {{forward, backward}}——词汇一变，评分器的 == 比对必失效")
    if "got == x_dir" not in ev:
        errs.append("评分器不再按 `got == x_dir` 硬比——口径变了，须同批改本条")

    # ------------------------------------------------ ④ 接上会怎样（模拟，只改内存）
    same = 0
    for c in cases:
        eng = dayun_direction(year_stem(c), gender_of(c))
        if CN2EN.get(book_dir(c)) == eng:
            same += 1
    if same != 12:
        errs.append(f"归一后方向一致 {same}／12，锁 12——顺逆由年干×性别唯一确定，理论上必全中")

    # 起运一侧：无料可评
    has_age_word = [c["id"] for c in cases if "起运" in json.dumps(c, ensure_ascii=False)]
    has_age_num = [c["id"] for c in cases if re.search(r"\d+\s*岁", json.dumps(c, ensure_ascii=False))]
    if len(has_age_word) != 1 or has_age_word != ["DY012"]:
        errs.append(f"含「起运」字面 {has_age_word}，锁 ['DY012']")
    if has_age_num:
        errs.append(f"出现「N 岁」字面 {has_age_num}——起运变得可评，本批结论须重写")

    # ------------------------------------------------ ⑤ 变异：两条都必须判红
    # ① 把一例的排法改反（写成与年干律相反的方向），模拟一致数必须下降
    bad = json.loads(json.dumps(dy))
    for c in bad["cases"]:
        if c["id"] == "DY001":
            c["expected"]["dayun"]["排法"] = "逆行（自月柱丁巳）"
    n_bad = sum(1 for c in bad["cases"]
                if CN2EN.get(book_dir(c)) == dayun_direction(year_stem(c), gender_of(c)))
    if n_bad == 12:
        errs.append("变异①未被识别：把 DY001 排法改成逆行后，一致数仍 12——比对没在核文本")
    # ② 词汇一旦本地化成中文，`==` 必失效：断言评分器里没有中文方向映射
    if re.search(r'"顺行"\s*[:=]|"逆行"\s*[:=]', ev):
        errs.append("变异②：评分器里出现中文方向映射——说明有人在没声明的情况下改了词汇口径")

    if errs:
        print("× dayun 双端断链取证：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ dayun 双端断链（三处断点取证）：语料 12 例在 bazi_dayun_cases.json，"
          "expected 顶层只有 dayun／pillars、方向写在嵌套 expected.dayun.排法（中文顺行／逆行）；"
          "评分装载只读 classical（340 例）＋external（69 例），DY 前缀 0 例、dayun_direction 0 例；"
          "引擎词汇为 forward／backward、评分器按 == 硬比；"
          "归一后方向 12／12 一致——但顺逆由年干×性别定义唯一确定，接上即自证；"
          "起运侧仅 DY012 含「起运」字面、带岁数 0 例，无料可评")
    return 0


if __name__ == "__main__":
    sys.exit(main())
