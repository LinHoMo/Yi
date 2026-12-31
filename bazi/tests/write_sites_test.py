# -*- coding: utf-8 -*-
"""写点登记门（第八百零二批；第八百零八批按批次 816 加强为逐行比对）。

判据（`bazi/` 内除 `scratch/`、`tests/` 外所有 `.py`）：

  ① 盘上出现写操作的文件必须在 `WRITERS` 登记（未登记写方 → 红）；
  ② 注册表内每个写方必须在盘上存在（幽灵行 → 红）；
  ③ 每个写方登记的写留存桶（`data/`、`docs/`、`references/`、`cache/`）
     必须与盘上实际写操作行的桶集合相符（漏登／多登桶 → 红）；
  ④ 豁免只认 `docs/`、`references/`、`data/`、`cache/` 四类留存区字面量；
     豁免清单里的幽灵写方 → 红；
  ⑤ **逐行比对（批次 816 加强）**：已登记写方文件内的写操作行集合，与
     `WRITE_LINES` 注册表按「行指纹多重集」逐项比对——盘上多出一行未登记写操作
     → 红（防「在已登记文件里偷偷加一行无桶字面量的写操作」）；注册表有、盘上
     消失一行 → 红（防漏登／删行未回写注册表）。行指纹 = `sha1(去首尾空白后的
     行文本)[:12]`，重复行按多重集保留次数。

写操作识别口径：落盘调用（`write_text`／`write_bytes`／`json.dump`／`.dump`／
`.mkdir`／`makedirs`／`open(..., w|a|b)`／`shutil.copy`／`csv.writer`／
`.writer`／`jsonlines`）。**不计入**：`str.replace`／`datetime.replace` 等字符串
方法、`errors="replace"` 编码参数、临时夹具与陈旧结果的 `unlink`／`rmtree`
清理（删除动作由隔离门另守，不在本写点表内）。

`WRITERS`／`WRITE_LINES` 是机械扫描后钉死的真源：新增／改动／删除写操作行，
必须同批重生成注册表并回写本文件；**不许为让门变绿而放宽桶集合或行指纹比对**。
注册表与盘上不符时，先归因是真漏登记还是门误判（AGENTS §四.3）。

负例自证（`--selftest`，只改内存，不留夹具）：未登记新写方、幽灵登记行、
已登记文件偷写 docs、幽灵豁免、已登记文件注入新写行、已登记文件删掉一行写操作。
"""
from __future__ import annotations

import hashlib
import re
import sys
from collections import Counter
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "bazi"

# 写操作行：落盘调用（口径见模块 docstring；字符串方法/删除清理不计入）。
WRITE_OP = re.compile(
    r"write_text\(|write_bytes\(|json\.dump\(|\.dump\(|\.mkdir\(|makedirs\("
    r"|open\([^)]*['\"][waab]|shutil\.copy|csv\.writer|\.writer\(|jsonlines"
)
# 豁免：写留存区字面量（docs/ references/ data/ cache/）。
KEEP = ("docs/", "references/", "data/", "cache/")


def _fp(line: str) -> str:
    return hashlib.sha1(line.strip().encode("utf-8")).hexdigest()[:12]


# 写方 → 写留存桶集合（`data/` `docs/` `references/` `cache/`）。
# 空元组 = 只写 `data/cache/` 生成物（如 analyze/chart/render/html/golden_kit）。
WRITERS: dict[str, tuple[str, ...]] = {
    "bazi/core/yishu_core/golden_kit.py": (),
    "bazi/core/yishu_core/report/html.py": (),
    "bazi/dev_tools/book_coverage.py": ("docs/",),
    "bazi/dev_tools/build_bazili_cases.py": ("data/",),
    "bazi/dev_tools/build_dts_cases.py": ("data/",),
    "bazi/dev_tools/build_dts_corpus.py": ("data/",),
    "bazi/dev_tools/build_dts_manual_candidates.py": ("data/",),
    "bazi/dev_tools/build_siku_dz.py": ("data/",),
    "bazi/dev_tools/build_t2s_table.py": ("data/",),
    "bazi/dev_tools/build_tiaohou.py": ("data/",),
    "bazi/dev_tools/build_tiaohou_cases.py": ("data/",),
    "bazi/dev_tools/check.py": ("docs/", "data/"),
    "bazi/dev_tools/check_case_dupes.py": ("data/",),
    "bazi/dev_tools/check_case_isolation.py": ("data/",),
    "bazi/dev_tools/check_cli_encoding.py": (),
    "bazi/dev_tools/check_dayun_cases.py": ("data/",),
    "bazi/dev_tools/check_determinism.py": (),
    "bazi/dev_tools/check_dim_lock.py": ("data/",),
    "bazi/dev_tools/check_doc_refs.py": ("docs/",),
    "bazi/dev_tools/check_edition_register.py": ("data/",),
    "bazi/dev_tools/check_house_conventions.py": (),
    "bazi/dev_tools/check_layer_contract.py": ("data/",),
    "bazi/dev_tools/check_regex_lists.py": (),
    "bazi/dev_tools/check_rule_evidence.py": (),  # 仅自检在 TemporaryDirectory 中写 negative.json。
    "bazi/dev_tools/check_source_provenance.py": ("data/",),
    "bazi/dev_tools/check_source_readings.py": ("data/",),
    "bazi/dev_tools/corpus_reports.py": ("docs/", "data/"),
    "bazi/dev_tools/cross_version_collate.py": ("data/",),
    "bazi/dev_tools/diff_siku_sanming.py": ("data/",),
    "bazi/dev_tools/eval_selftest.py": ("data/",),
    "bazi/dev_tools/feedback_store.py": ("data/",),
    "bazi/dev_tools/gen_solar_terms.py": ("data/",),
    "bazi/dev_tools/fetch_siku_sanming.py": ("data/",),
    "bazi/dev_tools/mine_dts_candidates.py": ("data/",),
    "bazi/dev_tools/mine_qianli_candidates.py": ("data/",),
    "bazi/dev_tools/mine_shenfeng_candidates.py": ("data/",),
    "bazi/dev_tools/open_candidate_pools.py": ("data/",),
    "bazi/dev_tools/regression.py": ("data/",),
    "bazi/dev_tools/run_all_tests.py": (),
    "bazi/dev_tools/scan_siku_gaps.py": ("data/",),
    "bazi/dev_tools/sync_tiaohou_engine.py": ("kernel/",),
    "bazi/dev_tools/verdict_audit.py": ("data/",),
    "bazi/eval/evaluate.py": ("data/",),
    "bazi/scripts/analyze.py": (),
    "bazi/scripts/chart.py": (),
    "bazi/scripts/narrate.py": (),
    "bazi/scripts/render.py": (),
}

# 写方 → 写操作行指纹多重集（批次 816 起逐行比对；机械扫描后钉死）。
# 顺序无关、重复行保留次数；指纹为 sha1(去空白行文本)[:12]。
WRITE_LINES: dict[str, tuple[str, ...]] = {
    "bazi/core/yishu_core/golden_kit.py": ('306519a90f80', 'cde79be93220', 'd427594291a9', 'f660fc985b7f'),
    "bazi/core/yishu_core/report/html.py": ('b82ed9219257', 'd347bf7085e7'),
    "bazi/dev_tools/book_coverage.py": ('0abd9d21d15b', '4bd3722ee605'),
    "bazi/dev_tools/build_bazili_cases.py": ('534954df465d', '534954df465d'),
    "bazi/dev_tools/build_dts_cases.py": ('0670b2bfe0e5',),
    "bazi/dev_tools/build_dts_corpus.py": ('795561d0a31e',),
    "bazi/dev_tools/build_dts_manual_candidates.py": ('124e56ecfca5',),
    "bazi/dev_tools/build_siku_dz.py": ('232155d40519', '69a538cafc45'),
    "bazi/dev_tools/build_t2s_table.py": ('cf2925c3f70b',),
    "bazi/dev_tools/build_tiaohou.py": ('711d33b1ffcf',),
    "bazi/dev_tools/build_tiaohou_cases.py": ('534954df465d', '534954df465d'),
    "bazi/dev_tools/check.py": ('3d5105109b62', '6e0bd27d268b', '75fd71e4d855', '75fd71e4d855', '81e51434f600', 'bbef5d12478b', 'd25d82209aa9', 'f7533f778d11', 'fb71962a9b67'),
    "bazi/dev_tools/check_case_dupes.py": ('f41ec35e816e',),
    "bazi/dev_tools/check_case_isolation.py": ('47eb5e699c95', 'cd688b1b0e0a', 'f5a07272dbb8'),
    "bazi/dev_tools/check_cli_encoding.py": ('0a89e4f84f32', '1725e9a3fc25', '3dfd0b68697d', '9dcf5842d7fa', 'bacbf579b320', 'c74817cee8f5', 'fbed709ed4fc'),
    "bazi/dev_tools/check_dayun_cases.py": ('f849b17566ab', 'f849b17566ab', 'f849b17566ab'),
    "bazi/dev_tools/check_determinism.py": ('21248b912b5b',),
    "bazi/dev_tools/check_dim_lock.py": ('528996aa8e30',),
    "bazi/dev_tools/check_doc_refs.py": ('3b00bff71882', '89f19d2289e6', '8c5a81318f20', 'cb55c2977e8e', 'ef252af84436', 'ef5e171ccf6b'),
    "bazi/dev_tools/check_edition_register.py": ('816b6d22eeba', 'cc3390a22920'),
    "bazi/dev_tools/check_house_conventions.py": ('018f610a5a3a', '7a0045f6d285'),
    "bazi/dev_tools/check_layer_contract.py": ('477b35cbf0af',),
    "bazi/dev_tools/check_regex_lists.py": ('0fd1e569fd9a', '10143c961e77', 'e7a1d2fbcd9a'),
    "bazi/dev_tools/check_rule_evidence.py": ('66645a593e00',),
    "bazi/dev_tools/check_source_provenance.py": ('087a81baa228', '0c2628a36a9f', '1751a97f3307', '3c25abd88300', '41309926cc71', '45d42512afcb', '45d42512afcb', '6a5727a2cb28', '6ef73b6b3f2a', '76f725dec86b', 'f93d1ec30279'),
    "bazi/dev_tools/check_source_readings.py": ('0678221364e4', '41fdabe11661', '90568e911a57', 'a74998a56fe2'),
    "bazi/dev_tools/corpus_reports.py": ('0a5c5c380a8e', '636de4244bc3'),
    "bazi/dev_tools/cross_version_collate.py": ('bc3b1e6a9c85', 'fa1916344295'),
    "bazi/dev_tools/diff_siku_sanming.py": ('6361b127a101', 'bc3b1e6a9c85'),
    "bazi/dev_tools/eval_selftest.py": ('89a2e30bfbc4',),
    "bazi/dev_tools/feedback_store.py": ('587b6ff5bf3a', 'dfe83375264f'),
    "bazi/dev_tools/gen_solar_terms.py": ('a031b17cfa5a', '1288a5783e92'),
    "bazi/dev_tools/fetch_siku_sanming.py": ('97ced25527dc', 'cffbaa9f7bc4'),
    "bazi/dev_tools/mine_dts_candidates.py": ('124e56ecfca5',),
    "bazi/dev_tools/mine_qianli_candidates.py": ('124e56ecfca5',),
    "bazi/dev_tools/mine_shenfeng_candidates.py": ('124e56ecfca5',),
    "bazi/dev_tools/open_candidate_pools.py": ('c8d1baa7214e',),
    "bazi/dev_tools/regression.py": ('5aa42416d173',),
    "bazi/dev_tools/run_all_tests.py": ('82228ffde108',),
    "bazi/dev_tools/scan_siku_gaps.py": ('6361b127a101', 'bc3b1e6a9c85'),
    "bazi/dev_tools/sync_tiaohou_engine.py": ('3b83f1d02a26',),
    "bazi/dev_tools/verdict_audit.py": ('753b0f8ac6b0',),
    # 本地 --save 默认目录不变，门禁创建独立临时报告目录。
    "bazi/eval/evaluate.py": ('1dd5ab8a4e8f', '827a6d785285', '83db85ab6aa9', 'a84defc52815', 'b6d9e92992cd', 'ceae32f14b3a'),
    "bazi/scripts/analyze.py": ('6a7217e20646', '7379358bcdf1'),
    "bazi/scripts/chart.py": ('b82ed9219257', 'd347bf7085e7'),
    "bazi/scripts/narrate.py": ('6a7217e20646', '7379358bcdf1'),
    "bazi/scripts/render.py": ('6a7217e20646', '7379358bcdf1'),
}


def scan() -> tuple[dict[str, tuple[str, ...]], dict[str, tuple[str, ...]], int]:
    """扫在盘写操作：返回 (桶集合, 行指纹多重集, 写操作总行数)。"""
    found: dict[str, tuple[str, ...]] = {}
    lines: dict[str, tuple[str, ...]] = {}
    ops = 0
    for p in sorted(DISC.rglob("*.py")):
        rel = p.relative_to(ROOT).as_posix()
        if "/scratch/" in rel or "tests/" in rel:
            continue
        text = p.read_text(encoding="utf-8")
        buckets, fps = set(), []
        for ln in text.splitlines():
            if WRITE_OP.search(ln):
                ops += 1
                fps.append(_fp(ln))
                for k in KEEP:
                    if k in ln:
                        buckets.add(k)
        if fps:
            found[rel] = tuple(sorted(buckets))
            lines[rel] = tuple(sorted(fps))
    return found, lines, ops


def _bucket_set(rel: str, ops: tuple[str, ...]) -> tuple[str, ...]:
    if rel in WRITERS:
        return WRITERS[rel]
    return tuple(sorted(k for k in KEEP if k in ops))


def check(found: dict[str, tuple[str, ...]],
          lines: dict[str, tuple[str, ...]], ops: int) -> tuple[list[str], dict]:
    fails: list[str] = []
    info: dict = {"writers": len(found), "ops": ops, "keep": []}

    # ① 未登记写方
    for rel in sorted(set(found) - set(WRITERS)):
        fails.append(f"`{rel}` 在盘上有写操作但未登记进 WRITERS")
    # ② 幽灵登记行（含豁免清单里的幽灵写方）
    for rel in sorted(set(WRITERS) - set(found)):
        fails.append(f"WRITERS 登记了 `{rel}`，但盘上无写操作行（幽灵行）")
    # ③ 桶集合相符
    for rel in sorted(set(found) & set(WRITERS)):
        if _bucket_set(rel, found[rel]) != WRITERS[rel]:
            fails.append(f"`{rel}` 写留存桶不符：登记 {WRITERS[rel]}，盘上 {found[rel]}")
    # ⑤ 逐行指纹多重集比对
    for rel in sorted(set(lines) & set(WRITE_LINES)):
        disk, reg = Counter(lines[rel]), Counter(WRITE_LINES[rel])
        extra = sorted((disk - reg).elements())
        missing = sorted((reg - disk).elements())
        if extra:
            fails.append(f"`{rel}` 盘上多出未登记写操作行指纹 {extra}（新增写点须补登 WRITE_LINES）")
        if missing:
            fails.append(f"`{rel}` 已登记写操作行在盘上消失 {missing}（删行须回写注册表，防漏登）")
    # 注册表有、盘上无写方的行集合幽灵；盘上有、注册表漏登的写方
    for rel in sorted(set(WRITE_LINES) - set(lines)):
        fails.append(f"WRITE_LINES 登记了 `{rel}` 的写行，但盘上该文件无写操作行（行集合幽灵）")
    for rel in sorted(set(lines) - set(WRITE_LINES)):
        fails.append(f"`{rel}` 盘上有写操作行但未登记进 WRITE_LINES（逐行比对漏登）")

    info["keep"] = sorted(rel for rel in found if found[rel])
    return fails, info


def _check_with_writers(writers: dict[str, tuple[str, ...]],
                        found: dict[str, tuple[str, ...]],
                        lines: dict[str, tuple[str, ...]], ops: int) -> tuple[list[str], dict]:
    """临时替换 WRITERS 注册表跑一遍 check（selftest 用，不改盘）。"""
    global WRITERS
    saved = WRITERS
    WRITERS = writers
    try:
        return check(found, lines, ops)
    finally:
        WRITERS = saved


def selftest() -> int:
    found, lines, ops = scan()
    fails, info = check(found, lines, ops)
    if fails:
        print("✗ 正例未过：")
        for f in fails:
            print("  ", f)
        return 1
    print(f"  正例：写方 {info['writers']} 个、写操作 {info['ops']} 行；"
          f"写留存区的是 {info['keep']}")

    # 负例①：未登记的新写方
    f1, _ = check({**found, "bazi/scripts/__probe_new_writer.py": ("data/",)}, lines, ops)
    ok1 = any("未登记进 WRITERS" in x for x in f1)
    # 负例②：盘上不存在的登记行（幽灵行）
    ghost_writers = {**WRITERS, "bazi/scripts/__probe_ghost.py": ()}
    f2, _ = _check_with_writers(ghost_writers, found, lines, ops)
    ok2 = any("幽灵行" in x for x in f2)
    # 负例③：已登记文件偷偷加一行写留存区（docs/）的写操作 → 逐行比对判红
    probe_docs_fp = "000000000003"
    f3, _ = check(found, {**lines, "bazi/scripts/analyze.py":
                          tuple(sorted(lines["bazi/scripts/analyze.py"] + (probe_docs_fp,)))}, ops)
    ok3 = any("多出未登记写操作行" in x and "analyze" in x for x in f3)
    # 负例④：幽灵豁免（WRITERS 有、盘上无）
    f4, _ = _check_with_writers({**WRITERS, "bazi/scripts/__probe_ghost_exempt.py": ()},
                                found, lines, ops)
    ok4 = any("幽灵行" in x for x in f4)
    # 负例⑤a：已登记文件注入一行新写操作（盘上多出指纹）→ 必须判红（M11 回归）
    probe_fp = "000000000001"
    f5a, _ = check(found, {**lines, "bazi/scripts/analyze.py":
                           tuple(sorted(lines["bazi/scripts/analyze.py"] + (probe_fp,)))}, ops)
    ok5a = any("多出未登记写操作行" in x for x in f5a)
    # 负例⑤b：已登记文件删掉一行写操作（注册表有、盘上消失）→ 必须判红（防漏登）
    victim = "bazi/scripts/analyze.py"
    dropped = tuple(lines[victim][:-1])
    f5b, _ = check(found, {**lines, victim: dropped}, ops)
    ok5b = any("在盘上消失" in x for x in f5b)

    print(f"  负例①（未登记的新写方）判红={ok1}，点名未登记={ok1}")
    print(f"  负例②（盘上不存在的登记行）判红={ok2}，点名幽灵行={ok2}")
    print(f"  负例③（已登记文件偷偷写 docs）判红={ok3}，点名留存区={ok3}")
    print(f"  负例④（幽灵豁免）判红={ok4}，点名幽灵豁免={ok4}")
    print(f"  负例⑤a（已登记文件注入新写行）判红={ok5a}，点名新增写点={ok5a}")
    print(f"  负例⑤b（已登记文件删掉一行写操作）判红={ok5b}，点名删行漏登={ok5b}")
    ok = ok1 and ok2 and ok3 and ok4 and ok5a and ok5b
    print(f"[selftest] {'√ 六个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    if "--selftest" in sys.argv:
        return selftest()
    found, lines, ops = scan()
    fails, info = check(found, lines, ops)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    print(f"√ 写入点总表：{info['writers']} 个写方、{info['ops']} 行写操作，与 "
          f"`WRITERS`／`WRITE_LINES` 逐项相符；写留存区的只有 {info['keep']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
