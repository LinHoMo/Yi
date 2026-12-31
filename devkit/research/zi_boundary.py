"""比较三种日柱与时柱的子时边界定义。只用仓内排历和干支接口。"""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, time, timedelta
from itertools import combinations
from pathlib import Path
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "bazi/scripts/chart.py").is_file())
sys.path.insert(0, str(ROOT / "bazi/scripts"))
from chart import chart
from time_tz import BEIJING_STD_OFFSET, in_cn_dst_window
from yishu_core.ganzhi_calendar import (
    EARTHLY_BRANCHES, HEAVENLY_STEMS, day_ganzhi_index, day_ganzhi_of,
    ganzhi_of, ganzhi_pair, hour_branch_index, hour_ganzhi_of,
)

N = 60
MODELS = ("A", "B", "C")
OFFSETS = (-61, -60, -1, 0, 59, 60)
DAY = timedelta(days=1)

def pillars(t, model):
    """传入北京时间的民用钟面。只重定日柱日期和起时干日期。"""
    d = t.date()
    candidate = d + DAY if t.hour == 23 else d
    day_date = candidate if model == "B" else d
    seed_date = candidate if model in ("B", "C") else d
    day = day_ganzhi_of(day_date.year, day_date.month, day_date.day)
    seed = day_ganzhi_of(seed_date.year, seed_date.month, seed_date.day)
    return day, hour_ganzhi_of(seed[0], t.hour, t.minute)

def distance(a, b, alphabet):
    return (alphabet.index(b) - alphabet.index(a)) % len(alphabet)

def steps(a, b):
    return (distance(a[0], b[0], HEAVENLY_STEMS),
            distance(a[1], b[1], EARTHLY_BRANCHES))

def validate_boundary(row, model):
    days, hours = zip(*row)
    assert len(row) == 6
    shift = 1 if model == "B" else 3
    assert [k for k in range(1, 6) if days[k] != days[k-1]] == [shift]
    assert steps(days[0], days[-1]) == (1, 1)
    assert len(set(hours[1:5])) == (2 if model == "A" else 1)
    assert hours[1] == hours[2] and hours[3] == hours[4]
    assert steps(hours[2], hours[3]) == ((2, 0) if model == "A" else (0, 0))
    assert steps(hours[0], hours[1]) == ((len(HEAVENLY_STEMS)-1, 1) if model == "A" else (1, 1))
    assert steps(hours[4], hours[5]) == (1, 1)

def must_reject(row, model):
    try:
        validate_boundary(row, model)
    except AssertionError:
        return
    raise AssertionError("对照错误未被识别")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="可选的逐点 CSV 路径，默认仅打印统计")
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("断言不可关闭。请用 python -B 运行。")
    origin = date(2026, 1, 1)
    start = next(d for d in (origin+i*DAY for i in range(N)) if day_ganzhi_index(d)==0)
    counter = Counter()
    records = []
    signs = set()
    months = set()
    current = set()
    for i in range(N):
        d = start + i*DAY
        assert day_ganzhi_index(d) == i
        instant = datetime.combine(d+DAY, time.min)
        points = [instant+timedelta(minutes=j) for j in OFFSETS]
        variants = {m: [pillars(t,m) for t in points] for m in MODELS}
        for j,t in enumerate(points):
            assert not in_cn_dst_window(t)
            # 内核接收无 tzinfo 的北京时间钟面。固定偏移只用来输出时间标识。
            base = ganzhi_of(t, boundary="instant")
            output = chart(datetime_str=t.strftime("%Y-%m-%d %H:%M"), boundary="instant")
            actual = tuple(output["pillars"][k]["ganzhi"] for k in ("day", "hour"))
            current.add(output["calendar_policy"]["zi_hour"])
            assert actual == (base.day_ganzhi, base.hour_ganzhi) == variants["A"][j]
            months.add(base.month_ganzhi)
            for m in MODELS:
                day, hour = variants[m][j]
                assert hour[1] == EARTHLY_BRANCHES[hour_branch_index(t.hour,t.minute)]
                assert day == ganzhi_pair(i+(j >= (1 if m=="B" else 3)))
                assert hour in {ganzhi_pair(n) for n in range(N)}
                signs.add((m,j,day))
            for x,y in combinations(MODELS,2):
                for k,axis in enumerate(("day","hour")):
                    diff = variants[x][j][k] != variants[y][j][k]
                    counter[x+y,axis] += diff
                    counter[x+y,axis,j] += diff
                    must_differ = (t.hour == 23 and
                                   ((axis=="day" and "B" in (x,y)) or (axis=="hour" and "A" in (x,y))))
                    assert diff == must_differ
            records.append([i+1,t.replace(tzinfo=BEIJING_STD_OFFSET).isoformat(timespec="minutes"),
                            base.month_ganzhi,*actual,*[v for m in MODELS for v in variants[m][j]]])
        for m, seq in variants.items():
            validate_boundary(seq,m)
            days,hours = zip(*seq)
            # 四个钟点之外再查整段子时，排除中途短暂跳干又复原。
            every_minute = [pillars(instant + timedelta(minutes=j), m)[1]
                            for j in range(-60, 60)]
            assert every_minute == [hours[1]] * 60 + [hours[3]] * 60
            counter[m,"same"] += len(set(every_minute))==1
            counter[m,"in"] += steps(hours[0],hours[1])==(1,1)
            counter[m,"mid"] += steps(hours[2],hours[3])==(0,0)
            counter[m,"out"] += steps(hours[4],hours[5])==(1,1)
            counter[m,"day23"] += days[0] != days[1]
            counter[m,"day00"] += days[2] != days[3]
            counter[m,"anchor"] += sum(h == hour_ganzhi_of(g[0],t.hour,t.minute)
                                       for (g,h),t in zip(seq,points))
        # 反例。混淆日界，拆断子时，以及调错丑初，分别要求失败。
        must_reject(variants["C"], "B")
        must_reject(variants["A"], "C")
        must_reject(variants["B"][:-1]+[variants["B"][-2]], "B")
    assert len(signs) == N*len(OFFSETS)*len(MODELS)
    assert len({r[1] for r in records})==N*len(OFFSETS) and len(months)>=2
    assert len(current)==1
    # 全部 12 个时支交界的独立统计。只看每次交界前一分钟和第一分钟。
    for m in MODELS:
        for i in range(N):
            for h in range(1,24,2):
                b=datetime.combine(start+i*DAY,time(h))
                a=b-timedelta(minutes=1)
                dh,db=steps(pillars(a,m)[1],pillars(b,m)[1])
                assert db==1
                counter[m,"all"]+=dh==1
                if h!=23: assert dh==1
        assert counter[m,"all"] == (N*len(EARTHLY_BRANCHES)-N if m=="A" else N*len(EARTHLY_BRANCHES))
    for m in MODELS:
        print(m, "零点换日", counter[m, "day00"], "整段同柱", counter[m, "same"],
              "按显示日干起时", counter[m, "anchor"], "时支交界顺进", counter[m, "all"])
    for x, y in combinations(MODELS, 2):
        print(x+y, "日柱差异", counter[x+y, "day"], "时柱差异", counter[x+y, "hour"])
    print("样本", len(records), "每模型逐分钟", N*120, "反例", 3*N, "现行策略", next(iter(current)))
    if args.output is None:
        return
    filename = args.output
    filename.parent.mkdir(exist_ok=True, parents=True)
    with filename.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["夜序","北京时间","交节月柱","程序日柱","程序时柱","A日柱","A时柱","B日柱","B时柱","C日柱","C时柱"])
        w.writerows(records)


if __name__ == "__main__":
    main()
