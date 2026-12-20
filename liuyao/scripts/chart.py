# -*- coding: utf-8 -*-
"""六爻纳甲·起卦（chart 段）—— 纯机械排盘，无解读成分（CONTRACT §一）。

对既有 `engine.build_hexagram_result` 的薄适配：不改引擎内部，
只负责按契约产出结构化的 chart JSON（排盘 + 干支 + 旬空 + 六亲），供 analyze 段消费。

chart 段**不做**经典增强分析（enhance_reading）：其输出含 summary/comment/meaning
级别的断语文本（"回头克（大凶）"一类），违反 CONTRACT §一「chart 禁一切吉凶措辞」；
且 analyze 段（thinking_chain.run_thinking_chain）本就按需自行产出 advanced_analysis，
消费链（step3/4/5、narrate、render、evidence、faithfulness）读的都是 analyze 输出，
换产地不删数据。验证走既有 `dev_tools/check.py` 与金标准指纹，不新增推演逻辑。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

# 第五百零八批升格：engine/ 在学科根下（不在 scripts/），故学科根也须入路径，
# `import engine` 才解析到 <学科根>/engine。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import engine  # noqa: E402  （第五百零九批：去掉 `as engine` 冗余别名，模块名即 engine）
from engine import build_hexagram_result, coin_toss  # noqa: E402
from yishu_core.runtime import force_utf8_stdio  # noqa: E402

# 根 README 的运行示例是 `python liuyao/scripts/chart.py --mode coin … --question "某事如何"`：
# 不带这行，GBK/cp936 控制台下 JSON 里的中文会输出成乱码（实测 rc=0 但 "question":"ĳ"），
# 命令"跑通了"却给出读不懂的产物。八字侧 chart.py 早有同名调用，此处补齐孪生差异。
force_utf8_stdio()


def _parse_yao_values(text: str) -> list[int]:
    fields = [x.strip() for x in text.replace("，", ",").split(",")]
    if len(fields) != 6 or any(x not in ("6", "7", "8", "9") for x in fields):
        raise ValueError("--yao 需要 6 个爻值（6=老阴动,7=少阳静,8=少阴静,9=老阳动），如 7,8,9,7,6,8")
    return [int(x) for x in fields]


def _resolve_moment(datetime_str: str | None, hour: int | None,
                    zi_hour_type: str | None = None,
                    distinguish_zi_hour: bool = False) -> tuple:
    """解析起卦时刻（含 --hour 覆盖与早晚子时），返回 (年, 月, 日, 时, 分, zi_info)。

    分只用于报告里"起卦时刻"的呈现：干支以时辰为单位，分钟不参与推演。
    --hour 覆盖小时时，分钟随之归零（否则会印出"覆盖后的小时 + 原分钟"这种
    并不存在的时刻）。

    子时口径（2026-10-09 修 G）：旧代码 `except TypeError` 兜底把
    `zi_hour_type=` kwarg 调用静默吞回默认口径——engine_calendar.handle_zi_hour
    当时根本没有该参数，early/late 旗标全部无效（SKILL.md 明禁的静默替代）。
    现签名真实支持，兜底删除：再出 TypeError 就直接炸，不允许就地降级。
    --distinguish-zi-hour 只启用夜子/晨子记录，口径仍为默认（当日换日）；
    欲采 23 点换日一派必须显式 --zi-hour-type late。
    """
    if datetime_str:
        dt = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M")
    else:
        now = datetime.now()
        dt = datetime(now.year, now.month, now.day, now.hour, now.minute)

    if hour is not None:
        hh, minute = hour, 0
    else:
        hh, minute = dt.hour, dt.minute
    year, month, day = dt.year, dt.month, dt.day

    zi_info = None
    if zi_hour_type or distinguish_zi_hour:
        zi_info = engine.handle_zi_hour(
            hh, minute, year, month, day, zi_hour_type=zi_hour_type)
        if zi_info is not None:
            year = zi_info["day_year"]
            month = zi_info["day_month"]
            day = zi_info["day_day"]
    return year, month, day, hh, minute, zi_info


def chart(mode: str, question: str, *, datetime_str: str | None = None,
          numbers: str | None = None, yao: str | None = None, seed: int | None = None,
          year: int | None = None, month: int | None = None, day: int | None = None,
          hour: int | None = None, longitude: float | None = None,
          distinguish_zi_hour: bool = False, zi_hour_type: str | None = None,
          boundary: str | None = None, certainty: str | None = None,
          tz: str | None = None, utc_offset_min: int | None = None) -> dict:
    """四段契约 chart：起卦 → 排盘 JSON。

    参数与 `engine/_core.py` 对齐：mode ∈ coin|time|number|manual。
    """
    # 子时口径：--zi-hour-type 是唯一能改日柱的旗标（late=23点换日、early=00点换日）；
    # --distinguish-zi-hour 只记录夜子/晨子，不改口径（旧代码把它映射成 "late"，
    # 等于默认启用换日派，与 engine_calendar 文档「不默认生效」直接矛盾，已纠）。
    zi_type = zi_hour_type

    # 入参一致性（批次 816）：--yao 只在 manual 模式生效；非 manual 给出 --yao 属
    # 入参矛盾，必须显式拒绝 rc=2，不许静默忽略；manual 缺 --yao 必须给中文报错，
    # 不许裸抛 AttributeError（ValueError 落到 main → _fail rc=2）。
    if mode != "manual" and yao is not None:
        raise ValueError("--yao 只在 --mode manual 下生效；coin/time/number 模式请去掉 --yao")
    if mode != "number" and numbers is not None:
        raise ValueError("--numbers 只在 --mode number 下生效")
    if mode != "coin" and seed is not None:
        raise ValueError(f"--mode {mode} 不接受 --seed，随机种子仅用于 coin")
    if mode == "manual" and yao is None:
        raise ValueError('--mode manual 需要 --yao "v1,...,v6"（初爻至上爻）')

    # 时间模式：显式年月日时优先，否则解析 datetime_str
    if mode == "time" and year is not None and month is not None and day is not None:
        yy, mm, dd, hh = year, month, day, hour if hour is not None else 12
        minute = 0
        _zi = engine.handle_zi_hour(hh, minute, yy, mm, dd,
                                    zi_hour_type=zi_type) if (
            zi_type or distinguish_zi_hour) else None
        if _zi is not None:
            yy, mm, dd = _zi["day_year"], _zi["day_month"], _zi["day_day"]
    else:
        yy, mm, dd, hh, minute, _zi = _resolve_moment(
            datetime_str, hour, zi_type, distinguish_zi_hour)

    # C1 双轴时区归一：年／月柱／月建走 instant 轴（物理瞬间折北京墙钟，与节气表
    # 同轴线比较）；日／时柱走 local 轴（出生地标准时，扣 DST）。无 --tz／
    # --utc-offset 时回退旧单轴口径，默认路径柱位零漂移。
    instant_dt = local_dt = None
    if tz is not None and utc_offset_min is not None:
        raise ValueError("--tz 与 --utc-offset 不得同时给出（时区口径二选一）")
    if tz is not None or utc_offset_min is not None:
        from time_tz import resolve_offset_pair, resolve_wall_pair, resolve_zone
        wall = datetime(yy, mm, dd, hh, minute)
        if tz is not None:
            try:
                zi = resolve_zone(tz)
            except Exception as exc:
                raise ValueError(f"未知 IANA 时区名 {tz!r}：{exc}") from exc
            pair = resolve_wall_pair(wall, zi)
            basis = "local_civilian+tz"
        else:
            offset_min = int(round(float(utc_offset_min)))
            if not (-720 <= offset_min <= 840):
                raise ValueError("--utc-offset 分钟须在 -720…840 之间（东经为正）")
            pair = resolve_offset_pair(wall, offset_min)
            basis = "local_standard_offset"
        instant_dt = pair["beijing_wall"]
        local_dt = pair["local_standard"]
        notices = []
        if pair["dst_min"] > 0:
            notices.append("dst_normalized")
        fold = pair.get("fold_state")
        if fold:
            # 钟面落在 DST 切换处（重复／不存在）：仍按 fold=0 取值，但两候选如实登记
            notices.append("dst_wall_ambiguous")
        time_meta = {
            "time_basis": basis,
            "time_base": {
                "tz": tz,
                "utcoffset_min": pair["utcoffset_min"],
                "dst_min": pair["dst_min"],
                "standard_offset_min": pair["standard_offset_min"],
                "instant_utc": pair["utc_instant"].strftime("%Y-%m-%d %H:%M:%S"),
                "local_standard_datetime": pair["local_standard"].strftime("%Y-%m-%d %H:%M"),
                "instant_beijing_datetime": pair["beijing_wall"].strftime("%Y-%m-%d %H:%M"),
            },
            "notice": notices,
        }
        if fold:
            time_meta["time_base"]["dst_fold"] = fold
    else:
        time_meta = {
            "time_basis": "assumed_asia_shanghai",
            "time_base": {"tz": None, "utcoffset_min": None, "dst_min": None,
                          "standard_offset_min": None, "instant_utc": None,
                          "local_standard_datetime": None, "instant_beijing_datetime": None},
            "notice": ["assumed_tz_cn"],
        }

    if mode == "coin":
        # coin_toss() 自身即摇满六爻、返回 6 个爻值；外面再套一层 range(6) 会把
        # 6 个子列表当成 6 个爻值，`val in (6, 9)` 恒 False → 恒阴、恒坤、永无动爻。
        # 2026-10-25 实测：连续五次铜钱起卦全部得「坤」，静卦无动，起卦彻底失效。
        rng = engine.random.Random(seed) if seed is not None else None
        yao_values = coin_toss(rng)
    elif mode == "time":
        # 四段契约 chart 段的时间起卦必须走梅花易数时间算法；早期实现里本分支缺失，
        # mode="time" 落到下面 coin 兜底，导致同一时刻两次起卦得不同卦（实测 小畜/谦）。
        yao_values = engine.time_based_hexagram(yy, mm, dd, hh)
    elif mode == "number":
        if not numbers:
            raise ValueError("--mode number 需要 --numbers \"a,b,c\"")
        fields = numbers.replace("，", ",").split(",")
        if len(fields) != 3 or not all(x.strip().removeprefix("-").isdecimal() for x in fields):
            raise ValueError("--numbers 需要三个数字，用逗号分隔")
        parts = [int(x) for x in fields]
        if any(p <= 0 for p in parts):
            raise ValueError("--numbers 三个数字都须为正整数（不接受 0 或负数）")
        yao_values = engine.number_based_hexagram(*parts)
    elif mode == "manual":
        yao_values = _parse_yao_values(yao)
    else:
        raise ValueError(f"未知起卦方式：{mode}（可用 coin/time/number/manual）")

    resolved_certainty = certainty or ("branch" if hour is not None else "minute")
    result = build_hexagram_result(
        yao_values, question, mode, yy, mm, dd, hh, minute=minute,
        boundary=boundary, certainty=resolved_certainty,
        instant_dt=instant_dt, local_dt=local_dt, time_meta=time_meta,
    )

    # 早晚子时信息（与引擎 main 一致地挂到 enhancements）
    if _zi is not None:
        result.setdefault("enhancements", {})["zi_hour_handling"] = {
            k: (v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else v)
            for k, v in _zi.items()
        }

    # 经典增强分析（advanced_analysis）不在本段产出：其 summary/comment/meaning
    # 含吉凶断语，属 analyze/narrate 层素材（CONTRACT §一 chart 禁吉凶措辞）。
    # analyze 段的 thinking_chain.run_thinking_chain 检测到 advanced_analysis
    # 缺失时会自行调 enhance_reading，产出的字段与消费链与此前完全一致。

    return result


class _OnceAction(argparse.Action):
    """单值旗标只接受一次：重复给出即报错 rc=2（parser.error），不再静默取后者。"""

    def __call__(self, parser, namespace, values, option_string=None):
        seen = getattr(parser, "_once_seen", None)
        if seen is None:
            seen = set()
            parser._once_seen = seen
        if self.dest in seen:
            parser.error(f"参数 {option_string or self.dest} 重复指定：该参数只能给出一次")
        seen.add(self.dest)
        setattr(namespace, self.dest, values)


def _fail(msg: str) -> int:
    print(f"× {msg}", file=sys.stderr)
    return 2


def main() -> int:
    ap = argparse.ArgumentParser(description="六爻纳甲起卦（chart 段）")
    ap.add_argument("--mode", choices=["coin", "time", "number", "manual"],
                    default="coin", action=_OnceAction, help="起卦方式（缺省 coin）")
    ap.add_argument("--question", default="", action=_OnceAction, help="求测问题")
    ap.add_argument("--datetime", action=_OnceAction,
                    help='时间起卦的指定时间，格式: "YYYY-MM-DD HH:MM"')
    ap.add_argument("--numbers", action=_OnceAction,
                    help='数字起卦的三个数字，格式: "a,b,c"')
    ap.add_argument("--yao", action=_OnceAction,
                    help='手动指定的6个爻值，格式: "v1,...,v6"')
    ap.add_argument("--seed", type=int, default=None, action=_OnceAction,
                    help="随机种子，用于可复现的铜钱摇卦")
    ap.add_argument("--longitude", type=float, default=None, action=_OnceAction,
                    help="记录经度参数；当前不做真太阳时换算，盘面按北京时间推算")
    ap.add_argument("--hour", type=int, default=None, action=_OnceAction,
                    help="手动指定小时(0-23)，覆盖 --datetime")
    ap.add_argument("--distinguish-zi-hour", action="store_true",
                    help="记录夜子/晨子信息（日柱口径仍为默认：当日换日，不换日）")
    ap.add_argument("--zi-hour-type", choices=["early", "late"], default=None, action=_OnceAction,
                    help="子时换日口径：late=23:00 换日（夜子时日柱取翌日）；"
                         "early=00:00 换日（与默认口径日柱相同）。不指定则不启用流派切换")
    ap.add_argument("--boundary", choices=["instant", "day"], default=None,
                    action=_OnceAction,
                    help="交节分柱口径：instant（默认，按交节瞬间分柱）／day（交节日整日切换，"
                         "无古籍明文、属软件惯例，发 boundary_day_no_source 告警）")
    ap.add_argument("--tz", action=_OnceAction,
                    help="IANA 时区名（例 Asia/Shanghai、America/New_York）；按历史规则扣除 "
                         "DST 后归一到标准时；年／月柱按物理瞬间、日／时柱按当地标准时。"
                         "不得与 --utc-offset 同给")
    ap.add_argument("--utc-offset", type=float, default=None, action=_OnceAction,
                    help="标准时偏移分钟（东经为正，不含夏令时 DST）；与 --tz 二选一")
    ap.add_argument("-o", "--out", type=Path, action=_OnceAction,
                    help="写出 chart JSON（缺省打印 stdout）")
    args = ap.parse_args()

    try:
        result = chart(
            args.mode, args.question,
            datetime_str=args.datetime, numbers=args.numbers, yao=args.yao,
            seed=args.seed, longitude=args.longitude, hour=args.hour,
            distinguish_zi_hour=args.distinguish_zi_hour, zi_hour_type=args.zi_hour_type,
            boundary=args.boundary, tz=args.tz, utc_offset_min=args.utc_offset,
        )
    except ValueError as exc:
        return _fail(f"入参不合法：{exc}；请核对起卦方式、爻值/数字格式与时辰参数")
    text = json.dumps(result, ensure_ascii=False, indent=2, default=str)
    try:
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        else:
            print(text)
    except OSError as exc:
        return _fail(f"写出失败：{args.out}：{exc.strerror or exc}；目标目录只读或不可写时，请改用 -o 指定可写路径")
    return 0


if __name__ == "__main__":
    sys.exit(main())
