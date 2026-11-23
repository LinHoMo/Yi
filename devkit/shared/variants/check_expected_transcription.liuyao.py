# -*- coding: utf-8 -*-
"""六爻科 · expected 誊抄静态门变体（805 批 G3）。

骨架与归一规则见 `expected_tx_core.py`（devkit 单一真源）；本文件只登记六爻科的：
字段三分类、C 类枚举白名单、B 类定义表复算钩子、跨字段一致性钩子。

判据边界（AGENTS §三.4）：B 类复算只用书载盘面（卦名、爻位、日辰、用神支）与
`core/yishu_core` 定义表（najia 纳甲支、symbols 三合/地支、relations 六亲），
**不导入 scripts 推演链、不读引擎结论**。纳甲支集合口径与 [49] 取用支门一致：
本卦六爻 ∪ 本宫首卦同位（伏神）。

    python dev_tools/check_expected_transcription.py            # full（默认）
    python dev_tools/check_expected_transcription.py --fast     # 仅 A 类
    python dev_tools/check_expected_transcription.py --selftest # 负例自证
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

DISC = Path(__file__).resolve().parents[1]
CORE = DISC / "core"
if str(CORE) not in sys.path:
    sys.path.insert(0, str(CORE))

import yishu_core.najia as N  # noqa: E402
import yishu_core.symbols as S  # noqa: E402

import expected_tx_core as core  # noqa: E402

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
DAY_RE = re.compile(r"[甲乙丙丁戊己庚辛壬癸]([子丑寅卯辰巳午未申酉戌亥])日")

# ── 字段三分类 ──────────────────────────────────────────────────────────
CLASSIFY: dict[str, str] = {
    # A 类：本案断语段／要点（须在自引书文窗口逐字命中；底本未随案携带时披露不判红）
    "detail": core.CLASS_A,
    "key_points[]": core.CLASS_A,
    # B 类：书载盘面 + 定义表可派生
    "use_god_branch": core.CLASS_B,
    "use_god_position": core.CLASS_B,
    "yingqi_branches[]": core.CLASS_B,
    "use_god_wangshuai": core.CLASS_B,
    "use_god_muku": core.CLASS_B,
    "gua_shen_branch": core.CLASS_B,
    "sanhe_full_combo": core.CLASS_B,
    "use_god_in_sanhe": core.CLASS_B,
    "use_god_six_spirit": core.CLASS_B,
    # C 类：解读结论，只做枚举/存在性校验
    "verdict": core.CLASS_C,
    "use_god": core.CLASS_C,
    "yingqi": core.CLASS_C,
    # 待分类（只警告不判红）：校勘/重建/空间描述说明、派生依据说明文字、应期主张、
    # 语义口径未定型的同支标记（same_as_day_branch 全库仅 2 例且口径不一致，见回执）
    "use_god_note": core.CLASS_UNKNOWN,
    "verdict_note": core.CLASS_UNKNOWN,
    "yingqi_note": core.CLASS_UNKNOWN,
    "reconstruction_note": core.CLASS_UNKNOWN,
    "spatial_detail": core.CLASS_UNKNOWN,
    "yingqi_claim": core.CLASS_UNKNOWN,
    "same_as_day_branch": core.CLASS_UNKNOWN,
    "use_god_position_basis": core.CLASS_UNKNOWN,
    "use_god_wangshuai_basis": core.CLASS_UNKNOWN,
    "use_god_muku_basis": core.CLASS_UNKNOWN,
    "gua_shen_branch_basis": core.CLASS_UNKNOWN,
    "sanhe_full_combo_basis": core.CLASS_UNKNOWN,
    "use_god_in_sanhe_basis": core.CLASS_UNKNOWN,
    "use_god_six_spirit_basis": core.CLASS_UNKNOWN,
}

ENUMS: dict[str, tuple[set[str], set[str]]] = {
    # 「下跌」是桑叶价占验的话题性结论（ZS015），在册遗留：披露不判红，不进 canonical。
    "verdict": ({"吉", "凶", "平吉", "大凶", "平/不利"}, {"下跌"}),
    "use_god": ({"父母", "官鬼", "子孙", "妻财", "兄弟", "世爻", "应爻"}, set()),
}

WANGSHUAI = {"旺", "相", "休", "囚", "死"}
MUKU_PARTS = {"不入墓", "入日墓", "入月墓", "动墓", "化墓"}
SANHE = {"无", "申子辰", "亥卯未", "寅午戌", "巳酉丑"}
SIX_SPIRITS = {"青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"}


def _locate_palace(name: str) -> str | None:
    for pal, info in S.EIGHT_PALACES.items():
        for g, _shi in info["order"]:
            if g == name:
                return pal
    return None


def branches_on_hex(name: str) -> set[str] | None:
    """本卦六爻支 ∪ 本宫首卦同位支（伏神）；卦名不可解析返回 None。口径同 [49]。"""
    pal = _locate_palace(name)
    if not pal:
        return None
    out = {N.najia_branch(name, i) for i in range(1, 7)}
    first = S.EIGHT_PALACES[pal]["order"][0][0]
    out |= {N.najia_branch(first, i) for i in range(1, 7)}
    return {b for b in out if b}


# ── B 类复算钩子 ────────────────────────────────────────────────────────
def b_check(case: dict, exp: dict, path: str, value: object) -> tuple[str, str]:
    hx = case.get("hexagram") or {}
    orig = str(hx.get("original") or "")
    branches = branches_on_hex(orig) if orig else None

    if path == "use_god_branch":
        if value is None or value == "":
            return "ok", ""
        if branches is None:
            return "unverifiable", f"卦名 {orig!r} 不在八宫表，无法核纳甲支"
        if str(value) in branches:
            return "ok", ""
        return "mismatch", f"支 {value!r} 不在本卦/本宫首卦纳甲支集合 {sorted(branches)}"

    if path == "use_god_position":
        if value is None or value == "":
            return "ok", ""
        try:
            pos = int(value)
        except (TypeError, ValueError):
            return "mismatch", f"爻位须为 1–6 整数，实为 {value!r}"
        if not 1 <= pos <= 6:
            return "mismatch", f"爻位 {pos} 越界（1–6）"
        branch = exp.get("use_god_branch")
        if orig and branch:
            want = N.najia_branch(orig, pos)
            if want and str(branch) != want:
                return "mismatch", f"第 {pos} 爻纳甲支为 {want}，与用神支 {branch!r} 不符"
        return "ok", ""

    if path == "yingqi_branches[]":
        got = list(value) if isinstance(value, list) else []
        bad = [b for b in got if b not in BRANCHES]
        if bad:
            return "mismatch", f"非法地支：{bad}"
        return "ok", ""

    if path == "use_god_wangshuai":
        if str(value) in WANGSHUAI:
            return "ok", ""
        return "mismatch", f"旺衰不在 {{旺,相,休,囚,死}}：{value!r}"

    if path == "use_god_muku":
        parts = [p for p in re.split(r"[、,，]", str(value or "")) if p]
        bad = [p for p in parts if p not in MUKU_PARTS]
        if bad:
            return "mismatch", f"墓库状态未在册：{bad}"
        return "ok", ""

    if path == "gua_shen_branch":
        if value is None or value == "":
            return "ok", ""
        if str(value) in BRANCHES:
            return "ok", ""
        return "mismatch", f"卦身支非法：{value!r}"

    if path in ("sanhe_full_combo", "use_god_in_sanhe"):
        if str(value) in SANHE:
            return "ok", ""
        return "mismatch", f"三合局不在在册集合：{value!r}"

    if path == "use_god_six_spirit":
        if str(value) in SIX_SPIRITS:
            return "ok", ""
        return "mismatch", f"六神不在在册集合：{value!r}"

    return "unverifiable", "未登记 B 类复算钩子"


# ── 跨字段一致性（负例⑤：同一案例两份 expected 互相矛盾）────────────────
def consistency(case: dict, exp: dict, _file_rel: str) -> list[str]:
    problems: list[str] = []
    branch = exp.get("use_god_branch")
    pos = exp.get("use_god_position")
    hx = case.get("hexagram") or {}
    orig = str(hx.get("original") or "")
    if isinstance(pos, int) and branch and orig:
        want = N.najia_branch(orig, pos)
        if want and str(branch) != want:
            problems.append(f"use_god_position={pos} 爻纳甲支为 {want}，"
                             f"use_god_branch={branch!r} 与之矛盾（两份 expected 打架）")
    return problems


PROFILE = core.Profile(
    subject="liuyao",
    classify=CLASSIFY,
    enums=ENUMS,
    b_check=b_check,
    consistency=consistency,
    source_window=lambda c: core.source_file_window(c, DISC),
)


def _selftest() -> int:
    """五条硬性负例 + 正例不误伤；全部内存构造，不落盘。"""
    fails: list[str] = []

    def audit(case):
        return core.audit_case(case, PROFILE, "夹具.json", fast=False)

    # 负例①：A 类断语改一个字 → 必须判红（source 级内存底本窗口）
    old_hook = PROFILE.source_window
    PROFILE.source_window = lambda _c: (core.norm_text("辰土财爻持世，戌日冲破填实"), "内存底本")
    try:
        ok_a = {"id": "A1", "expected": {"detail": "辰土财爻持世，戌日冲破填实"}}
        ps, _ = audit(ok_a)
        if any("A 类书证不符" in p for p in ps):
            fails.append("负例①假阳性：逐字命中的断语被判红")
        bad_a = {"id": "A2", "expected": {"detail": "辰土财爻持世，戌日冲破填室"}}
        ps, _ = audit(bad_a)
        if not any("A 类书证不符" in p for p in ps):
            fails.append("负例①失效：A 类改一字未判红")
    finally:
        PROFILE.source_window = old_hook

    # 负例②：B 类用神支改一位（纳甲表核不出）→ 必须判红
    # 益卦三爻纳甲支为辰（core 实测）；改成不在卦上的「午」。
    bad_b = {"id": "B1", "hexagram": {"original": "益"},
             "expected": {"use_god_branch": "午"}}
    ps, _ = audit(bad_b)
    if not any("use_god_branch" in p and "纳甲支集合" in p for p in ps):
        fails.append("负例②失效：用神支改位未判红")
    ok_b = {"id": "B2", "hexagram": {"original": "益"},
            "expected": {"use_god_branch": "辰"}}
    ps, _ = audit(ok_b)
    if any("use_god_branch" in p for p in ps):
        fails.append("负例②假阳性：在册纳甲支被判红")

    # 负例③：C 类非法枚举值 → 必须判红
    bad_c = {"id": "C1", "expected": {"verdict": "大富大贵"}}
    ps, _ = audit(bad_c)
    if not any("枚举越界" in p for p in ps):
        fails.append("负例③失效：C 类非法枚举未判红")
    ok_c = {"id": "C2", "expected": {"verdict": "吉"}}
    ps, _ = audit(ok_c)
    if any("枚举越界" in p for p in ps):
        fails.append("负例③假阳性：合法枚举被判红")

    # 负例④：仅标点/空白差异 → 归一后命中，不得误杀
    PROFILE.source_window = lambda _c: (core.norm_text("辰土财爻持世，戌日冲破。"), "内存底本")
    punct = {"id": "A3", "expected": {"detail": "辰土财爻 持世，戌日冲破"}}
    ps, _ = audit(punct)
    if any("A 类书证不符" in p for p in ps):
        fails.append("负例④假阳性：标点/空白差异被误判为不符")
    PROFILE.source_window = old_hook

    # 负例⑤：同一案例两份 expected 互相矛盾（爻位纳甲支 vs 用神支）
    contra = {"id": "X1", "hexagram": {"original": "益"},
              "expected": {"use_god_position": 3, "use_god_branch": "午"}}
    ps, _ = audit(contra)
    if not any("矛盾" in p for p in ps):
        fails.append("负例⑤失效：爻位与用神支矛盾未判红")

    for f in fails:
        print(f"  × selftest：{f}")
    if fails:
        return 1
    print("  √ selftest：A 改字／B 改支／C 越界／标点归一／跨字段矛盾 五类负例全部判红，"
          "正例与标点差异放行")
    return 0


def main() -> int:
    return core.run_cli(PROFILE, DISC / "data" / "cases", _selftest)


if __name__ == "__main__":
    raise SystemExit(main())
