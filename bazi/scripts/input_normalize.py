# -*- coding: utf-8 -*-
"""输入规范化（阶段 B · 第七百八十九批）：CLI 入参 → 四态时间精度 + 结构化 ``input_status``。

职责边界（AGENTS §一.1）：本模块只做参数归一并装配**输入状态**，不做任何象数推算
（起局、排盘、旺衰、应期一律归代码内核，不在此心算）。警告一句话、假设说明、缩限段
措辞全部外置 ``data/narrative_templates.json#input_status``，本模块不堆断语字面量。

四态（规格 §2.1，键名/取值/冻结表不得改名改义）：

- ``minute``  精确时刻：``--datetime "YYYY-MM-DD HH:MM"``；
- ``branch``  时辰：``--date`` + ``--hour-branch``，时柱按冻结代表时刻中点推算；
- ``unknown`` 日期：``--date`` 单独给，时柱及依赖时柱的内容不产出；
- 待补参：``--date`` + ``--period``，跨多个时辰，不产唯一盘（rc=2 + 结构化 JSON）。
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from time_tz import BEIJING_STD_OFFSET, resolve_zone

_DATA = Path(__file__).resolve().parent.parent / "data"
_TEMPLATES = json.loads((_DATA / "narrative_templates.json").read_text(encoding="utf-8"))
_STATUS_TPL = _TEMPLATES["input_status"]

#: 十二支顺序（与内核干支表同序，仅作校验/展示用）
HOUR_BRANCHES = list("子丑寅卯辰巳午未申酉戌亥")

#: 时支代表时刻（冻结表，规格 §2.1）：各时辰两小时窗口的中点；子时取 00:00（same-day 口径）。
BRANCH_REPRESENTATIVE_TIME: dict[str, str] = {
    "子": "00:00", "丑": "02:00", "寅": "04:00", "卯": "06:00",
    "辰": "08:00", "巳": "10:00", "午": "12:00", "未": "14:00",
    "申": "16:00", "酉": "18:00", "戌": "20:00", "亥": "22:00",
}

#: 时段 → 候选时支（冻结表；边界时段相邻重叠属正常，故必须补参，不产唯一盘）。
PERIOD_CANDIDATES: dict[str, list[str]] = {
    "凌晨": ["子", "丑", "寅", "卯"],
    "上午": ["卯", "辰", "巳", "午"],
    "下午": ["午", "未", "申", "酉"],
    "晚上": ["酉", "戌", "亥", "子"],
}

PRECISION_MINUTE = "minute"
PRECISION_BRANCH = "branch"
PRECISION_UNKNOWN = "unknown"

#: 规格 §2.3 登记在册、且本阶段有真实产出路径的警告码。
#: ``calendar_conflict`` 属阶段 D（农历）立项后登记，本阶段不写入此集合。
WARNING_CODES = (
    "hour_unknown",
    "time_approximate",
    "zi_policy_explicit",
    "location_unapplied",
    "limited_reading",
    "boundary_near",
    "boundary_day_no_source",
    "solar_term_precision_approx",
)


_RELATIVE_YEARS = {"去年": -1, "今年": 0, "明年": 1, "后年": 2, "大后年": 3}
_CN_YEAR_DIGITS = {
    "〇": "0", "零": "0", "○": "0", "Ｏ": "0", "O": "0", "o": "0",
    "一": "1", "二": "2", "三": "3", "四": "4", "五": "5",
    "六": "6", "七": "7", "八": "8", "九": "9",
}
_FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９", "0123456789")
_YEAR_TOKEN = re.compile(
    r"(?<!\d)\d{4}(?!\d)年?"
    r"|(?<![〇零○一二三四五六七八九])[〇零○一二三四五六七八九]{4}年?"
    r"|去年|今年|明年|大后年|后年"
)
_YEAR_RANGE_SUFFIX = re.compile(
    r"^(?:年)?(?:以前|之前|以后|之后|以来|开始|起(?!运)|"
    r"前(?=[的运事财走发看，,。？?\s]|$)|后(?=[的运事财走发看，,。？?\s]|$))"
)


def _normalized_question(question: str) -> str:
    return re.sub(r"\s+", "", (question or "").translate(_FULLWIDTH_DIGITS))


def _year_token_value(raw: str) -> str:
    """阿拉伯/全角/中文数字年份统一成四位数字；相对年份原样返回。"""
    if raw and raw[0] in _CN_YEAR_DIGITS:
        return "".join(_CN_YEAR_DIGITS[ch] for ch in raw.rstrip("年"))
    return raw.rstrip("年") if raw and raw[0].isdigit() else raw


def question_year_range(question: str) -> bool:
    """问某年以前/以后/以来，而不是单独一个流年。"""
    text = _normalized_question(question)
    for match in _YEAR_TOKEN.finditer(text):
        if _YEAR_RANGE_SUFFIX.match(text[match.end():]):
            return True
    return False


_MONTH_DAY = r"(?:\d{1,2}|[一二三四五六七八九十]{1,3})"
_MONTH_SCOPE = re.compile(rf"(?:{_MONTH_DAY}(?:月|[-—~至到]{_MONTH_DAY}月)|[上下]半年|第?[一二三四1-4]季度)")
_LUNAR_SCOPE = re.compile(rf"(?:阴历|农历)闰?(?:{_MONTH_DAY}|正|冬|腊)月(?:初?{_MONTH_DAY}[日号]?)?")
_CLOCK_NUMBER = rf"(?:[零〇][一二三四五六七八九\d]|{_MONTH_DAY}|[零〇两])"
_CIVIL_DAY = re.compile(
    rf"(?:的?(?P<m>{_MONTH_DAY})月(?P<d>{_MONTH_DAY})[日号]|"
    r"(?P<sep>[-/.])(?P<mm>\d{1,2})(?P=sep)(?P<dd>\d{1,2})(?=\d{1,2}[:：]|[^\d]|$))"
    r"(?:(?P<period>凌晨|上午|下午|晚上|中午)?(?:T?(?P<hour>\d{1,2})[:：](?P<minute>\d{2})(?!\d)"
    rf"|(?P<clock>{_CLOCK_NUMBER})[点时](?:(?P<quarter>[一三13]刻)|(?P<half>半)|(?P<mins>{_CLOCK_NUMBER})分?)?))?"
)


def _background_date(before: str, after: str) -> bool:
    """履历中的完整日期不指定所问的流年。"""
    if re.search(r"(?:出生|生于|生在|生日|生辰|生年|生的)(?:是|为|于|在|[:：])?$", before):
        return True
    return bool(re.match(
        r"于?(?:(?:凌晨|上午|下午|晚上|早晨|中午)?\d{1,2}[时点](?:\d{1,2}分?)?)?"
        r"(?:出生|生的|生人|生于|生(?:[，,。]|$)|的人|换了工作|结了婚|(?:换工作|离职|结婚|入职|毕业|跳槽)(?:了|后|以来|[，,。]))",
        after))


def question_years(question: str) -> set[str]:
    """提取所问流年，保留比较中的多个年份，不把出生和履历日期当作目标。"""
    text = _normalized_question(question)
    found = set()
    for match in _YEAR_TOKEN.finditer(text):
        raw = match.group(0)
        before, after = text[:match.start()], text[match.end():]
        scope = _CIVIL_DAY.match(after) or _LUNAR_SCOPE.match(after) or _MONTH_SCOPE.match(after)
        if scope:
            if not _background_date(before, after[scope.end():]):
                found.add(_year_token_value(raw))
            continue
        if (re.search(r"(?:出生|生于|生在|生日|生辰|生年|生的)(?:是|为|于|在|[:：])?$", before)
                or re.match(r"出生|生(?:的|人|于|[，,。]|$)", after)
                or re.match(
                    r"(?:是|为|在|于)?(?:[0-9]{1,2}|[一二三四五六七八九十]{1,3})月"
                    r"(?:\d{1,2}[日号]|[一二三四五六七八九十]{1,3}[日号])?"
                    r"(?:出生|生的|生人|生|的人)", after)
                or re.match(r"[-/.]\d{1,2}(?!\d)", after)):
            continue
        if (raw.isdigit() and not re.search(r"(?:流年|岁运|流月|大运|运势|看|[:：、~—-])$", before)
                and not re.match(r"(?:到|至|和|与|[-—~、])(?:\d{4}|[〇零○一二三四五六七八九]{4}|今年|明年|去年|大后年|后年)", after)):
            continue
        subject = re.sub(r"^(?:我|的|能不能|能否|可不可以|适不适合|适合|可以|是否|会不会|会|能|想|要|在)*", "", after)
        if re.match(r"(?:换|升|跳|结|工作|入职|毕业|创业|结婚|离职|辞职|跳槽|换工作)(?:了|过|的|后|之后|以来)", subject):
            continue
        if (re.match(r"运势|流年|运程|行运|岁运|大运|交运|换大运|起运|流月|走哪|发展|事业|工作|换岗|换工作|跳槽|求职|"
                     r"升职|晋升|创业|考公|财运|收入|赚钱|投资|婚姻|感情|结婚|恋爱|健康|如何|怎么样|有何|有什么", subject)
                or re.search(r"(?:流年|岁运|流月|运势|行运|大运|事业|财运|工作|婚姻)(?:看|是|为|在|选|[:：])?$", before)
                or re.match(r"(?:到|至|和|与|[-—~、])(?=\d{4}|[〇零○一二三四五六七八九]{4}|今年|明年|去年|大后年|后年)", after)
                or re.search(r"(?:\d{4}年?|[〇零○一二三四五六七八九]{4}年|今年|明年|去年|大后年|后年)(?:到|至|和|与|[-—~、])$", before)
                or _YEAR_RANGE_SUFFIX.match(after)
                or re.match(r"^(?:度|底|尾|初|内|末|中)", after)
                or re.match(r"^(?:上|下)?半年", after)
                or _MONTH_SCOPE.match(after.lstrip("的")) or after.startswith("季度")
                or re.match(r"^春节前", after)
                or re.match(r"^(?:春节|除夕|元宵|端午|七夕|中元|中秋|重阳|腊八|清明)", after)
                or before.endswith(("从", "自"))
                or (not after.strip("？?。") and (raw.endswith("年") or before.endswith("看")))):
            found.add(_year_token_value(raw))
    return found


def requested_year(question: str, year: int | None) -> int | None:
    if question_year_range(question):
        return year
    targets = question_years(question)
    if len(targets) != 1:
        return year
    target = targets.pop()
    if target in _RELATIVE_YEARS:
        # 仅在问题明确指向相对年份时读取运行地公历年。显式 year 可复现旧问。
        return year if year is not None else date.today().year + _RELATIVE_YEARS[target]
    if year is not None and year != int(target):
        raise ValueError("所问流年与 year 参数不一致，请核对年份")
    return int(target)


_CN_MONTHS = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6,
              "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12}


def _month_number(token: str) -> int:
    return int(token) if token.isdigit() else _CN_MONTHS.get(token, 0)


def _calendar_number(token: str) -> int:
    if token.startswith(("零", "〇")):
        return _month_number(token[1:])
    if token == "两":
        return 2
    if token.isdigit() or token in _CN_MONTHS:
        return _month_number(token)
    left, sep, right = token.partition("十")
    if sep and left in ("", "二", "三", "四", "五") and (not right or right in "一二三四五六七八九" and len(right) == 1):
        return 10 * (_month_number(left) or 1) + _month_number(right)
    return -1


def _target_tail(question: str, year: int) -> str:
    text = _normalized_question(question)
    targets = question_years(text)
    tails = []
    for match in _YEAR_TOKEN.finditer(text):
        value = _year_token_value(match.group())
        relative = value in _RELATIVE_YEARS and (
            len(targets) == 1 or date.today().year + _RELATIVE_YEARS[value] == year)
        if value not in targets or not (value == str(year) or relative):
            continue
        tail = text[match.end():].lstrip("的")
        lunar = _LUNAR_SCOPE.match(tail)
        scope = _CIVIL_DAY.match(tail) or lunar or _MONTH_SCOPE.match(tail)
        if not scope or _background_date(text[:match.start()], tail[scope.end():]):
            continue
        if lunar or text[:match.start()].endswith(("农历", "阴历")):
            raise ValueError("所问日期请先换成公历，不能把农历月日直接当作公历")
        tails.append(tail)
    if not tails and not targets:
        # 单独传 --year 时，问题可以只写月日。跳过已带年份的出生日期和履历。
        for match in _MONTH_SCOPE.finditer(text):
            head, tail = text[:match.start()], text[match.start():]
            day = _CIVIL_DAY.match(tail)
            rest = tail[day.end():] if day else text[match.end():]
            if head.endswith("年") or _background_date(head, rest):
                continue
            if head.endswith(("农历", "阴历")):
                raise ValueError("所问日期请先换成公历，不能把农历月日直接当作公历")
            tails.append(tail)
            break
    if len(tails) > 1:
        raise ValueError("问题含多个公历时段，请分别指定要核对的日期或月份")
    return tails[0] if tails else ""


def requested_months(question: str, year: int) -> list[int]:
    """提取紧跟在目标年份后的公历月份/半年/季度；不把出生日期的月份算进来。"""
    return _scope_months(_target_tail(question, year))


def _scope_months(tail: str) -> list[int]:
    if not tail or _CIVIL_DAY.match(tail):
        return []
    half = re.match(r"^(上|下)半年", tail)
    if half:
        return list(range(1, 7)) if half.group(1) == "上" else list(range(7, 13))
    quarter = re.match(r"^第?([一二三四1-4])季度", tail)
    if quarter:
        raw = quarter.group(1)
        index = int(raw) if raw.isdigit() else "一二三四".index(raw) + 1
        return [index * 3 - 2, index * 3 - 1, index * 3]
    num = r"(\d{1,2}|[一二三四五六七八九十]{1,3})"
    span = re.match(rf"^{num}月?(?:份)?(?:到|至|[-—~]){num}月", tail)
    if span:
        lo, hi = _month_number(span.group(1)), _month_number(span.group(2))
        if 1 <= lo <= hi <= 12:
            return list(range(lo, hi + 1))
        raise ValueError("所问公历月份范围无效，请按同年先后顺序指定 1 至 12 月")
    single = re.match(rf"^{num}月(?![\d一二三四五六七八九十]{{1,3}}[日号])", tail)
    if single:
        if re.match(rf"(?:和|与|或|、){_MONTH_DAY}月", tail[single.end():]):
            raise ValueError("请分别核对不连续的公历月份")
        month = _month_number(single.group(1))
        if not 1 <= month <= 12:
            raise ValueError("所问公历月份须在 1 至 12 月之间")
        return [month]
    return []


#: 农历节日 → (月, 日)：与六爻同表；除夕按腊月末另算。只做日期换算，不判吉凶。
_LUNAR_HOLIDAYS = {"春节": (1, 1), "元宵": (1, 15), "端午": (5, 5), "七夕": (7, 7),
                   "中元": (7, 15), "中秋": (8, 15), "重阳": (9, 9), "腊八": (12, 8)}


def _lunar_holiday_solar(name: str, year: int) -> str:
    """农历节日在指定农历年的公历日期；越界或换算失败返回空串（不猜）。"""
    if name == "清明":
        try:
            from yishu_core.ganzhi_calendar import qualified_term
            return qualified_term(year, "清明")["instant"].date().isoformat()
        except Exception:
            return ""
    from lunar_calendar import LunarInputError, convert_lunar_to_solar
    try:
        if name == "除夕":
            return (convert_lunar_to_solar(year, 1, 1) - timedelta(days=1)).isoformat()
        month, day = _LUNAR_HOLIDAYS[name]
        return convert_lunar_to_solar(year, month, day, allow_plain_in_leap_month=True).isoformat()
    except (LunarInputError, ValueError):
        return ""

def question_calendar(question: str, year: int | None) -> dict:
    """仅对所问年份转换月中干支和节日，叙述层不重新起历。"""
    from yishu_core.ganzhi_calendar import ganzhi_of

    months = []
    tail = _target_tail(question, year) if year else ""
    day = _CIVIL_DAY.match(tail)
    if day:
        remainder = tail[day.end():]
        if re.match(r"(?:至|到|[-—~、和与])(?:\d|[一二三四五六七八九十]|次日|翌日)|之前|之后|以前|以后|以来|[前后](?!年|途)", remainder):
            raise ValueError("一次只核对一个公历日期，不能只取日期区间的第一天")
        if re.match(rf"[:：]\d|(?:上午|下午|晚上|中午|凌晨)?\d+[:：]|[{''.join(HOUR_BRANCHES)}]时|"
                    rf"(?:{_CLOCK_NUMBER})?[刻秒]|T?\d+[:：]|[零〇]\d", remainder):
            raise ValueError("请用 HH:MM 指定所问公历日期的北京时刻，精确到分钟")
        hour = _calendar_number(day["hour"] or day["clock"] or "0")
        minute = 30 if day["half"] else _calendar_number(day["minute"] or day["mins"] or "0")
        if day["quarter"]:
            minute = 15 * _calendar_number(day["quarter"][0])
        if day["period"] in ("下午", "晚上", "中午") and 1 <= hour <= 11:
            hour += 12
        elif day["period"] == "凌晨" and hour == 12:
            hour = 0
        try:
            target = datetime(year, _month_number(day["m"] or day["mm"]), _calendar_number(day["d"] or day["dd"]),
                              hour, minute)
        except ValueError as exc:
            raise ValueError("所问公历日期或时刻无效，请核对年月日与时间") from exc
        return {"year": year, "months": [], "holiday": None,
                "date": target.date().isoformat(), "time": target.strftime("%H:%M") if day["hour"] or day["clock"] else ""}
    if year:
        for month in _scope_months(tail):
            gz = ganzhi_of(datetime(year, month, 15, 12)).month_ganzhi
            months.append({"month": month, "ganzhi": gz})
    holiday = None
    match = re.search("|".join([*_LUNAR_HOLIDAYS, "除夕", "清明"]), question)
    if match:
        name = match.group()
        holiday = {"name": name, "basis": "节气表" if name == "清明" else "农历表",
                   "date": _lunar_holiday_solar(name, year) if year else ""}
    return {"year": year, "months": months, "holiday": holiday}


class InputRejected(Exception):
    """入参被拒绝（退出码 2）。``payload`` 为待写盘/落 stdout 的结构化 JSON（可为 None）。"""

    def __init__(self, message: str, *, rc: int = 2, payload: dict | None = None):
        super().__init__(message)
        self.message = message
        self.rc = rc
        self.payload = payload


def make_warning(code: str, **overrides) -> dict:
    """按模板装配一条警告；``overrides`` 可覆盖 message/affected_fields 等（不增删码名）。"""
    tpl = _STATUS_TPL["warnings"][code]
    return {
        "code": code,
        "severity": tpl["severity"],
        "message": tpl["message"],
        "affected_fields": list(tpl["affected_fields"]),
        "allow_continue": bool(tpl["allow_continue"]),
        **overrides,
    }


def make_assumption(key: str) -> dict:
    tpl = _STATUS_TPL["assumptions"][key]
    return {"key": key, "text": tpl["text"], "impact": list(tpl["impact"])}


@dataclass
class NormalizedInput:
    """归一后的入参；``dt`` 仅 branch/minute 路径有值，unknown 路径不得携带占位时刻。"""

    precision: str
    birth_date: str
    dt: datetime | None = None
    hour_branch: str | None = None
    representative_time: str | None = None
    candidates: list[str] = field(default_factory=list)
    warnings: list[dict] = field(default_factory=list)
    assumptions: list[dict] = field(default_factory=list)
    limits: list[str] = field(default_factory=list)
    requires_confirmation: bool = False
    longitude: float | None = None
    gender: str | None = None
    question: str = "命局排盘"
    date_calendar: str = "solar"
    boundary: str = "instant"
    tz: str | None = None
    standard_offset_min: float | None = None


def build_input_status(norm: NormalizedInput) -> dict:
    """装配 chart/analyze 同名 ``input_status`` 键（规格 §2.2 结构，键名冻结）。"""
    return {
        "date_calendar": norm.date_calendar,
        "time_precision": norm.precision,
        "hour_branch": norm.hour_branch,
        "representative_time": norm.representative_time,
        "birth_date": norm.birth_date,
        "requires_confirmation": norm.requires_confirmation,
        "candidates": list(norm.candidates),
        "warnings": norm.warnings,
        "assumptions": norm.assumptions,
        "limits": list(norm.limits),
    }


def default_status() -> dict:
    """analyze 兜底：旧盘（无 input_status）按完整输入登记，不补造时辰信息。"""
    return {
        "date_calendar": "solar",
        "time_precision": PRECISION_MINUTE,
        "hour_branch": None,
        "representative_time": None,
        "birth_date": "",
        "requires_confirmation": False,
        "candidates": [],
        "warnings": [],
        "assumptions": [],
        "limits": [],
        "unavailable_outputs": [],
    }


def _base_warnings(longitude: float | None, *, applied: bool = False) -> list[dict]:
    warnings = [make_warning("zi_policy_explicit")]
    # 真太阳时路径经度已参与校正，不再标「经度未应用」；缺开关时经度仅记录。
    if longitude is not None and not applied:
        warnings.append(make_warning("location_unapplied"))
    return warnings


def normalize_cli(args, *, question: str) -> NormalizedInput:
    """把 CLI 命名空间归一成 :class:`NormalizedInput`；不可归一时抛 :class:`InputRejected`。"""
    assumptions = [make_assumption("zi_hour_policy")]

    # --calendar=lunar 的历法换算与合法性裁决在 chart 段 ``_resolve_time_input`` 完成；
    # 这里只按归一后的日期/时辰装配四态状态，不再 blanket 拒绝农历。

    # 互斥兜底（CLI 互斥组已拦一次，这里防直接调函数绕过）。
    if args.datetime and (args.date or args.hour_branch or args.period):
        raise InputRejected("--datetime 与 --date/--hour-branch/--period 互斥，不得同给")

    if args.datetime:
        try:
            dt = datetime.strptime(args.datetime, "%Y-%m-%d %H:%M")
        except ValueError as exc:
            raise InputRejected(f"--datetime 格式应为 YYYY-MM-DD HH:MM：{exc}") from exc
        return NormalizedInput(
            precision=PRECISION_MINUTE,
            birth_date=dt.strftime("%Y-%m-%d"),
            dt=dt,
            hour_branch=None,
            representative_time=dt.strftime("%H:%M"),
            warnings=_base_warnings(args.longitude,
                                    applied=getattr(args, "true_sun", False)),
            assumptions=assumptions,
            longitude=args.longitude,
            gender=args.gender,
            question=question,
        )

    if not args.date:
        # 无任何时间入参：拒绝起盘（rc=2），不回落到当前时刻，也不静默走 unknown——
        # 用户没给日期就无法起盘。提示给出可执行的两条入参路径。
        raise InputRejected(
            "需要 --datetime \"YYYY-MM-DD HH:MM\" 或 --date \"YYYY-MM-DD\"；"
            "不确定时辰请用 --date"
        )

    try:
        d = date.fromisoformat(args.date)
    except ValueError as exc:
        raise InputRejected(f"--date 格式应为 YYYY-MM-DD：{exc}") from exc

    # --date + --period：待补参，不产唯一盘（rc=2 + 结构化 JSON，列候选时支）。
    if args.period:
        if args.period not in PERIOD_CANDIDATES:
            raise InputRejected(
                f"--period 仅支持：{'／'.join(PERIOD_CANDIDATES)}；收到 {args.period!r}"
            )
        candidates = PERIOD_CANDIDATES[args.period]
        pending_tpl = _STATUS_TPL["pending_supplement"]
        status = {
            "date_calendar": "solar",
            "time_precision": PRECISION_UNKNOWN,
            "hour_branch": None,
            "representative_time": None,
            "birth_date": d.isoformat(),
            "requires_confirmation": True,
            "candidates": candidates,
            "warnings": [
                make_warning("zi_policy_explicit"),
                make_warning("time_approximate", affected_fields=["pillars.hour"]),
            ],
            "assumptions": assumptions,
            "limits": ["time_approximate"],
        }
        payload = {
            "discipline": "bazi",
            "input_status": status,
            "error": {
                "code": "pending_supplement",
                "title": pending_tpl["title"],
                "message": pending_tpl["body"].format(candidates="、".join(candidates)),
            },
        }
        raise InputRejected(payload["error"]["message"], payload=payload)

    if args.hour_branch:
        if args.hour_branch not in BRANCH_REPRESENTATIVE_TIME:
            raise InputRejected(
                f"--hour-branch 应为十二支之一：{'／'.join(HOUR_BRANCHES)}；收到 {args.hour_branch!r}"
            )
        rep = BRANCH_REPRESENTATIVE_TIME[args.hour_branch]
        hh, mm = rep.split(":")
        dt = datetime(d.year, d.month, d.day, int(hh), int(mm))
        return NormalizedInput(
            precision=PRECISION_BRANCH,
            birth_date=d.isoformat(),
            dt=dt,
            hour_branch=args.hour_branch,
            representative_time=rep,
            warnings=_base_warnings(args.longitude,
                                     applied=getattr(args, "true_sun", False))
            + [make_warning("time_approximate")],
            assumptions=assumptions,
            limits=["time_approximate"]
            + ([] if getattr(args, "true_sun", False)
               else (["location_unapplied"] if args.longitude is not None else [])),
            longitude=args.longitude,
            gender=args.gender,
            question=question,
        )

    # --date 单独给：unknown 时辰。
    return NormalizedInput(
        precision=PRECISION_UNKNOWN,
        birth_date=d.isoformat(),
        warnings=_base_warnings(args.longitude,
                                 applied=getattr(args, "true_sun", False))
        + [make_warning("hour_unknown"), make_warning("limited_reading")],
        assumptions=assumptions,
        limits=["hour_unknown", "limited_reading"]
        + ([] if getattr(args, "true_sun", False)
           else (["location_unapplied"] if args.longitude is not None else [])),
        longitude=args.longitude,
        gender=args.gender,
        question=question,
    )


def civil_branch_windows(civil: datetime):
    """输入时支在所给民用日内的半开区间。子时包含同日首尾两段。"""
    from yishu_core.ganzhi_calendar import hour_branch_index

    midnight = datetime.combine(civil.date(), datetime.min.time())
    branch = hour_branch_index(civil.hour, civil.minute)
    intervals = ((0, 1), (23, 24)) if branch == 0 else ((2 * branch - 1, 2 * branch + 1),)
    for start, stop in intervals:
        yield midnight + timedelta(hours=start), midnight + timedelta(hours=stop)


def birth_side_of_boundary(chart: dict, boundary: datetime, *, approximate: bool = False) -> str | None:
    """按输入精度判季内分界。boundary 是北京标准时，返回 before、after 或未决 None。

    表内季内切点按出生分钟比较，同刻归后。表外只在 ±15 分钟外定侧。
    时辰用原始民用钟面，不能用扣夏令时或真太阳时后的时支还原输入。
    农历日期和时辰锚在北京。仅在所有可能瞬间落于同一侧时给出确定归属。
    """
    status = chart.get("input_status") or {}
    precision = status.get("time_precision", PRECISION_MINUTE)
    time_input = chart.get("time_input") or {}
    base = time_input.get("time_base") or {}
    birth = str((chart.get("birth") or {}).get("datetime") or "")
    if precision == PRECISION_MINUTE:
        stamp = base.get("instant_beijing_datetime") or birth
        if len(stamp) < 16:
            return None
        instant = datetime.fromisoformat(stamp[:16])
        if approximate and abs(instant - boundary) <= timedelta(minutes=15):
            return None
        return "before" if instant < boundary else "after"
    if precision != PRECISION_BRANCH:
        return None

    day = status.get("birth_date") or birth[:10]
    clock = status.get("representative_time") or birth[11:16]
    if not day or not clock:
        return None
    civil = datetime.fromisoformat(f"{day} {clock}")
    zone = None
    if time_input.get("calendar") != "lunar":
        if base.get("tz"):
            zone = resolve_zone(base["tz"])
        elif base.get("standard_offset_min") is not None:
            # 固定偏移也须把原始时辰两端折成北京标准时，UTC+0 同样有效。
            zone = timezone(timedelta(minutes=base["standard_offset_min"]))
    margin = timedelta(minutes=15 if approximate else 0)
    sides = set()
    for first, end in civil_branch_windows(civil):
        # 首秒在内、末端在外。逐端折算，覆盖夏令时回拨时重复的本地时刻。
        last = end - timedelta.resolution
        if zone:
            first = first.replace(tzinfo=zone, fold=0).astimezone(BEIJING_STD_OFFSET).replace(tzinfo=None)
            last = last.replace(tzinfo=zone, fold=1).astimezone(BEIJING_STD_OFFSET).replace(tzinfo=None)
        if last < boundary - margin:
            sides.add("before")
        elif first >= boundary + margin:
            sides.add("after")
        else:
            return None
    return sides.pop() if len(sides) == 1 else None


def consistency_problems(chart: dict) -> list[str]:
    """内存一致性回验（负例自证用）：状态声称的精度与盘面结构必须对得上。

    只报结构矛盾，不重算盘。典型负例：unknown 盘被塞回时柱／占位 12:00；
    minute 盘缺时柱。
    """
    problems: list[str] = []
    status = chart.get("input_status") or {}
    precision = status.get("time_precision") or PRECISION_MINUTE
    pillars = chart.get("pillars") or {}
    birth = chart.get("birth") or {}
    birth_dt = str(birth.get("datetime") or "")

    if precision == PRECISION_UNKNOWN:
        if "hour" in pillars:
            problems.append("unknown 路径盘面不得出现时柱（pillars.hour）")
        if len(birth_dt) > 10:
            problems.append(f"unknown 路径 birth.datetime 只到日期，收到带时刻的 {birth_dt!r}")
        if birth_dt.endswith("12:00"):
            problems.append("unknown 路径不得用 12:00 占位出生时刻")
    elif precision == PRECISION_MINUTE:
        if "hour" not in pillars:
            problems.append("minute 路径盘面必须有时柱（pillars.hour）")
    elif precision == PRECISION_BRANCH:
        if "hour" not in pillars:
            problems.append("branch 路径盘面必须有时柱（pillars.hour）")
    return problems
