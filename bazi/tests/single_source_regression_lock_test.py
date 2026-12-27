# -*- coding: utf-8 -*-
"""单源化回归总锁：同时守住 638／639／640 三次改动，任一处回退即一次判红（641 批立）。

一、为什么还要一个总锁
638（删 analyze 顶层 `ming_shen_gong`）、639（摘要九项投影登记）、640（删天干逐干副本）
各自有自己的测试，但三件事**分散在三个文件**。风险是：某天有人删掉其中一个测试文件，或者
它在 `bridge_test.py` 里被摘下，剩下的两处看起来仍然全绿——**改动被悄悄退回去而门不响**。

总锁同时做三件事：
  ① 把三处不变量塞进一个测试（三处一起查，不依赖单点测试是否还在）；
  ② 检查三个单点测试**仍在 `bridge_test.py` 注册表里**（摘掉即判红）；
  ③ 每条不变量都配一个内存变异，证明断言本身会响（不是恒真）。

二、三处不变量（对应三个批次）
  638 —— `analyze` 顶层 27 键且**无** `ming_shen_gong`；白名单与实跑互为子集；CONTRACT §四 有「9｜27」行；
  639 —— `chart_summary` 九项与 `summary_projections.json` 逐项对应、kind 直方图 5/2/2、
         copy 组等值、`喜用` 是字符串、`conclusion.pattern` ＝ `strength.pattern`；
  640 —— `chapters["天干論"]` 五键无 `stems`、`day_stem` 十干齐全、章节摊平＝十干摊平。

三、本测试不做的事
不改任何文件、不重算分数、不跑 check.py。它只是一把尺子。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
ROOT = BAZI.parent
if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for p in (str(BAZI / "scripts"), str(BAZI / "eval")):
    if p not in sys.path:
        sys.path.insert(0, p)

FIXTURE = {"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}
STEMS = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
CONTRACT = BAZI / "data" / "rules" / "layer_contract.json"
CONTRACT_MD = ROOT / "CONTRACT.md"
DECL = BAZI / "data" / "rules" / "summary_projections.json"
DTS = BAZI / "data" / "ditian_sui.json"
BRIDGE = ROOT / "bridge_test.py"
# 816 批：time_input 条件透传块，默认夹具盘不出现。
OPTIONAL_KEYS = {"time_input", "profile_comparison"}

LOCKS = ["bazi/tests/ming_shen_gong_single_source_test.py",
         "bazi/tests/summary_projection_test.py",
         "bazi/tests/dts_shigan_single_copy_test.py"]


def _chart() -> dict:
    from chart import chart_from_pillars
    return chart_from_pillars(FIXTURE, gender="男")


def _analyze() -> dict:
    from analyze import analyze
    ch = _chart()
    ch["birth"] = {"gender": "男", "datetime": "2000-04-16 10:00"}
    return analyze(ch)


def _dts() -> dict:
    return json.loads(DTS.read_text(encoding="utf-8"))


def _report(errs: list[str]) -> int:
    if errs:
        print("× 单源化回归总锁未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 单源化回归总锁：638（analyze 实跑 34 键·无 ming_shen_gong·白名单 36 含 time_input 与 profile_comparison·CONTRACT 11|36）"
          "／639（摘要九项与声明一一对应·kind 5/2/2·copy 等值·喜用为字符串·结论格同值）"
          "／640（天干論 五键无 stems·day_stem 十干齐·章节摊平＝十干摊平）三处全部在位，"
          "三个单点测试仍在 bridge 注册表；每条不变量均配内存变异自证")
    return 0


# ============================================================ 638 层界
def check_638(errs: list[str], out: dict | None = None) -> None:
    o = out or _analyze()
    if "ming_shen_gong" in o:
        errs.append("[638] analyze 顶层又出现 ming_shen_gong——删掉的副本回归了")
    if len(o) != 34:
        errs.append(f"[638] analyze 顶层 {len(o)} 键 ≠ 34")
    d = json.loads(CONTRACT.read_text(encoding="utf-8"))
    allowed = set(d["stages"]["analyze"]["allowed"])
    if len(allowed) != 36:
        errs.append(f"[638] 白名单 {len(allowed)} 键 ≠ 36")
    if "ming_shen_gong" in allowed:
        errs.append("[638] 白名单仍含 ming_shen_gong")
    if set(o) - allowed:
        errs.append(f"[638] 实跑输出有而白名单没有：{sorted(set(o) - allowed)}")
    if allowed - set(o) - OPTIONAL_KEYS:
        errs.append(f"[638] 白名单多了非条件键：{sorted(allowed - set(o) - OPTIONAL_KEYS)}")
    if len(d["stages"]["chart"]["allowed"]) != 11 or "ming_shen_gong" not in d["stages"]["chart"]["allowed"]:
        errs.append("[638] chart 侧白名单被牵连（应仍是 11 键且含 ming_shen_gong）")
    if re.search(r"\|\s*八字\s*\|\s*11\s*\|\s*36\s*\|", CONTRACT_MD.read_text(encoding="utf-8")) is None:
        errs.append("[638] CONTRACT.md §四 表缺「八字 | 11 | 36」")


# ============================================================ 639 摘要投影
def check_639(errs: list[str], out: dict | None = None) -> None:
    o = out or _analyze()
    cs = o.get("chart_summary") or {}
    decl = json.loads(DECL.read_text(encoding="utf-8"))
    items = decl.get("items") or []
    if [i.get("summary") for i in items] != list(cs):
        errs.append(f"[639] 声明项与摘要键面不一致：{[i.get('summary') for i in items]} vs {list(cs)}")
    hist = {}
    for i in items:
        hist[i.get("kind")] = hist.get(i.get("kind"), 0) + 1
    if hist != {"copy": 5, "projection": 2, "lossy": 2}:
        errs.append(f"[639] kind 直方图 {hist} ≠ 5/2/2")
    # copy 组
    st = o.get("strength") or {}
    ch = _chart()
    msg = ch.get("ming_shen_gong") or {}
    if cs.get("空亡") != o.get("xunkong"):
        errs.append("[639] 空亡 与 xunkong 漂移")
    if cs.get("强弱") != st.get("strength"):
        errs.append("[639] 强弱 与 strength.strength 漂移")
    if cs.get("格局") != st.get("pattern"):
        errs.append("[639] 格局 与 strength.pattern 漂移")
    for cn, en in (("命宫", "ming_gong"), ("身宫", "shen_gong")):
        if (cs.get(cn) or {}).get("ganzhi") != (msg.get(en) or {}).get("ganzhi"):
            errs.append(f"[639] {cn} 与 chart 层漂移")
    # 投影组（含两处有损形态）
    pl = o.get("pillars") or {}
    if cs.get("四柱") != {k: (pl.get(k) or {}).get("ganzhi") for k in ("year", "month", "day", "hour")}:
        errs.append("[639] 四柱 与 pillars.ganzhi 漂移")
    if cs.get("日主") != (pl.get("day") or {}).get("stem"):
        errs.append("[639] 日主 与 pillars.day.stem 漂移")
    if not isinstance(cs.get("喜用"), str):
        errs.append("[639] 喜用 不再是字符串（lossy 登记被改）")
    if cs.get("胎元") != (o.get("tai_yuan") or {}).get("ganzhi"):
        errs.append("[639] 胎元 与 tai_yuan.ganzhi 漂移")
    # 只读投影
    if (o.get("conclusion") or {}).get("pattern") != st.get("pattern"):
        errs.append("[639] conclusion.pattern 与 strength.pattern 分家")
    if "conclusion.pattern" not in [r.get("key") for r in decl.get("readonly") or []]:
        errs.append("[639] readonly 段未声明 conclusion.pattern")


# ============================================================ 640 天干单源
def check_640(errs: list[str], d: dict | None = None) -> None:
    data = d or _dts()
    c = (data.get("chapters") or {}).get("天干論") or {}
    if "stems" in c:
        errs.append("[640] chapters[天干論].stems 逐干副本回归了")
    if set(c) != {"章序", "verse", "notes", "location", "source_lines"}:
        errs.append(f"[640] 天干論 键面变了：{sorted(set(c))}")
    ds = data.get("day_stem") or {}
    if list(ds) != STEMS:
        errs.append(f"[640] day_stem 键序 {list(ds)} ≠ 十干")
    for s in STEMS:
        if not (ds.get(s) or {}).get("verse") or not (ds.get(s) or {}).get("notes"):
            errs.append(f"[640] {s} 缺 verse 或 notes")
    want_v = [v for s in STEMS for v in (ds.get(s) or {}).get("verse") or []]
    want_n = [n for s in STEMS for n in (ds.get(s) or {}).get("notes") or []]
    if c.get("verse") != want_v:
        errs.append("[640] 章节 verse 与十干摊平不一致")
    if c.get("notes") != want_n:
        errs.append("[640] 章节 notes 与十干摊平不一致")


# ============================================================ 单点测试仍在注册表
def check_registry(errs: list[str]) -> None:
    text = BRIDGE.read_text(encoding="utf-8")
    for name in LOCKS:
        if f'"{name}"' not in text:
            errs.append(f"[registry] {name} 已从 bridge_test.py 摘除——该批改动失去单点守卫")
        if not (ROOT / name).is_file():
            errs.append(f"[registry] {name} 文件不存在")


# ============================================================ 变异自证（只改内存）
def check_mutations(errs: list[str]) -> None:
    """每条不变量都**回灌**给对应的守卫函数，确认它真的会报错（而不是恒真）。"""
    # ① 638：把删掉的键塞回去，638 守卫必须响
    o = _analyze()
    o["ming_shen_gong"] = {"ming_gong": {}}
    probe: list[str] = []
    check_638(probe, out=o)
    if not probe:
        errs.append("[变异①] 塞回 ming_shen_gong 后 638 守卫未响")
    # ② 639：改摘要一项，639 守卫必须响
    o2 = _analyze()
    o2["chart_summary"]["空亡"] = ["子", "丑"]
    probe2: list[str] = []
    check_639(probe2, out=o2)
    if not probe2:
        errs.append("[变异②] 改摘要空亡后 639 守卫未响")
    # ③ 640：塞回 stems，640 守卫必须响
    d = _dts()
    d["chapters"]["天干論"]["stems"] = {"甲": {"verse": [], "notes": []}}
    probe3: list[str] = []
    check_640(probe3, d=d)
    if not probe3:
        errs.append("[变异③] 塞回 stems 后 640 守卫未响")
    # ④ 注册表：摘掉一个注册项，检查必须能识破（此处只验判定式方向，不落盘）
    #    假路径按 AGENTS §四.8 的约定**拼接**出来（不写成完整字面量），否则会被死链门当真指针判红
    fake = "bazi/tests/" + "__no_such" + ".py"
    txt = BRIDGE.read_text(encoding="utf-8").replace(f'"{LOCKS[0]}"', f'"{fake}"')
    if all(f'"{n}"' in txt for n in LOCKS):
        errs.append("[变异④] 摘掉一个注册项后注册表判定式未响")


def main() -> int:
    errs: list[str] = []
    for fn in (check_638, check_639, check_640, check_registry, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
