# -*- coding: utf-8 -*-
"""六爻思维链：基元表 / 断语库 / 通用辅助 / 五步推演 / 应期 / 叙事组装。聚合入口见 thinking_chain.py。"""

from __future__ import annotations

import os as _ks_os, sys as _ks_sys   # 内核定位规则只在 kernel_path.py 一份实现

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))

if _ks_d not in _ks_sys.path:
    _ks_sys.path.insert(0, _ks_d)

from kernel_path import ensure_kernel_on_path as _ensure_kernel, data_path

_ensure_kernel(__file__)

from yishu_core.symbols import (  # noqa: E402  象数基元唯一真值源
    CHONG_PAIRS,
    HEAVENLY_STEMS,
    HEXAGRAM_TRIGRAMS,
    HE_PAIRS,
    SHENG_WO,
    KE_WO,
    TRIGRAM_ELEMENTS as _CORE_TRIGRAM_ELEMENTS,
    TWELVE_GROWTH as _CORE_TWELVE_GROWTH,
    TWELVE_GROWTH_STAGES as _CORE_TWELVE_GROWTH_STAGES,
    TWELVE_GROWTH_TABLES as _CORE_TWELVE_GROWTH_TABLES,
    XUN_KONG as _CORE_XUN_KONG,
)
from yishu_core.symbols import SAN_HE_GROUPS as _CORE_SAN_HE  # noqa: E402
from yishu_core.relations import SIX_RELATIONS  # noqa: E402

from datetime import datetime

import json

import re

from pathlib import Path


STEMS = list(HEAVENLY_STEMS)


# 生我(SHENG_WO)/克我(KE_WO)唯一真值源在内核 yishu_core.symbols（SKILL.md），此处仅引用。
# 历史债务：此前本文件与 classical_tables.py 各就地推导一份，连同内核共 3 份副本。


PALACE_GENERATING = dict(SHENG_WO)


PALACE_OVERCOMING = dict(KE_WO)


# 三合/十二长生/旬空：真值源在 core.yishu_core（SKILL.md），此处仅别名。
SAN_HE = _CORE_SAN_HE  # core.symbols.SAN_HE_GROUPS 别名


TWELVE_GROWTH_TABLES = _CORE_TWELVE_GROWTH_TABLES


TWELVE_GROWTH_STAGES = _CORE_TWELVE_GROWTH_STAGES




RELATION_ELEMENT = {
    "兄弟": None,
    "子孙": None,
    "妻财": None,
    "官鬼": None,
    "父母": None,
}


# 化绝：五行「绝」地＝内核十二长生表第 9 位（0=长生 … 9=绝）。
# 旧表手抄一份，且把**土**写作「亥」——那是火土同宫派（命科）的绝地，
# 与本科 core「土从水：长生申、临官亥、绝巳」自相矛盾（core 明写"同一学科内
# 不得跨派混用，混用会让同一个土爻的长生与墓互相否定"）。
# 书证：《卜筮正宗》源L3200「辰土发动，以辰土财爻为用．化亥水乃是临官」——土在亥为临官非绝；
# 同句「辰土死于卯日」即土在卯为死，与 core 表逐位相符。
# 《增删卜易》源L1706「大凡世与用神或绝于日或化绝」——化绝判的是绝地，
# 土绝在巳（core），不在亥。故本表改为**从内核派生**，不再手抄第二份。
JUE_MAP = {elem: table[9] for elem, table in TWELVE_GROWTH_TABLES.items() if len(table) > 9}


SIX_SPIRITS = ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"]


SPIRIT_ELEMENT = {
    "青龙": "木",
    "朱雀": "火",
    "勾陈": "土",
    "螣蛇": "土",
    "白虎": "金",
    "玄武": "水",
}


TRIGRAM_ELEMENT = _CORE_TRIGRAM_ELEMENTS  # 卦五行唯一真值源在内核（SKILL.md）


XUN_KONG = _CORE_XUN_KONG


HEXAGRAM_LIUHE = ["泰", "否", "贲", "困", "旅", "豫", "复", "小畜"]


# 小畜：巽宫一世，巽上乾下，上卦「巳丑酉·六合」，下卦「午卯子·六冲」。
# 《火珠林》以小畜为 六合+六冲 双卦 (本利见合而逢冲则散) — 象数同源表须两存。
# hex_adjustment 中 六合+0.5 与 六冲-0.5 相抵为 0，三刑+六合覆写 (chain_step5 §5.5i)
# 以「在 HEXAGRAM_LIUHE」判定，不依赖 hex_adjustment>0，确保叠加六冲后仍被覆写。
HEXAGRAM_LIUCHONG = ["乾", "坤", "坎", "离", "艮", "震", "巽", "兑",
                     "无妄", "大壮", "晋", "明夷", "蹇", "解", "夬", "姤",
                     "遁", "同人", "履", "小畜"]


_USE_GOD_DICT_PATH = data_path("rules", "domain", "question_use_gods.json")


def _load_question_use_gods() -> tuple[dict, dict, dict]:
    """装载问题词典 → (词典, 按键依据, 覆盖层引文)。

    缺表时取用神会静默退化成一律世爻，故装载失败直接抛错、不降级；
    entries 顺序即 JSON 顺序（同分 tie-break 依赖插入序），保持原序。
    """
    try:
        data = json.loads(_USE_GOD_DICT_PATH.read_text(encoding="utf-8"))
        word_map: dict = {}
        basis: dict = {}
        for fam in data["families"]:
            fb = dict(fam.get("basis") or {})
            fb["label"] = fam.get("label", "")
            if fam.get("note"):
                fb["note"] = fam["note"]
            for ent in fam["entries"]:
                word_map[ent["k"]] = ent["v"]
                basis[ent["k"]] = fb
        layers = data.get("layer_citations") or {}
        return word_map, basis, layers
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(
            f"问题词典装载失败：{_USE_GOD_DICT_PATH}（{exc}）。"
            "缺词典时取用神会静默退化成一律世爻，按铁律一不降级、直接报排盘异常。"
        ) from exc


_QUESTION_USE_GOD_MAP, _QUESTION_USE_GOD_BASIS, _USE_GOD_LAYER_CITATIONS = _load_question_use_gods()


# ── 问事归类唯一映射表（缺陷 D 修复，2026-10-09）──────────────────────────
# 旧病灶：step5/timing 各自用关键词元组对自由文本做子串嗅探决定方向门控与应期
# 分岔，改写措辞/换简繁即静默变向。现收敛为单一结构枚举 question_class，由
# step2 单点产出；关键词族与取类优先级全部在 data/rules/question_classes.json
# （§三：判类关键词不写进 .py）。
_QUESTION_CLASSES_PATH = data_path("rules", "domain", "question_classes.json")


def _load_question_classes() -> dict:
    """题类与下游语境必须成套。装载失败会让判定和应期分岔静默失效。"""
    try:
        data = json.loads(_QUESTION_CLASSES_PATH.read_text(encoding="utf-8"))
        priority = list(data["priority"])
        keywords = {c["class"]: list(c["keywords"]) for c in data["classes"]}
        missing = [c for c in priority if c not in keywords]
        if missing:
            raise KeyError(f"priority 中的类目在 classes 里缺失: {missing}")
        topics = data["topics"]
        for cls in [*priority, data["default"]]:
            if data["class_topics"][cls] not in topics:
                raise KeyError(cls)
        for row in [*data["phrases"], *data["purchase"]["objects"]]:
            if row["topic"] not in topics or not row["keywords"]:
                raise ValueError(row)
            if "use_key" in row and row["use_key"] not in _QUESTION_USE_GOD_MAP:
                raise KeyError(row["use_key"])
        data["keywords"] = keywords
        return data
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(
            f"问事归类映射表装载失败：{_QUESTION_CLASSES_PATH}（{exc}）。"
            "缺表时 question_class 判类会静默失真，按铁律一直接报排盘异常。"
        ) from exc


_QUESTIONS = _load_question_classes()
QUESTION_CLASS_PRIORITY = _QUESTIONS["priority"]
QUESTION_CLASS_KEYWORDS = _QUESTIONS["keywords"]
QUESTION_CLASS_DEFAULT = _QUESTIONS["default"]
PARTNER_KEYS = _QUESTIONS["partner_keys"]
TIME_WORDS = _QUESTIONS["time_words"]
_REFERENCE_ATTRIBUTES = "|".join(map(re.escape, _QUESTIONS["purchase"]["reference_attributes"]))
_PAY_AMOUNT = r"(?:全部|全额|所有|全数)"
_PAID = (rf"(?:已(?:经)?|早就|早已){_PAY_AMOUNT}?(?:支付|付|交)(?:清|完)?了?|"
         rf"{_PAY_AMOUNT}?(?:支付|付|交)(?:清了?|完了?|了)")
_WHEN_PAID = r"(?:刚才|刚刚|早先|之前|[前昨今]天|上(?:个?月|周|星期)[一二三四五六日天]?)"
_PAID_GOODS = re.compile(
    rf"(?:(?:{_PAID})(?:{_PAY_AMOUNT}的?|这笔)?货款|货款(?:我们?)?{_WHEN_PAID}?(?:{_PAID}))(?:之?后|以后)?"
)
_REPAY_TIME = (r"(?:在|到)?(?:[今明后]天|[本这下]个?月|[本这下]?(?:周|星期)[一二三四五六日天]?|月底|月末|何时|什么时候|"
               r"(?:未来|接下来|近)?[0-9一二两三四五六七八九十]+个?(?:日|天|周|月|年)(?:之?内)?)前?")
_PAYEE = r"(?:朋友|同事|家人|他|她|对方|银行|债主)"
_DEBT = r"(?:欠款|债务|贷款|房贷|车贷|借款|信用卡|欠债|债款|欠的钱|借的钱)"
_REPAY_ACTION = r"(?:偿还|还清|结清|还完|还得?上|还款|还债|还钱|还(?:房|车)?贷)"
_CASH = r"(?:钱|款|债|账|利息|押金|定金|房租|[0-9一二两三四五六七八九十百千万亿]+(?:元|块))"
_REPAY_MODIFIER = rf"(?:能否|能不能|可以|可否|按时|按期|准时|如期|提前|是不是|有能力|就|{_REPAY_TIME}|要|想|能|会)"
_SELF_REPAY = re.compile(
    rf"我们?(?:{_REPAY_MODIFIER}|把|将|的|这笔|{_DEBT}|(?:给|帮){_PAYEE}){{0,6}}"
    rf"(?:还?欠|{_REPAY_ACTION}|还(?:给)?{_PAYEE}的?钱|归还|钱还给|还给{_PAYEE}|还信用卡)"
)
_PAYMENT_OBJECT = rf"(?:这笔|那笔)?(?:{_DEBT}|货款|尾款|账款|钱款|款项|房款)"
_PAYMENT_TARGET = rf"(?:{_PAYEE}|客户|供应商|卖家|商家)"
_SELF_PAYMENT = re.compile(
    rf"(?<![给向帮替为])我们?{_REPAY_MODIFIER}{{0,6}}"
    rf"(?:(?:(?:给|向){_PAYMENT_TARGET})?支?付(?:清|完|给{_PAYMENT_TARGET})?{_PAYMENT_OBJECT}|"
    rf"(?:把|将){_PAYMENT_OBJECT}支?付(?:清|完|给{_PAYMENT_TARGET}))"
    r"(?!了|后|以后|之后|给我|的)"
)
_MONEY_RETURN = re.compile(r"(?:钱|款项|借款|欠款)还给我|还(?:给)?我的?钱|(?:向|跟|从)我(?:们)?借的?钱|借走我的钱")
_BORROWER = re.compile(rf"(?:我们?|自己)(?:的?{_DEBT}|向{_PAYEE}借的|欠{_PAYEE}的?钱)")
_OTHER_BORROWER = re.compile(
    rf"{_PAYEE}[^我，。！？,!?]{{0,12}}(?:还(?:房|车)?贷|(?:{_REPAY_ACTION}|付清)[^我，。！？,!?]{{0,8}}{_DEBT}|"
    rf"欠(?:银行|别人|他人|朋友)?的?(?:钱|债)[^我，。！？,!?]{{0,12}}{_REPAY_ACTION})"
)


def _repayment_role(q: str, collection: dict) -> str:
    """按钱款的流向区分本人偿债、追收和代问。称谓本身不能证明谁是债权人。"""
    if any(word in q for word in collection["refund"]) or "人情" in q:
        return ""
    if _MONEY_RETURN.search(q):
        return "收回"
    # “他借给我”和“我借给他”的流向相反；“我给他还钱”中的“他还”不作主语。
    lending = q.replace("借给我", "")
    if any(word in lending for word in collection["creditor"] if word not in ("他还", "她还", "对方还")):
        return ""
    # 明确由本人支付的款项不能套用催收。已付之后另问交付、他人付给我等不在此列。
    if _SELF_PAYMENT.search(q):
        return "本人"
    # 对方明确向我付款，但未提拖欠，不据此加上追债条件。限定动词以排除“交付给我”。
    if (re.search(rf"{_PAYMENT_TARGET}{_REPAY_MODIFIER}{{0,6}}支?付给我们?钱?[吗呢]?[?？]?$", q)
            or re.search(rf"付清{_PAYMENT_OBJECT}给我", q)):
        return "收款"
    if (re.search(rf"借给我(?:的)?{_CASH}|我(?:们)?(?:欠|借了).{{0,5}}的?钱", q)
            and re.search(r"还(?:吗|上|完|清|给|得|$|[？?])|偿还", q)):
        return "本人"
    repayment = _SELF_REPAY.search(q)
    if repayment and ("钱" in repayment[0] or re.search(rf"{_DEBT}|还钱|还款|还债|还清|货款|钱款|这笔钱|欠.{{0,5}}钱", q)):
        return "本人"
    if _OTHER_BORROWER.search(q) and not re.search(r"到账|逾期|拖欠|催收|催款", q):
        return "代问"
    if _BORROWER.search(q) and re.search(_REPAY_ACTION, q):
        return "本人"
    if re.search(r"还清(?:债|银行贷款|贷款)", q):
        return "本人"
    return ""


def question_subject(context: dict) -> str:
    """保留旧档的款项路由键，报告端按同一次取用确定的付款角色称呼。"""
    if context.get("payer"):
        return "本人还款"
    return context.get("focus") or "所问之事"


def use_description(context: dict, text: str) -> str:
    """997 批旧档带付款人标志，但定用摘要和取用追踪曾沿用收款主题。"""
    if context.get("payer") and text.startswith("款项收回取妻财"):
        return question_subject(context) + text.removeprefix("款项收回")
    return text


def _returned_object(q: str) -> tuple[str, str | None] | None:
    """归还实物先看所借标的，避免“借给…收回”直接命中索债。"""
    if re.search(_CASH, q):
        return None
    returning = re.search(rf"我(?:们)?(?:给|向){_PAYEE}(?:归还|还)", q)
    receiving = "还给我" in q or ("借" in q and re.search(r"拿回|要回|收回|还我|归还|讨回", q))
    if not returning and not receiving:
        return None
    key = next((row["use_key"] for row in _QUESTIONS["purchase"]["objects"]
                if any(word in q for word in row["keywords"])), None)
    if not key and "书" in q:
        key = "书"
    return ("归还物品" if returning else "取回物品"), key


def _purchase_reference_unit(obj: str, purchase: dict) -> str | None:
    """只有代指或省略宾语才回看前文。空串表示未指定量词，None 表示另有宾语。"""
    tail = re.sub(r"\s+", "", obj).rstrip("吗嗎呢啊么麼了的嘛呀啦吧")
    # “相同品种”“一样的款式”等只修饰已知对象，具体后置名词仍交给宾语词典。
    tail = re.sub(rf"(?:相同|同[样樣]|一[样樣])的?(?:{_REFERENCE_ATTRIBUTES})", "相同", tail)
    if not tail.strip("它到得着手") or tail in purchase["references"]:
        return ""
    # 数量与同款可以倒置；金额、配件、另一件具体物品都不能只看前缀。
    for ref in purchase["references"]:
        if tail.endswith(ref):
            tail = tail.removesuffix(ref)
            break
        if tail.startswith(ref):
            tail = tail.removeprefix(ref).removeprefix("的")
            break
    count = re.fullmatch(r"(?:另外?)?[\d零〇一二两兩三四五六七八九十百千万萬几幾多]+(.)", tail)
    return count[1] if count else None


# 仅认独立的录入说明。不能把“代录的儿子何日归”或“代占”中的人物删掉。
_CLERK = (
    r"(?:儿子|兒子|女儿|女兒|孩子|父亲|父親|母亲|母親|爸爸|妈妈|媽媽|丈夫|妻子|"
    r"哥哥|弟弟|姐姐|妹妹|同事|朋友|同学|同學|医生|醫生|助理|家人|秘书|秘書)"
)
_RECORDER = (
    rf"(?:(?:(?:仅|僅|只)(?:是)?(?:由|让|讓)?|由)?(?:我的?)?{_CLERK}"
    rf"(?:[帮幫][我忙]|替我|只|仅|僅)?(?:代录|代錄|代为录入|代為錄入|代打字)"
    rf"|(?:仅|僅|只)(?:是)?(?:由|让|讓)?(?:我的?)?{_CLERK}(?:帮我|幫我|替我)?打字)"
)
_RECORDER_NOTE = re.compile(
    rf"(?:(?:^|(?<=[，,。！？!?；;\n]))[ \t]*{_RECORDER}[ \t]*(?:[，,。；;：:！!]|\n|$)"
    rf"|（\s*{_RECORDER}[。]?\s*）|\(\s*{_RECORDER}[。]?\s*\))"
)


def substantive_question(text: str) -> str:
    """只为语义分析分离纯代录人。回显、研究题面和封存始终保留原文。"""
    if not text or not any(k in text for k in ("录", "錄", "打字")):
        return text
    clean, removed = _RECORDER_NOTE.subn("", text)
    # 剩余问题可能仍指向录入者，或问的就是录入工作。保留角色线索。
    if removed and re.search(r"(?<!其)他|她|(?<!我)本人|此人|[对對]方|代[录錄]|[录錄]入|打字|[录錄]完", clean):
        return text
    if removed and clean.strip(" \t\r\n，,。；;！？!?"):
        return clean.strip().rstrip("，,；;")
    return text


def _main_request(q: str) -> str:
    """只在另有明确诉求时略去已付款的背景，保留尚待退还或追收的款项。"""
    purchase = _QUESTIONS["purchase"]
    remainder, count = _PAID_GOODS.subn(" ", q)
    request = remainder.replace("买回来", "买回").replace("买卖", "")
    if not count or any(word in request for word in purchase["payment_request"]):
        return q
    if re.search(r"发货|到货|送到|没收到|未收到|签收", request) and not re.search(r"钱|款|账|发票", request):
        return remainder.strip(" ，,。；;？！?!")
    if any(verb in request for verb in purchase["verbs"]) or any(word in request for word in purchase["profit"]):
        return remainder.strip(" ，,。；;？！?!")
    return q


def _purchase_focus(q: str) -> tuple[str, str] | None:
    """《增删卜易》525、528–529 行，《易冒》1302 行。只看求购的宾语，渠道名不作宾语。"""
    purchase = _QUESTIONS["purchase"]
    if re.search(r"发货|到货|送到|没收到|未收到|签收", q) and not any(word in q for word in purchase["exclude"]):
        for item in purchase["objects"]:
            if any(word in q for word in item["keywords"]):
                return "物品交付", item["use_key"]
    if not any(verb in q for verb in purchase["verbs"] + purchase["sale"]):
        return None
    if any(word in q for word in purchase["profit"]):
        return "买卖获利", "求财"
    text = q.replace("买卖", "  ")  # 保持索引与原句一致，取前置对象时再剥渠道名。
    end = max((text.rfind(verb) + len(verb) for verb in purchase["verbs"] if verb in text), default=0)
    if not end or any(word in q for word in purchase["exclude"]):
        return None
    obj = re.split(r"[，,。；;？！?!]", text[end:], maxsplit=1)[0]
    # “衣服在平台能买到吗”把对象提前。后面另有宾语时不能倒取渠道里的动物、车辆等词。
    unit = _purchase_reference_unit(obj, purchase)
    if unit is not None:
        prefix = re.split(r"[。；;？！?!]", q[:end])[-1]
        clause = re.split(r"[，,]", prefix)[-1]
        if any(word in clause for word in purchase["intent"]):
            return None
        obj = re.sub(r"(?:在|从|通过|去|到)[^，,。；;？！?!]*?(?:平台|市场|网站|网店|商城)", "", prefix)
        obj = re.sub(r"[^，,。；;？！?!]*买卖(?:平台|市场|网站|网店|商城)", "", obj)
    for row in purchase["objects"]:
        if unit and unit not in row["units"]:
            continue
        if any(word in obj for word in row["keywords"]):
            if text[:end].endswith(("索回", "取回")):
                return "取回物品", row["use_key"]
            return row["topic"], row["use_key"]
    return None


def question_context(text: str) -> dict:
    """整词优先。传统题类驱动计分，主题分别投影到持世、判定、解读与建议。"""
    from yishu_core.symbols import normalize_question_text
    q = _main_request(normalize_question_text(substantive_question(str(text or ""))).casefold())

    def hits(words):
        return any(word and word in q for word in words)

    cleaned = q
    for word in _QUESTIONS["ignore_compounds"]:
        cleaned = cleaned.replace(word, " ")
    matches = [c for c in QUESTION_CLASS_PRIORITY
               if any(k and k in cleaned for k in QUESTION_CLASS_KEYWORDS[c])]
    # 时长只在另有病情语境时起作用。「半年没工作」不能触发久病规则。
    chronic = "疾病·久病" in matches
    if chronic and "疾病·近病" not in matches and not hits(_QUESTIONS["chronic_terms"]):
        matches.remove("疾病·久病")
    cls = matches[0] if matches else QUESTION_CLASS_DEFAULT
    focus = _QUESTIONS["class_topics"][cls]
    key = None
    for row in _QUESTIONS["phrases"]:
        if "when" in row and cls not in row["when"]:
            continue
        if row.get("fallback") and cls != QUESTION_CLASS_DEFAULT:
            continue
        if row.get("requires") and not hits(row["requires"]):
            continue
        if hits(row["keywords"]) and not hits(row.get("exclude", ())):
            focus = row["topic"]
            cls = _QUESTIONS["topics"][focus].get("class", QUESTION_CLASS_DEFAULT)
            key = row.get("use_key")
            break
    collection = _QUESTIONS["collection"]
    role = _repayment_role(q, collection)
    if role and focus in ("人际沟通", "所问之事", "财务往来", "款项收回", "房屋", "行人归期"):
        focus = "偿债能力" if role == "代问" else "款项收回"
        key = "讨债" if role in ("收回", "收款") else "钱"
        cls = _QUESTIONS["topics"][focus].get("class", QUESTION_CLASS_DEFAULT)
    if focus in ("款项收回", "人际沟通", "所问之事", "行人归期", "财务往来"):
        returned = _returned_object(q)
        if returned:
            focus, key = returned
            cls = QUESTION_CLASS_DEFAULT
    if focus == "款项收回" and "人情" in q and not re.search(r"款|钱|元|账|借贷", q):
        focus, key, cls = "人际沟通", None, QUESTION_CLASS_DEFAULT
    # “欠我”也可能是欠人情，只在明示为金钱时补作收款题。
    if focus in ("所问之事", "行人归期", "人际沟通") and re.search(
            r"欠我(?:们)?(?:钱|款|[零〇一二三四五六七八九十百千万亿两0-9.,]+(?:元|块))", q):
        focus, key = "款项收回", "讨债"
        cls = _QUESTIONS["topics"][focus]["class"]
    if (focus in ("款项收回", "合作", "所问之事") and hits(collection["cooperation"])
            and not hits(collection["payment"])):
        focus, key = "合作", "对方履约"
        cls = QUESTION_CLASS_DEFAULT
    if focus in ("财务往来", "所问之事", "行人归期", "天气"):
        purchase = _purchase_focus(q)
        if purchase:
            focus, key = purchase
            cls = _QUESTIONS["topics"][focus].get("class", QUESTION_CLASS_DEFAULT)
        elif focus == "财务往来" and key is None and re.search(r"价.{0,4}[涨跌]|[涨跌]价", q):
            key = "价格"
    receipt = focus == "款项收回"
    payer = receipt and role == "本人"
    # 归还钱款仍然按财物取用。求财篇“持世必得”等专指取得财物，不能用来判断偿债。
    topic = _QUESTIONS["topics"]["本人还款" if payer else focus]
    if payer:
        cls = QUESTION_CLASS_DEFAULT
    if chronic and topic.get("domain") == "疾病":
        cls = "疾病·久病"
    ask = ("地点" if hits(_QUESTIONS["location_words"]) and cls == "失物" else
           "时间" if hits(TIME_WORDS) else "趋势")
    context = {"class": cls, "focus": focus, "ask": ask, "scenario": topic.get("scenario", ""),
               "domain": topic.get("domain", ""), "advice": topic.get("advice", ""),
               "use_key": key, "payer": payer}
    recovering_loan = "借款" in q and hits(collection["creditor"])
    if receipt and not payer and (role == "收回" or hits(collection["debt"]) or recovering_loan) and not hits(collection["refund"]):
        context["collecting"] = True
    return context


def classify_question(text: str) -> str:
    return question_context(text)["class"]


def reading_context(result: dict) -> dict:
    """推演中与序列化后均取 step2 已定的口径。老格式才回到原始问题。"""
    tc = result.get("thinking_chain") or result
    s2 = result.get("_step2_data") or tc.get("step2_use_god_identification") or {}
    return s2.get("question_context") or question_context(result.get("question", ""))


USE_GOD_RELATIONSHIPS = {
    "木": {"原神": "水", "忌神": "金", "仇神": "土"},
    "火": {"原神": "木", "忌神": "水", "仇神": "金"},
    "土": {"原神": "火", "忌神": "木", "仇神": "水"},
    "金": {"原神": "土", "忌神": "火", "仇神": "木"},
    "水": {"原神": "金", "忌神": "土", "仇神": "火"},
}


TWELVE_GROWTH = _CORE_TWELVE_GROWTH


_TWELVE_GROWTH_SCORE = {
    "帝旺": 0.4, "临官": 0.3, "长生": 0.2,
    "衰": -0.2, "病": -0.2,
    "死": -0.4, "墓": -0.4,
    "绝": -0.6,
    "沐浴": 0.0, "冠带": 0.0, "胎": 0.0, "养": 0.0,
}


# 六冲对照：由 core.CHONG_PAIRS 派生，不另抄一份
_BRANCH_CLASHES = {a: b for a, b in CHONG_PAIRS}
_BRANCH_CLASHES.update({b: a for a, b in CHONG_PAIRS})


_HEXAGRAM_HARMONY_SET = set()


_SAN_HE_SET = set()


_BRANCH_CLASH_MAP = {}


_HE_MAP = {}


for _a, _b in HE_PAIRS:
    _HEXAGRAM_HARMONY_SET.add(f"{_a}{_b}")
    _HEXAGRAM_HARMONY_SET.add(f"{_b}{_a}")

for _elem, _branches in SAN_HE.items():
    for i in range(len(_branches)):
        for j in range(i + 1, len(_branches)):
            _SAN_HE_SET.add(f"{_branches[i]}{_branches[j]}|{_elem}")
            _SAN_HE_SET.add(f"{_branches[j]}{_branches[i]}|{_elem}")

for _a, _b in CHONG_PAIRS:
    _BRANCH_CLASH_MAP[_a] = _b
    _BRANCH_CLASH_MAP[_b] = _a

for _a, _b in HE_PAIRS:
    _HE_MAP.setdefault(_a, []).append(_b)
    _HE_MAP.setdefault(_b, []).append(_a)


_ELEMENT_PEAK_MONTHS = {
    "木": [2, 3],       # 寅卯月（春）
    "火": [5, 6],       # 巳午月（夏）
    "土": [4, 7, 10, 1],  # 辰戌丑未月（四季之末月）
    "金": [8, 9],       # 申酉月（秋）
    "水": [11, 12],     # 亥子月（冬）
}


_60_CYCLE_BASE = datetime(2024, 1, 1)


_HEX_NAMES = sorted((n for n in HEXAGRAM_TRIGRAMS if len(n) >= 2), key=len, reverse=True)


_CHART_TAIL = re.compile(r"[，,、]?\s*(?P<orig>[一-鿿]{1,4})[之變变](?P<chg>[一-鿿]{1,4})\s*$")

