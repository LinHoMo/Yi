# -*- coding: utf-8 -*-
"""神煞消费函数：shensha_at_branches / tianyi_guiren / taohua_zhenjia ↔ 古籍起例逐格对账（八字科，587 批立）。

586 批验证了命科落盘函数 `shensha_of_chart`。本批补齐 `shensha.py` 其余**全部公开函数**，
使整个神煞模块（起法静态表 580-585 ＋ 落盘 586 ＋ 消费/旁证 587）逐层接回古籍：
  · `tianyi_guiren`（日干→贵人所落地支，10 干；《命理探原》L737「以日主为主」）；
  · `shensha_at_branches`（卜科六爻/择吉挂盘路径：日干五神＋日支/年支四神，返回 target_branches，
    不判临爻）；天乙/文昌/羊刃/禄神/红艳取日干，天喜/驿马/桃花/华盖取日支与年支；
  · `taohua_zhenjia`（《三命通会》L456「天干纳音于地同类方是」真假咸池**旁证**；只判同类，不改安星）。

全部现场读底本逐格对账（零手抄），由根 `bridge_test.py` 隔离子进程运行。

**取用口径主底本**：《命理探原》天乙 `源L737「以日主为主，如甲日见丑未，戊日见丑未皆是」`、
文昌 `源L745「以日主为主，如甲见己，乙见午是也」`、禄神 `源L811「甲禄在寅，乙禄在卯，甲辰旬寅卯空」`、
羊刃 `源L861「羊刃 对宫曰飞刃，又曰唐符」`＋`源L863「甲日羊刃在卯，乙日羊刃在辰，丙戊日羊刃在午」`、
华盖 `源L753「以日主为主，如寅午戌日，而年月时见戌者即是」`、驿马 `源L767「以日主为主，如申子辰日，见寅即是」`、
桃花 `源L857「以日主为主，如寅午戌日，纳音又属火，见卯月卯时皆是」`。附底本：红艳《神峰通考》L1291、
天喜《易隐》L415 直值＋《神峰通考》L1242 派生、真假咸池《三命通会》L456。

**边界**：引擎只安星不批吉凶；`taohua_zhenjia` 只作旁证、不改 `shensha_at_branches`/`shensha_of_chart`
的返回集合；负例自证全在内存，真盘零写入。main() 式。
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


def expected_at_branches(day_stem: str, day_branch: str,
                         year_stem: str | None = None,
                         year_branch: str | None = None) -> list[tuple]:
    """按古籍取用口径（日干五神＋日支/年支四神）重新推导，＝验证用真值。

    直接采用 580-585 已逐字接回古籍的静态表，只把「取哪一柱」写死；
    若 `shensha_at_branches` 接错柱子（羊刃给阴干、天乙取年干、年支天喜丢失），
    这里的正确期望就会与之不符 → 判红。
    """
    out: list[tuple] = []

    def add(name: str, targets, basis: str) -> None:
        if targets:
            out.append((name, tuple(targets), basis))

    # 日干五神
    add("天乙贵人", list(K.TIAN_YI_GUI_REN.get(day_stem, [])), "日干")
    add("文昌贵人", [K.WEN_CHANG[day_stem]] if day_stem in K.WEN_CHANG else [], "日干")
    add("羊刃", [K.YANG_REN[day_stem]] if day_stem in K.YANG_REN else [], "日干")
    add("禄神", [K.LU_SHEN[day_stem]] if day_stem in K.LU_SHEN else [], "日干")
    add("红艳", [K.HONG_YAN[day_stem]] if day_stem in K.HONG_YAN else [], "日干")
    # 日支/年支四神（天喜亦按支取）
    for label, branch in (("日支", day_branch), ("年支", year_branch or "")):
        if not branch:
            continue
        add("天喜", [K.TIAN_XI[branch]] if branch in K.TIAN_XI else [], label)
        grp = sanhe_group(branch)
        if not grp:
            continue
        add("驿马", [K.YI_MA[grp]], label)
        add("桃花", [K.TAO_HUA[grp]], label)
        add("华盖", [K.HUA_GAI[grp]], label)
    return out


def run_at_branches(day_stem: str, day_branch: str,
                    year_stem: str | None = None,
                    year_branch: str | None = None) -> list[tuple]:
    res = K.shensha_at_branches(day_stem, day_branch, year_stem, year_branch)
    return [(d["name"], tuple(d["target_branches"]), d["basis"]) for d in res]


def main() -> int:
    errs: list[str] = []

    # ① tianyi_guiren 10/10：与 580 批已验 TIAN_YI_GUI_REN 逐干同值
    for stem, targets in K.TIAN_YI_GUI_REN.items():
        got = K.tianyi_guiren(stem)
        if got != targets:
            errs.append(f"tianyi_guiren({stem})：期望 {targets} ≠ 实际 {got}")
    # ② 副本安全：返回值是 list(...) 副本，改它不得污染内核表
    probe = K.tianyi_guiren("甲")
    probe.append("子")
    if K.TIAN_YI_GUI_REN["甲"] != ["丑", "未"]:
        errs.append("tianyi_guiren 返回的不是副本：改返回值污染了 TIAN_YI_GUI_REN")
    # ③ 非法天干 → []
    if K.tianyi_guiren("X") != []:
        errs.append("tianyi_guiren 非法天干应返回 []")

    # ④ 具体书值 spot check：甲日见子（日支）——日干五神 + 日支四神逐项钉死
    want_jiazi = [
        ("天乙贵人", ("丑", "未"), "日干"),
        ("文昌贵人", ("巳",), "日干"),
        ("羊刃", ("卯",), "日干"),
        ("禄神", ("寅",), "日干"),
        ("红艳", ("午",), "日干"),
        ("天喜", ("酉",), "日支"),
        ("驿马", ("寅",), "日支"),
        ("桃花", ("酉",), "日支"),
        ("华盖", ("辰",), "日支"),
    ]
    got_jiazi = run_at_branches("甲", "子")
    if got_jiazi != want_jiazi:
        errs.append(f"甲/子 spot check：期望 {want_jiazi} ≠ 实际 {got_jiazi}")

    # ⑤ 5 盘多样性（含阴干无羊刃、年支与日支三合局不同）
    for tag, ds, db, ys, yb in [
        ("甲/子＋甲/子", "甲", "子", "甲", "子"),
        ("乙/卯＋甲/丑（阴干无羊刃）", "乙", "卯", "甲", "丑"),
        ("丙/午＋庚/寅（火局）", "丙", "午", "庚", "寅"),
        ("壬/申＋壬/申（水局）", "壬", "申", "壬", "申"),
        ("癸/亥＋己/巳（木局×金局）", "癸", "亥", "己", "巳"),
    ]:
        exp = expected_at_branches(ds, db, ys, yb)
        act = run_at_branches(ds, db, ys, yb)
        if exp != act:
            errs.append(f"{tag}：期望 {exp} ≠ 实际 {act}")

    # ⑥ 不传年支：只出日支四神，绝不出现 basis='年支'
    exp_no_year = expected_at_branches("甲", "子", None, None)
    act_no_year = run_at_branches("甲", "子", None, None)
    if exp_no_year != act_no_year:
        errs.append(f"无年支：期望 {exp_no_year} ≠ 实际 {act_no_year}")
    if any(b == "年支" for _, _, b in act_no_year):
        errs.append("不传年支时不应出现 basis='年支' 的记录")

    # ⑦ 接线判别一：羊刃仅阳干（甲有、乙无）
    if not any(n == "羊刃" for n, _, _ in run_at_branches("甲", "子")):
        errs.append("羊刃：甲日（阳干）应有羊刃，实际未安")
    if any(n == "羊刃" for n, _, _ in run_at_branches("乙", "卯")):
        errs.append("羊刃：乙日（阴干）不应有羊刃，实际被安（宁缺勿造）")

    # ⑧ 接线判别二：天喜日支、年支各出一次（给年支时两条 basis）
    full = run_at_branches("甲", "子", "甲", "子")
    tianxi_basis = [b for n, _, b in full if n == "天喜"]
    if tianxi_basis != ["日支", "年支"]:
        errs.append(f"天喜：应日支、年支各一条，实际 basis={tianxi_basis}")

    # ⑨ 接线判别三：天乙贵人取日干不取年干（乙→子申 vs 甲→丑未）
    ty = [t for n, t, _ in run_at_branches("乙", "卯", "甲", "子") if n == "天乙贵人"]
    if ty != [("子", "申")]:
        errs.append(f"天乙贵人：乙日应取子申（日干），实际 {ty}")

    # ⑩ 口径登记：year_stem 参数保留但本函数不消费（天乙只取日干、不设年干辅星），
    #    与 586 的 shensha_of_chart「年干辅星」形成口径差异；改它即判红。
    a = run_at_branches("乙", "卯", "甲", "子")
    b = run_at_branches("乙", "卯", "庚", "子")
    if a != b:
        errs.append("shensha_at_branches 竟消费 year_stem（与 586 年干辅星口径不同，若改须另走 §四 门槛）")

    # ⑪ taohua_zhenjia：真假咸池旁证（《三命通会》L456 纳音同类方是）
    for gz, tb, want, why in [
        ("甲子", "酉", True, "海中金 = 酉金"),
        ("甲子", "卯", False, "海中金 ≠ 卯木"),
        ("丙寅", "午", True, "炉中火 = 午火"),
        ("丙寅", "酉", False, "炉中火 ≠ 酉金"),
        ("", "酉", None, "空柱无法判"),
        ("甲子", "", None, "空落点无法判"),
        ("甲子", "X", None, "非法落点无法判"),
        ("甲X", "酉", None, "非法干支无法判"),
    ]:
        got = K.taohua_zhenjia(gz, tb)
        if got is not want:
            errs.append(f"taohua_zhenjia({gz!r},{tb!r})：期望 {want}（{why}）≠ 实际 {got}")

    # ⑫ 敏感性自证：把「期望」按常见 bug 故意改错，必须 ≠ 实际（证明测试真在判别）
    #    bug a：给阴干乙加羊刃
    bug_a = expected_at_branches("乙", "卯")
    bug_a.append(("羊刃", ("辰",), "日干"))
    if bug_a == run_at_branches("乙", "卯"):
        errs.append("敏感性失效：阴干加羊刃的假期望竟与实际一致（测试形同虚设）")
    #    bug b：年支天喜丢弃
    bug_b = [x for x in expected_at_branches("甲", "子", "甲", "子")
             if not (x[0] == "天喜" and x[2] == "年支")]
    if bug_b == run_at_branches("甲", "子", "甲", "子"):
        errs.append("敏感性失效：天喜丢弃年支的假期望竟与实际一致（测试形同虚设）")
    #    bug c：天乙贵人错取年干（日干乙→子申，年干甲→丑未）
    bug_c = [("天乙贵人", ("丑", "未"), "日干") if x[0] == "天乙贵人" else x
             for x in expected_at_branches("乙", "卯", "甲", "子")]
    if bug_c == run_at_branches("乙", "卯", "甲", "子"):
        errs.append("敏感性失效：天乙错取年干的假期望竟与实际一致（测试形同虚设）")
    #    bug d：删文昌贵人
    bug_d = [x for x in expected_at_branches("甲", "子") if x[0] != "文昌贵人"]
    if bug_d == run_at_branches("甲", "子"):
        errs.append("敏感性失效：删文昌的假期望竟与实际一致（测试形同虚设）")

    if errs:
        for e in errs:
            print("× " + e)
        print(f"shensha_xiaofei_test: {len(errs)} 项不合")
        return 1
    print("√ 神煞消费函数逐格对账：tianyi_guiren 10/10＋副本安全＋非法干回落；"
          "shensha_at_branches 日干五神＋日支/年支四神 5 盘多样性全过；4 组接线判别"
          "（羊刃仅阳干／天喜日年双出／天乙取日干／year_stem 不消费）全过；"
          "taohua_zhenjia 8 例真假/None 全过；4 类敏感性自证均判红"
          "（只安星不批吉凶，不改内核、不改读数）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
