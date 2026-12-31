# -*- coding: utf-8 -*-
"""阅读流水线门：全部试点书的定界与校验必须同时全绿。

为什么需要它（2026-12-14）：`library/reading/prepare.py` 与 `verify.py` 此前只有人手工跑，
没有任何门保证「试点资产与底本仍然对得上」。改一次定界器（如扩标题模式）就可能让
试点 manifest 与新定界结果不符，而人不会每次记得重跑。

判据：
  1. **定界器可重跑**：对每本试点书重跑 prepare 到临时目录，章数/段数/正文起点
     必须与已登记的 manifest 相同（防止「改了切法但试点没更新」）；
  2. **试点校验全绿**：每份试点资产过 verify 的四门；
  3. **结构置信度诚实**：manifest 自报 low 的书不准宣称通读；
  4. **计数非零**：试点书数 ≥ 2（只验一本书不算验证了通用性）。
  5. **负例自证和分发**：定界、处置、复核、分科索引与实际底本及凭证一致。

负例自证（`--selftest`，只改内存/临时目录）：
  ① 篡改 manifest 章数 → 判红（重跑不一致）；
  ② 篡改资产引文一字 → 判红（逐字门）；
  ③ 试点书数减到 1 → 判红（通用性未验）。
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / "library" / "reading"
PILOT = READING / "pilot"
BOOKS = ROOT / "library" / "books"
MIN_PILOTS = 2
sys.path.insert(0, str(ROOT))
from library.reading import layer, merge, prepare, verify


def pilots() -> list[Path]:
    return sorted(p for p in PILOT.glob("B*") if (p / "manifest.json").is_file())


def source_of(asset: dict) -> Path:
    source = merge.provenance(asset)
    return BOOKS / source["subject"] / source["edition"]


def check(reprepare: bool = True) -> tuple[list[str], dict]:
    fails: list[str] = []
    ps = pilots()
    info = {"pilots": len(ps), "claims": 0, "chapters": 0, "accepted": 0, "published": 0}
    if len(ps) < MIN_PILOTS:
        fails.append(f"试点书只有 {len(ps)} 本，应 ≥ {MIN_PILOTS}")
    if prepare.selftest() or verify.selftest():
        fails.append("定界或阅读校验负例自证未过")
    if not reprepare:
        for p in ps:
            try:
                asset = merge.read_json(p / "asset.json")
                manifest, parents = verify.load_prepared(p)
                fails.extend(f"{p.name}：{e}" for e in verify.audit(asset, manifest, parents, p))
                info["claims"] += len(asset["claims"])
                info["chapters"] += manifest["chapter_count"]
            except (ValueError, OSError, KeyError, TypeError) as exc:
                fails.append(f"{p.name} 快速校验失败，请先从底本重建：{exc}")
        return fails, info
    try:
        books = merge.merge()
        for book in books:
            for key in ("claims", "chapters", "accepted"):
                info[key] += book["progress"][key]
        for subject in ("bazi", "liuyao"):
            expected = layer.index_for(subject, books)
            info["published"] += len(expected["entries"])
            path = ROOT / subject / "data" / "rules" / "reviewed.json"
            if not path.is_file() or merge.read_json(path) != expected:
                fails.append(f"{subject} 已审索引与独立凭证不一致，请由 layer.py 生成")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        fails.append(str(exc))
    return fails, info


def selftest() -> int:
    fails, _ = check()
    if fails:
        print("× 正例未过：" + "；".join(fails))
        return 1
    victim = pilots()[0]
    asset = merge.read_json(victim / "asset.json")
    # 测试样本在临时目录从底本重建，不依赖未纳入版本库的 parents.jsonl。
    with tempfile.TemporaryDirectory() as td:
        fake = Path(td) / victim.name
        shutil.copytree(victim, fake)
        prepare.prepare(source_of(asset), victim.name, fake)
        manifest, parents = verify.load_prepared(fake)
        ev = asset["claims"][0]["evidence"][0]
        ev["quote"] += "__不存在的引文"
        if not any("逐字" in e for e in verify.audit(asset, manifest, parents, fake)):
            fails.append("改字未判红")
        manifest["chapter_count"] += 7
        (fake / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        try:
            merge.extract_cards(fake)
        except ValueError as exc:
            if "清单" not in str(exc):
                fails.append(str(exc))
        else:
            fails.append("清单改章数未判红")
    if len(pilots()[:1]) >= MIN_PILOTS:
        fails.append("单本门槛失效")
    if layer.public_summary("字字照录，原文仍在。", "字字照录原文仍在"):
        fails.append("加标点照录未判红")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        book = tmp / "__chapter.txt"
        book.write_text("一、题名\n第一段正文。\n第二段正文。\n第三段正文。\n二、末章\n短句。\n", encoding="utf-8")
        if prepare.prepare(book, "B000", tmp)["structure_confidence"] != "low":
            fails.append("首章吞掉过半正文未判低置信")
        book.write_text("1．甲乙\n说明。\n2．乙丙\n说明。\n3．丙丁\n说明。\n", encoding="utf-8")
        if prepare.prepare(book, "B000", tmp)["chapter_count"] != 3:
            fails.append("条目式底本未分章")
    item = {"claim_id": "B000-A01", "review": {"decision": "accepted"}, "card_kind": "concept"}
    if not layer.eligible(item, {}, {}):
        fails.append("审定概念卡正例误判")
    for changes in ({"review": None}, {"review": {"decision": "disputed"}},
                    {"card_kind": "case"}, {"divergence_ids": ["open"]},
                    {"card_kind": "rule", "rule_id": "__missing"}):
        if layer.eligible(dict(item, **changes), {}, {}):
            fails.append(f"分发泄漏 {changes}")
    probe = dict(item, card_kind="rule", rule_id="example",
                 rule={"judgment": "例", "book": "书", "conditions": ["条件"], "counter_examples": ["反例"]})
    for field in ("conditions", "counter_examples"):
        for invalid in (True, " ", [" "], ["有效", None]):
            broken = probe | {"rule": probe["rule"] | {field: invalid}}
            if layer.eligible(broken, {"example": {"rule_id": "example", "claim_id": item["claim_id"]}}, {}):
                fails.append(f"无有效条件或反例仍准入 {field} {invalid!r}")
    for claim in (None, "B000-A02", "B000-A01"):
        target = {"rule_id": "example"}
        if claim:
            target["claim_id"] = claim
        if layer.eligible(probe, {"example": target}, {}) != (claim == probe["claim_id"]):
            fails.append(f"规则双向绑定失效 {claim}")
    scoped = dict(probe, rule_id="ming.tiaohou", rule=probe["rule"] | {
        "lookup": {"month_branch": "寅", "day_stem": "乙", "main": "丙", "assist": "癸"}})
    rule = {"rule_id": "ming.tiaohou", "lookup_claims": {"寅乙": scoped["claim_id"]}}
    for cell, ok in (("寅乙", True), ("卯乙", False), ("寅甲", False)):
        scoped["rule"]["lookup"].update(month_branch=cell[0], day_stem=cell[1])
        if layer.eligible(scoped, {rule["rule_id"]: rule}, {}) != ok:
            fails.append(f"调候单元格越界 {cell}")
    if fails:
        print("× 负例自证失败：" + "；".join(fails))
        return 1
    print("√ 重建、逐字、试点数量、案例、未审和照录隔离负例通过")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="阅读流水线门（试点定界与校验）")
    ap.add_argument("--selftest", action="store_true", help="负例自证")
    ap.add_argument("--fast", action="store_true", help="跳过定界器重跑（只校验资产）")
    args = ap.parse_args()

    if args.selftest:
        return selftest()

    fails, info = check(reprepare=not args.fast)
    if fails:
        print(f"× 阅读流水线门 {len(fails)} 项失败：")
        for f in fails:
            print(f"  - {f}")
        return 1
    detail = "使用本地定界缓存" if args.fast else f"独立通过 {info['accepted']}，入索引 {info['published']}"
    print(f"√ 阅读流水线门全绿：{info['pilots']} 本试点、"
          f"{info['chapters']} 章、{info['claims']} 条主张。{detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
