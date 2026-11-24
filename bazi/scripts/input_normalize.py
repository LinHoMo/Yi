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
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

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
