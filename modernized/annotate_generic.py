#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""通用术语注释器：给新批（殆知阁源）古籍 .md 加【注】与标准化出处头。

与 annotate_books.py 的区别：
  - annotate_books.py 是逐书手写术语表 + 逐章白话大意（深度加工，维基文库主力批用）；
  - 本工具是**跨书通用**术语表 + 结构化出处头（广度加工，殆知阁 50 部批用），
    只在生僻术数术语首现处加一行注，不做逐章白话大意（见下方"诚实边界"）。

用法：
  python modernized/annotate_generic.py            # 处理 DZ_DISCIPLINE_MAP 全部 50 部
  python modernized/annotate_generic.py <file.md>  # 只处理一个文件（重复运行幂等）

诚实边界（写在每个文件头，供 LLM/读者知悉口径）：
  1. 原文一字未改，注只插入不覆盖；
  2. 注释为跨书通用义，未必是该书的特殊用法；
  3. 本批未做逐章白话大意（深度批 = 维基文库主力批，见 LEDGER）。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from clean_wikitext import DZ_DISCIPLINE_MAP  # noqa: E402

# ── 通用术数术语表（一行一义，标准通义；按需增补）──────────────────────────
GLOSSARY = {
    # 六爻/卜筮
    "纳甲": "将天干地支配入八卦六爻的装卦法（京房所创），为六爻配六亲、断生克的基础。",
    "世应": "一卦六爻中，世爻代表求测者自身，应爻代表对方或所测之事，隔三位相配。",
    "六亲": "卦爻与宫五行生克所得的类象：父母、兄弟、子孙、妻财、官鬼。",
    "用神": "所测之事在卦中对应的爻（六爻义）；命理中指对格局成败起关键作用的字（八字义）。",
    "原神": "生用神的爻，为用神之根源。",
    "忌神": "克用神的爻（六爻义）；命理中指对命局不利的神（八字义）。",
    "仇神": "克原神、又生忌神的爻。",
    "飞神": "伏神所伏之位上的本位爻。",
    "伏神": "本卦不现的六亲，从本宫首卦借来，藏于飞神之下。",
    "旬空": "以日辰所在之旬推算，旬中无天干相配的两个地支为空亡，落空之爻力量减弱。",
    "空亡": "即旬空：一旬十日配不完十二支，所缺二支为空亡。",
    "月破": "月支所冲之爻为破，主事散败。",
    "反吟": "卦爻地支对冲相冲，主事反复。",
    "伏吟": "卦变而地支不变，主事呻吟滞留难动。",
    "六兽": "即六神：青龙、朱雀、勾陈、螣蛇、白虎、玄武，依日干配于六爻。",
    "六神": "青龙、朱雀、勾陈、螣蛇、白虎、玄武六种配爻神煞，各主不同性质的人事。",
    "青龙": "六神之一，属木东方，主喜庆、婚姻、财帛。",
    "朱雀": "六神之一，属火南方，主口舌、文书、信息。",
    "勾陈": "六神之一，属土，主田土、牢狱、迟滞。",
    "螣蛇": "六神之一，属火土，主怪异、惊恐、虚惊。",
    "白虎": "六神之一，属金西方，主凶伤、疾病、丧事。",
    "玄武": "六神之一，属水北方，主暗昧、盗贼、欺诈。",
    "火珠林": "唐宋间纳甲占法之祖源文献，摇钱断卦一脉由此而来。",
    # 八字
    "十神": "以日干为基准的十种生克命名：比肩、劫财、食神、伤官、偏财、正财、七杀、正官、偏印、正印。",
    "比肩": "与日干同五行同阴阳之干，主兄弟朋友、帮身夺财。",
    "劫财": "与日干同五行异阴阳之干，主争夺破耗。",
    "食神": "日干所生同阴阳之干，主福寿才艺、口福。",
    "伤官": "日干所生异阴阳之干，主聪明才艺，亦主克官。",
    "偏财": "日干所克同阴阳之干，主众人之财、偏业之财。",
    "正财": "日干所克异阴阳之干，主正业之财、妻财。",
    "七杀": "克日干同阴阳之干（又称偏官），主威权激烈、病伤。",
    "正官": "克日干异阴阳之干，主官贵、约束、名誉。",
    "偏印": "生日干同阴阳之干，又称枭神，主领悟力与孤独。",
    "正印": "生日干异阴阳之干，主庇荫、学业、贵人。",
    "格局": "依月令与透干所定的八字结构类型（如正官格、财格），子平论命骨架。",
    "调候": "依月令寒暖燥湿取用之法：冬生喜暖、夏生喜润，《穷通宝鉴》即调候专书。",
    "病药": "张楠《神峰通考》论命法：八字有病，得药则贵。",
    "从格": "日主无根而全局一气，弃命从财、从官杀等的格局。",
    "化格": "日干与邻干相合而化气成格。",
    "纳音": "六十甲子配三十种五行之音（如海中金、炉中火），古法论命所用。",
    "大运": "依月柱与性别阴阳排出的行运，十年一换。",
    "流年": "所过之年的干支，与命局、大运参合而断。",
    "太岁": "当年干支之神，掌一年之权，犯之宜慎。",
    "羊刃": "阳干帝旺之支，主刚烈险峻。",
    "禄神": "天干的临官之支，主衣食俸禄。",
    "驿马": "三合局首支之冲位，主奔波迁移。",
    "桃花": "即咸池，子午卯酉之位，主情色姻缘。",
    "华盖": "三合墓库之支，主孤高、艺术、宗教缘。",
    "天乙贵人": "口诀所定第一吉神（甲戊庚牛羊等），主逢凶化吉。",
    "长生": "十二长生之首，五行寄生十二宫的初生之位。",
    "帝旺": "十二长生中五行最旺之位。",
    "墓库": "十二长生中五行入藏之位；辰戌丑未为四墓库。",
    "身强身弱": "日主得令、得地、得势与否的强弱判断，为取用前提。",
    "寒暖燥湿": "命局气候状态：寒暖燥湿失度须调候补之。",
    # 紫微斗数
    "十四主星": "紫微、天机、太阳、武曲、天同、廉贞、天府、太阴、贪狼、巨门、天相、天梁、七杀、破军。",
    "四化": "化禄、化权、化科、化忌，依年干飞入诸星，为斗数动态枢纽。",
    "命宫": "命盘十二宫之首，主本人基本格局。",
    "大限": "斗数十年一限的行运。",
    "庙旺": "星曜入宫的亮度等级之一档，主星力全。",
    "落陷": "星曜亮度最弱一档，吉力减而凶力显。",
    # 大六壬
    "月将": "太阳所在之宫（日躔），加于占时之上起天盘，六壬起课之枢。",
    "三传": "课的初、中、末三段传，依九宗门法取之。",
    "四课": "日干阴阳、日支阴阳四层起课要素，发三传之基础。",
    "天将": "贵人以下十二将（贵蛇雀合勾龙空虎常玄阴后），乘临十二支断吉凶。",
    "贵人": "天将之首，分昼夜取用，决定十二将顺逆布法。",
    "涉害": "九宗门之一：四课多重贼克时，比较受克深浅取三传。",
    "遥克": "九宗门之一：四课无贼克时，以四神上下遥相克取三传。",
    "昴星": "九宗门之一：无遥无克时，取昴星（酉）位起三传。",
    "别责": "九宗门之一：无遥无克别取责三传之法。",
    "八专": "九宗门之一：干支同位之课专用之法。",
    "伏吟课": "天地盘相同之课，主静守呻吟。",
    "返吟课": "天地盘对冲之课，主事反复。",
    "寄宫": "天干所寄之地支宫位（甲寄寅之类），立课基础。",
    # 梅花易数
    "体用": "梅花断法：起卦后分体卦（主己）与用卦（应事），以生克断吉凶。",
    "互卦": "取本卦二三四、三四五爻所成之卦，示事之中间过程。",
    "变卦": "本卦动爻变后所得之卦，示事之终结。",
    "卦气": "卦随季节的旺衰（震巽木旺于春之类），断体用强弱之据。",
    "先天卦数": "乾一、兑二、离三、震四、巽五、坎六、艮七、坤八，起卦之数。",
    # 择吉
    "建除": "建除十二神（建、除、满、平、定、执、破、危、成、收、开、闭），依月建轮值择日。",
    "黄道": "青龙、明堂、金匮、天德、玉堂、司命六神值日为黄道，宜行吉事。",
    "黑道": "天刑、朱雀、白虎、天牢、玄武、勾陈六神值日为黑道，大事慎用。",
    "岁破": "太岁对冲之方，其日其方大事不可用。",
    "三煞": "劫煞、灾煞、岁煞，所临之方忌动土修造。",
    # 通义
    "五行相生": "木生火，火生土，土生金，金生水，水生木。",
    "五行相克": "木克土，土克水，水克火，火克金，金克木。",
}

MAX_NOTES_PER_SECTION = 8

HEADER_NOTE = (
    "> **原始出处**：{site}（《{title}》，{bytes} 字节，sha256 前 16 位 `{sha}`）\n"
    "> **清洗/结构化**：`tools/clean_wikitext.py` → `tools/structure_classical.py`\n"
    "> **现代化方法**：保留原文一字不改；结构化分章分段；术数术语首现处以（【注】…）随文括注\n"
    "> **诚实边界**：注释为跨书通用义，未必是该书的特殊用法；本批未做逐章白话大意"
    "（深度注释批见维基文库主力诸书）。殆知阁为志愿转录、未经专业校勘，"
    "同书异源对勘数据见 `data/sources/crosscheck_report.json`。\n"
)


def header_block(key: str) -> str:
    prov_path = ROOT / "data" / "sources" / f"{key}.provenance.json"
    prov = {}
    if prov_path.is_file():
        prov = json.loads(prov_path.read_text(encoding="utf-8"))
    return HEADER_NOTE.format(
        site=prov.get("site", "殆知阁古代文献 v2.0"),
        title=prov.get("title", key),
        bytes=prov.get("stats", {}).get("bytes", "?"),
        sha=(prov.get("sha256", "") or "")[:16] or "N/A",
    )


def split_sections(text: str):
    """按 ## 标题切节；返回 [(header_line, body, start_idx, end_idx)] 的近似结构。"""
    parts = list(re.finditer(r"^##\s+.+$", text, flags=re.M))
    sections = []
    for i, m in enumerate(parts):
        end = parts[i + 1].start() if i + 1 < len(parts) else len(text)
        sections.append((m.group(0), m.end(), end))
    return sections


def annotate_section(body: str, cap: int = MAX_NOTES_PER_SECTION) -> tuple[str, int]:
    """在节正文里给术语首现处插【注】，返回 (新正文, 注数)。"""
    # 已有注的区间不再注
    note_spans = [(m.start(), body.find("\n", m.start()) if body.find("\n", m.start()) >= 0
                   else len(body)) for m in re.finditer(r"【注】", body)]

    def inside_note(pos: int) -> bool:
        return any(s <= pos < e for s, e in note_spans)

    inserts = []  # (pos, tag)
    used = set()
    for term, note in sorted(GLOSSARY.items(), key=lambda kv: -len(kv[0])):
        if len(inserts) >= cap:
            break
        if term in used:
            continue
        idx = body.find(term)
        while idx >= 0 and (inside_note(idx) or
                            body[idx + len(term):idx + len(term) + 7].startswith("（【注】") or
                            any(abs(idx - p) < len(t) for p, t in inserts)):
            idx = body.find(term, idx + len(term))
        if idx < 0:
            continue
        inserts.append((idx + len(term), f"（【注】{note}）"))
        used.add(term)
    for pos, tag in sorted(inserts, key=lambda x: -x[0]):
        body = body[:pos] + tag + body[pos:]
    return body, len(inserts)


def annotate_file(path: Path) -> int:
    text = path.read_text(encoding="utf-8")
    # 已处理标记＝标准头部块在；注释插入本身带"后面已是注"守卫，重跑不重复
    if "**原始出处**" in text:
        print(f"  = {path.name}：已处理过，跳过（幂等）")
        return 0
    sections = split_sections(text)
    total = 0
    if not sections:
        # 回退：全书识别不出任何 ## 节（如课例密集型文本）→ 整书作一节，
        # 上限放宽到 32 条，聊胜于无；如实打印。
        body_start = text.find("\n", text.find("# ")) + 1
        new_body, n = annotate_section(text[body_start:], cap=32)
        text = text[:body_start] + new_body
        total += n
        print(f"  ✓ {path.relative_to(ROOT)}：{total} 条术语注（全书单节回退）")
    else:
        for header, start, end in sections:
            body = text[start:end]
            new_body, n = annotate_section(body)
            if n:
                text = text[:start] + new_body + text[end:]
                total += n
        print(f"  ✓ {path.relative_to(ROOT)}：{total} 条术语注")
    # 头部块：插在 H1 之后（前面已确保未处理过才走到这里）
    m = re.match(r"^#\s+.+\n", text)
    key = path.stem
    block = "\n" + header_block(key)
    if m:
        text = text[:m.end()] + block + text[m.end():]
    path.write_text(text, encoding="utf-8")
    return total


def main() -> int:
    args = sys.argv[1:]
    if args:
        files = [Path(a) for a in args]
    else:
        files = []
        for disc in sorted(set(DZ_DISCIPLINE_MAP.values())):
            d = ROOT / "modernized" / disc
            if d.is_dir():
                files += sorted(d.glob("*_dz.md"))
    print(f"待处理 {len(files)} 个文件：")
    total = 0
    for f in files:
        if f.is_file():
            total += annotate_file(f)
    print(f"\n完成：{len(files)} 文件 / 共 {total} 条注。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
