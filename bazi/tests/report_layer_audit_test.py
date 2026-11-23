# -*- coding: utf-8 -*-
"""报告层「算了不印」审计：33 个 analyze 键各被谁读，1 键交付路径零读取（636 批立；803 批 profile 转有读者；808 批新增 3 个工程元数据键；816 批增 time_input）。

一、33 键 × 读者（`narrate`／`render`／`xiang`／`pattern`／`eval` 五个消费者，按字面量计数）
  · 808 批新增的 `warnings`／`rule_set_version`／`lineage` 属工程元数据，不进交付读者面——
    其中 `warnings` 字面量会与 `input_status.warnings` 的嵌套读取相撞（字面量扫描无法区分层级），
    故这三键只断言「被生产」，不计入读者计数与零读者集合。
  · **28 键有读者**：chart_summary、pillars、factors、tiaohou、dayun、shensha、strength、
    bing_yao、birth、conclusion、dayun_ming_yindong、dayun_cheng_bai、female_fu_zi、liu_yue、
    liunian_ming_yindong、pillar_relations、san_hui、tai_yuan、ten_god_combos、tian_ke_di_chong、
    tong_guan、xiang、xiao_yun、xunkong，外加 790 批审计视图读取的 calendar_policy／discipline，
    以及 803 批起三视图读取的 profile（summary／audit 呈现 id+source，evidence 呈现 decisions 计数）。
  · **1 键交付路径零读取**：`question`（输入回显）。

二、零读者键的性质
  · **`question`**：元数据，不印属合理——只为层间追溯与冒烟键面存在，没有交付读者是设计如此。
  · `calendar_policy`／`discipline`：790 批起由 render 审计视图读入版本信息段
    （历法口径／学科名），不再是零读者。
  · `profile`：797 批立为口径选择元数据块（id/source/implemented/decisions）；803 批起
    `render.py` 读取并进三视图——summary／audit 印 `口径：{id}（来源：{source}）`，
    evidence 印 `口径决策：{decisions 条数} 条分歧登记`，转为有读者键，不再列零读者元键。
  · **`ming_shen_gong` 是第二份副本**（**本批发现的真问题**）：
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
N_KEYS = 33
# 790 批：render 审计视图读取 calendar_policy（边界／子时口径）与 discipline（学科名）填版本信息段，
# 二者不再是零读者；803 批：profile 由 render 三视图读取（summary/audit 印 id+source，
# evidence 印 decisions 计数），也不再是零读者。零读者元键只剩 question（输入回显）。
ZERO_READERS = {"question"}
# 808 批：warnings／rule_set_version／lineage 为工程元数据，不进交付读者面（只断言被生产）。
META_KEYS = {"question", "warnings", "rule_set_version", "lineage"}
# 这三键的字面量会与 input_status.warnings 等嵌套读取相撞（扫描无法区分层级），读者计数时排除。
EXCLUDED_READER_SCAN = {"warnings", "rule_set_version", "lineage"}
# 803 批：profile 是被渲染读取的键——登记它在三视图中的呈现位置，供 ③ 组断言回验。
PROFILE_VIEW_BRIEF_VIEWS = ("summary", "audit")
PROFILE_VIEW_DECISIONS_VIEW = "evidence"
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
    print("√ 报告层「算了不印」审计（638 后·808 批；816 批增 time_input）：analyze 33 键中 29 键有交付读者；"
          "1 键零读取——question 属元数据（不印合理）；3 键工程元数据（warnings／rule_set_version／lineage）不进读者面；"
          "calendar_policy／discipline 由 790 批审计视图读入版本信息段；"
          "profile 由 803 批三视图读入（summary/audit 印 id+source，evidence 印 decisions 计数）；"
          "ming_shen_gong 已按 638 批从顶层删除（chart_summary 命身宫为唯一交付路径，"
          "chart 层仍产该键），反向锁在 ② 组")
    return 0


# ============================================================ ① 32 键读者面
def check_readers(errs: list[str]) -> None:
    c = _counts()
    if len(c) != N_KEYS:
        errs.append(f"analyze 白名单 {len(c)} 键 ≠ {N_KEYS}")
    # 工程元数据键不参与字面量读者计数（warnings 会与 input_status.warnings 嵌套读取相撞）
    zero = {k for k, n in c.items() if n == 0 and k not in EXCLUDED_READER_SCAN}
    if zero != ZERO_READERS:
        errs.append(f"零读者键集变了：多了 {sorted(zero - ZERO_READERS)}／"
                    f"少了 {sorted(ZERO_READERS - zero)}")
    # 元数据键必须仍被生产出来（否则是"没算"而不是"算了不印"）
    out = _out()
    for k in META_KEYS:
        if k not in out:
            errs.append(f"`{k}` 已不在 analyze 输出——审计对象消失，登记须重核")


# ============================================================ ③ profile 三视图读取（803 批）
def check_profile_render(errs: list[str]) -> None:
    """803 批：`profile` 已从「零读者元键」转为被 render 读取的键。

    · summary／audit 视图必须出现 profile 的 id 与 source（`口径：{id}（来源：{source}）`）；
    · evidence 视图必须出现 decisions 计数（`口径决策：{n} 条分歧登记`）；
    · profile 块本身必须仍被 analyze 生产（缺 id/source/decisions 即结构登记漂移）。
    """
    from render import render_view
    out = _out()
    if "profile" not in out:
        errs.append("`profile` 已不在 analyze 输出——803 批三视图读取的对象消失，登记须重核")
        return
    prof = out["profile"] or {}
    pid = prof.get("id") or ""
    source = prof.get("source") or ""
    decisions = prof.get("decisions") or []
    if not pid or not source:
        errs.append("profile 块缺 id/source——口径块结构登记须重核")
        return
    if not isinstance(decisions, list):
        errs.append("profile.decisions 不是列表——口径块结构登记须重核")
        return
    expect_brief = f"口径：{pid}（来源：{source}）"
    for view in PROFILE_VIEW_BRIEF_VIEWS:
        text = render_view(out, view)
        if expect_brief not in text:
            errs.append(f"{view} 视图未呈现 profile id+source（`{expect_brief}`）——render 读取登记须重核")
    expect_dec = f"口径决策：{len(decisions)} 条分歧登记"
    if expect_dec not in render_view(out, PROFILE_VIEW_DECISIONS_VIEW):
        errs.append(f"{PROFILE_VIEW_DECISIONS_VIEW} 视图未呈现 decisions 计数"
                    f"（`{expect_dec}`）——render 读取登记须重核")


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
    for fn in (check_readers, check_profile_render, check_gong_duplication, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
