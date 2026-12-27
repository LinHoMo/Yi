# -*- coding: utf-8 -*-
"""八字科 · expected 誊抄静态门变体（805 批 G3）。

骨架与归一规则见 `expected_tx_core.py`（devkit 单一真源）；本文件只登记八字科的：
字段三分类、C 类枚举白名单、B 类定义表复算钩子、跨字段一致性钩子。

判据边界（AGENTS §三.4）：B 类复算只用书载四柱（案例 `pillars`／`pillars_raw`／
`note` 抽取）与 `core/yishu_core` 定义表（relations 十神、ming_tables 藏干/调候/
大运方向、ganzhi_calendar 干支历），**不导入 scripts 推演链、不读引擎结论**。

    python dev_tools/check_expected_transcription.py            # full（默认）
    python dev_tools/check_expected_transcription.py --fast     # 仅 A 类
    python dev_tools/check_expected_transcription.py --selftest  # 负例自证
"""
from __future__ import annotations

import re
import sys
from datetime import datetime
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

import yishu_core.relations as R  # noqa: E402
import yishu_core.ming_tables as M  # noqa: E402
import yishu_core.ganzhi_calendar as GC  # noqa: E402

import expected_tx_core as core  # noqa: E402

POS = ("year", "month", "day", "hour")

GZ_RE = re.compile(r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]")
BOOK_FOUR_RE = re.compile(
    r"(?:书源命例四柱|原局四柱|四柱[:：])\s*"
    r"([甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]"
    r"(?:\s*[/、，,]\s*[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]){3})")

# 六十甲子合法集合（定义表：干支序位同奇偶闭合）
JIAZI = {GC.ganzhi_pair(i) for i in range(60)}

# ── 字段三分类 ──────────────────────────────────────────────────────────
CLASSIFY: dict[str, str] = {
    # A 类：书判断语/依据说明（须在本案书文窗口逐字命中；底本未随案携带时披露不判红）
    "dayun.书判[].断": core.CLASS_A,
    "dayun.卒": core.CLASS_A,
    "bing_yao.机理": core.CLASS_A,
    "bing_yao.去病后应验": core.CLASS_A,
    # B 类：书载真值 + 定义表可派生
    "pillars.year": core.CLASS_B,
    "pillars.month": core.CLASS_B,
    "pillars.day": core.CLASS_B,
    "pillars.hour": core.CLASS_B,
    "ten_gods.year": core.CLASS_B,
    "ten_gods.month": core.CLASS_B,
    "ten_gods.day": core.CLASS_B,
    "ten_gods.hour": core.CLASS_B,
    "hidden_stems.year[]": core.CLASS_B,
    "hidden_stems.month[]": core.CLASS_B,
    "hidden_stems.day[]": core.CLASS_B,
    "hidden_stems.hour[]": core.CLASS_B,
    "tiaohou.main": core.CLASS_B,
    "tiaohou.assist": core.CLASS_B,
    "dayun.排法": core.CLASS_B,
    "dayun.运序[]": core.CLASS_B,
    "dayun.书判[].运": core.CLASS_B,
    "dayun.流年": core.CLASS_B,
    "dayun.成格变格[].运": core.CLASS_B,
    "bing_yao.病神": core.CLASS_B,
    "bing_yao.病神所在": core.CLASS_B,
    "bing_yao.去病之神": core.CLASS_B,
    "shensha[]": core.CLASS_B,
    # C 类：解读结论，只做枚举/存在性校验
    "strength": core.CLASS_C,
    "pattern_cheng_bai": core.CLASS_C,
    "cong_ge": core.CLASS_C,
    "from_kind": core.CLASS_C,
    "from_type": core.CLASS_C,
    "hua_type": core.CLASS_C,
    "pattern": core.CLASS_C,
    "dayun.成格变格[].裁决[]": core.CLASS_C,
    # 待分类（只警告不判红）：书载类别自由文本／空占位标量／派生依据说明文字
    "strength_book_category": core.CLASS_UNKNOWN,
    "tiaohou": core.CLASS_UNKNOWN,
    "dayun.书判[].运依据": core.CLASS_UNKNOWN,
}

ENUMS: dict[str, tuple[set[str], set[str]]] = {
    "strength": ({"偏弱", "偏旺", "中和"}, set()),
    "pattern_cheng_bai": ({"成格", "破格", "救应成格"}, set()),
    "from_kind": ({"从官杀", "从儿", "从财", "从旺", "从势", "曲直", "炎上",
                   "稼穑", "从革", "润下", "从气", "从强"}, set()),
    "from_type": ({"真从", "假从"}, set()),
    "hua_type": ({"真化", "假化", "不化"}, set()),
    "dayun.成格变格[].裁决[]": ({"成格引动", "变格引动", "填实引动"}, set()),
}

# 神煞在册别名（书证回填口径；未在册名只披露不判红）
SHENSHA_NAMES = {"羊刃", "阳刃", "驿马", "桃花", "华盖", "文昌", "天乙贵人",
                 "将星", "劫煞", "亡神", "飞刃", "金舆", "禄神", "红艳", "天喜"}


# ── 书载四柱抽取 ────────────────────────────────────────────────────────
def _book_pillars(case: dict) -> tuple[dict[str, str] | None, str]:
    p = case.get("pillars")
    if isinstance(p, dict):
        vals = {k: str(p.get(k) or "") for k in POS}
        if all(vals.values()):
            return vals, "pillars"
    raw = case.get("pillars_raw")
    if isinstance(raw, dict):
        vals = {k: str(raw.get(k) or "") for k in POS}
        if all(vals.values()):
            return vals, "pillars_raw"
    m = BOOK_FOUR_RE.search(str(case.get("note") or ""))
    if m:
        gz = GZ_RE.findall(m.group(1))
        if len(gz) == 4:
            return dict(zip(POS, gz)), "note"
    return None, ""


def _calendar_pillars(case: dict) -> dict[str, str] | None:
    dt = (case.get("pillars") or {}).get("datetime") or case.get("datetime")
    if not dt:
        return None
    try:
        moment = GC.ganzhi_of(datetime.strptime(str(dt), "%Y-%m-%d %H:%M"))
    except Exception:  # noqa: BLE001 —— 历法解析失败按依据缺失处理
        return None
    return {"year": moment.year_ganzhi, "month": moment.month_ganzhi,
            "day": moment.day_ganzhi, "hour": moment.hour_ganzhi}


def _valid_gz(value: str) -> bool:
    return str(value) in JIAZI


def _valid_gz_pair_text(value: str) -> bool:
    """「戊午己未」这类双运／单运干支串：按两字切片逐片验。"""
    tokens = GZ_RE.findall(str(value))
    if not tokens:
        return False
    return all(t in JIAZI for t in tokens)


# ── B 类复算钩子 ────────────────────────────────────────────────────────
def b_check(case: dict, exp: dict, path: str, value: object) -> tuple[str, str]:
    book, src = _book_pillars(case)
    if book is None:
        book = _calendar_pillars(case)
        src = "calendar" if book else src

    if path.startswith("pillars."):
        pos = path.split(".")[1]
        if book is None:
            return "unverifiable", "书载四柱与 datetime 均缺失，无法复算"
        want = book[pos]
        if str(value) == want:
            return "ok", ""
        return "mismatch", f"书载四柱（{src}）为 {want}，expected 誊抄不符"

    if path.startswith("ten_gods."):
        pos = path.split(".")[1]
        if book is None:
            return "unverifiable", "书载四柱缺失，无法复算十神"
        day_stem = book["day"][0]
        stem = book[pos][0]
        want = R.ten_god(day_stem, stem)
        if want is None:
            return "unverifiable", f"定义表查不到 {day_stem} 对 {stem} 的十神"
        if str(value) == want:
            return "ok", ""
        return "mismatch", f"按日主 {day_stem} 对 {stem} 复算应为 {want}"

    if path.startswith("hidden_stems."):
        pos = path.split(".")[1][:-2]  # 去 []
        if book is None:
            return "unverifiable", "书载四柱缺失，无法复算藏干"
        branch = book[pos][1]
        want = M.hidden_stems(branch)
        got = list(value) if isinstance(value, list) else [value]
        bad = [g for g in got if g not in want]
        if bad:
            return "mismatch", f"按 {branch} 藏干表 {want}，在册外藏干 {bad}"
        return "ok", ""

    if path == "tiaohou.main" or path == "tiaohou.assist":
        if book is None:
            return "unverifiable", "书载四柱缺失，无法复算调候用神"
        month, day = book["month"][1], book["day"][0]
        before = False
        if (month, day) == ("酉", "乙"):
            stamp = (case.get("pillars") or {}).get("datetime") or case.get("datetime")
            if not stamp:
                return "unverifiable", "无公历锚点，不能确定秋分前后"
            born = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
            term = GC.qualified_term(born.year, "秋分")
            if not term["in_table"] and abs((born - term["instant"]).total_seconds()) <= 900:
                return "unverifiable", "交节时刻可能跨秋分"
            before = born < term["instant"]
        cell = M.tiaohou_of(month, day, before_equinox=before)
        if cell is None:
            return "unverifiable", "调候表该格无明文（宁缺勿滥）"
        want = cell["main"] if path.endswith("main") else cell["assist"]
        got = str(value or "")
        if path.endswith("assist") and got == "":
            # 辅助调候为可选项：书未转录即留空，不判红（表内有辅不代表书必载）。
            return "ok", ""
        if path.endswith("assist") and want == "":
            # 表内该格无辅、expected 却填了辅：辅助列可能未填全，按依据不足披露，
            # 不反推 expected 为错（§二 数据缺陷 vs 引擎缺陷；不拿表压书载）。
            return "unverifiable", "调候表该格无辅助用神，expected 所填辅神无从复算（披露不判红）"
        if got == want:
            return "ok", ""
        return "mismatch", f"调候表复算应为 {want!r}"

    if path == "dayun.排法":
        if book is None:
            return "unverifiable", "书载年干缺失，无法复算大运顺逆"
        gender = str(case.get("gender") or "")
        direction = M.dayun_direction(book["year"][0], gender)
        if direction is None:
            return "unverifiable", "年干/性别不足以定大运方向"
        want_word = "顺行" if direction == "forward" else "逆行"
        if want_word in str(value):
            return "ok", ""
        return "mismatch", f"按年干 {book['year'][0]}＋性别 {gender or '?'} 应为{want_word}"

    if path in ("dayun.运序[]", "dayun.书判[].运", "dayun.流年",
                "dayun.成格变格[].运"):
        if path == "dayun.运序[]":
            got = list(value) if isinstance(value, list) else []
            bad = [t for t in got if not _valid_gz(t)]
            if bad:
                return "mismatch", f"非六十甲子干支：{bad}"
            return "ok", ""
        if not _valid_gz_pair_text(str(value)):
            return "mismatch", "干支串不合六十甲子（定义表）"
        return "ok", ""

    if path == "bing_yao.病神" or path == "bing_yao.去病之神":
        if value is None or value == "":
            return "ok", ""
        if GZ_RE.search(str(value)):
            return "ok", ""
        return "unverifiable", "病药定位无干支可核（口径分歧已登记，不判红）"

    if path == "bing_yao.病神所在":
        if re.fullmatch(r"[年月日时]支藏干", str(value or "")):
            return "ok", ""
        return "unverifiable", "藏干位置表述未在册，不判红"

    if path == "shensha[]":
        got = list(value) if isinstance(value, list) else []
        unknown = [x for x in got if x not in SHENSHA_NAMES]
        if unknown:
            return "unverifiable", f"神煞名未在册别名表：{unknown}（披露不判红）"
        return "ok", ""

    return "unverifiable", "未登记 B 类复算钩子"


# ── 跨字段一致性（负例⑤：同一案例两份 expected 互相矛盾）────────────────
def consistency(case: dict, exp: dict, _file_rel: str) -> list[str]:
    problems: list[str] = []
    pillars = exp.get("pillars")
    gods = exp.get("ten_gods")
    if not isinstance(pillars, dict) or not isinstance(gods, dict):
        return problems
    day_stem = str(pillars.get("day") or "")[:1]
    if not day_stem:
        return problems
    for pos in POS:
        gz = str(pillars.get(pos) or "")
        if len(gz) != 2:
            continue
        want = R.ten_god(day_stem, gz[0])
        got = gods.get(pos)
        if want is not None and got is not None and str(got) != want:
            problems.append(f"ten_gods.{pos}={got!r} 与 expected.pillars 复算的 "
                             f"{want!r} 矛盾（两份 expected 互相打架）")
    return problems


PROFILE = core.Profile(
    subject="bazi",
    classify=CLASSIFY,
    enums=ENUMS,
    b_check=b_check,
    consistency=consistency,
    source_window=lambda c: core.source_file_window(c, DISC),
)


def _selftest() -> int:
    """五条硬性负例 + 正例不误伤；全部内存构造，不落盘。"""
    fails: list[str] = []

    book_case = {
        "id": "ST01", "gender": "男",
        "pillars": {"year": "丙午", "month": "庚寅", "day": "丙午", "hour": "庚寅"},
        "expected": {},
    }

    def audit(case):
        return core.audit_case(case, PROFILE, "夹具.json", fast=False)

    # 负例①：A 类引文改一个字 → 必须判红（source 级内存底本窗口，不落盘）
    old_hook = PROFILE.source_window
    PROFILE.source_window = lambda _c: (core.norm_text("两间不杂，按察"), "内存底本")
    try:
        a_ok = {"id": "A1", "expected": {"dayun.书判[].断": "两间不杂，按察"}}
        ps, _ = audit(a_ok)
        if any("A 类书证不符" in p for p in ps):
            fails.append("负例①假阳性：逐字命中的引文被判红")
        bad_a = {"id": "A2", "expected": {"dayun.书判[].断": "两间不杂，按官"}}
        ps, _ = audit(bad_a)
        if not any("A 类书证不符" in p for p in ps):
            fails.append("负例①失效：A 类改一字在底本窗口未判红")
    finally:
        PROFILE.source_window = old_hook

    # 负例②：B 类四柱改一位 → 必须判红（书载真值＋定义表复算）
    bad_pillars = dict(book_case)
    bad_pillars["expected"] = {"pillars": {"year": "甲子", "month": "庚寅",
                                           "day": "丙午", "hour": "庚寅"}}
    ps, _ = audit(bad_pillars)
    if not any("pillars.year" in p and "誊抄不符" in p for p in ps):
        fails.append("负例②失效：四柱改一位未判红")
    ok_pillars = dict(book_case)
    ok_pillars["expected"] = {"pillars": {"year": "丙午", "month": "庚寅",
                                          "day": "丙午", "hour": "庚寅"}}
    ps, _ = audit(ok_pillars)
    if any("pillars" in p for p in ps):
        fails.append("负例②假阳性：书载一致的四柱被判红")

    # 负例③：C 类非法枚举值 → 必须判红
    bad_c = {"id": "C1", "expected": {"strength": "大富大贵"}}
    ps, _ = audit(bad_c)
    if not any("枚举越界" in p for p in ps):
        fails.append("负例③失效：C 类非法枚举未判红")
    ok_c = {"id": "C2", "expected": {"strength": "偏旺"}}
    ps, _ = audit(ok_c)
    if any("枚举越界" in p for p in ps):
        fails.append("负例③假阳性：合法枚举被判红")

    # 负例④：仅标点/空白差异 → 归一后命中，不得误杀
    punct = {"id": "A3", "source_quote": "两间不杂，按察。",
             "expected": {"dayun.书判[].断": "两间不杂 按察"}}
    ps, _ = audit(punct)
    if any("A 类书证不符" in p for p in ps):
        fails.append("负例④假阳性：标点/空白差异被误判为不符")

    # 负例⑤：同一案例两份 expected 互相矛盾（四柱 vs 十神）
    contra = {"id": "X1", "expected": {
        "pillars": {"year": "丙午", "month": "庚寅", "day": "丙午", "hour": "庚寅"},
        "ten_gods": {"year": "偏财", "month": "比肩", "day": "比肩", "hour": "偏财"}}}
    ps, _ = audit(contra)
    if not any("矛盾" in p for p in ps):
        fails.append("负例⑤失效：四柱与十神互相矛盾未判红")

    for f in fails:
        print(f"  × selftest：{f}")
    if fails:
        return 1
    print("  √ selftest：A 改字／B 改柱／C 越界／标点归一／跨字段矛盾 五类负例全部判红，"
          "正例与标点差异放行")
    return 0


def main() -> int:
    return core.run_cli(PROFILE, DISC / "data" / "cases", _selftest)


if __name__ == "__main__":
    raise SystemExit(main())
