"""子时规则对八字强弱和格局的影响。只用合成干支，未检验真实事件。"""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, time, timedelta
from pathlib import Path
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from zi_boundary import pillars
from chart import chart, chart_from_pillars
from analyze import analyze
from yishu_core.ganzhi_calendar import ganzhi_of, day_ganzhi_index, EARTHLY_BRANCHES

MODELS = "ABC"
KEYS = ("strength", "pattern", "pattern_cheng_bai")
def grids():
    start = date(2026, 2, 19)
    assert day_ganzhi_index(start) == 0
    times = [datetime.combine(start+timedelta(days=i), time(23)) for i in range(60)]
    yield "60夜", times
    # 按日从 2000 年找每个格的第一个实际钟面，控制月支、民用日序各层的计数。
    grid = {}
    for i in range(366 * 20):
        t = datetime(2000,1,1,23) + timedelta(days=i)
        base = ganzhi_of(t, boundary="instant")
        k = (base.month_ganzhi[1], day_ganzhi_index(t.date()))
        grid.setdefault(k,t)
        if len(grid) == len(EARTHLY_BRANCHES)*60:
            break
    assert len(grid)==720 and len(set(grid.values()))==720
    assert set(Counter(k[0] for k in grid).values()) == {60}
    assert set(Counter(k[1] for k in grid).values()) == {12}
    yield "月支日序", sorted(grid.values())

def signature(c, expected):
    a = analyze(c)
    assert a["profile"]["id"] == "bazi.profile.engine_default"
    assert {k:v["ganzhi"] for k,v in a["pillars"].items()} == expected
    return tuple(a["strength"][k] for k in KEYS)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="可选逐点统计文件")
    args = parser.parse_args()
    if not __debug__:
        parser.error("需启用断言")
    rows = []
    for group,times in grids():
        counts=Counter()
        for t in times:
            origin=chart(datetime_str=t.strftime("%Y-%m-%d %H:%M"),boundary="instant")
            given={k:v["ganzhi"] for k,v in origin["pillars"].items()}
            original=signature(origin,given)
            fields={}
            row=[group,t.isoformat(timespec="minutes"),given["year"],given["month"]]
            for m in MODELS:
                d,h=pillars(t,m)
                p=dict(given,day=d,hour=h)
                diff={k for k in p if p[k]!=given[k]}
                assert diff=={"A":set(),"B":{"day","hour"},"C":{"hour"}}[m]
                fields[m]=signature(chart_from_pillars(p),p)
                row.extend([d,h,*fields[m]])
            assert fields["A"]==original,(t,fields["A"],original)
            assert pillars(t,"B")[1]==pillars(t,"C")[1]
            for x,y in ("AC","BC","AB"):
                for index,key in enumerate(KEYS):
                    counts[x+y,key]+=int(fields[x][index]!=fields[y][index])
                counts[x+y,"any"]+=fields[x]!=fields[y]
            a, b, c = (fields[m][-1] for m in MODELS)
            category = ("三者相同" if a == b == c else "仅C不同" if a == b else
                        "仅B不同" if a == c else "仅A不同" if b == c else "三者各异")
            counts[category] += 1
            rows.append(row)
        categories = {k: counts[k] for k in ("三者相同", "仅A不同", "仅B不同", "仅C不同", "三者各异")}
        assert sum(categories.values()) == len(times)
        print(group, len(times), times[0], times[-1], "成败对照", categories, flush=True)
        for pair in ("AC","BC","AB"):
            print(pair, {k:counts[pair,k] for k in (*KEYS,"any")},flush=True)
    if args.output:
        args.output.parent.mkdir(exist_ok=True, parents=True)
        with args.output.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f)
            w.writerow(["group","UTC+08:00","year","month"]+[m+"_"+k for m in MODELS for k in ("day","hour",*KEYS)])
            w.writerows(rows)

if __name__=="__main__":
    main()
