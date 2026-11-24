# -*- coding: utf-8 -*-
"""二十四节气精确时刻表生成器（`data/solar_terms/solar_terms_table.json` 唯一构建入口）。

口径
----
- 覆盖 1900-01-01 … 2100-12-31（201 年 × 24 = 4,824 条）；两端各留一年缓冲，
  供 1 月初的月柱回查上一年冬至／小寒。
- 时刻：北京时间（UTC+8，naive datetime），整秒。主源 sxtwl 2.0.7（寿星天文历族
  C++ 历算，VSOP87 精算 + ΔT），校核源 lunar-python 1.4.9（独立 Java/Python 历算
  实现，自带 ΔT 表）。两源内部均已含 ΔT 修正，本器不再做 ΔT→UT 换算。
- 本器只取两源的事实性交节时刻，不复制其推演／神煞／宜忌代码。

模式
----
    python dev_tools/gen_solar_terms.py            # dry-run：重算并自检，不写盘
    python dev_tools/gen_solar_terms.py --write    # 重生成数据表（确定性，逐字节可复现）
    python dev_tools/gen_solar_terms.py --check     # 在盘表 ↔ 重算结果逐项对拍

依赖：sxtwl、lunar-python 须装在运行解释器环境（本机隔离 CPython 3.11 venv）。
缺包时明确报错并以退出码 2 结束，不静默降级、不用本仓内核自算结果回填。

退出码：0 通过；1 自检／对拍不一致；2 用法错误或缺依赖。
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

# 控制台编码守卫：GBK/cp936 控制台下本器的中文输出会退化成乱码字节（rc 仍为 0，只有这条管得住）。
# 位置在 __future__ 之后、其余语句之前；import 期解释器告警仍需调用方 PYTHONUTF8=1 才能全拦。
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 扁平化后脚本位于 <学科根>/dev_tools/；学科根=bazi（parents[1]）。
DISC = Path(__file__).resolve().parents[1]
TABLE_DIR = DISC / "data" / "solar_terms"
TABLE_JSON = TABLE_DIR / "solar_terms_table.json"

YEAR_START, YEAR_END = 1900, 2100
EXPECTED_ENTRIES = 24 * (YEAR_END - YEAR_START + 1)

# 年内时序（索引即表内 index）：小寒 → 大寒 → … → 冬至。
TERM_ORDER = ["小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏",
              "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分",
              "寒露", "霜降", "立冬", "小雪", "大雪", "冬至"]

# 条目数组列序（紧凑表；位置 i 即 index i，与 term_order[i] 对应）。
ENTRY_FIELDS = ["index", "name", "instant", "ab_diff_sec"]

# sxtwl jqIndex → 节气名（与该包 jqmc 索引一致）。
_JQ_INDEX_NAME = {0: "冬至", 1: "小寒", 2: "大寒", 3: "立春", 4: "雨水", 5: "惊蛰",
                  6: "春分", 7: "清明", 8: "谷雨", 9: "立夏", 10: "小满", 11: "芒种",
                  12: "夏至", 13: "小暑", 14: "大暑", 15: "立秋", 16: "处暑", 17: "白露",
                  18: "秋分", 19: "寒露", 20: "霜降", 21: "立冬", 22: "小雪", 23: "大雪"}

# lunar-python 节气代码 → 节气名。
_CODE2CN = {"DONG_ZHI": "冬至", "XIAO_HAN": "小寒", "DA_HAN": "大寒", "LI_CHUN": "立春",
            "YU_SHUI": "雨水", "JING_ZHE": "惊蛰", "CHUN_FEN": "春分", "QING_MING": "清明",
            "GU_YU": "谷雨", "LI_XIA": "立夏", "XIAO_MAN": "小满", "MANG_ZHONG": "芒种",
            "XIA_ZHI": "夏至", "XIAO_SHU": "小暑", "DA_SHU": "大暑", "LI_QIU": "立秋",
            "CHU_SHU": "处暑", "BAI_LU": "白露", "QIU_FEN": "秋分", "HAN_LU": "寒露",
            "SHUANG_JIANG": "霜降", "LI_DONG": "立冬", "XIAO_XUE": "小雪", "DA_XUE": "大雪"}

INSTANT_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")


def _load_sources():
    """懒加载第三方历算包；缺包时退出码 2（--help 路径不触发本函数，3.13 裸解释器可用）。"""
    try:
        import sxtwl  # type: ignore
        from lunar_python import Solar  # type: ignore
    except ImportError as exc:
        print(f"× 缺少独立历算依赖（{exc}）。本器需要 sxtwl==2.0.7 与 "
              "lunar-python==1.4.9，请在隔离 CPython 3.11 venv 内安装后重跑"
              "（口径与许可见 data/solar_terms/ATTRIBUTION.md）。", file=sys.stderr)
        raise SystemExit(2)
    return sxtwl, Solar


def _sxtwl_year_map(sxtwl, year: int) -> dict[str, datetime]:
    """主源：该公历年内 24 节气的北京时刻（整秒，小数秒四舍五入，进位走 timedelta）。"""
    out: dict[str, datetime] = {}
    for y in (year - 1, year, year + 1):
        for j in sxtwl.getJieQiByYear(y):
            t = sxtwl.JD2DD(j.jd)
            base = datetime(int(t.Y), int(t.M), int(t.D), int(t.h), int(t.m), 0)
            base += timedelta(seconds=math.floor(float(t.s) + 0.5))
            if base.year == year:
                out[_JQ_INDEX_NAME[j.jqIndex]] = base
    return out


def _lunarpy_year_map(Solar, year: int) -> dict[str, datetime]:
    """校核源：该公历年内 24 节气的北京时刻（整秒）。"""
    solar = Solar.fromYmdHms(year, 6, 15, 12, 0, 0)
    table = solar.getLunar().getJieQiTable()
    out: dict[str, datetime] = {}
    for key, val in table.items():
        name = _CODE2CN.get(key, key)
        if name not in TERM_ORDER or val is None:
            continue
        dt = datetime.strptime(val.toYmdHms(), "%Y-%m-%d %H:%M:%S")
        if dt.year == year:
            out[name] = dt
    return out


def _metadata() -> dict:
    return {
        "schema": "yi-solar-terms-table/1",
        "timezone": "Asia/Shanghai",
        "utc_offset": "+08:00",
        "naive_datetime": True,
        "year_start": YEAR_START,
        "year_end": YEAR_END,
        "entry_count": EXPECTED_ENTRIES,
        "term_order": TERM_ORDER,
        "entry_fields": ENTRY_FIELDS,
        "primary_source": {
            "package": "sxtwl", "version": "2.0.7", "license": "BSD-3-Clause",
            "url": "https://github.com/yuangu/sxtwl_cpp",
            "role": "主判据：交节时刻取自该源北京民用时刻，小数秒四舍五入到整秒",
        },
        "check_source": {
            "package": "lunar-python", "version": "1.4.9", "license": "MIT",
            "url": "https://github.com/6tail/lunar-python",
            "role": "独立校核源；ab_diff_sec = 主源整秒 − 校核源整秒（秒，带符号）",
        },
        "caliber_note": (
            "时刻为北京时间（UTC+8）naive；两源内部已含 ΔT 修正，本表不再做 ΔT→UT 换算。"
            "跨源残差最大数十秒，源于两库 ΔT 表取值差异，属历书口径差，不代表时刻错误。"
        ),
    }


def build_payload() -> tuple[dict, dict]:
    """重算全表；返回 (payload, stats)。缺条／异常记入 stats['problems']。"""
    sxtwl, Solar = _load_sources()
    terms: dict[str, list[dict]] = {}
    problems: list[str] = []
    ab_diffs: list[int] = []

    for year in range(YEAR_START, YEAR_END + 1):
        amap = _sxtwl_year_map(sxtwl, year)
        bmap = _lunarpy_year_map(Solar, year)
        entries: list[dict] = []
        for index, name in enumerate(TERM_ORDER):
            ai, bi = amap.get(name), bmap.get(name)
            if ai is None:
                problems.append(f"{year} {name}：sxtwl 缺条")
            if bi is None:
                problems.append(f"{year} {name}：lunar-python 缺条")
            diff = round((ai - bi).total_seconds()) if ai is not None and bi is not None else None
            if ai is not None and bi is not None:
                ab_diffs.append(abs(diff))
            entries.append([
                index,
                name,
                ai.strftime("%Y-%m-%dT%H:%M:%S") if ai else "",
                diff,
            ])
        terms[str(year)] = entries

    payload = _metadata()
    payload["terms"] = terms
    stats = {"problems": problems, "ab_abs_sec": ab_diffs}
    return payload, stats


def structural_problems(payload: dict) -> list[str]:
    """不依赖第三方包的表内自检：结构、条数、时序、格式、年份归属。"""
    probs: list[str] = []
    if not isinstance(payload, dict):
        return ["顶层不是对象"]
    terms = payload.get("terms")
    if not isinstance(terms, dict):
        return ["缺 terms 对象"]

    want_years = [str(y) for y in range(YEAR_START, YEAR_END + 1)]
    got_years = sorted(terms.keys())
    if got_years != want_years:
        missing = sorted(set(want_years) - set(got_years))
        extra = sorted(set(got_years) - set(want_years))
        probs.append(f"年份键不符：缺 {missing[:5]}，多出 {extra[:5]}")

    total = 0
    for year_str, entries in terms.items():
        year = int(year_str)
        if not isinstance(entries, list) or len(entries) != 24:
            probs.append(f"{year_str}：条目数 {len(entries) if isinstance(entries, list) else '非列表'} ≠ 24")
            continue
        prev: datetime | None = None
        seen_instants: set[str] = set()
        for index, entry in enumerate(entries):
            if not isinstance(entry, list) or len(entry) != 4:
                probs.append(f"{year_str} 第 {index} 条：条目非四元数组 {entry!r}")
                continue
            e_idx, e_name, instant, diff = entry
            if e_idx != index or e_name != TERM_ORDER[index]:
                probs.append(f"{year_str} 第 {index} 条：index/name 与时序表不符")
            if not INSTANT_RE.match(instant):
                probs.append(f"{year_str} {e_name}：时刻格式非法 {instant!r}")
                continue
            dt = datetime.strptime(instant, "%Y-%m-%dT%H:%M:%S")
            if dt.year != year:
                probs.append(f"{year_str} {e_name}：时刻归属年份 {dt.year} ≠ {year}")
            if instant in seen_instants:
                probs.append(f"{year_str}：时刻重复 {instant}")
            seen_instants.add(instant)
            if prev is not None and dt <= prev:
                probs.append(f"{year_str} {e_name}：时刻未严格递增")
            prev = dt
            if not isinstance(diff, int):
                probs.append(f"{year_str} {e_name}：ab_diff_sec 非整数")
        total += len(entries)

    if total != EXPECTED_ENTRIES:
        probs.append(f"总条数 {total} ≠ {EXPECTED_ENTRIES}")
    return probs


def render_json(payload: dict) -> str:
    """确定性序列化：固定键序、紧凑分隔、UTF-8 直出中文、无时间戳。"""
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def _print_stats(payload: dict, stats: dict) -> None:
    diffs = stats["ab_abs_sec"]
    if diffs:
        diffs_sorted = sorted(diffs)
        n = len(diffs)
        median = diffs_sorted[n // 2] if n % 2 else (diffs_sorted[n // 2 - 1] + diffs_sorted[n // 2]) / 2
        print(f"条目 {n}；主源↔校核源绝对差：max={max(diffs)}s，"
              f"中位={median}s，平均={sum(diffs) / n:.2f}s")
    if stats["problems"]:
        print(f"× 源缺条/异常 {len(stats['problems'])} 条：")
        for p in stats["problems"][:10]:
            print("  · " + p)


def cmd_write() -> int:
    payload, stats = build_payload()
    probs = structural_problems(payload)
    if stats["problems"] or probs:
        for p in stats["problems"][:10] + probs[:10]:
            print("  × " + p, file=sys.stderr)
        print("× 自检未过，未写盘", file=sys.stderr)
        return 1
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    TABLE_JSON.write_text(render_json(payload), encoding="utf-8")
    _print_stats(payload, stats)
    print(f"√ 已写入 {TABLE_JSON.relative_to(DISC)}（{EXPECTED_ENTRIES} 条）")
    return 0


def cmd_check() -> int:
    if not TABLE_JSON.exists():
        print(f"× 在盘表不存在：{TABLE_JSON}", file=sys.stderr)
        return 1
    on_disk = json.loads(TABLE_JSON.read_text(encoding="utf-8"))
    probs = structural_problems(on_disk)
    if probs:
        for p in probs:
            print("  × " + p, file=sys.stderr)
        print("× 在盘表结构自检未过", file=sys.stderr)
        return 1

    payload, stats = build_payload()
    if stats["problems"]:
        for p in stats["problems"][:10]:
            print("  × " + p, file=sys.stderr)
        return 1
    if on_disk != payload:
        # 定位首处分歧，便于人审。
        for year_str, entries in payload["terms"].items():
            disk_entries = on_disk.get("terms", {}).get(year_str)
            if disk_entries != entries:
                for i, (d, g) in enumerate(zip(disk_entries or [], entries)):
                    if d != g:
                        print(f"× 分歧：{year_str} 第 {i} 条 在盘={d} 重算={g}", file=sys.stderr)
                        break
                break
        print("× 在盘表与重算结果不一致（跑 `--write` 重生成）", file=sys.stderr)
        return 1
    _print_stats(payload, stats)
    print(f"√ 在盘表与两源重算逐项一致（{EXPECTED_ENTRIES} 条）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        description="二十四节气精确时刻表生成器（data/solar_terms/solar_terms_table.json）")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="重生成数据表并写盘")
    mode.add_argument("--check", action="store_true", help="在盘表 ↔ 两源重算逐项对拍")
    args = ap.parse_args()

    if args.write:
        return cmd_write()
    if args.check:
        return cmd_check()

    # 默认 dry-run：重算 + 自检，不写盘。
    payload, stats = build_payload()
    probs = structural_problems(payload)
    _print_stats(payload, stats)
    if stats["problems"] or probs:
        for p in stats["problems"][:10] + probs[:10]:
            print("  × " + p, file=sys.stderr)
        return 1
    print(f"√ dry-run 通过：{EXPECTED_ENTRIES} 条，未写盘（--write 落盘，--check 对拍）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
