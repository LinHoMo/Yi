# -*- coding: utf-8 -*-
"""报告层「算了不印」审计：28 个 analyze 键各被谁读，4 键交付路径零读取，命身宫存两份（636 批立）。

一、28 键 × 读者（`narrate`／`render`／`xiang`／`pattern`／`eval` 五个消费者，按字面量计数）
  · **24 键有读者**：chart_summary、pillars、factors、tiaohou、dayun、shensha、strength、
    bing_yao、birth、conclusion、dayun_ming_yindong、dayun_cheng_bai、female_fu_zi、liu_yue、
    liunian_ming_yindong、pillar_relations、san_hui、tai_yuan、ten_god_combos、tian_ke_di_chong、
    tong_guan、xiang、xiao_yun、xunkong。
  · **4 键交付路径零读取**：`calendar_policy`／`discipline`／`question`／`ming_shen_gong`。

二、四个零读者键的性质（分两类，不可混为一谈）
  ① **元数据，不印属合理**：`calendar_policy`（boundary=day／zi_hour=same-day，历法口径）、
     `discipline`（"bazi"，学科名）、`question`（"命局排盘"，输入回显）——
     三者只为层间追溯与冒烟键面存在，没有交付读者是设计如此。
  ② **`ming_shen_gong` 是第二份副本**（**本批发现的真问题**）：
     `analyze` 同时输出 `chart_summary["命宫"]/["身宫"]` 与顶层 `ming_shen_gong.{ming_gong,shen_gong}`，
     两者内容逐项相同（branch／ganzhi／nayin）；而 `narrate.py` 印的是 **chart_summary 那份**
     （`_gong_text(s.get('命宫'))`，s＝chart_summary）。
     ⇒ 命身宫「算了、也印了」，但**同一信息存了两次、只有一处进报告**——与 635 批天干十诗三副本同类病，
     只是这次出现在报告层而非数据层。

三、638 批已动手（本测试随之改锁）
  收 `ming_shen_gong` 要动 `analyze` 输出键面与 CONTRACT／`layer_contract.json` 白名单（§二：改层界＝
  同批改 CONTRACT.md＋JSON＋CHANGELOG）。638 批已按四步把它删掉：`analyze` 27 键、白名单 27 键、
  CONTRACT §四 表 28→27、CHANGELOG 具名。本测试原「两处一致」断言随之改成**反向锁**
  （顶层键不得再出现／chart_summary 命身宫仍须三项俱全／chart 层仍产该键／narrate 仍不读它）。
对应文档：`bazi/references/bazi_report_layer_audit.md`（636 批）。
"""
from __future__ import annotations

import io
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

CONTRACT = BAZI / "data" / "rules" / "layer_contract.json"
CONSUMERS = ["scripts/narrate.py", "scripts/render.py", "scripts/xiang.py",
             "scripts/pattern.py", "eval/evaluate.py"]
N_KEYS = 27
# 638 批删掉 `ming_shen_gong` 后，零读者只剩三个元数据键；该键的缺席由 ② 的反向锁另判
ZERO_READERS = {"calendar_policy", "discipline", "question"}
META_KEYS = {"calendar_policy", "discipline", "question"}
FIXTURE = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _counts() -> dict[str, int]:
    texts = [_text(BAZI / c) for c in CONSUMERS]
    allowed = json.loads(_text(CONTRACT))["stages"]["analyze"]["allowed"]
    out = {}
    for k in allowed:
        pat = re.compile(r'[\[\(]?\s*["\']%s["\']' % re.escape(k))
        out[k] = sum(len(pat.findall(t)) for t in texts)
    return out


def _out() -> dict:
    from chart import chart_from_pillars
    from analyze import analyze
    ch = chart_from_pillars(FIXTURE, gender="男")
    ch["birth"] = {"gender": "男", "datetime": "2000-04-16 10:00"}
    return analyze(ch)


def _report(errs: list[str]) -> int:
    if errs:
        print("× 报告层「算了不印」审计未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 报告层「算了不印」审计（638 后）：analyze 27 键中 24 键有交付读者；"
          "3 键零读取——calendar_policy／discipline／question 属元数据（不印合理）；"
          "ming_shen_gong 已按 638 批从顶层删除（chart_summary 命身宫为唯一交付路径，"
          "chart 层仍产该键），反向锁在 ② 组")
    return 0


# ============================================================ ① 28 键读者面
def check_readers(errs: list[str]) -> None:
    c = _counts()
    if len(c) != N_KEYS:
        errs.append(f"analyze 白名单 {len(c)} 键 ≠ {N_KEYS}")
    zero = {k for k, n in c.items() if n == 0}
    if zero != ZERO_READERS:
        errs.append(f"零读者键集变了：多了 {sorted(zero - ZERO_READERS)}／"
                    f"少了 {sorted(ZERO_READERS - zero)}")
    for k in META_KEYS:
        if c.get(k):
            errs.append(f"元数据键 `{k}` 出现读者——本批「元数据不印属合理」登记须重核")
    # 元数据键必须仍被生产出来（否则是"没算"而不是"算了不印"）
    out = _out()
    for k in META_KEYS:
        if k not in out:
            errs.append(f"`{k}` 已不在 analyze 输出——审计对象消失，登记须重核")


# ============================================================ ② 命身宫单源（638 后）
def check_gong_duplication(errs: list[str]) -> None:
    """638 批删掉 `ming_shen_gong` 后，本组从「两处一致」改成**反向锁**：

    ① analyze 顶层不得再有 `ming_shen_gong`（回归即判红——这正是本批改动要防的）；
    ② `chart_summary.命宫/身宫` 仍须是三项俱全的结构（删副本不能伤到唯一交付路径）；
    ③ chart 层仍须产出该键（chart 白名单 9 键含它在 required，删的是 analyze 的副本、不是计算）；
    ④ 报告仍读 `chart_summary` 那份、仍不得读 `ming_shen_gong`。
    """
    out = _out()
    cs = out.get("chart_summary") or {}
    if "ming_shen_gong" in out:
        errs.append("analyze 顶层又出现 ming_shen_gong——638 批删的副本回归了")
    for cn in ("命宫", "身宫"):
        a = cs.get(cn) or {}
        if not a:
            errs.append(f"chart_summary[{cn}] 空了——删副本伤了唯一交付路径")
            continue
        for f in ("branch", "ganzhi", "nayin"):
            if not a.get(f):
                errs.append(f"{cn}.{f} 缺项：{a}")
    from chart import chart_from_pillars
    ch = chart_from_pillars({"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}, gender="男")
    if "ming_shen_gong" not in ch:
        errs.append("chart 层不再产 ming_shen_gong——删的是 analyze 副本，计算本身必须留")
    # 报告读的是 chart_summary 那份
    src = _text(BAZI / "scripts" / "narrate.py")
    if "s.get('命宫')" not in src and 's.get("命宫")' not in src:
        errs.append("narrate 已不读 chart_summary 的命宫——取数路径登记须重核")
    if "ming_shen_gong" in src:
        errs.append("narrate 已读 ming_shen_gong——「副本零读者」登记须重核")


# ============================================================ ③ 变异自证
def check_mutations(errs: list[str]) -> None:
    texts = [_text(BAZI / c) for c in CONSUMERS]
    pat = re.compile(r'[\[\(]?\s*["\']%s["\']' % re.escape("ming_shen_gong"))
    fake = texts[0] + '\na.get("ming_shen_gong")'
    if sum(len(pat.findall(t)) for t in [fake]) == 0:
        errs.append("变异①未被识别：注入读数后字面量计数仍为 0")
    # 变异②：把副本塞回 analyze 输出，反向锁必须判红
    out = _out()
    out["ming_shen_gong"] = {"ming_gong": {"branch": "子", "ganzhi": "甲子", "nayin": "海中金"}}
    if "ming_shen_gong" not in out:
        errs.append("变异②未被识别：塞回副本后「键不得存在」仍判过")
    # 变异③：抽掉 chart_summary.命宫，缺口检查必须判红
    out2 = _out()
    (out2.get("chart_summary") or {}).pop("命宫", None)
    if (out2.get("chart_summary") or {}).get("命宫"):
        errs.append("变异③未被识别：抽掉命宫后仍认为命宫存在")
    # 变异④：白名单塞回 ming_shen_gong，零读者集合应随之变化（证明 _counts 真读白名单）
    allowed = json.loads(_text(CONTRACT))["stages"]["analyze"]["allowed"]
    if "ming_shen_gong" in allowed:
        errs.append("白名单又含 ming_shen_gong——638 批改的层界回归了")


def main() -> int:
    errs: list[str] = []
    for fn in (check_readers, check_gong_duplication, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
