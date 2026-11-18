# -*- coding: utf-8 -*-
"""地支藏干 → 十神：canggan_ten_gods ↔ 藏遁歌＋十神表逐格对账（八字科，589 批立）。

588 批把**天干十神** 100 格接回《命理探原》。本批补「十神」维度的另一半——**地支藏干逐干十神**：
  · `CANG_GAN` 12 支藏干**集合** ←《渊海子平》L42《又地支藏遁歌》（578 批已验 12/12，本测试现场重读重验）；
  · `canggan_ten_gods(day_stem, branch)` 对每个藏干逐一取十神 ←《命理探原》L385-L427 十神表
    （588 批已验 100 格；本篇按同一底本现场解析）；
  · `CANG_GAN_LAYER` 本气/中气/余气 ← 引擎本气权重序（578 批登记的歌诀叙述序差异，不改表）。
全部现场读底本逐格对账（零手抄），由根 `bridge_test.py` 隔离子进程运行。

**异名登记**（同 588）：底本「败财」「偏官」→ 内核「劫财」「七杀」，测试归一不改内核。

**边界**：引擎只出藏干十神标签、不批吉凶；负例自证全在内存，真盘零写入。main() 式。
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if str(BAZI / "core") not in sys.path:
    sys.path.insert(0, str(BAZI / "core"))

from yishu_core import ming_tables as M  # noqa: E402
from yishu_core import relations as R  # noqa: E402
from yishu_core.symbols import HEAVENLY_STEMS  # noqa: E402

STEMS = set("甲乙丙丁戊己庚辛壬癸")
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
SRC_YH = BAZI / "data" / "sources" / "yuanhai_ziping_dz.dz.txt"
SRC_ML = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
SONG_LINE = 42
_ALIAS = {"败财": "劫财", "偏官": "七杀"}


def parse_song(line: str) -> dict[str, set[str]]:
    """《又地支藏遁歌》一句一支 → {地支: 藏干集合}；句首必须是按序地支，防串行。"""
    parts = [p.strip() for p in re.split(r"[，；。]", line) if p.strip()]
    if len(parts) != 12:
        raise ValueError(f"歌文应为 12 句，实得 {len(parts)} 句：{parts}")
    out: dict[str, set[str]] = {}
    for i, p in enumerate(parts):
        if p[0] != BRANCHES[i]:
            raise ValueError(f"第 {i+1} 句句首「{p[0]}」≠ 应有地支「{BRANCHES[i]}」")
        out[BRANCHES[i]] = {c for c in p if c in STEMS}
    return out


def parse_shishen_table() -> dict[tuple[str, str], str]:
    """现场解析《命理探原》L381-L427 五阳干/五阴干十神表 → {(日干, 他干): 十神名}。"""
    lines = SRC_ML.read_text(encoding="utf-8").splitlines()
    out: dict[tuple[str, str], str] = {}
    i = 0
    while i < len(lines):
        if lines[i].strip() in ("五阳干", "五阴干"):
            j = i + 1
            while not lines[j].strip():
                j += 1
            cols = lines[j].split()
            j += 1
            rows = 0
            while rows < 10:
                while not lines[j].strip():
                    j += 1
                parts = lines[j].split()
                name, vals = parts[0], parts[1:]
                if len(vals) != len(cols):
                    raise AssertionError(f"十神表行解析异常：{lines[j]!r}")
                for col, v in zip(cols, vals):
                    out[(col, v)] = _ALIAS.get(name, name)
                rows += 1
                j += 1
            i = j
        else:
            i += 1
    return out


def main() -> int:
    errs: list[str] = []

    # ── 底本一：藏遁歌（藏干集合） ──
    lines = SRC_YH.read_text(encoding="utf-8", errors="replace").splitlines()
    if len(lines) < SONG_LINE:
        print(f"× 底本不足 {SONG_LINE} 行，无法回验（0 结果不冒充通过）")
        return 1
    song_line = lines[SONG_LINE - 1]
    if "子宫癸水在其中" not in song_line or "亥藏壬甲是真踪" not in song_line:
        print("× L42 不是预期的《又地支藏遁歌》全文——先排除行号漂移")
        return 1
    song = parse_song(song_line)

    # ── 底本二：十神表（逐干十神） ──
    shishen = parse_shishen_table()
    if len(shishen) != 100:
        errs.append(f"十神表解析应得 100 格，实得 {len(shishen)}")

    # ① 藏干集合 12/12：歌诀 ↔ CANG_GAN
    for b in BRANCHES:
        want, got = song[b], set(M.CANG_GAN.get(b) or [])
        if want != got:
            errs.append(f"{b}支藏干集合：歌诀 {''.join(sorted(want))} ≠ 引擎 {''.join(sorted(got))}")

    # ② hidden_stems：顺序＝本气/中气/余气权重序；返回副本；非法支回落 []
    for b in BRANCHES:
        if M.hidden_stems(b) != list(M.CANG_GAN.get(b) or []):
            errs.append(f"hidden_stems({b}) 与 CANG_GAN 顺序不一致")
    probe = M.hidden_stems("子")
    probe.append("甲")
    if M.CANG_GAN["子"] != ["癸"]:
        errs.append("hidden_stems 返回的不是副本：改返回值污染了 CANG_GAN")
    if M.hidden_stems("X") != []:
        errs.append("hidden_stems 非法地支应返回 []")

    # ③ canggan_ten_gods 全量：10 日干 × 12 支，逐藏干对「藏干序 + 十神表 + 层位」
    combos = 0
    for ds in HEAVENLY_STEMS:
        for b in BRANCHES:
            combos += 1
            got = M.canggan_ten_gods(ds, b)
            want_stems = list(M.CANG_GAN.get(b) or [])
            if [d["stem"] for d in got] != want_stems:
                errs.append(f"canggan_ten_gods({ds},{b}) 藏干序：期望 {want_stems} ≠ 实际 {[d['stem'] for d in got]}")
                continue
            for i, d in enumerate(got):
                want_tg = shishen.get((ds, d["stem"]))
                if d["ten_god"] != want_tg:
                    errs.append(f"canggan_ten_gods({ds},{b})[{i}] {d['stem']}：十神表 {want_tg} ≠ 实际 {d['ten_god']}")
                want_layer = M.CANG_GAN_LAYER[i] if i < len(M.CANG_GAN_LAYER) else "余气"
                if d["layer"] != want_layer:
                    errs.append(f"canggan_ten_gods({ds},{b})[{i}] 层位：期望 {want_layer} ≠ 实际 {d['layer']}")
    if combos != 120:
        errs.append(f"日干×支组合应为 120，实跑 {combos}")

    # ④ 具体书值 spot check（甲日×子/丑、丙日×寅）
    for ds, b, want in [
        ("甲", "子", [("癸", "正印", "本气")]),
        ("甲", "丑", [("己", "正财", "本气"), ("癸", "正印", "中气"), ("辛", "正官", "余气")]),
        ("丙", "寅", [("甲", "偏印", "本气"), ("丙", "比肩", "中气"), ("戊", "食神", "余气")]),
    ]:
        got = [(d["stem"], d["ten_god"], d["layer"]) for d in M.canggan_ten_gods(ds, b)]
        if got != want:
            errs.append(f"spot {ds}日×{b}：期望 {want} ≠ 实际 {got}")

    # ⑤ 非法输入
    if M.canggan_ten_gods("甲", "X") != []:
        errs.append("canggan_ten_gods 非法地支应返回 []")

    # ⑥ 敏感性自证：按常见 bug 改错期望，必须 ≠ 实际
    #    bug a：藏干集合改一格（子藏癸 → 子藏甲）
    bad_song = copy.deepcopy(song)
    bad_song["子"] = {"甲"}
    if all(bad_song[b] == set(M.CANG_GAN.get(b) or []) for b in BRANCHES):
        errs.append("敏感性失效：藏干集合改一格的假期望竟与引擎全一致")
    #    bug b：十神改错（甲日见癸本当正印，改判伤官）
    bug_b = dict(shishen)
    bug_b[("甲", "癸")] = "伤官"
    act = M.canggan_ten_gods("甲", "子")[0]["ten_god"]
    if bug_b[("甲", "癸")] == act:
        errs.append("敏感性失效：甲日见癸改判伤官的假期望竟与实际一致")
    #    bug c：层位改错（子藏癸本气 → 改标中气）
    got_zi = M.canggan_ten_gods("甲", "子")[0]
    if got_zi["layer"] == "中气":
        errs.append("敏感性失效：子藏癸的层位竟标成中气")
    #    bug d：藏干序改错（甲日×丑 本气己被换到中气）
    got_chou = [(d["stem"], d["layer"]) for d in M.canggan_ten_gods("甲", "丑")]
    if got_chou == [("癸", "本气"), ("己", "中气"), ("辛", "余气")]:
        errs.append("敏感性失效：丑藏干序改错（癸本己中）竟与实际一致")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"canggan_shishen_test: {len(errs)} 项不合")
        return 1
    print("√ 藏干→十神逐格对账：藏遁歌 12/12 支藏干集合与 CANG_GAN 一致；"
          "canggan_ten_gods 10 日干×12 支＝120 组全跑，逐藏干「藏干序＋十神表（命理探原 100 格）＋"
          "本气/中气/余气层位」全过；甲日×子/丑、丙日×寅 spot check 全过；"
          "4 类敏感性自证均判红（只出标签不批吉凶，不改内核、不改读数）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
