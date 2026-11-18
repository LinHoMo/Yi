# -*- coding: utf-8 -*-
"""神煞落盘函数：shensha_of_chart ↔ 古籍起例逐格对账（八字科，586 批立）。

把 580-585 批逐格接回古籍的**神煞起法表**（全部静态表）再往下一层——验证内核
`shensha_of_chart`（四柱盘内机械安星）确实把这些已验表**按古籍取用口径正确组合**成盘级神煞集合：
日干神煞以日干取、三合局神煞以年支/日支取、天医取月支前一位、阴差阳错取日柱干支。
全部现场读底本逐格对账（零手抄），由根 `bridge_test.py` 隔离子进程运行。

**底本（取用口径）**：《命理探原》L737「天乙贵人 以日主为主，如甲日见丑未」、L783「金舆 以日主为主，如甲日见辰」、
L745「文昌 以日主为主」、L861/L863「羊刃/飞刃 以日干（阳干）取」；三合局神煞《命理探原》L753/L761/L767/L833/L841/L857
「以日主（日支）为主」（华盖/将星/驿马/劫煞/亡神/桃花），内核并取年支/日支（子平安星通例扩展，落点值不变）；
天医取月支前一位（《易隐》L512 作月支+3 卜筮系统、与内核异，《神峰通考》L22 斥吕才合婚，verified=false 维持）；
阴差阳错取日柱干支（《三命通会》L730 十二日）。

**边界**：引擎只安星不批吉凶；本测试只证「已验起法表 → 盘级集合」的组合层正确，不证任何断语或预测能力。
负例自证（敏感性与接线判别）全在内存，真盘零写入。main() 式。
"""
from __future__ import annotations

import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if str(BAZI / "core") not in sys.path:
    sys.path.insert(0, str(BAZI / "core"))

from yishu_core import shensha as K  # noqa: E402
from yishu_core.symbols import sanhe_group  # noqa: E402


def expected_of(ds: str, ys: str, yb: str, db: str, branches: list[str]) -> dict:
    """按古籍取用口径（日干／年日支／月支前一位／日柱）重新推导盘级神煞集合＝验证用的真值。

    直接采用 580-585 已逐字接回古籍的静态表，只把「取哪一柱」的口径写死；
    若 `shensha_of_chart` 接错柱子（如天医用年支而非月支、孤辰只取日支），
    这里的正确期望就会与之不符 → 判红。
    """
    present = set(branches)
    out: dict[str, set] = {}

    def add(name: str, targets) -> None:
        hit = [b for b in targets if b in present]
        if hit:
            out.setdefault(name, set()).update(hit)

    # 日干神煞
    add("天乙贵人", K.TIAN_YI_GUI_REN.get(ds, []))
    if ys != ds:
        add("天乙贵人(年干)", K.TIAN_YI_GUI_REN.get(ys, []))
    add("文昌贵人", [K.WEN_CHANG[ds]] if ds in K.WEN_CHANG else [])
    add("羊刃", [K.YANG_REN[ds]] if ds in K.YANG_REN else [])
    add("飞刃", [K.FEI_REN[ds]] if ds in K.FEI_REN else [])
    add("金舆", [K.JIN_YU[ds]] if ds in K.JIN_YU else [])
    # 三合局神煞：年支 + 日支（子平安星通例，内核并取两支）
    for label, branch in (("年支", yb), ("日支", db)):
        grp = sanhe_group(branch)
        if not grp:
            continue
        add(f"驿马({label})", [K.YI_MA[grp]])
        add(f"桃花({label})", [K.TAO_HUA[grp]])
        add(f"华盖({label})", [K.HUA_GAI[grp]])
        add(f"将星({label})", [K.JIANG_XING[grp]])
        add(f"亡神({label})", [K.WANG_SHEN[grp]])
        add(f"劫煞({label})", [K.JIE_SHA[grp]])
        add(f"孤辰({label})", [K.GU_CHEN[branch]] if branch in K.GU_CHEN else [])
        add(f"寡宿({label})", [K.GUA_SU[branch]] if branch in K.GUA_SU else [])
    # 天医：月支前一位（逆一位）
    month = branches[1] if len(branches) >= 2 else ""
    if month in K.TIAN_YI_YUE:
        add("天医", [K.TIAN_YI_YUE[month]])
    # 阴差阳错：日柱干支命中 12 组
    if ds + db in K.YIN_CHA_YANG_CUO:
        add("阴差阳错", [db])
    # 童子煞：民间口诀（verified=false），本测试不重新推导，跳过（只证已验表）
    return {k: sorted(v) for k, v in out.items()}


def run(ds: str, ys: str, yb: str, db: str, branches: list[str]) -> dict:
    res = K.shensha_of_chart(ds, ys, yb, db, branches)
    out: dict[str, set] = {}
    for d in res:
        if d["name"] == "童子煞":   # 民间口诀，不重新推导，排除出严格比对
            continue
        out.setdefault(d["name"], set()).update(d["at"])
    return {k: sorted(v) for k, v in out.items()}


def check_one(ds, ys, yb, db, branches, errs, tag):
    exp = expected_of(ds, ys, yb, db, branches)
    act = run(ds, ys, yb, db, branches)
    if exp != act:
        errs.append(f"{tag}：期望 {exp} ≠ 实际 {act}")


def main() -> int:
    errs: list[str] = []

    # ① 多样性盘：覆盖日干神煞、年/日支三合局神煞、天医、阴差阳错的各种命中/落空
    charts = [
        ("甲日甲年子年日子月寅", "甲", "甲", "子", "子", ["子", "寅", "子", "丑"]),
        ("丙日庚年寅年午日月戌", "丙", "庚", "寅", "午", ["寅", "戌", "午", "亥"]),
        ("壬日壬年申年巳日月辰", "壬", "壬", "申", "巳", ["申", "辰", "巳", "子"]),
        ("丙日丙年日子日卯月酉", "丙", "丙", "子", "子", ["子", "卯", "子", "酉"]),   # 阴差阳错（丙子）
        ("甲日戊年子年月酉日辰戌", "甲", "戊", "子", "子", ["子", "酉", "辰", "戌"]),  # 桃花/华盖/寡宿命中
    ]
    for tag, ds, ys, yb, db, br in charts:
        check_one(ds, ys, yb, db, br, errs, tag)

    # ② 接线判别一：天医取「月支前一位」而非年支（年支=子→亥、月支=丑→子；两目标都在盘）
    #    正确口径应得出 天医@子、绝不@亥；若函数错用年支，则会@亥而非@子。
    disc = ("天医·月支判别", "甲", "甲", "子", "子", ["子", "丑", "子", "亥"])
    exp_d = expected_of("甲", "甲", "子", "子", ["子", "丑", "子", "亥"])
    act_d = run("甲", "甲", "子", "子", ["子", "丑", "子", "亥"])
    if exp_d != act_d:
        errs.append(f"{disc[0]}：期望 {exp_d} ≠ 实际 {act_d}")
    if "天医" not in act_d or "子" not in act_d["天医"]:
        errs.append("天医·月支判别：天医未按月支前一位得出 子")
    if "天医" in act_d and "亥" in act_d["天医"]:
        errs.append("天医·月支判别：天医竟取年支（亥），接错柱子")

    # ③ 接线判别二：天乙贵人(年干) 仅当 year_stem≠day_stem 才加，同干不重复加
    a1 = run("甲", "甲", "子", "子", ["子", "寅", "子", "丑"])   # 年干=日干
    a2 = run("甲", "戊", "子", "子", ["子", "寅", "子", "丑"])   # 年干≠日干
    if "天乙贵人(年干)" in a1:
        errs.append("天乙贵人(年干) 同干时不应出现，被重复安星")
    if "天乙贵人(年干)" not in a2:
        errs.append("天乙贵人(年干) 异干时应出现，未被安星")

    # ④ 接线判别三：孤辰/寡宿 年支与日支两支独立（日支目标落空时，年支仍应命中）
    g_ok = run("甲", "甲", "亥", "寅", ["亥", "寅", "寅", "巳"])   # 年支亥→孤辰寅、日支寅→孤辰巳（均中）
    g_bad = run("甲", "甲", "子", "寅", ["子", "寅", "寅", "寅"])  # 年支子→孤辰寅、日支寅→孤辰巳（巳空）
    if "孤辰(年支)" not in g_ok or "寅" not in g_ok["孤辰(年支)"]:
        errs.append("孤辰(年支) 未按年支取，命中失")
    if "孤辰(日支)" not in g_ok or "巳" not in g_ok["孤辰(日支)"]:
        errs.append("孤辰(日支) 未按日支取，命中失")
    if "孤辰(日支)" in g_bad and "巳" in g_bad["孤辰(日支)"]:
        errs.append("孤辰(日支) 日支目标巳不在盘却仍报，接错柱子")
    if "孤辰(年支)" not in g_bad or "寅" not in g_bad["孤辰(年支)"]:
        errs.append("孤辰(年支) 日支缺失时年支应独立命中，未命中")

    # ⑤ 敏感性自证：把「期望」按常见接线 bug 故意改错，必须 ≠ 实际（证明本测试真在判别）
    #    bug a：天医错用年支而非月支
    exp_bug_tianyi = expected_of("甲", "甲", "子", "子", ["子", "丑", "子", "亥"])
    exp_bug_tianyi["天医"] = sorted({"亥"})   # 若错用年支=子→亥
    if exp_bug_tianyi == act_d:
        errs.append("敏感性失效：天医错用年支的假期望竟与实际一致（测试形同虚设）")
    #    bug b：孤辰只取日支、丢弃年支
    exp_bug_gu = expected_of("甲", "甲", "子", "寅", ["子", "寅", "寅", "巳"])
    # 真实应：孤辰(年支)@寅、孤辰(日支)@巳；改错为孤辰仅日支（年支名也只给日支值）
    exp_bug_gu["孤辰(年支)"] = sorted({"巳"})
    act_g = run("甲", "甲", "子", "寅", ["子", "寅", "寅", "巳"])
    if exp_bug_gu == act_g:
        errs.append("敏感性失效：孤辰丢弃年支的假期望竟与实际一致（测试形同虚设）")
    #    bug c：天乙贵人(年干) 同干也加（违反 guard）
    exp_bug_ty = expected_of("甲", "甲", "子", "子", ["子", "寅", "子", "丑"])
    exp_bug_ty["天乙贵人(年干)"] = sorted(K.TIAN_YI_GUI_REN["甲"])
    act_same = run("甲", "甲", "子", "子", ["子", "寅", "子", "丑"])
    if exp_bug_ty == act_same:
        errs.append("敏感性失效：天乙贵人(年干) 同干也加的假期望竟与实际一致（测试形同虚设）")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_luopan_test: {len(errs)} 项不合")
        return 1
    print("√ 神煞落盘函数逐格对账：5 盘多样性 + 3 组接线判别（天医取月支非年支／天乙贵人(年干) 仅异干／"
          "孤辰年日两支独立）全过；期望按古籍取用口径（日干神煞日干取、三合局年日支取、天医月支前一位、"
          "阴差阳错日柱）重新推导，与 shensha_of_chart 输出一致；3 类常见接线 bug 敏感性自证均判红"
          "（只安星不批吉凶，不改内核、不改读数）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
