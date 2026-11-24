# -*- coding: utf-8 -*-
"""真太阳时（apparent solar time）校正：NOAA 截断公式，纯离线、纯机械。

仅在用户显式请求且同时给出合法经度与时区偏移时启用；默认盘面仍用民用时间，
本模块不得在默认路径被静默调用。

口径（NOAA Solar Position Calculator 截断算法）：

- 标准经线 = 民用标准时偏移（小时）× 15°；
- 经度差分钟 = 4 × (经度 − 标准经线)，东经为正、西经为负；
- 均时差 EoT（分钟， apparent − mean）：
  B = 360/365 × (年积日 − 81)（度）
  EoT = 9.87·sin(2B) − 7.53·cos(B) − 1.5·sin(B)
- 地方平时 = 民用时间 + 经度差；真太阳时 = 地方平时 + EoT。

近似误差量级：截断公式对每日 EoT 的典型偏差约 ±0.5 分钟；锚点校验允许 ±1.5 分钟。
不解析 IANA 历史夏令时：``utc_offset`` 必须是出生当时适用的标准时偏移（小时，东经为正）。
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timedelta

SOURCE_URL = "https://gml.noaa.gov/grad/solcalc/azel.html"
ALGORITHM = "noaa-truncated-eot-v1"

LONGITUDE_RANGE = (-180.0, 180.0)
OFFSET_RANGE = (-12.0, 14.0)


class SolarTimeError(ValueError):
    """真太阳时入参不可用；``code`` 供上层点名与机读回执。"""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def equation_of_time_min(dt: datetime) -> float:
    """均时差（分钟，apparent − mean）。年积日按民用日期，不跨时区换算。"""
    n = dt.timetuple().tm_yday
    b = math.radians(360.0 / 365.0 * (n - 81))
    return 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)


@dataclass
class ApparentSolarTime:
    utc_offset: float
    standard_offset_min: float
    standard_meridian_deg: float
    longitude: float
    longitude_diff_min: float
    equation_of_time_min: float
    local_mean_dt: datetime
    apparent_dt: datetime
    day_crossed: bool
    algorithm: str
    source: str

    def as_dict(self) -> dict:
        return {
            "enabled": True,
            "utc_offset": self.utc_offset,
            "standard_offset_min": round(self.standard_offset_min, 1),
            "standard_meridian_deg": round(self.standard_meridian_deg, 4),
            "longitude": self.longitude,
            "longitude_diff_min": round(self.longitude_diff_min, 4),
            "equation_of_time_min": round(self.equation_of_time_min, 4),
            "local_mean_time": self.local_mean_dt.strftime("%Y-%m-%d %H:%M"),
            "apparent_solar_time": self.apparent_dt.strftime("%Y-%m-%d %H:%M"),
            "day_crossed": self.day_crossed,
            "algorithm": self.algorithm,
            "source": self.source,
        }


def _check_range(value: float, low: float, high: float, code: str, label: str) -> float:
    if value is None or math.isnan(value):
        raise SolarTimeError(code, f"{label} 缺失")
    if not (low <= value <= high):
        raise SolarTimeError(code, f"{label} {value} 越出范围 [{low}, {high}]")
    return value


def compute_apparent(civil_dt: datetime, longitude: float, utc_offset: float) -> ApparentSolarTime:
    """民用时刻 → 真太阳时；入参不合法抛 :class:`SolarTimeError`。"""
    lon = _check_range(longitude, *LONGITUDE_RANGE, "SUN_BAD_LONGITUDE", "经度")
    off = _check_range(utc_offset, *OFFSET_RANGE, "SUN_BAD_OFFSET", "时区偏移")

    standard_meridian = off * 15.0
    longitude_diff = 4.0 * (lon - standard_meridian)
    eot = equation_of_time_min(civil_dt)
    local_mean = civil_dt + timedelta(minutes=longitude_diff)
    apparent = local_mean + timedelta(minutes=eot)

    return ApparentSolarTime(
        utc_offset=off,
        standard_offset_min=off * 60.0,
        standard_meridian_deg=standard_meridian,
        longitude=lon,
        longitude_diff_min=longitude_diff,
        equation_of_time_min=eot,
        local_mean_dt=local_mean,
        apparent_dt=apparent,
        day_crossed=apparent.date() != civil_dt.date(),
        algorithm=ALGORITHM,
        source=SOURCE_URL,
    )
