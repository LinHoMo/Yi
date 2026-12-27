# -*- coding: utf-8 -*-
"""649 批：印逢财退位核查（`strength.pattern_yin_cai`）——书的关系判据落成读数，不覆盖 `pattern`。

一、为什么单做这一条
  648 批的影子对照证明：会支／透干两种**几何**判据无论怎么组合，7 例书证最多补到 6／7，
  剩下 PBC002 补不了——书说「印逢财而退位」，要的是**财克印**这层关系，不是「透没透字」。
  本批就把这层关系单独读出来，仍然**不改 `pattern`、不进评分**。

二、口径（只登记）
  · `印透`／`财透`：年月时天干上的正偏印／正偏财；
  · `印财同透`：两侧皆非空——「财能克印」的前置成立，但书没给「夺尽」的权重；
  · `退位`：印财同透且月令本气之十神不是印（本气即印时印有根，书未言退）；
  · `剩余格`：退位后按本气仍定的格（＝现行 `pattern`），只用于对照；
  · 书给了「印退位」这个结论，**没给「退位后取谁」**的判据——PBC002 书说「格成伤官」，
    剩余格却是正官格，故只摆分歧、不替书补这一步。
"""
import hashlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bazi" / "scripts"))

from chart import chart_from_pillars                  # noqa: E402
from analyze import analyze                           # noqa: E402
from narrate import narrate                           # noqa: E402
from render import render                             # noqa: E402
from bazi_factors.strength import strength_and_pattern  # noqa: E402
from yishu_core.relations import ten_god              # noqa: E402

if hasattr(sys, "stdout") and hasattr(sys, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

DZ = ROOT / "bazi" / "data" / "sources" / "ziping_zhenquan_pingzhu_dz.dz.txt"
BOOK = ROOT / "bazi" / "data" / "rules" / "pattern_book_cases.json"
CASES = ROOT / "bazi" / "data" / "cases" / "bazi_classical_cases.json"
SRC = ROOT / "bazi" / "scripts" / "bazi_factors" / "strength.py"

QUOTE = "乙生申月，透壬化印，而又透戊，则财能生官，印逢财而退位，虽通月令，格成伤官，戊官忌见"

# 7 例见证集的现行格（647 时点读数，本批一字不许动）
WANT_PATTERN = {
    "PBC001": "正财格", "PBC002": "正官格", "PBC003": "伤官格", "PBC004": "伤官格",
    "PBC005": "偏印格", "PBC006": "月刃格", "PBC007": "偏财格",
}
# 68 例全库：印财同透（＝退位）的 14 例
WANT_BOTH = {"MT017", "ZC003", "ZC015", "ZP009", "ZP012", "ZP020", "ZP031", "QL001", "ZC016", "ZC018", "ZC019", "ZC022", "ZC024", "ZC025", "ZC028"}
# 三盘正文指纹。第八百四十六批逐盘核对：交运日期、岁运同期、流月年份及报告简答
# 改变文字长度。印逢财退位的登记结果与主格未变，仍独立于报告和评分。
# 2026-11-25 规则链修复批：实证盘 reason 串去掉误加的「合神不专一（两合相并）」（B2，
# 年干五合不计入专一性计数）；假化标签、格局（伤官格）、强弱（偏弱 -4.7）均不变，
# 仅 reason 文案与正文长度随串变化；甲日／庚日两盘指纹未动。
# 866 批默认报告改为先回答、再列机械依据与规则轨迹。动态审定条目另测。
WANT_FP = {
    "实证盘": ("6253", "2a4f9a86524ab3dc", "1809", "2297ab356173ad0d"),
    "甲日": ("6356", "c28582e069160ca8", "1774", "97f8e7f7b3c2ca5a"),
    "庚日": ("6130", "1666c916b1f8e4cf", "1724", "f0f4996cd12a83ae"),
}
FP_CHARTS = {
    "实证盘": ({"year": "壬子", "month": "壬辰", "day": "丁酉", "hour": "甲辰"}, "男"),
    "甲日": ({"year": "甲子", "month": "丙寅", "day": "甲戌", "hour": "丁卯"}, "男"),
    "庚日": ({"year": "庚申", "month": "甲申", "day": "庚午", "hour": "丙戌"}, "女"),
}


def read(pillars, gender="男"):
    return strength_and_pattern(chart_from_pillars(pillars, gender=gender))


def full_cases() -> list[dict]:
    raw = json.loads(io.open(CASES, encoding="utf-8").read())
    items = raw.get("cases") or raw
    return [c for c in items if (c.get("pillars") or {}) and len(c["pillars"]) == 4]


def main() -> int:
    errs: list[str] = []
    dz = DZ.read_text(encoding="utf-8")
    src = SRC.read_text(encoding="utf-8")

    # ------------------------------------------------ ① 书证：底本与代码里的引文同句
    if QUOTE not in dz:
        errs.append("源L157 引文不在底本里（底本可能换了）")
    # 代码里的长句按行拼接过，比对前先把引号、加号与空白都抹平
    squash = lambda s: "".join(s.split()).replace('"', "").replace("+", "")   # noqa: E731
    if squash(QUOTE) not in squash(src):
        errs.append("`strength.py` 的 `书则` 未逐字内联该书句")

    # ------------------------------------------------ ② PBC002 实测（书的关系例）
    pbc = json.loads(io.open(BOOK, encoding="utf-8").read())
    p2 = next(c for c in pbc["cases"] if c["id"] == "PBC002")
    sp2 = read(p2["pillars"], p2.get("gender", "男"))
    y2 = sp2["pattern_yin_cai"]
    if [x["十神"] for x in y2["印透"]] != ["正印", "正印"]:
        errs.append(f"PBC002 印透为 {[x['十神'] for x in y2['印透']]}，应为两壬正印")
    if [x["十神"] for x in y2["财透"]] != ["正财"]:
        errs.append(f"PBC002 财透为 {[x['十神'] for x in y2['财透']]}，应为戊正财")
    if not (y2["印财同透"] and y2["退位"]):
        errs.append("PBC002 印财同透／退位应均为 True——书明写「印逢财而退位」")
    if y2["剩余格"] != sp2["pattern"] or sp2["pattern"] != "正官格":
        errs.append(f"PBC002 剩余格 {y2['剩余格']} 与现行 {sp2['pattern']} 不一致，或现行格非正官格")
    if "伤官" in y2["剩余格"]:
        errs.append("剩余格不得写成伤官格——书说「格成伤官」但引擎推不出，只可摆分歧")

    # ------------------------------------------------ ③ 不覆盖：7 例 pattern 一字未动
    for c in pbc["cases"]:
        got = read(c["pillars"], c.get("gender", "男"))
        if got["pattern"] != WANT_PATTERN[c["id"]]:
            errs.append(f"{c['id']}：现行格 {got['pattern']}，锁数 {WANT_PATTERN[c['id']]}——本批不得改格名")
        if not got["pattern_basis"].startswith("月令本气十神="):
            errs.append(f"{c['id']}：pattern_basis 形态被改（{got['pattern_basis']}）")
        if not isinstance(got["pattern"], str):
            errs.append(f"{c['id']}：pattern 须仍是单个字符串")
    # 新子键只在 strength 内、不进 analyze 顶层
    a = analyze(chart_from_pillars(p2["pillars"], gender=p2.get("gender", "男")))
    if "pattern_yin_cai" in a:
        errs.append("`pattern_yin_cai` 出现在 analyze 顶层——应只在 strength 内")
    if "pattern_yin_cai" not in (a.get("strength") or {}):
        errs.append("`pattern_yin_cai` 未落在 strength 内")
    if len(a) != 34:
        errs.append(f"analyze 顶层键 {len(a)}，锁数 34（866 批增 question_calendar、rule_trace 后）——本批不得改键面")

    # ------------------------------------------------ ④ 全库读数锁数
    both, ids = 0, set()
    for c in full_cases():
        sp = read(c["pillars"])
        y = sp["pattern_yin_cai"]
        if y["印财同透"]:
            both += 1
            ids.add(c["id"])
            if y["剩余格"] != sp["pattern"]:
                errs.append(f"{c['id']}：剩余格与现行格不一致")
    if both != 15:
        errs.append(f"56 例印财同透 {both}，锁数 8")
    if ids != WANT_BOTH:
        errs.append(f"56 例同透名单不符：差 {sorted(WANT_BOTH - ids)} / 多 {sorted(ids - WANT_BOTH)}")

    # ------------------------------------------------ ⑤ 三盘正文指纹
    for name, (p, g) in FP_CHARTS.items():
        ch = chart_from_pillars(p, gender=g)
        ch["birth"] = {"gender": g, "datetime": "2000-04-16 10:00"}
        aa = analyze(ch)
        t = narrate(aa)
        for step in aa["rule_trace"]:
            step["evidence"] = []
        m = render(aa)
        want = WANT_FP[name]
        got = (str(len(t)), hashlib.sha256(t.encode()).hexdigest()[:16],
               str(len(m)), hashlib.sha256(m.encode()).hexdigest()[:16])
        if got != want:
            errs.append(f"{name}：正文指纹 {got} ≠ 锁 {want}")

    # ------------------------------------------------ ⑥ 变异：两条都必须判红
    # （PBC002 的月干戊→壬：财透消失，同透必须变 False）
    pil = dict(p2["pillars"])
    pil["month"] = "壬申"
    y_bad = read(pil)["pattern_yin_cai"]
    if y_bad["印财同透"]:
        errs.append("变异①未被识别：抹掉戊财后仍判「印财同透」")
    # （ten_god 参数顺序反过来算：印透应全空，同透必须变 False）
    day = p2["pillars"]["day"][0]
    wrong = [s for s in (p2["pillars"][k][0] for k in ("year", "month", "hour"))
             if ten_god(s, day) in ("正印", "偏印")]
    if wrong:
        errs.append(f"变异②不成立：反序调用 ten_god 竟仍得到印 {wrong}——正反同解，无法用作负例")

    if errs:
        print("× 印逢财退位核查：")
        for e in errs:
            print(f"   - {e}")
        return 1

    print("√ 印逢财退位核查（源L157 逐字）：PBC002 两壬正印＋戊正财→印财同透、退位 True、"
          "剩余格仍正官格（书说伤官，只摆分歧不补）；7 例现行格一字未动；"
          f"56 例中印财同透 {both} 例（{'／'.join(sorted(ids))}）；"
          "三盘 narrate／render 指纹与登记一致；本读数不进评分")
    return 0


if __name__ == "__main__":
    sys.exit(main())
