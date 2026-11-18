# -*- coding: utf-8 -*-
"""纳音取象的「别名」与《性质名口径》门（第六百五十九批）。

守三件事：
  1. **性质名合规**：性质名必须是性质引文去掉干支前缀（2 字，或用例外的双格前缀 4 字）
     与其后的系词（又曰／又为／为／者／乃／曰）之后剩下的那个物性分类词——
     这是 data/nayin_quxiang.json `_meta.性质名口径` 自己写的规矩，不是本门另立。
  2. **引文落在所指行**：性质引文必须是 `性质行` 所指底本行的逐字子串（底本＝
     `_meta.书源` 里那份 dz）。别名没有豁免权——它和主条一样要能指回原文。
  3. **别名不许被静默吞掉**：带 `别称` 的格，每一个别名都要有性质名／性质行／性质引文三件套，
     且其性质名同样过第 1 条（此前 `己丑` 的唯一别名写作「为天将之火」，正是这条被漏掉的错）。

负例自证（--selftest）：把 `己丑` 别名的性质名改回带系词的「为天将之火」，本门必须判红；
再塞一个引文不在该行的别名，也要判红。两次都只改内存，不动在盘文件。
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DISC = Path(__file__).resolve().parents[1]
DATA = DISC / "data" / "nayin_quxiang.json"

CONNECTIVES = ("又曰", "又为", "又云", "为", "者", "乃", "曰")
STEM_LENS = (2, 4)          # 单格前缀 / 双格合述前缀（如「戊子己丑水中之火」）


def _load() -> dict:
    obj = json.loads(DATA.read_text(encoding="utf-8"))
    meta = obj["_meta"]
    src = meta["书源"]
    start, end = src.index("data/sources/"), src.index(".dz.txt") + len(".dz.txt")
    book_path = DISC / src[start:end]
    lines = io.open(book_path, encoding="utf-8").read().splitlines()
    return {"obj": obj, "lines": lines, "book": book_path.name}


def _derive(quote: str) -> list[str]:
    """性质引文 → 允许的性质名集合（去掉 2 或 4 字干支前缀，再剥一层系词）。"""
    out = []
    for n in STEM_LENS:
        s = quote[n:]
        for c in CONNECTIVES:
            if s.startswith(c):
                s = s[len(c):]
                break
        out.append(s)
    return out


def check(bag: dict) -> list[str]:
    fails = []
    entries = 0
    for gz, v in bag["obj"]["纳音性质"].items():
        rows = [(gz, v, False)] + [
            (f"{gz}/别称{i}", a, True) for i, a in enumerate(v.get("别称", []))
        ]
        for tag, e, is_alias in rows:
            entries += 1
            for key in ("性质名", "性质行", "性质引文"):
                if not e.get(key):
                    fails.append(f"{tag}：缺 {key}（别称必须三件套齐全）")
            name, line, quote = e.get("性质名", ""), e.get("性质行", ""), e.get("性质引文", "")
            if not (name and line and quote):
                continue
            if any(name.startswith(c) for c in CONNECTIVES):
                fails.append(f"{tag}：「{name}」带系词开头——口径要求性质名只留物性分类词本身")
            if _derive(quote)[0:1] and name not in _derive(quote):
                fails.append(
                    f"{tag}：性质名「{name}」≠ 引文「{quote}」去干支前缀与系词后的结果 "
                    f"（派生候选 {_derive(quote)}）"
                )
            if not line.startswith("L") or not line[1:].isdigit():
                fails.append(f"{tag}：性质行「{line}」不是 L<数字> 形态")
                continue
            ln = int(line[1:])
            if not (1 <= ln <= len(bag["lines"])):
                fails.append(f"{tag}：性质行 {line} 越界（底本共 {len(bag['lines'])} 行）")
                continue
            if quote not in bag["lines"][ln - 1]:
                fails.append(f"{tag}：性质引文「{quote}」不是 {bag['book']} {line} 的逐字子串")
    if fails:
        fails.insert(0, f"[nayin-alias] {len(fails)} 处不合规（共 {entries} 条性质名）")
    return fails, entries


def selftest(bag: dict) -> int:
    import copy

    base, entries = check(bag)
    if base:
        print("✗ 正例就没过关，先修在盘数据")
        for f in base:
            print("  ", f)
        return 1

    # 负例 1：把合法别名改回带系词
    mut = copy.deepcopy(bag)
    alias = mut["obj"]["纳音性质"]["己丑"]["别称"][1]
    alias["性质名"] = "为" + alias["性质名"]
    fails, _ = check(mut)
    ok1 = any("带系词开头" in f for f in fails)
    print(f"  负例①（别名带系词「为天将之火」）判红={bool(fails)}，指明系词={ok1}")

    # 负例 2：把别名引文挪到不相干的行
    mut2 = copy.deepcopy(bag)
    mut2["obj"]["纳音性质"]["己丑"]["别称"][0]["性质行"] = "L1000"
    fails2, _ = check(mut2)
    ok2 = any("逐字子串" in f for f in fails2)
    print(f"  负例②（别名引文不在所指行）判红={bool(fails2)}，指明引文={ok2}")

    # 负例 3：别名缺三件套之一
    mut3 = copy.deepcopy(bag)
    del mut3["obj"]["纳音性质"]["戊子"]["别称"][0]["性质引文"]
    fails3, _ = check(mut3)
    ok3 = any("缺 性质引文" in f for f in fails3)
    print(f"  负例③（别名缺引文）判红={bool(fails3)}，指明缺件={ok3}")

    passed = bool(fails) and ok1 and bool(fails2) and ok2 and bool(fails3) and ok3
    print(f"[selftest] {'√ 三个负例都判红且指对位置：' if passed else '× 负例自证未过：'}"
          f"正例 {entries} 条性质名全合规")
    return 0 if passed else 1


def main() -> int:
    bag = _load()
    if "--selftest" in sys.argv:
        return selftest(bag)
    fails, entries = check(bag)
    for f in fails:
        print("×", f)
    if fails:
        return 1
    alias_n = sum(1 for v in bag["obj"]["纳音性质"].values() if v.get("别称"))
    alias_rows = sum(len(v.get("别称", [])) for v in bag["obj"]["纳音性质"].values())
    print(
        f"√ 纳音别名与性质名口径：{entries} 条性质名（60 主条 ＋ {alias_rows} 条别名，"
        f"分布在 {alias_n} 格）全部符合「去干支前缀与系词」口径，且每条引文都是 {bag['book']} "
        f"所指行的逐字子串；别名缺三件套或缺系词修正即判红"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
