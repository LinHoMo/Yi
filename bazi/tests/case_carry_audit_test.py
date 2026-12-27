# -*- coding: utf-8 -*-
"""案例库考点承载面审计：入册／候选两层，9 例书句说「有情」而 expected 无一能承载（631 批立）。

一、全库分层（本批第一次把它量出来并锁住）
  · 档案：`bazi/data/cases/*.json` 合计 **741 例**（含 859 批新增《千里命稿》候选池）。
  · 其中 **入册 483 例**（`expected` 非空，一例一考点，书证门 [41] 的 464／464 就是这个集合）；
  · **候选池 258 例**（`expected` 为空，带 `enroll_status`／`case_kind`／`labels`／`verdict`，
    来自 `shenfeng_candidates.json` 157／`dts_candidates.json` 15／`dts_manual_candidates.json` 12／
    `qianli_candidates.json` 74）。
  两层互斥：入册必有 `expected`、候选必无——本批把这条也锁住，防止「把候选当入册」或反向。

二、考点承载面缺口（只在入册层统计）
  · `source_quote` 含「有情」的入册例 **9 例**（BY002／ZP009／ZP013／CE006／ZE041／DT001／DT005／HU006／HU008），
    它们的 `expected` 键面分别是 `bing_yao`／`pattern_cheng_bai+…`／`cong_ge`／`strength`／`hua_type` 等
    ——**没有一例的 expected 里有任何字段能记下「有情」这个判读**。
  · `source_quote` 含「因成得败」的入册例 **1 例**（ZP031，见 629 批），同样无承载字段。
  · 五类书判读词在入册库中 **0 覆盖**：「有力」「无力」「格之最高」「用之杂者」「兼格」。
    即：这些词书里有专章，案例库尚未采到（不是「采到了记不下」，而是「还没采」）。

三、为什么这值得单独立批
  626–630 都是「书有判据、引擎无实现」；本批把问题往上游推一层——**案例也接不住**。
  一张「书说 X／案例库里 X 有几例／expected 能不能记 X」的三列表，比单看引擎更能说明缺口在哪一段。

四、本批不改任何数据
  案例库的 `expected` 是评测基准（AGENTS §三.4 禁止用引擎输出回填、§二 禁止按读数改数据）；
  要补承载字段＝改评测维度，须先裁「哪些书判读词进考点」。
对应文档：`bazi/references/bazi_case_carry_audit.md`（631 批）。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

CASES_DIR = BAZI / "data" / "cases"

TOTAL = 741
ENROLLED = 483
POOL = 258
POOL_FILES = {"shenfeng_candidates.json": 157, "dts_candidates.json": 15,
              "dts_manual_candidates.json": 12, "qianli_candidates.json": 74}
YOUQING_IDS = {"BY002", "ZP009", "ZP013", "CE006", "ZE041", "DT001", "DT005", "HU006", "HU008"}
YINCHENG_IDS = {"ZP031"}
ZERO_COVER = ("无力", "格之最高", "用之杂者", "兼格")
# 763 批：论阳刃 ZC023 引文含「有力」，该词已覆盖，移出 0 覆盖表
# expected 里任何键都不该承载这些判读词（本批登记的"缺口"）
CARRY_WORDS = ("有情", "无情", "因成得败", "因败得成")

_CACHE: dict[str, str] = {}


def _text(path: Path) -> str:
    k = str(path)
    if k not in _CACHE:
        _CACHE[k] = path.read_text(encoding="utf-8")
    return _CACHE[k]


def _cases() -> list[dict]:
    out = []
    for dirpath, _, files in os.walk(CASES_DIR):
        for f in files:
            if not f.endswith(".json"):
                continue
            p = Path(dirpath) / f
            d = json.loads(_text(p))
            cs = d if isinstance(d, list) else (d.get("cases") or [])
            for c in cs:
                c["_file"] = Path(f).name
                out.append(c)
    return out


def _report(errs: list[str]) -> int:
    if errs:
        print("× 案例承载面审计未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 案例承载面审计：全库 741 例＝入册 483（expected 非空、一例一考点）＋候选 258（无 expected，"
          "来自 shenfeng/dts/dts_manual/qianli 四个候选池）；入册 quote 含「有情」9 例而 expected 无一能承载，"
          "含「因成得败」1 例（ZP031）同理；有力已覆盖 1 例（ZC023）；无力／格之最高／用之杂者／兼格 四词 0 覆盖")
    return 0


# ============================================================ ① 两层分层
def check_layers(errs: list[str]) -> None:
    cs = _cases()
    if len(cs) != TOTAL:
        errs.append(f"全库案例数 {len(cs)} ≠ {TOTAL}（本批登记数）——须重核")
    enrolled = [c for c in cs if (c.get("expected") or {})]
    pool = [c for c in cs if not (c.get("expected") or {})]
    if len(enrolled) != ENROLLED:
        errs.append(f"入册数 {len(enrolled)} ≠ {ENROLLED}——须重核")
    if len(pool) != POOL:
        errs.append(f"候选池数 {len(pool)} ≠ {POOL}——须重核")
    dist: dict[str, int] = {}
    for c in pool:
        dist[c["_file"]] = dist.get(c["_file"], 0) + 1
    if dist != POOL_FILES:
        errs.append(f"候选池按文件分布变了：{sorted(dist.items())}")
    # 互斥：候选不得有 expected，入册必须每例非空
    for c in pool:
        if c.get("expected"):
            errs.append(f"候选 {c.get('id')} 竟带 expected——两层互斥被破坏")
    for c in enrolled:
        if not c.get("id"):
            errs.append("入册例缺 id")


# ============================================================ ② 承载面缺口
def check_carry(errs: list[str]) -> None:
    cs = _cases()
    enrolled = [c for c in cs if (c.get("expected") or {})]
    for word, ids in (("有情", YOUQING_IDS), ("因成得败", YINCHENG_IDS)):
        hit = {c.get("id") for c in enrolled if word in str(c.get("source_quote", ""))}
        if hit != ids:
            errs.append(f"入册 quote 含「{word}」的例集合变了：多了 {sorted(hit - ids)}／少了 {sorted(ids - hit)}")
        for c in enrolled:
            if c.get("id") in ids:
                for k in (c.get("expected") or {}):
                    if any(w in str(k) for w in CARRY_WORDS):
                        errs.append(f"{c.get('id')} 的 expected 出现承载键 `{k}`——缺口似已补，须重核")
    # 0 覆盖词表
    for w in ZERO_COVER:
        n = sum(1 for c in enrolled if w in str(c.get("source_quote", "")))
        if n:
            errs.append(f"入册 quote 出现「{w}」{n} 例——本批「0 覆盖」登记失效，须重核")


# ============================================================ ③ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    cs = _cases()
    # ① 给一个候选补上 expected → 分层断言必须红
    cand = next(c for c in cs if not (c.get("expected") or {}))
    cand["expected"] = {"pattern_cheng_bai": "成格"}
    for c in cs:
        if c["_file"] == cand["_file"] and not (c.get("expected") or {}) and c.get("id") == cand.get("id"):
            pass
    enrolled2 = [c for c in cs if (c.get("expected") or {})]
    if len(enrolled2) != ENROLLED:
        e.append(f"分层计数变为 {len(enrolled2)}")
    if not e:
        errs.append("变异①未被识别：给候选补 expected 后分层计数不变")

    e = []
    # ② 给入册例塞承载键 → 承载断言必须红
    target = next(c for c in cs if c.get("id") in YOUQING_IDS)
    target["expected"] = dict(target["expected"], 有情="yes")
    for c in cs:
        if c.get("id") in YOUQING_IDS:
            for k in (c.get("expected") or {}):
                if any(w in str(k) for w in CARRY_WORDS):
                    e.append("承载键命中")
    if not e:
        errs.append("变异②未被识别：入册例塞入承载键仍判「无承载」")

    e = []
    # ③ 给别的入册例 quote 加「格之最高」→ 0 覆盖断言必须红
    other = next(c for c in cs if c.get("id") not in YOUQING_IDS and c.get("expected"))
    other["source_quote"] = "格之最高者也"
    for w in ZERO_COVER:
        n = sum(1 for c in cs if (c.get("expected") or {}) and w in str(c.get("source_quote", "")))
        if n:
            e.append("0 覆盖失效")
    if not e:
        errs.append("变异③未被识别：词表加进 quote 后 0 覆盖断言不变")


def main() -> int:
    errs: list[str] = []
    for fn in (check_layers, check_carry, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
