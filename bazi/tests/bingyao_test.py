# -*- coding: utf-8 -*-
"""病药判据书证核验：五行层 5 条 ＋ 十神层 3 条 ＋ 「从重者论」取法（八字科；603 批立）。

**为什么查这一块**

`bingyao.py`（病药）已经进报告：`analyze.py` 把它落成 `bing_yao` 标签与
`conclusion.verdicts[]` 的 `bing_yao`／`bing_yao_medicine` 两条，narrate 也渲染它。
但它是本科**唯一没有专属机器断言的判据模块**——`tests/` 里没有病药测试，
`data/verdicts.json` 的「病药引文」节只有 4 个键（label／thesis／所本／note），
且 note 原是**概括**（「病＝原所害之神，药＝得一字以去之」），不是书源句。
本批把这一节连同 `BING_RULES_BY_KE`／`BING_RULES_BY_GOD` 逐条回指到底本。

**603 批实测结论（本文件守的就是这个状态）**

    ① 病药总纲成立：thesis／note 全部改为源L40 逐字句
    ② 五行层「病＝有余、药＝所克」**有书证**，但逐字依据在《损益生长四药说类》源L47
       （不是《病药说类》）；土→木／木→金／金→火三对逐字，火→水／水→土属通例推得
    ③ 五个病名里只有「土厚埋金」逐字；「土重埋身」「木旺折身」「金重伐身」「火炎焚身」
       「水泛身浮」五串在 24 份底本**逐串 0 命中**——是引擎拟的名，basis 里明写「引擎拟名」
    ④ 十神层：比肩夺财／枭神夺食两条**逐字可回指**（源L40）；「印重财轻」**底本有**但属
       子平书系（千里命稿 L1087／子平真诠评注 L444），不在神峰病药章——引擎的「印为病、
       财为药」是推得，provenance 标 generalization 正确
    ⑤ 书的病不止「旺」一种：另有雕／枯／弱三病与损／益／生长三药，引擎**零实现**（登记）
    ⑥ 原 basis 把底本「以火为例」的句子用 {axis} 变量插值 ⇒ **引号内非逐字**，本批改正

对应文档：`bazi/references/bazi_bingyao.md`。零行为变更：只改引注文本与注释，
判据（取月令主轴、配对病药十神）与表值一律未动——40 个金标用例遮蔽全部 basis 后
conclusion 哈希改前改后同为 `d295efc178f45aab`（见文档 §七）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BAZI = HERE.parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
for sub in ("core", "scripts"):
    if str(BAZI / sub) not in sys.path:
        sys.path.insert(0, str(BAZI / sub))

from bazi_factors import _common as CM  # noqa: E402
from bazi_factors.bingyao import LIT_PAIR_CITE  # noqa: E402

SRC = BAZI / "data" / "sources"
SF_DZ = SRC / "shenfeng_tongkao_dz.dz.txt"      # 《神峰通考》dz（病药说类在 L39–40）
SF_WX = SRC / "shen-feng-tong-kao.wikitext.txt"  # 《神峰通考》wikitext（同段在 L74）
ML_DZ = SRC / "mingli_tanyuan_dz.dz.txt"         # 《命理探源》（L1050 为病药段转录）
QL = SRC / "qianli_minggao_dz.dz.txt"             # 《千里命稿》
ZP = SRC / "ziping_zhenquan_pingzhu_dz.dz.txt"    # 《子平真诠评注》
VERDICTS = BAZI / "data" / "verdicts.json"

L_BING = 40          # 病药说类正文行（dz）
L_SUN = 47           # 损益生长四药说类「损」条行（dz）
L_DIAO = 42          # 雕枯旺弱四病说类首条行（dz）
WX_BING = 74         # 病药说类正文行（wikitext）
WX_SUN = 88          # 损益生长四药说类「损」条行（wikitext）
ML_BING = 1050       # 《命理探源》病药段行

# 底本逐字句（照录，不改字）
Q_BING_DEF = "何以为之病？原八字中原所害之神也；何以为之药？如八字原有所害之字，而得一字以去之谓了"
Q_THESIS = "有病方为贵，无伤不是奇；格中如去病，财禄两相随"
Q_TUKAO = "如金日干，则为土厚埋金"
Q_TUKAO_YAO = "是则土为诸格之病，俱喜木为医药，以去其病也"
Q_BISHAI = "如用财见比肩为病，喜见官杀为药也"
Q_XIAOSHEN = "如用食神伤官，以印为病，喜财为药也"
Q_CONGZHONG = ("如八字中看了日干，次看了月令，且如月令中支中所属是火，先看月令中此一火字起，"
               "又看年上或火，又看月时上或有火，宜将以上各火做一处看，或为病，或非病…故曰：从重者论")
Q_SUN_YU = "损者，损其有余也"
Q_SUN_MU = "若木有余之病，用金以制之"
Q_SUN_JIN = "金气有余之病，用火以克之"
Q_BISHAI_YI = "如用财见比肩为病，喜官煞为药也"   # 《命理探源》异文：官**煞**

# 引擎拟的病名（底本逐串 0 命中）
ENGINE_NAMES = ("土重埋身", "木旺折身", "木多塞塞", "金重伐身", "火炎焚身", "水泛身浮")
# 十神层病名「印重财轻」：**底本有**（子平书系），但不在神峰病药章——见 §④
GOD_NAME_OTHER_BOOK = "印重财轻"
QL_GOD = 1087        # 《千里命稿》「日强印重财轻，即怕七杀…」
ZP_GOD = 444        # 《子平真诠评注》「即或印重财轻而兼露伤食…」

_LINES: dict[str, list[str]] = {}


def lines_of(path: Path) -> list[str]:
    key = str(path)
    if key not in _LINES:
        _LINES[key] = path.read_text(encoding="utf-8").splitlines()
    return _LINES[key]


def hit(path: Path, line: int, quote: str) -> bool:
    """引文须为该底本该行的逐字子串（省略号分段，段段都要在）。"""
    ls = lines_of(path)
    if not (0 < line <= len(ls)):
        return False
    seg = ls[line - 1]
    return all(p in seg for p in quote.split("…"))


def all_sources() -> list[Path]:
    return sorted(SRC.glob("*.txt"))


OK_MSG = ("√ 病药判据：总纲与取法逐字命中源L40（dz L40／wikitext L74）；"
          "药方向三对逐字（土→木／木→金／金→火）、两对引擎口径；"
          "五个引擎拟病名在 24 份底本 0 命中已钉、「印重财轻」属子平书另一体系已分开；"
          "四病四药零实现已登记")


def _report(errs: list[str]) -> int:
    if errs:
        print("× 病药判据书证核对未过：")
        for e in errs:
            print("   -", e)
        return 1
    print(OK_MSG)
    return 0


# ============================================================ ① 总纲逐字
def check_thesis(errs: list[str], data: dict | None = None) -> None:
    data = json.loads(VERDICTS.read_text(encoding="utf-8")) if data is None else data
    bing = data["病药引文"]
    if Q_THESIS not in bing["thesis"]:
        errs.append(f"病药 thesis 非底本逐字：{bing['thesis']!r}")
    if not hit(SF_DZ, L_BING, Q_THESIS):
        errs.append(f"《神峰通考》源L{L_BING} 未见 thesis 句")
    if not hit(SF_WX, WX_BING, Q_THESIS):
        errs.append(f"《神峰通考》wikitext 源L{WX_BING} 未见 thesis 句")
    if Q_BING_DEF not in bing["note"]:
        errs.append("病药 note 未含底本逐字定义句（须照录源L40）")
    if not hit(SF_DZ, L_BING, Q_BING_DEF):
        errs.append(f"《神峰通考》源L{L_BING} 未见病/药定义句")
    if "源L40" not in bing["所本"]:
        errs.append("病药 所本 未带源L（书证须可回指）")


# ============================================================ ② 药方向覆盖
def check_pair_cover(errs: list[str], pairs: dict | None = None) -> None:
    """引擎的「病＝有余、药＝所克」逐字依据在《损益生长四药说类》，不在《病药说类》。"""
    pairs = LIT_PAIR_CITE if pairs is None else pairs
    if not hit(SF_DZ, L_SUN, Q_SUN_YU):
        errs.append(f"《神峰通考》源L{L_SUN} 未见「{Q_SUN_YU}」——五行层的书证位置变了？")
    if not hit(SF_DZ, L_SUN, Q_SUN_MU):
        errs.append(f"《神峰通考》源L{L_SUN} 未见「{Q_SUN_MU}」")
    if not hit(SF_DZ, L_SUN, Q_SUN_JIN):
        errs.append(f"《神峰通考》源L{L_SUN} 未见「{Q_SUN_JIN}」")
    if not hit(SF_DZ, L_BING, Q_TUKAO_YAO):
        errs.append(f"《神峰通考》源L{L_BING} 未见「{Q_TUKAO_YAO}」")
    # 表里的五行层药方向必须与底本三对逐字一致（dict 键是五行轴，值元组首位是**病名**）
    for axis, (_name, yao, prov) in CM.BING_RULES_BY_KE.items():
        if (axis, yao) not in pairs and prov == "source_backed_exact":
            errs.append(f"五行层 {axis}→{yao} 标 source_backed_exact，却不在逐字覆盖表里")
    for pair in pairs:
        axis, yao = pair
        got = CM.BING_RULES_BY_KE.get(axis)
        if not got or got[1] != yao:
            errs.append(f"逐字覆盖表里的 {axis}→{yao} 与 BING_RULES_BY_KE 不符")


# ============================================================ ③ 引擎拟名 0 命中
def check_engine_names(errs: list[str], names: tuple | None = None) -> None:
    """五个病名在库内 0 命中——它们是引擎拟的，basis 必须这么标。"""
    names = ENGINE_NAMES if names is None else names
    for name in names:
        found = []
        for p in all_sources():
            for i, l in enumerate(lines_of(p)):
                if name in l:
                    found.append(f"{p.name}:{i + 1}")
                    break
        if found:
            errs.append(f"引擎拟名「{name}」竟在底本出现 {found[:2]}——拟名结论作废，须重核")
    # 且这些名字必须真的在用（否则断言的是空对象）
    used = {v[0] for v in CM.BING_RULES_BY_KE.values()}
    for name in names:
        if not any(name in u for u in used):
            errs.append(f"引擎拟名「{name}」已不在 BING_RULES_BY_KE 里——登记须重核")
    if not any(GOD_NAME_OTHER_BOOK == g[0] for g in CM.BING_RULES_BY_GOD):
        errs.append(f"十神层已无「{GOD_NAME_OTHER_BOOK}」——登记须重核")
    # 「印重财轻」在库内**有**出处，但不在神峰病药章——它是子平书语，引擎的「印为病、财为药」
    # 是推得（底本那两句讲的是印重则财轻、喜伤食制煞生财，不是「以财为药」）。
    if GOD_NAME_OTHER_BOOK in lines_of(SF_DZ)[L_BING - 1]:
        errs.append("神峰病药章里竟出现「印重财轻」——跨书归属结论须重核")
    for path_, ln in ((QL, QL_GOD), (ZP, ZP_GOD)):
        if not hit(path_, ln, GOD_NAME_OTHER_BOOK):
            errs.append(f"{path_.name} 源L{ln} 未见「{GOD_NAME_OTHER_BOOK}」——子平书出处没了？")


# ============================================================ ④ 十神层两条逐字
def check_god_rules(errs: list[str], rules: tuple | None = None) -> None:
    rules = CM.BING_RULES_BY_GOD if rules is None else rules
    if not hit(SF_DZ, L_BING, Q_BISHAI):
        errs.append(f"《神峰通考》源L{L_BING} 未见「{Q_BISHAI}」")
    if not hit(SF_DZ, L_BING, Q_XIAOSHEN):
        errs.append(f"《神峰通考》源L{L_BING} 未见「{Q_XIAOSHEN}」")
    if not hit(ML_DZ, ML_BING, Q_BISHAI_YI):
        errs.append(f"《命理探源》源L{ML_BING} 未见异文「{Q_BISHAI_YI}」（第二书源也没了？）")
    if Q_BISHAI in lines_of(ML_DZ)[ML_BING - 1]:
        errs.append("《命理探源》竟作「官杀」——异文登记须重核（该本作「官煞」）")
    prov = {g[0]: g[5] for g in rules}
    if prov.get("比肩夺财") != "source_informed_generalization":
        errs.append("比肩夺财 的 provenance 变了（书给的是「比肩／官杀」，引擎集合更宽）")
    if prov.get("枭神夺食") != "source_backed_exact":
        errs.append("枭神夺食 的 provenance 变了（源L40「如用食神伤官，以印为病，喜财为药也」逐字）")


# ============================================================ ⑤ 「从重者论」取法
def check_qufa(errs: list[str]) -> None:
    if not hit(SF_DZ, L_BING, Q_CONGZHONG):
        errs.append(f"《神峰通考》源L{L_BING} 未见「从重者论」取法句")
    if not hit(SF_WX, WX_BING, Q_CONGZHONG):
        errs.append(f"《神峰通考》wikitext 源L{WX_BING} 未见「从重者论」取法句")
    # 引擎主轴＝月令本气（结构相合）：轴必须等于月支五行
    from bazi_factors._common import BRANCH_ELEMENTS
    for mbranch, want in (("子", "水"), ("寅", "木"), ("巳", "火"), ("申", "金"), ("辰", "土")):
        if BRANCH_ELEMENTS.get(mbranch) != want:
            errs.append(f"月支 {mbranch} 的五行应是 {want}，实为 {BRANCH_ELEMENTS.get(mbranch)}")


# ============================================================ ⑥ 四病四药零实现
def check_missing_sections(errs: list[str]) -> None:
    """底本有雕／枯／旺／弱四病与损／益／生长四药，引擎只做「旺」一支——登记这个缺口。"""
    for i, word in ((L_DIAO, "何以为之雕也"), (L_DIAO + 1, "何以为之枯也"),
                    (L_DIAO + 2, "何以为之旺也"), (L_DIAO + 3, "何以为之弱也")):
        if not hit(SF_DZ, i, word):
            errs.append(f"《神峰通考》源L{i} 未见「{word}」——四病章结构变了？")
    if "雕" in CM.BING_RULES_BY_KE or "枯" in CM.BING_RULES_BY_KE:
        errs.append("五行层出现了「雕／枯」键——若已实现须同步改本文档的「零实现」登记")
    if len(CM.BING_RULES_BY_KE) != 5:
        errs.append(f"五行层应仍为 5 键（只做旺一支），实为 {len(CM.BING_RULES_BY_KE)}")


# ============================================================ ⑦ basis 不得插值
def check_basis_no_interp(errs: list[str]) -> None:
    """原 basis 把底本「以火为例」的句子用 {axis} 插值——引号内必须回到逐字。"""
    from chart import chart
    from analyze import analyze
    a = analyze(chart("病药探", datetime_str="1984-12-08 08:00", gender="女"))
    basis = ((a.get("bing_yao") or {}).get("bing") or {}).get("basis") or ""
    if not basis:
        errs.append("病药 basis 为空——取样失败或字段改名")
        return
    if "所属是水" in basis or "此一水字起" in basis:
        errs.append("basis 里又出现按主轴插值的引文（{axis} 替换底本的「火」）")
    for seg in basis.split("「")[1:]:
        q = seg.split("」")[0]
        if q.startswith("如八字中看了日干"):
            if not hit(SF_DZ, L_BING, q):
                errs.append(f"basis 首段引文非底本逐字：{q[:30]}")


# ============================================================ ⑧ 门可见性
def check_gate_visible(errs: list[str]) -> None:
    src = (BAZI / "scripts" / "bazi_factors" / "bingyao.py").read_text(encoding="utf-8")
    n = sum(1 for l in src.splitlines() if "源L" in l)
    if n < 4:
        errs.append(f"bingyao.py 含源L 的行应 ≥4，实得 {n}——引注被回退？")
    if "L5238" in src:
        errs.append("bingyao.py 仍留着错行号 L5238（假化章命例实为源L5247）")
    v = (BAZI / "data" / "verdicts.json").read_text(encoding="utf-8")
    if "源L40" not in v:
        errs.append("verdicts.json 的病药节已无源L40——书证被回退？")


# ============================================================ ⑨ 变异自证
def check_mutations(errs: list[str]) -> None:
    e: list[str] = []
    bad = json.loads(VERDICTS.read_text(encoding="utf-8"))
    bad["病药引文"]["thesis"] = "有病方为贵，无伤不是奇"   # 砍掉后半句
    check_thesis(e, bad)
    if not e:
        errs.append("变异①未被识别：thesis 被改坏仍判通过")
    e = []
    bad = json.loads(VERDICTS.read_text(encoding="utf-8"))
    bad["病药引文"]["note"] = "（病＝原所害之神）"   # 退回概括
    check_thesis(e, bad)
    if not e:
        errs.append("变异②未被识别：note 退回概括仍判通过")
    e = []   # ③ 覆盖表里删掉一对（土→木）→ 覆盖表判红
    bad_pairs = {k: v for k, v in LIT_PAIR_CITE.items() if k != ("土", "木")}
    check_pair_cover(e, bad_pairs)
    if not e:
        errs.append("变异③未被识别：覆盖表被改坏仍判通过")
    e = []   # ④ 把「枭神夺食」的 provenance 改成 generalization → 十神层判红
    bad_rules = tuple(
        (g[0], g[1], g[2], g[3], g[4], "source_informed_generalization")
        if g[0] == "枭神夺食" else g for g in CM.BING_RULES_BY_GOD)
    check_god_rules(e, bad_rules)
    if not e:
        errs.append("变异④未被识别：十神层书证被改坏仍判通过")
    e = []   # ⑤ 把「土厚埋金」（底本有）当成引擎拟名 → 判红
    check_engine_names(e, ENGINE_NAMES + ("土厚埋金",))
    if not e:
        errs.append("变异⑤未被识别：引擎拟名判定失效")


def main() -> int:
    errs: list[str] = []
    checks = (
        ("① 总纲逐字", check_thesis),
        ("② 药方向覆盖", check_pair_cover),
        ("③ 引擎拟名 0 命中", check_engine_names),
        ("④ 十神层两条逐字", check_god_rules),
        ("⑤ 从重者论取法", check_qufa),
        ("⑥ 四病四药零实现", check_missing_sections),
        ("⑦ basis 不得插值", check_basis_no_interp),
        ("⑧ 门可见性", check_gate_visible),
        ("⑨ 变异自证", check_mutations),
    )
    for name, fn in checks:
        before = len(errs)
        fn(errs)
        if len(errs) > before and "-v" in sys.argv:
            print(f"  [{name}] 红 {len(errs) - before} 条")
    return _report(errs)


if __name__ == "__main__":
    raise SystemExit(main())
