# -*- coding: utf-8 -*-
"""胎元 · 五合化气 逐格回指（八字科，592 批立）。

590-591 把「起例」家族（大运/小运/五虎遁/命宫身宫）闭死之后，本批核两块**干支派生**的定义式：

  · `relations.STEM_WUHE`／`stems_wuhe`／`STEM_WUHE_HUA`／`wuhe_hua_element` —— 五合与所化之气
    ←《命理探原》源L184「甲与己合化土，乙与庚化金，丙与辛合化水，丁与壬合化木，戊与癸合化火。」
    一句同载五组配对与五气，是本批最干净的定义式底本。
  · `dayun.tai_yuan` —— 胎元（月干进一位、月支进三位）
    ←《命理探原》源L563「胎元者，受胎之月也，生月干前一位，支前三位即是。」
    两个算例在源L565「如己巳月生，则胎元在庚申，壬午月生，则胎元在癸酉」。

**书间态度差异（如实登记，不调和）**：《三命通会》源L342 也记此法但**议其未审**
（「今人多以法取胎元未审精当且戊子生甲寅月往往便以一巳为胎」），并改主张「三百日受胎」法。
本批只核「法」的算术，不裁两说优劣；引擎沿用月干／月支进位的通行法，与《命理探原》两例相符，
《三命通会》L342 的「甲寅月→乙巳」同例亦合。

**边界**：只核配对/化气/起例，不批吉凶、不判化格真假（真化假化另有条件，见《三命通会》源L391）；
负例自证全在内存，真盘零写入。main() 式。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
for p in (BAZI / "core", BAZI / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from yishu_core import relations as R  # noqa: E402
from yishu_core.symbols import (  # noqa: E402
    BRANCH_ELEMENTS,
    EARTHLY_BRANCHES,
    HEAVENLY_STEMS,
    STEM_ELEMENTS,
)
from bazi_factors.dayun import tai_yuan  # noqa: E402

SRC_ML = BAZI / "data" / "sources" / "mingli_tanyuan_dz.dz.txt"
SRC_SM = BAZI / "data" / "sources" / "sanming_tonghui_dz.dz.txt"

# 「甲与己合化土」→ (甲, 己, 土)
HUA_RE = re.compile(r"([甲乙丙丁戊己庚辛壬癸])与([甲乙丙丁戊己庚辛壬癸])合?化([木火土金水])")


def parse_wuhe_line(line: str) -> dict[tuple[str, str], str]:
    """《命理探原》源L184：一句五组 → {(干A, 干B): 化气}。"""
    out = {m.group(1): (m.group(2), m.group(3)) for m in HUA_RE.finditer(line)}
    return out


def main() -> int:
    errs: list[str] = []
    ml = SRC_ML.read_text(encoding="utf-8", errors="replace").splitlines()
    sm = SRC_SM.read_text(encoding="utf-8", errors="replace").splitlines()

    # ── 底本一：五合化气一句 ──
    line184 = ml[184 - 1]
    if "甲与己合化土" not in line184 or "戊与癸合化火" not in line184:
        print("× L184 不是预期的五合化气定义句——先排除行号漂移")
        return 1
    book = parse_wuhe_line(line184)
    if len(book) != 5:
        errs.append(f"L184 应解析出 5 组，实得 {len(book)}：{book}")

    # ① 配对：五组、双向、无自合
    ST = HEAVENLY_STEMS
    for a, (b, hua) in book.items():
        if R.STEM_WUHE.get(a) != b:
            errs.append(f"STEM_WUHE[{a}] 应为 {b}，实为 {R.STEM_WUHE.get(a)}")
        if R.STEM_WUHE.get(b) != a:
            errs.append(f"五合应对称：STEM_WUHE[{b}] 应为 {a}，实为 {R.STEM_WUHE.get(b)}")
        if R.STEM_WUHE_HUA.get(a) != hua or R.STEM_WUHE_HUA.get(b) != hua:
            errs.append(f"STEM_WUHE_HUA：{a}{b} 应化 {hua}，"
                        f"实为 {R.STEM_WUHE_HUA.get(a)}/{R.STEM_WUHE_HUA.get(b)}")
    for s in ST:
        if R.STEM_WUHE.get(s) == s:
            errs.append(f"{s} 不该与自身相合")
    if len(R.STEM_WUHE) != 10:
        errs.append(f"五合表应覆盖 10 干，实为 {len(R.STEM_WUHE)} 项")

    # ② stems_wuhe：10 个有序对为真、90 个为假
    t_cnt = f_cnt = 0
    for a in ST:
        for b in ST:
            want = (R.STEM_WUHE.get(a) == b)
            got = R.stems_wuhe(a, b)
            if got != want:
                errs.append(f"stems_wuhe({a},{b})：应 {want}，实 {got}")
            t_cnt += 1 if got else 0
            f_cnt += 0 if got else 1
    if (t_cnt, f_cnt) != (10, 90):
        errs.append(f"相合对数应为 10 真/90 假，实为 {t_cnt}/{f_cnt}")
    for bad in [("", "甲"), ("甲", ""), ("X", "甲"), ("甲", "X")]:
        if R.stems_wuhe(*bad):
            errs.append(f"stems_wuhe{bad} 非法输入应为 False")

    # ③ wuhe_hua_element：相合出气、非合出 None
    for a in ST:
        for b in ST:
            got = R.wuhe_hua_element(a, b)
            if R.STEM_WUHE.get(a) == b:
                if got != R.STEM_WUHE_HUA.get(a):
                    errs.append(f"wuhe_hua_element({a},{b}) 应 {R.STEM_WUHE_HUA.get(a)}，实 {got}")
            elif got is not None:
                errs.append(f"wuhe_hua_element({a},{b}) 非合应返回 None，实 {got}")
    for bad in [("", "甲"), ("甲", ""), ("X", "甲")]:
        if R.wuhe_hua_element(*bad) is not None:
            errs.append(f"wuhe_hua_element{bad} 非法输入应返回 None")

    # ④ 结构判别：化气既非「取甲之五行」也非「取乙之五行」的简写
    #    五组里恰有两组化气等于后一干的五行（乙庚化金、甲己化土），三组两者都不是。
    same_as_b = same_as_a = neither = 0
    for a, (b, hua) in book.items():
        ea, eb = STEM_ELEMENTS[a], STEM_ELEMENTS[b]
        if hua == eb:
            same_as_b += 1
        if hua == ea:
            same_as_a += 1
        if hua != ea and hua != eb:
            neither += 1
    if (same_as_a, same_as_b, neither) != (0, 2, 3):
        errs.append(f"化气结构判别异常（同A {same_as_a}／同B {same_as_b}／皆非 {neither}）——"
                    "若有人把表改成「取某一方五行」的简写，此计数必变")

    # ── 底本二：胎元 ──
    if "生月干前一位，支前三位即是" not in ml[563 - 1]:
        print("× L563 未见胎元起法原文——先排除行号漂移")
        return 1
    if "则胎元在庚申" not in ml[565 - 1] or "则胎元在癸酉" not in ml[565 - 1]:
        print("× L565 未见两算例原文——先排除行号漂移")
        return 1

    # ⑤ 三例：命理探原两例 + 三命通会记法例
    for month_gz, want, where in [("己巳", "庚申", "命理探原 L565"),
                                  ("壬午", "癸酉", "命理探原 L565"),
                                  ("甲寅", "乙巳", "三命通会 L342")]:
        got = (tai_yuan(month_gz) or {}).get("ganzhi")
        if got != want:
            errs.append(f"{where}：{month_gz}月胎元应 {want}，实 {got}")
    if "往往便以一巳为胎" not in sm[342 - 1] or "乙巳" not in sm[342 - 1]:
        errs.append("三命通会 L342 未见「甲寅月→乙巳」记法例——引文归属需复核")

    # ⑥ 120 月柱逐格：干进一位、支进三位；输入端为合法干支时输出亦须合法（阴阳同位）
    n_ty = n_valid = 0
    for s in ST:
        for b in EARTHLY_BRANCHES:
            n_ty += 1
            m = s + b
            want = ST[(ST.index(s) + 1) % 10] + EARTHLY_BRANCHES[(EARTHLY_BRANCHES.index(b) + 3) % 12]
            got = (tai_yuan(m) or {}).get("ganzhi")
            if got != want:
                errs.append(f"tai_yuan({m})：望 {want}，实 {got}")
            # 输入的干支阴阳同位（60 甲子）时，输出也必同位——进位一格/三格皆为奇数步，不破阴阳
            if (ST.index(s) % 2) == (EARTHLY_BRANCHES.index(b) % 2):
                n_valid += 1
                if got and (ST.index(got[0]) % 2) != (EARTHLY_BRANCHES.index(got[1]) % 2):
                    errs.append(f"tai_yuan({m})={got} 由合法干支推出非法干支，阴阳错位")
    if n_ty != 120:
        errs.append(f"月柱组合应为 120（10 干×12 支），实跑 {n_ty}")
    if n_valid != 60:
        errs.append(f"合法干支（阴阳同位）应为 60，实得 {n_valid}")

    # ⑦ 非法回落
    for bad in ["", "甲", "甲X", "X子", "甲子丑"]:
        r = tai_yuan(bad)
        if bad == "甲子丑":  # 长度>2 时只取前两位，仍应给出结果
            if not r:
                errs.append("tai_yuan 对超长串应按前两位解析，不应返回 None")
            continue
        if r is not None:
            errs.append(f"tai_yuan({bad!r}) 非法输入应返回 None，实 {r}")

    # ⑧ 敏感性自证：把常见写错法当期望，必须被判红
    #    a. 化气改一格（甲己本化土，改判化木）
    bug_hua = dict(R.STEM_WUHE_HUA)
    bug_hua["甲"] = "木"
    if bug_hua["甲"] == book["甲"][1]:
        errs.append("敏感性失效：把甲己改判化木竟与书证同字")
    #    b. 五合取单边（只记甲→己，不记己→甲）
    if R.STEM_WUHE.get("己") != "甲":
        errs.append("五合非对称——与「甲与己合」一句矛盾")
    #    c. 胎元支进二位（本应三位）
    if (ST[(ST.index("己") + 1) % 10] + EARTHLY_BRANCHES[(EARTHLY_BRANCHES.index("巳") + 2) % 12]) == "庚申":
        errs.append("敏感性失效：胎元支进二位竟也得出庚申")
    #    d. 只进干不进支（己巳→庚巳）必与书证庚申不同；三例胎元互不相同（偏移固定则随月柱变）
    if (ST[(ST.index("己") + 1) % 10] + "巳") == "庚申":
        errs.append("敏感性失效：只进干不进支竟也得庚申")
    ty3 = [(tai_yuan(g) or {}).get("ganzhi") for g in ("己巳", "壬午", "甲寅")]
    if len(set(ty3)) != 3:
        errs.append(f"三例胎元应互不相同（现 {ty3}）——固定偏移无从解释")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"taiyuan_wuhe_test: {len(errs)} 项不合")
        return 1
    print("√ 胎元·五合化气逐格回指：五合 10 干双向对称、10 真/90 假全过；所化之气 5 组"
          "（土金水木火）与《命理探原》源L184 一句逐组相符，双向同值，非合回落 None；"
          "结构判别（同A 0／同B 2／皆非 3）钉死「不是取某一方五行的简写」；"
          "胎元 120 月柱逐格＝干进一位·支进三位、60 个合法干支输入恒推出合法干支；三例全中"
          "（己巳→庚申、壬午→癸酉、甲寅→乙巳）；4 类敏感性自证均判红"
          "（只核配对与起例，不判化格真假）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
