"""在六十日合成记录上复核时序。只依赖标准库和被检 CSV。"""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
from pathlib import Path
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

LABELS = ("程序", "A", "B", "C")
BASE = datetime.fromisoformat("2026-02-20T00:00+08:00")
STEPS = (-61, -60, -1, 0, 59, 60)


def delta(a, b):
    return ((b[0] - a[0]) % 10, (b[1] - a[1]) % 12)


def pair(index):
    return index % 10, index % 12


def check(rows):
    assert len(rows) == 360
    # 只取样本中 22:59 的显示日柱作为符号顺序，不用任何时柱训练映射。
    # 起点为试验约定，无法独立核验字符整体置换或绝对历日。
    anchors = [row["程序日柱"] for row in rows[::6]]
    assert anchors[0] == "甲子" and len(set(anchors)) == 60
    stems = tuple(dict.fromkeys(g[0] for g in anchors))
    branches = tuple(dict.fromkeys(g[1] for g in anchors))
    assert (len(stems), len(branches)) == (10, 12)

    def decode(g):
        assert len(g) == 2
        return stems.index(g[0]), branches.index(g[1])

    same = dict.fromkeys(LABELS, 0)
    direct = dict.fromkeys(LABELS, 0)
    for i in range(60):
        block = rows[i*6:(i+1)*6]
        for j, row in enumerate(block):
            instant = BASE + timedelta(days=i, minutes=STEPS[j])
            assert row["北京时间"] == instant.isoformat(timespec="minutes")
            assert int(row["夜序"]) == i+1
        for model in LABELS:
            days = [decode(r[model+"日柱"]) for r in block]
            hours = [decode(r[model+"时柱"]) for r in block]
            # 整数日编号和一日 12 个时支的序号，用不同的式子核对起时及相邻差。
            for j, (day, hour) in enumerate(zip(days, hours)):
                t = datetime.fromisoformat(block[j]["北京时间"])
                n = (t.date() - BASE.date()).days + 1
                late = int(t.hour == 23)
                b = ((60*t.hour+t.minute+60)//120) % 12
                assert day == pair(n + late*(model == "B")), (i, model, j, "日")
                seed = n + late*(model in ("B", "C"))
                assert hour == pair(12*seed + b), (i, model, j, "时")
                direct[model] += (2*day[0] + b) % 10 == hour[0]
            same[model] += len(set(hours[1:5])) == 1
            for j in range(5):
                day_diff = int(j == (0 if model == "B" else 2))
                assert delta(days[j], days[j+1]) == (day_diff, day_diff)
                dh = (-11, 0, 12, 0, 1) if model in ("程序", "A") else (1, 0, 0, 0, 1)
                assert delta(hours[j], hours[j+1]) == pair(dh[j])
    assert tuple(same.values()) == (0, 0, 60, 60)
    assert tuple(direct.values()) == (360, 360, 360, 240)
    return same, direct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", type=Path, help="zi_boundary.py 导出的逐点 CSV")
    series = parser.parse_args().series
    if not __debug__:
        raise RuntimeError("检查要求启用断言")
    with series.open(encoding="utf-8-sig", newline="") as src:
        rows = list(csv.DictReader(src))
    print("SHA256", hashlib.sha256(series.read_bytes()).hexdigest())
    print("同一子时同柱夜数、直接起时点数", check(rows))
    # 仅在内存中破坏日界、时干及支序。替换值均来自其他合成样本。
    for key, j, source in (("B日柱", 1, 0), ("C时柱", 1, 7), ("程序时柱", 5, 4)):
        altered = rows.copy()
        altered[j] = {**rows[j], key: rows[source][key]}
        try:
            check(altered)
        except AssertionError as err:
            assert err.args == ((0, key[:-2], j, key[-2]),)
        else:
            raise AssertionError("漏检 " + key)
    print("通过，逐组核对日柱和时柱", len(rows)*len(LABELS),
          "组，组间差", 60*5*len(LABELS), "次，反例 3 项。")


if __name__ == "__main__":
    main()
