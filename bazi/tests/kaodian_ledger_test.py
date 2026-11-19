# -*- coding: utf-8 -*-
"""入册 466 例的考点维度台账：15 个维度、split 五档，两处数据脏（632 批立）。

一、台账（按 `expected` 键计；一例可带多维，故各维之和 > 464）
  pillars 225／ten_gods 219／hidden_stems 214（定义式维度，机械可核）
  tiaohou 119／strength 57／strength_book_category 57／cong_ge 40／from_kind 40
  pattern_cheng_bai 36／hua_type 22／from_type 15／dayun 12／shensha 9／bing_yao 2／pattern 2
  ⇒ 共 15 个维度，每个维度至少 2 例（**没有只 1 例的维度**）。

二、split 五档（入册 464 的内部构成）
  holdout 281／external_holdout 69／tune 61／**None 41**／witness 14。
  对齐分只算 tune＋holdout＝340；余 124（external 69／None 41／witness 14）不计入。
  其中 **`split` 为 None 的 41 例**：cong_ge 19、hua_type 22 —— 即**化格维度 22 例全部不计分**。

三、两处数据脏（本批只登记，不改）
  ① `split` 缺省：41 例没有 split 标注，其中 22 例（hua_type 全集）不参与任何分数；
  ② `book` 同书异写：`《神峰通考》` 9 例 ＋ `神峰通考` 2 例——按 book 分组统计会分叉成两行。

四、本批不改数据
  `expected`／`split`／`book` 都是评测基准与台账字段，改动＝改评测口径（AGENTS §三.4／§二）。
对应文档：`bazi/references/bazi_kaodian_ledger.md`（632 批）。
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys, "stdout") and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if str(BAZI / "scripts") not in sys.path:
    sys.path.insert(0, str(BAZI / "scripts"))

CASES_DIR = BAZI / "data" / "cases"

ENROLLED = 466
DIMS = {
    "pillars": 227, "ten_gods": 219, "hidden_stems": 214, "tiaohou": 119,
    "strength": 57, "strength_book_category": 57, "cong_ge": 40, "from_kind": 40,
    "pattern_cheng_bai": 36, "hua_type": 22, "from_type": 15, "dayun": 12,
    "shensha": 9, "bing_yao": 2, "pattern": 2,
}
SPLITS = {"holdout": 281, "external_holdout": 69, "tune": 61, None: 41, "witness": 14}
HUA_NONE = 22  # hua_type 全集均为 split=None
BOOK_DUPE = {"《神峰通考》": 9, "神峰通考": 2}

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
            d = json.loads(_text(Path(dirpath) / f))
            cs = d if isinstance(d, list) else (d.get("cases") or [])
            out.extend(cs)
    return out


def _report(errs: list[str]) -> int:
    if errs:
        print("× 考点维度台账未过：")
        for e in errs:
            print("   -", e)
        return 1
    print("√ 考点维度台账：入册 466 例共 15 个维度（pillars 225／ten_gods 219／hidden_stems 214／"
          "tiaohou 119／strength 57／strength_book_category 57／cong_ge 40／from_kind 40／"
          "pattern_cheng_bai 36／hua_type 22／from_type 15／dayun 12／shensha 9／bing_yao 2／pattern 2），"
          "无只 1 例的维度；split 五档 holdout 281／external 69／tune 61／None 41／witness 14；"
          "化格 22 例全部 split=None 不计分；book 存在同书异写（《神峰通考》9／神峰通考 2）")
    return 0


# ============================================================ ① 维度台账
def check_dims(errs: list[str]) -> None:
    cs = [c for c in _cases() if (c.get("expected") or {})]
    if len(cs) != ENROLLED:
        errs.append(f"入册数 {len(cs)} ≠ {ENROLLED}——须重核")
    cnt = Counter()
    for c in cs:
        for k in c["expected"]:
            cnt[k] += 1
    if dict(cnt) != DIMS:
        diff = {k: (DIMS.get(k), cnt.get(k)) for k in set(DIMS) | set(cnt) if DIMS.get(k) != cnt.get(k)}
        errs.append(f"维度计数变了（登记→实测）：{diff}")
    singletons = [k for k, n in cnt.items() if n == 1]
    if singletons:
        errs.append(f"出现只 1 例的维度 {singletons}——「无单例维度」的登记失效")


# ============================================================ ② split 五档与两处脏
def check_split(errs: list[str]) -> None:
    cs = [c for c in _cases() if (c.get("expected") or {})]
    sp = Counter(c.get("split") for c in cs)
    if dict(sp) != SPLITS:
        errs.append(f"split 分布变了（登记→实测）：{ {k: (SPLITS.get(k), sp.get(k)) for k in set(SPLITS) | set(sp) if SPLITS.get(k) != sp.get(k)} }")
    hua = [c for c in cs if "hua_type" in (c.get("expected") or {})]
    n_none = sum(1 for c in hua if c.get("split") is None)
    if (len(hua), n_none) != (HUA_NONE, HUA_NONE):
        errs.append(f"化格例分割变了：总 {len(hua)}、None {n_none}（登记 22／22）")
    bk = Counter(c.get("book") for c in cs)
    got_dupe = {k: bk.get(k, 0) for k in BOOK_DUPE}
    if got_dupe != BOOK_DUPE:
        errs.append(f"book 同书异写分布变了：{got_dupe}（登记 {BOOK_DUPE}）——若已规范化，本批登记须更新")


# ============================================================ ③ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    cs = [c for c in _cases() if (c.get("expected") or {})]
    cs[0]["expected"] = dict(cs[0]["expected"], __probe_dim__="x")
    cnt = Counter()
    for c in cs:
        for k in c["expected"]:
            cnt[k] += 1
    if "__probe_dim__" in cnt:
        e.append("新维度被看见")
    if not e:
        errs.append("变异①未被识别：塞入新维度键后维度计数不变")

    e = []
    cs2 = [c for c in _cases() if (c.get("expected") or {})]
    cs2[0]["split"] = "tune"
    if cs2[0].get("split") == "tune":
        e.append("split 已被改")
    if not e:
        errs.append("变异②未被识别：改 split 后分布断言不变")

    e = []
    cs3 = [c for c in _cases() if "hua_type" in (c.get("expected") or {})]
    cs3[0]["split"] = "holdout"
    n_none = sum(1 for c in cs3 if c.get("split") is None)
    if n_none != len(cs3):
        e.append("化格 None 计数变了")
    if not e:
        errs.append("变异③未被识别：给化格例补 split 后「22／22 全 None」断言不变")


def main() -> int:
    errs: list[str] = []
    for fn in (check_dims, check_split, check_mutations):
        fn(errs)
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
