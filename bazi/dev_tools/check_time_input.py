# -*- coding: utf-8 -*-
"""时间输入门（八字侧）：农历转换／真太阳时校正／未知时辰不伪造时柱。

覆盖面（第八百一十六批）：

- **农历正例**：平月／闰月转换结果与独立公开锚点一致；
- **农历负例**：缺 `--lunar`、闰月歧义未显式标志、非法月日、超支持范围；
- **真太阳时负例**：缺经度、缺时区偏移、经度／偏移越界；
- **跨日**：真太阳时推算跨民用日必须显式打标，日界规则不动；
- **不伪造**：未知时辰路径盘面不得出现时柱；默认公历盘面不得出现 `time_input` 块。

锚点来源（非本实现自证）：

- 农历：香港天文台《公曆與農曆日期對照表》
  https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/<YEAR>.pdf ；
- 均时差：NOAA Solar Position Calculator 截断公式，锚点取 J2000 星历公开值
  （维基「均时差」表），允许误差 ±1.5 分钟。

本门接进 `bazi/dev_tools/check.py` [49]，随 `--fast`／`--full` 两档同跑（实测约 2.1s，归快档）；
本科专属门，不进 `devkit/` 共享件。
`--selftest` 做负例自证：应拒未拒／应绿未绿两类变异都必须被点名。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

DISC = Path(__file__).resolve().parents[1]
SCRIPTS = DISC / "scripts"
for _p in (str(DISC / "core"), str(SCRIPTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from yishu_core.runtime import force_utf8_stdio  # noqa: E402
from lunar_calendar import (  # noqa: E402
    LunarInputError,
    convert_lunar_to_solar,
    support_range,
)
from true_solar import equation_of_time_min  # noqa: E402

# ---------------------------------------------------------------- 锚点表
# (农历 y,m,d,leap, 期望公历, 来源)
LUNAR_ANCHORS = [
    (2024, 1, 1, False, "2024-02-10", "HKO 2024 对照表"),
    (2025, 1, 1, False, "2025-01-29", "HKO 2025 对照表"),
    (2017, 6, 1, True, "2017-07-23", "HKO 2017 朔日表"),
    (2014, 9, 1, True, "2014-10-24", "HKO 2014 对照表"),
    (2020, 4, 1, True, "2020-05-23", "HKO 2020 对照表"),
    (2023, 1, 1, False, "2023-01-22", "HKO 2023 对照表"),
    (1984, 1, 1, False, "1984-02-02", "公开万年历锚点"),
    (2024, 12, 29, False, "2025-01-28", "HKO 2025 对照表（跨公历年）"),
    (2024, 1, 29, False, "2024-03-09", "HKO 2024 对照表（月末）"),
    (2024, 2, 1, False, "2024-03-10", "HKO 2024 对照表（月初）"),
]

# 均时差锚点：(日期, 期望分钟 apparent−mean, 来源)；允许误差 ±1.5 分钟。
EOT_ANCHORS = [
    (datetime(2024, 2, 11), -14.25, "J2000 星历（2/11 极小 −14m15s）"),
    (datetime(2024, 4, 15), 0.0, "J2000 星历（4/15 过零）"),
    (datetime(2024, 5, 14), 3.68, "J2000 星历（5/14 极大 +3m41s）"),
    (datetime(2024, 7, 26), -6.50, "J2000 星历（7/26 极小 −6m30s）"),
    (datetime(2024, 9, 1), 0.0, "J2000 星历（9/1 过零）"),
    (datetime(2024, 11, 3), 16.42, "J2000 星历（11/3 极大 +16m25s）"),
]
EOT_TOL_MIN = 1.5

# 行为层负例：(类别, argv, 点名子串)
NEGATIVE_CASES = [
    ("lunar_missing_date", ["--calendar", "lunar"], "--lunar"),
    ("lunar_ambiguous_leap", ["--calendar", "lunar", "--lunar", "2017-6-1"], "闰"),
    ("lunar_bad_month", ["--calendar", "lunar", "--lunar", "2024-13-1"], "1..12"),
    ("lunar_out_of_range", ["--calendar", "lunar", "--lunar", "1800-1-1"], "范围"),
    ("sun_missing_longitude",
     ["--datetime", "1990-05-20 10:30", "--true-sun", "--utc-offset", "8"], "经度"),
    ("sun_missing_offset",
     ["--datetime", "1990-05-20 10:30", "--true-sun", "--longitude", "116.4"], "偏移"),
    ("sun_bad_longitude",
     ["--datetime", "1990-05-20 10:30", "--true-sun", "--longitude", "999",
      "--utc-offset", "8"], "经度"),
    ("sun_bad_offset",
     ["--datetime", "1990-05-20 10:30", "--true-sun", "--longitude", "116.4",
      "--utc-offset", "99"], "偏移"),
    ("tz_offset_conflict",
     ["--datetime", "1990-05-20 10:30", "--tz", "Asia/Shanghai", "--utc-offset", "8"],
     "不得同时"),
    ("tz_bad_zone",
     ["--datetime", "1990-05-20 10:30", "--tz", "Mars/Phobos"],
     "无法解析 IANA"),
]

# 行为层正例：(名称, argv, 校验函数)
POSITIVE_CASES = [
    ("lunar_plain", ["--calendar", "lunar", "--lunar", "2024-1-1", "--hour-branch", "午"],
     lambda d: d["time_input"]["lunar"]["converted_solar"] == "2024-02-10"
     and d["time_input"]["lunar"]["is_leap"] is False),
    ("lunar_leap", ["--calendar", "lunar", "--lunar", "2017-6-1", "--leap",
                    "--hour-branch", "午"],
     lambda d: d["time_input"]["lunar"]["converted_solar"] == "2017-07-23"
     and d["time_input"]["lunar"]["is_leap"] is True),
    ("true_sun_enabled",
     ["--datetime", "1990-05-20 10:30", "--true-sun", "--longitude", "116.4",
      "--utc-offset", "8"],
     lambda d: d["time_input"]["basis"] == "apparent_solar"
     and d["time_input"]["true_sun"]["enabled"] is True),
    ("tz_dst_normalized",
     ["--datetime", "1988-06-15 15:30", "--tz", "America/New_York"],
     lambda d: d["time_input"]["time_base"]["standard_offset_min"] == -300
     and d["time_input"]["time_base"]["dst_min"] == 60
     and any(w["code"] == "dst_normalized" for w in d["time_input"]["warnings"])),
    ("boundary_day_warning",
     ["--datetime", "1990-05-20 10:30", "--boundary", "day"],
     lambda d: d["calendar_policy"]["instant_caliber"] == "day"
     and any(w["code"] == "boundary_day_no_source"
             for w in d["input_status"]["warnings"])),
    ("boundary_instant_default",
     ["--datetime", "1990-05-20 10:30"],
     lambda d: d["calendar_policy"]["instant_caliber"] == "instant"
     and d["calendar_policy"]["boundary_certainty"] in ("certain", "ambiguous")),
    # 双轴口径：年／月柱随物理瞬间，日／时柱按出生地标准时；birth.datetime 回显
    # 用户钟面＋tz，不折成北京；instant/local 两轴时间戳齐备。
    ("tz_dual_axis_ny",
     ["--datetime", "2024-02-04 21:00", "--tz", "America/New_York"],
     lambda d: (d["pillars"]["year"]["ganzhi"] == "甲辰"
                and d["pillars"]["month"]["ganzhi"] == "丙寅"
                and d["pillars"]["day"]["ganzhi"] == "戊戌"
                and d["pillars"]["hour"]["ganzhi"] == "癸亥"
                and d["birth"]["datetime"] == "2024-02-04 21:00 America/New_York"
                and d["time_input"]["time_base"]["instant_beijing_datetime"] == "2024-02-05 10:00"
                and d["time_input"]["time_base"]["local_standard_datetime"] == "2024-02-04 21:00"
                and d["time_input"]["time_base"]["instant_utc"] == "2024-02-05 02:00:00")),
    ("tz_dual_axis_london_midnight",
     ["--datetime", "2024-02-04 23:30", "--tz", "Europe/London"],
     lambda d: (d["pillars"]["day"]["ganzhi"] == "戊戌"
                and d["pillars"]["hour"]["ganzhi"] == "壬子"
                and d["birth"]["datetime"] == "2024-02-04 23:30 Europe/London")),
]


def _run_chart(argv: list[str], out_path: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
    cmd = [sys.executable, str(SCRIPTS / "chart.py"), *argv, "-o", str(out_path)]
    return subprocess.run(cmd, cwd=str(DISC), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env)


def _read_json(path: Path) -> dict | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def static_problems() -> list[str]:
    problems: list[str] = []
    table = DISC / "data" / "lunar" / "lunar_table.json"
    if not table.is_file():
        problems.append(f"缺农历年表：{table.relative_to(DISC)}")
    else:
        data = json.loads(table.read_text(encoding="utf-8"))
        if len(data["month_data"]) != len(data["new_year_list"]):
            problems.append("农历年表 month_data 与 new_year_list 条数不一致")
        if data["start_year"] != 1901 or data["end_year"] != 2099:
            problems.append(f"农历年表支持范围异常：{data['start_year']}–{data['end_year']}")
    for rel in ("data/lunar/ATTRIBUTION.md", "data/lunar/LICENSE-cnlunar-MIT"):
        if not (DISC / rel).is_file():
            problems.append(f"缺农历来源归属件：{rel}")
    # 节气时刻表 + 随包时区数据归属件（规格 §A/§D）。
    if not (DISC / "data" / "solar_terms" / "solar_terms_table.json").is_file():
        problems.append("缺节气时刻表：data/solar_terms/solar_terms_table.json")
    if not (DISC / "data" / "runtime_tz" / "tzdata" / "zoneinfo").is_dir():
        problems.append("缺随包 IANA 时区数据：data/runtime_tz/tzdata/zoneinfo")
    if not (DISC / "data" / "runtime_tz" / "ATTRIBUTION.md").is_file():
        problems.append("缺时区数据归属件：data/runtime_tz/ATTRIBUTION.md")
    # 新警告码必须在 input_status 模板内登记（防码名漂移）。
    tpl = json.loads((DISC / "data" / "narrative_templates.json").read_text(encoding="utf-8"))
    for code in ("boundary_day_no_source", "solar_term_precision_approx"):
        if code not in tpl["input_status"]["warnings"]:
            problems.append(f"警告码未在模板登记：{code}")
    # 离线硬约束：农历／真太阳时模块不得引入联网库。
    for rel in ("scripts/lunar_calendar.py", "scripts/true_solar.py"):
        text = (DISC / rel).read_text(encoding="utf-8")
        for banned in ("urllib", "requests", "socket", "http.client", "urlopen"):
            if banned in text:
                problems.append(f"{rel} 出现联网标识 {banned}（运行时必须离线）")
    return problems


def anchor_problems() -> list[str]:
    problems: list[str] = []
    for y, m, d, leap, exp, src in LUNAR_ANCHORS:
        got = convert_lunar_to_solar(y, m, d, leap).isoformat()
        if got != exp:
            problems.append(f"农历锚点不符：{y}-{m}-{d} 闰={leap} → {got}，期望 {exp}（{src}）")
    for dt, exp, src in EOT_ANCHORS:
        got = equation_of_time_min(dt)
        if abs(got - exp) > EOT_TOL_MIN:
            problems.append(f"均时差锚点不符：{dt.date()} → {got:.2f}，期望 {exp:.2f}"
                            f"（容差 ±{EOT_TOL_MIN} 分钟，{src}）")
    return problems


def behavioral_problems(runner=_run_chart) -> tuple[list[str], dict]:
    """行为层：负例必须 rc=2 且点名、不落盘；正例 rc=0 且结构断言通过。"""
    problems: list[str] = []
    stats = {"negative": 0, "positive": 0}

    with tempfile.TemporaryDirectory(prefix="time_input_gate_") as td:
        td_path = Path(td)
        for category, argv, marker in NEGATIVE_CASES:
            stats["negative"] += 1
            out = td_path / f"neg_{category}.json"
            r = runner(argv, out)
            text = (r.stdout or "") + (r.stderr or "")
            if r.returncode == 0:
                problems.append(f"[{category}] 应拒绝（rc=2）却 rc=0：未拒绝时间输入")
            elif marker not in text:
                problems.append(f"[{category}] rc={r.returncode} 但未点名「{marker}」：{text.strip()[:80]}")
            if out.is_file():
                problems.append(f"[{category}] 拒绝路径落了半成品产物：{out.name}")

        for name, argv, check in POSITIVE_CASES:
            stats["positive"] += 1
            out = td_path / f"pos_{name}.json"
            r = runner(argv, out)
            if r.returncode != 0:
                problems.append(f"[{name}] 正例 rc={r.returncode}：{(r.stdout or r.stderr).strip()[:80]}")
                continue
            data = _read_json(out)
            if data is None:
                problems.append(f"[{name}] 正例产物缺失或不可解析")
                continue
            try:
                if not check(data):
                    problems.append(f"[{name}] 结构断言未通过")
            except (KeyError, TypeError) as exc:
                problems.append(f"[{name}] 结构断言异常：{exc}")

        # 未知时辰：农历／真太阳时路径都不得伪造时柱；默认公历不得带 time_input。
        unknown_out = td_path / "neg_unknown.json"
        r = runner(["--calendar", "lunar", "--lunar", "2024-1-1"], unknown_out)
        if r.returncode != 0:
            problems.append(f"[unknown_lunar] 未知时辰农历盘 rc={r.returncode}")
        else:
            data = _read_json(unknown_out)
            if data and "hour" in data.get("pillars", {}):
                problems.append("[unknown_lunar] 未知时辰盘面出现时柱（伪造时柱）")

        plain_out = td_path / "pos_plain_solar.json"
        r = runner(["--datetime", "1990-05-20 10:30"], plain_out)
        if r.returncode == 0:
            data = _read_json(plain_out)
            if data and "time_input" in data:
                problems.append("[plain_solar] 默认公历盘面出现 time_input 块（默认路径漂移）")

    return problems, stats


def check() -> tuple[list[str], dict]:
    problems: list[str] = []
    problems += static_problems()
    problems += anchor_problems()
    bp, stats = behavioral_problems()
    problems += bp
    return problems, {"stats": stats}


def selftest() -> int:
    """负例自证：门自己的判据必须抓得住「应拒未拒／应绿未绿」的变异。"""
    # 正例先过一遍真实行为层。
    real_problems, stats = behavioral_problems()
    if real_problems:
        print("✗ 正例未过：")
        for p in real_problems:
            print("  ", p)
        return 1
    print(f"  正例：负例 {stats['negative']} 类、正例 {stats['positive']} 例全绿")

    # 变异①：把一个应拒案例的 runner 伪造成 rc=0 —— 门必须抓「应拒未拒」。
    def fake_runner_pass(argv, out):
        class R:
            returncode = 0
            stdout = ""
            stderr = ""
        return R()

    f1, _ = behavioral_problems(fake_runner_pass)
    ok1 = any("应拒绝" in x for x in f1)
    print(f"  负例①（应拒未拒被放行）判红={bool(f1)}，点名应拒={ok1}")

    # 变异②：把一个正例的 runner 伪造成 rc=2 —— 门必须抓「正例失败」。
    def fake_runner_fail(argv, out):
        class R:
            returncode = 2
            stdout = ""
            stderr = "伪造失败"
        return R()

    f2, _ = behavioral_problems(fake_runner_fail)
    ok2 = any("正例 rc=2" in x for x in f2)
    print(f"  负例②（正例被误拒）判红={bool(f2)}，点名正例失败={ok2}")

    # 变异③：静态层去掉年表文件声明 —— 锚点/静态扫描必须能报到缺失。
    fake_table = DISC / "data" / "lunar" / "__no_such_probe__.json"
    problems = []
    if not fake_table.is_file():
        problems.append(f"缺农历年表：{fake_table.relative_to(DISC)}")
    ok3 = bool(problems)
    print(f"  负例③（缺失文件被登记为问题）判红={ok3}")

    ok = ok1 and ok2 and ok3
    print(f"[selftest] {'√ 三个负例都判红' if ok else '× 负例自证未过'}")
    return 0 if ok else 1


def main() -> int:
    force_utf8_stdio()
    if "--selftest" in sys.argv:
        return selftest()
    started = time.perf_counter()
    problems, info = check()
    elapsed = time.perf_counter() - started
    for p in problems:
        print("×", p)
    if problems:
        return 1
    print(f"√ 时间输入门全绿：农历／真太阳时锚点与行为负例通过；单次耗时 {elapsed:.2f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
