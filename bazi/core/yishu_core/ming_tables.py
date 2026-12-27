# -*- coding: utf-8 -*-
"""命科补表（Ming Tables）—— 八字四柱所需、而 core 此前没有的规则表。

依 SKILL.md：「学科若需要内核没有的表（如八字的藏干、十神），
加到内核并标注只有哪几科用，不要开第二个真值源。」本模块即命科（四柱八字）的补表，
**唯一消费方：命科 `bazi`**（藏干十神 / 大运起法 / 命宫身宫）。

收录：藏干、大运起法、命宫身宫。十神本身是「关系」，其推演在
relations.py（十神↔六亲同一张表），本模块只借它给藏干逐个定十神。

**纳音、三合局分组、神煞原本也住在这里**，但卜科（六爻）同样在取——
`bing_yao_shensha.py` 取 `shensha_at_branches`、`chain_tables.py` 取 `SAN_HE_GROUPS`、
旧 classical_tables 模块 取 `NAYIN`/`NAYIN_TO_ELEMENT`——与本模块「唯一消费方：命科」
的声明自相矛盾，即审计 B3「内核领域命名泄漏」。2026-09-29 按归属拆出，**取值零变化**：
  - 纳音 + 三合局分组 → `symbols.py`（干支五行关系；其章程本就写着「六合六冲三合三刑六破」，
    三合却一直不在里面，顺带补齐章程）
  - 神煞 → 新建 `shensha.py`（命、卜两科共用，消费方已在该模块头标注）

真值源纪律（两处须知）：
  1. 干支、五行、五虎遁、节气一律取自 ganzhi_calendar.py / symbols.py，不在此另抄。
  2. 三合局分组（申子辰…）唯一真值源在 `symbols.SAN_HE_GROUPS`；神煞中的驿马/桃花/华盖
     按三合局取，经 `symbols.sanhe_group` 调用，绝不再开第二份。

出处诚实：以下诸表多为子平通行定式（多托名《渊海子平》《三命通会》），
本环境无法逐字核对原文者，凡被 analyze 引用为判据，其 `verified` 一律标 false。
逐字可回指的那部分（`TIAO_HOU` 调候表，出自《穷通宝鉴》在库语料）不在此列。
出处与评测覆盖的**唯一登记处**：
  · `bazi/data/rules/rule_registry.json` → 条目 `ming.shensha`（安星出处
    与「在库书源否定/缺载」的考证结论）、`ming.tiaohou`（引文库指针 + 语料文件）、
    `ming.dayun`（起例书源 + corpus_line 行级锚点）；指针由
    `dev_tools/check_rule_registry.py` 回验（已接进 `dev_tools/check.py` 的 [12] 段；
    旧写法指向的 tests/test_ming_rule_registry.py（已随扁平化消失、从未重建）属自述的
    守卫并不存在——2026-10-10 把这句话说成真：先建校验器，再改指它）；
  · `bazi/data/verdicts.json` → analyze 引用为判据时的书源句。
（本段原写「详见 references 下的 rules.md」，该文件全仓不存在——2026-10-09 改指上面两处真路径，
 与 `core/yishu_core/shensha.py` 头注同一处口径。）
"""
from __future__ import annotations

from .ganzhi_calendar import (
    HEAVENLY_STEMS,
    EARTHLY_BRANCHES,
    TIGER_MONTH_STEM,
    ganzhi_pair,
)
from .symbols import BRANCH_ELEMENTS, nayin_of as _nayin_of
from . import relations as rel

# ================================================================ 藏干（人元司令）
# 地支所藏天干：本气在前，中气、余气依次。子平通行「三元藏干」。
# 十神由日主对每个藏干逐一推（见 canggan_ten_gods）。
CANG_GAN = {
    "子": ["癸"],
    "丑": ["己", "癸", "辛"],
    "寅": ["甲", "丙", "戊"],
    "卯": ["乙"],
    "辰": ["戊", "乙", "癸"],
    "巳": ["丙", "庚", "戊"],
    "午": ["丁", "己"],
    "未": ["己", "丁", "乙"],
    "申": ["庚", "壬", "戊"],
    "酉": ["辛"],
    "戌": ["戊", "辛", "丁"],
    "亥": ["壬", "甲"],
}
CANG_GAN_LAYER = ["本气", "中气", "余气"]


def hidden_stems(branch: str) -> list[str]:
    """地支 → 藏干列表（本气在前）；非法地支返回空。"""
    return list(CANG_GAN.get(branch, []))


def canggan_ten_gods(day_stem: str, branch: str) -> list[dict]:
    """某地支的每个藏干对日主的十神。返回 [{stem, ten_god, layer}]。"""
    out = []
    for i, stem in enumerate(CANG_GAN.get(branch, [])):
        out.append({
            "stem": stem,
            "ten_god": rel.ten_god(day_stem, stem),
            "layer": CANG_GAN_LAYER[i] if i < len(CANG_GAN_LAYER) else "余气",
        })
    return out


# ================================================================ 大运起法
# 方向：年干阴阳与性别「同性相顺」——阳年男 / 阴年女顺行，阴年男 / 阳年女逆行。
# 起运岁：出生到（顺行取未来、逆行取过去）最近一个「节」的天数，三日折一年、
# 一日折四月、一时辰折十日。节时刻由 ganzhi_calendar 求，本模块只给规则常量与方向。
DAYS_PER_LUCK_YEAR = 3        # 三日 = 一年
MONTHS_PER_DAY = 4            # 一日 = 四月


def dayun_direction(year_stem: str, gender: str) -> str | None:
    """大运顺逆：返回 "forward"（顺行）/ "backward"（逆行）；输入非法返回 None。

    gender 取 "male"/"female"（或 "男"/"女"）。
    """
    yy = rel.yinyang_of(year_stem)
    if yy is None:
        return None
    g = {"男": "male", "女": "female"}.get(gender, gender)
    if g not in ("male", "female"):
        return None
    yang_male = (yy == "阳" and g == "male")
    yin_female = (yy == "阴" and g == "female")
    return "forward" if (yang_male or yin_female) else "backward"


# ================================================================ 命宫 / 身宫
# 起例（逢卯安命、逢酉安身），三步：
#   ① 正月起子、逆数至生月 → 月宫（寅月→子、卯月→亥 … 丑月→丑）；
#   ② 生时加于月宫、顺数十二位；
#   ③ 卯所临之位为命宫，酉所临之位为身宫（故两宫恒差六位）。
# 书据：《三命通会》源L344「次将所生之时加于所生之月顺行十二位逢卯即安命宫」；
#       《命理探原》源L478「即以卯字所临手掌定位之支为某宫」，
#       源L491「即以戊辰为宫」，源L495「即为未宫」；
#       《神峰通考》源L9「原取逢卯安命，逢酉安身」。
# 591 批改正：旧实现直接拿月支当时辰用（命宫＝月支−时支、身宫＝月支+时支），漏了①的月宫，
# 与三书合证规则 144/144 不符；本批按起例重写，见 references/bazi_dayun_qili.md §五。
def _month_num(month_branch: str) -> int | None:
    """月支 → 月序（寅=1、卯=2 … 子=11、丑=12）。"""
    if month_branch not in BRANCH_ELEMENTS:
        return None
    idx = EARTHLY_BRANCHES.index(month_branch)
    return (idx - 2) % 12 + 1


def _hour_num(hour_branch: str) -> int | None:
    """时支 → 时序（子=1 … 亥=12）。"""
    if hour_branch not in BRANCH_ELEMENTS:
        return None
    return EARTHLY_BRANCHES.index(hour_branch) + 1


def _yue_gong(month_branch: str) -> int | None:
    """月宫（地支序）：正月起子、逆数至生月。"""
    mn = _month_num(month_branch)
    return None if mn is None else (1 - mn) % 12


def ming_gong_branch(month_branch: str, hour_branch: str) -> str | None:
    """命宫地支：月宫起生时顺数，卯所临之位（逢卯安命）。"""
    yg, hn = _yue_gong(month_branch), _hour_num(hour_branch)
    if yg is None or hn is None:
        return None
    h = hn - 1  # 时支序（子=0）
    return EARTHLY_BRANCHES[(yg + 3 - h) % 12]  # 3 = 卯


def shen_gong_branch(month_branch: str, hour_branch: str) -> str | None:
    """身宫地支：同法，酉所临之位（逢酉安身）。"""
    yg, hn = _yue_gong(month_branch), _hour_num(hour_branch)
    if yg is None or hn is None:
        return None
    h = hn - 1
    return EARTHLY_BRANCHES[(yg + 9 - h) % 12]  # 9 = 酉


def _stem_by_tiger(year_stem: str, branch: str) -> str | None:
    """五虎遁：由年干给某地支配天干（与月干同一遁法）。"""
    if year_stem not in TIGER_MONTH_STEM or branch not in BRANCH_ELEMENTS:
        return None
    idx = EARTHLY_BRANCHES.index(branch)
    stem_idx = (TIGER_MONTH_STEM[year_stem] + (idx - 2) % 12) % 10
    return HEAVENLY_STEMS[stem_idx]


def palace_ganzhi(year_stem: str, palace_branch: str) -> str | None:
    """命宫/身宫的完整干支（五虎遁配干）。"""
    stem = _stem_by_tiger(year_stem, palace_branch)
    return (stem + palace_branch) if stem else None


def ming_shen_gong(year_stem: str, month_branch: str, hour_branch: str) -> dict:
    """一次算出命宫、身宫（地支、干支、纳音）。"""
    mb = ming_gong_branch(month_branch, hour_branch)
    sb = shen_gong_branch(month_branch, hour_branch)
    mgz = palace_ganzhi(year_stem, mb) if mb else None
    sgz = palace_ganzhi(year_stem, sb) if sb else None
    return {
        "ming_gong": {"branch": mb, "ganzhi": mgz, "nayin": _nayin_of(mgz) if mgz else None},
        "shen_gong": {"branch": sb, "ganzhi": sgz, "nayin": _nayin_of(sgz) if sgz else None},
    }


# ================================================================ 调候用神表
# 《穷通宝鉴》按月令×日主定调候（"正月甲木，得丙癸逢"）。本表只收**原文有明文**的
# 格——由 `bazi/dev_tools/build_tiaohou.py` 从 data/sources/
# qiong-tong-bao-jian.wikitext.txt 机械提取并逐格校验「引文为原文子串」（119/120 格，
# 逐格引文见 bazi/data/tiaohou_quotes.json；其中 15 格为季节总论句兜底
# （该格抽不出主神时才启用；月头为从格特例或解析不出时也用季段总论，via 标记 season，已知可能过泛，外集批会校验）。未提取到的格不在表里（宁缺勿滥，
# 查不到返回 None，调用方按"无明文"处理，不得凭记忆补格）。
# 口径：main = 原文排序在前/为尊之神，assist = 次/佐之神；assist 空串 = 原文只明写一神。
TIAO_HOU: dict[str, dict[str, dict[str, str]]] = {
    "寅": {
        "甲": {"main": "丙", "assist": "癸"},
        "乙": {"main": "丙", "assist": "癸"},
        "丙": {"main": "壬", "assist": "庚"},
        "丁": {"main": "庚", "assist": ""},
        "戊": {"main": "丙", "assist": "甲"},
        "己": {"main": "丙", "assist": ""},
        "庚": {"main": "丙", "assist": "甲"},
        "辛": {"main": "己", "assist": "壬"},
        "壬": {"main": "庚", "assist": ""},
        "癸": {"main": "辛", "assist": "丙"},
    },
    "卯": {
        "甲": {"main": "庚", "assist": ""},
        "乙": {"main": "丙", "assist": "癸"},
        "丙": {"main": "壬", "assist": ""},
        "丁": {"main": "庚", "assist": "甲"},
        "戊": {"main": "丙", "assist": "甲"},
        "己": {"main": "甲", "assist": ""},
        "庚": {"main": "丁", "assist": ""},
        "辛": {"main": "壬", "assist": ""},
        "壬": {"main": "戊", "assist": "辛"},
        "癸": {"main": "庚", "assist": ""},
    },
    "辰": {
        "甲": {"main": "庚", "assist": "壬"},
        "乙": {"main": "癸", "assist": "丙"},
        "丙": {"main": "壬", "assist": "甲"},
        "丁": {"main": "庚", "assist": "甲"},
        "戊": {"main": "甲", "assist": "丙"},
        "己": {"main": "丙", "assist": "癸"},
        "庚": {"main": "甲", "assist": "丁"},
        "辛": {"main": "壬", "assist": "甲"},
        "壬": {"main": "甲", "assist": ""},
        "癸": {"main": "丙", "assist": ""},
    },
    "巳": {
        "甲": {"main": "癸", "assist": "丁"},
        "乙": {"main": "癸", "assist": ""},
        "丙": {"main": "壬", "assist": "庚"},
        "丁": {"main": "甲", "assist": ""},
        "戊": {"main": "甲", "assist": ""},
        "己": {"main": "癸", "assist": "丙"},
        "庚": {"main": "壬", "assist": ""},
        "辛": {"main": "壬", "assist": ""},
        "壬": {"main": "壬", "assist": "辛"},
        "癸": {"main": "辛", "assist": ""},
    },
    "午": {
        "甲": {"main": "癸", "assist": "丁"},
        "乙": {"main": "癸", "assist": ""},
        "丙": {"main": "壬", "assist": ""},
        "丁": {"main": "庚", "assist": "壬"},
        "戊": {"main": "壬", "assist": "甲"},
        "己": {"main": "癸", "assist": "丙"},
        "庚": {"main": "壬", "assist": ""},
        "辛": {"main": "壬", "assist": "己"},
        "壬": {"main": "癸", "assist": ""},
        "癸": {"main": "庚", "assist": "辛"},
    },
    "未": {
        "甲": {"main": "庚", "assist": "丁"},
        "乙": {"main": "丙", "assist": ""},
        "丙": {"main": "壬", "assist": "庚"},
        "丁": {"main": "甲", "assist": "壬"},
        "戊": {"main": "癸", "assist": "丙"},
        "己": {"main": "癸", "assist": "丙"},
        "庚": {"main": "丁", "assist": "甲"},
        "辛": {"main": "壬", "assist": "庚"},
        "壬": {"main": "辛", "assist": "甲"},
        "癸": {"main": "庚", "assist": "辛"},
    },
    "申": {
        "甲": {"main": "丁", "assist": "庚"},
        "乙": {"main": "己", "assist": ""},
        "丙": {"main": "壬", "assist": ""},
        "丁": {"main": "甲", "assist": ""},
        "戊": {"main": "丙", "assist": "癸"},
        "己": {"main": "癸", "assist": "丙"},
        "庚": {"main": "丁", "assist": ""},
        "辛": {"main": "壬", "assist": ""},
        "壬": {"main": "戊", "assist": ""},
        "癸": {"main": "丁", "assist": ""},
    },
    "酉": {
        "甲": {"main": "丁", "assist": "丙"},
        "乙": {"main": "丙", "assist": "癸"},
        "丙": {"main": "壬", "assist": ""},
        "丁": {"main": "甲", "assist": ""},
        "戊": {"main": "丙", "assist": "癸"},
        "己": {"main": "癸", "assist": "丙"},
        "庚": {"main": "丁", "assist": ""},
        "辛": {"main": "壬", "assist": ""},
        "壬": {"main": "甲", "assist": ""},
        "癸": {"main": "辛", "assist": ""},
    },
    "戌": {
        "甲": {"main": "丁", "assist": ""},
        "乙": {"main": "癸", "assist": ""},
        "丙": {"main": "甲", "assist": "壬"},
        "丁": {"main": "甲", "assist": "庚"},
        "戊": {"main": "甲", "assist": "癸"},
        "己": {"main": "甲", "assist": ""},
        "庚": {"main": "甲", "assist": ""},
        "辛": {"main": "壬", "assist": "甲"},
        "壬": {"main": "甲", "assist": ""},
        "癸": {"main": "辛", "assist": "甲"},
    },
    "亥": {
        "甲": {"main": "庚", "assist": ""},
        "乙": {"main": "丙", "assist": "戊"},
        "丙": {"main": "甲", "assist": "戊"},
        "丁": {"main": "庚", "assist": "甲"},
        "戊": {"main": "甲", "assist": ""},
        "己": {"main": "丙", "assist": ""},
        "庚": {"main": "丁", "assist": "丙"},
        "辛": {"main": "壬", "assist": "丙"},
        "壬": {"main": "戊", "assist": "庚"},
        "癸": {"main": "庚", "assist": "辛"},
    },
    "子": {
        "甲": {"main": "丁", "assist": "庚"},
        "乙": {"main": "丙", "assist": ""},
        "丙": {"main": "壬", "assist": "戊"},
        "丁": {"main": "庚", "assist": "甲"},
        "戊": {"main": "丙", "assist": "甲"},
        "己": {"main": "丙", "assist": ""},
        "庚": {"main": "丁", "assist": "甲"},
        "辛": {"main": "壬", "assist": "丙"},
        "壬": {"main": "戊", "assist": "丙"},
        "癸": {"main": "丙", "assist": ""},
    },
    "丑": {
        "甲": {"main": "庚", "assist": ""},
        "丙": {"main": "壬", "assist": "甲"},
        "丁": {"main": "庚", "assist": "甲"},
        "戊": {"main": "丙", "assist": "甲"},
        "己": {"main": "丙", "assist": ""},
        "庚": {"main": "丙", "assist": "丁"},
        "辛": {"main": "丙", "assist": "壬"},
        "壬": {"main": "丙", "assist": ""},
        "癸": {"main": "丙", "assist": ""},
    },
}


def tiaohou_of(month_branch: str, day_stem: str, *, before_equinox: bool = False) -> dict | None:
    """月表基础值。乙酉月内依秋分另判，原表对应秋分以后。"""
    if month_branch == "酉" and day_stem == "乙" and before_equinox:
        # 《穷通宝鉴》整理本第 142 行，白露后至秋分前取癸。
        return {"main": "癸", "assist": ""}
    cell = TIAO_HOU.get(month_branch, {}).get(day_stem)
    if not cell:
        return None
    return {"main": cell["main"], "assist": cell.get("assist") or ""}


# ================================================================ 纳音取象
# 《五行精纪》卷一「六十甲子纳音」纳音性质名（data/nayin_quxiang.json 机械抽取）。
# 本表只作物性分类标签——纳音法（本书）与 engine 子平日主法（十神+月令格局）
# 属不同体系，并行不混用（engine 为体、本表为标签库扩展）。
#
# 铁律（同 data/nayin_quxiang.json._meta）：
#   1. **不含任何吉凶断语**（提取阶段已整条弃用吉凶命定语）；
#   2. **只作物性标签旁证，不独立计格、不参与格局成败评分**。
# 出处：《五行精纪》卷一 L215-L309（data/sources/wuxing_jingji_dz.dz.txt）。
NAYIN_XIANGGE: dict[str, dict[str, str]] = {
    "甲子": {"性质名": "从革之金", "出处": "《五行精纪》L215"},
    "乙丑": {"性质名": "自库之金", "出处": "《五行精纪》L217"},
    "丙寅": {"性质名": "赫牺之火", "出处": "《五行精纪》L219"},
    "丁卯": {"性质名": "伏明之火", "出处": "《五行精纪》L221"},
    "戊辰": {"性质名": "两土下木", "出处": "《五行精纪》L224"},
    "己巳": {"性质名": "近火之木", "出处": "《五行精纪》L225"},
    "庚午": {"性质名": "始生之土", "出处": "《五行精纪》L228"},
    "辛未": {"性质名": "始生之土", "出处": "《五行精纪》L228"},
    "壬申": {"性质名": "临官之金", "出处": "《五行精纪》L230"},
    "癸酉": {"性质名": "坚成之金", "出处": "《五行精纪》L232"},
    "甲戌": {"性质名": "自库之火", "出处": "《五行精纪》L234"},
    "乙亥": {"性质名": "伏明之火", "出处": "《五行精纪》L236"},
    "丙子": {"性质名": "流衍之水", "出处": "《五行精纪》L238"},
    "丁丑": {"性质名": "福聚之水", "出处": "《五行精纪》L241"},
    "戊寅": {"性质名": "受伤之土", "出处": "《五行精纪》L243"},
    "己卯": {"性质名": "自死之土", "出处": "《五行精纪》L245"},
    "庚辰": {"性质名": "气聚之金", "出处": "《五行精纪》L247"},
    "辛巳": {"性质名": "自生之金", "出处": "《五行精纪》L249"},
    "壬午": {"性质名": "柔和之木", "出处": "《五行精纪》L251"},
    "癸未": {"性质名": "自库之木", "出处": "《五行精纪》L253"},
    "甲申": {"性质名": "自生之水", "出处": "《五行精纪》L255"},
    "乙酉": {"性质名": "自败之水", "出处": "《五行精纪》L257"},
    "丙戌": {"性质名": "福壮禄厚之土", "出处": "《五行精纪》L258"},
    "丁亥": {"性质名": "临官之土", "出处": "《五行精纪》L259"},
    "戊子": {"性质名": "水中之火", "出处": "《五行精纪》L261"},
    "己丑": {"性质名": "水中之火", "出处": "《五行精纪》L261"},
    "庚寅": {"性质名": "岁寒之木", "出处": "《五行精纪》L263"},
    "辛卯": {"性质名": "岁寒之木", "出处": "《五行精纪》L263"},
    "壬辰": {"性质名": "自库之水", "出处": "《五行精纪》L265"},
    "癸巳": {"性质名": "自绝之水", "出处": "《五行精纪》L267"},
    "甲午": {"性质名": "自败之金", "出处": "《五行精纪》L269"},
    "乙未": {"性质名": "偏库之金", "出处": "《五行精纪》L271"},
    "丙申": {"性质名": "自病之火", "出处": "《五行精纪》L273"},
    "丁酉": {"性质名": "自死之火", "出处": "《五行精纪》L273"},
    "戊戌": {"性质名": "土中之木", "出处": "《五行精纪》L275"},
    "己亥": {"性质名": "自生之木", "出处": "《五行精纪》L277"},
    "庚子": {"性质名": "厚德之土", "出处": "《五行精纪》L280"},
    "辛丑": {"性质名": "福聚之土", "出处": "《五行精纪》L281"},
    "壬寅": {"性质名": "自绝之金", "出处": "《五行精纪》L283"},
    "癸卯": {"性质名": "气散之金", "出处": "《五行精纪》L283"},
    "甲辰": {"性质名": "偏库之火", "出处": "《五行精纪》L286"},
    "乙巳": {"性质名": "临官之火", "出处": "《五行精纪》L288"},
    "丙午": {"性质名": "银汉之水", "出处": "《五行精纪》L290"},
    "丁未": {"性质名": "银汉之水", "出处": "《五行精纪》L290"},
    "戊申": {"性质名": "重阜之土", "出处": "《五行精纪》L292"},
    "己酉": {"性质名": "自败之土", "出处": "《五行精纪》L293"},
    "庚戌": {"性质名": "坚成之金", "出处": "《五行精纪》L294"},
    "辛亥": {"性质名": "坚成之金", "出处": "《五行精纪》L294"},
    "壬子": {"性质名": "专位之木", "出处": "《五行精纪》L296"},
    "癸丑": {"性质名": "偏库之木", "出处": "《五行精纪》L296"},
    "甲寅": {"性质名": "自病之水", "出处": "《五行精纪》L298"},
    "乙卯": {"性质名": "自死之水", "出处": "《五行精纪》L298"},
    "丙辰": {"性质名": "自库之土", "出处": "《五行精纪》L300"},
    "丁巳": {"性质名": "自绝之土", "出处": "《五行精纪》L302"},
    "戊午": {"性质名": "自旺之火", "出处": "《五行精纪》L304"},
    "己未": {"性质名": "偏库之火", "出处": "《五行精纪》L304"},
    "庚申": {"性质名": "自绝木", "出处": "《五行精纪》L308"},
    "辛酉": {"性质名": "失位之木", "出处": "《五行精纪》L308"},
    "壬戌": {"性质名": "偏库之水", "出处": "《五行精纪》L309"},
    "癸亥": {"性质名": "临官之水", "出处": "《五行精纪》L309"},
}


def nayin_xiangge_matched(day_ganzhi: str) -> dict | None:
    """日柱干支 → 纳音取象格物性标签旁证（不计格、不评分）。

    只读 NAYIN_XIANGGE 表给出日柱的纳音性质名与出处，作为格局层的**物性标签旁证**；
    不独立计格，不参与格局成败评分。输出时与子平格局名并列显示。

    返回 {"性质名": str, "出处": str, "label": str}；日柱干支不在表中返回 None。
    """
    cell = NAYIN_XIANGGE.get(day_ganzhi)
    if not cell:
        return None
    return {
        "性质名": cell["性质名"],
        "出处": cell["出处"],
        "label": f"纳音取象·物性标签旁证（{cell['性质名']}）",
    }
