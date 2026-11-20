# -*- utf-8 -*-
"""格局成败「条件位」schema：登记书里的附加条件，按谓词族分类（782 批，BC003/004）。

**为什么单开一张表，不改 `PATTERN_CB_RULES` 的形状**

613／614 两批查出的缺口是同一个：书里的成／忌句几乎都带条件，而规则表每格只有
`cheng`／`ji`／`jiu` 三个键、值一律裸十神类名，**没有写条件的位置**。直接把条件塞进
三键值里会破坏「值＝十神类名」的既有消费方（判定函数、引文门、多处测试）。

本表是**并列的条件登记**：一条记录 = 「某格某层的某个十神项，在什么条件下才成立」。
- `layer`：`cheng`／`ji`／`jiu`；
- `targets`：受条件约束的十神类名；
- `kind`：谓词族，粗分七族（对应 614 的六类＋613 的五行条件）：
  `relation`（刑冲破害）／`strength`（身强弱与搭配）／`position`（位置）／
  `root`（根气轻重）／`presence`（有无）／`control`（制伏）／`element`（五行）；
- `status`：`active`＝判定函数已消费；`registered`＝只登记、未实现（求值返回 None，
  **不得**被当成「条件成立」或「条件不成立」）。
- `quote`／`source`：逐字书证；源L 行号指向各底本。

**782 批只激活一条**：`伤官格·ji·官杀` 的「非金水」条件（源L140）。其余 12 条
（614 的 12 处附加条件）全部 `registered`。这不是「条件已经做完」，而是把
**条件位**先立起来，避免继续用裸十神冒充条件；BC004 的其余条件与 BC003 的
②③条仍待 Round 8／后续批按同一 schema 逐条实现。

**纪律**：本表不判吉凶，只登记「书要求什么」与「引擎是否已实现」；未实现的条件
不得静默当作通过（`ok=None` 必须原样保留）。
"""
from __future__ import annotations

from yishu_core.relations import element_of

# 七族谓词（用于测试计数与文档对账）
KINDS = ("relation", "strength", "position", "root", "presence", "control", "element")


def _r(cid: str, pattern: str, layer: str, targets: tuple[str, ...], kind: str,
       mode: str, quote: str, source: str, status: str = "registered",
       value: tuple[str, ...] = ()) -> dict:
    return {"id": cid, "pattern": pattern, "layer": layer, "targets": targets,
            "kind": kind, "mode": mode, "value": value, "quote": quote,
            "source": source, "status": status}


# 614 的 12 处附加条件（全部 registered）＋ 613 的「非金水」（唯一 active）
CONDITIONS = (
    # —— BC004：成层 12 处 ——
    _r("BC004.ZG.CHENG.NO_XINGCHONG", "正官格", "cheng", ("财", "印"),
       "relation", "no_xing_chong_po_hai",
       "又无刑冲破害", "《子平真诠评注》源L136"),
    _r("BC004.CAI.CHENG.SHEN_QIANG_DAI_BI", "正财格", "cheng", ("食伤",),
       "strength", "shen_qiang_dai_bi",
       "财逢食生而身强带比", "《子平真诠评注》源L136"),
    _r("BC004.CAI.CHENG.WEIZHI_TUOTIE", "正财格", "cheng", ("印",),
       "position", "wei_zhi_tuo_tie",
       "财格透印而位置妥贴，两不相克", "《子平真诠评注》源L136"),
    _r("BC004.YIN.CHENG.YIN_QING", "正印格", "cheng", ("官杀",),
       "root", "yin_qing",
       "印轻逢煞", "《子平真诠评注》源L136"),
    _r("BC004.YIN.CHENG.CAI_TOU_GEN_QING", "正印格", "cheng", ("财",),
       "root", "cai_tou_gen_qing",
       "印多逢财而财透根轻", "《子平真诠评注》源L136"),
    _r("BC004.SHI.CHENG.SHI_DAI_SHA_WU_CAI", "食神格", "cheng", ("食伤",),
       "presence", "shi_dai_sha_wu_cai",
       "食带煞而无财", "《子平真诠评注》源L136"),
    _r("BC004.SHA.CHENG.SHEN_QIANG_SHA_YOU_ZHI", "偏官格", "cheng", ("食伤",),
       "strength", "shen_qiang_sha_you_zhi",
       "身强七煞逢制", "《子平真诠评注》源L136"),
    _r("BC004.SG.CHENG.PEI_YIN_SHANG_WANG_YIN_YOU_GEN", "伤官格", "cheng", ("印",),
       "root", "pei_yin_shang_wang_yin_you_gen",
       "伤官佩印而伤官旺，印有根", "《子平真诠评注》源L136"),
    _r("BC004.SG.CHENG.SHANG_WANG_SHEN_RUO_TOU_SHA_YIN", "伤官格", "cheng",
       ("官杀", "印"), "strength", "shang_wang_shen_ruo_tou_sha_yin",
       "伤官旺、身主弱而透煞印", "《子平真诠评注》源L136"),
    _r("BC004.SG.CHENG.SHANG_DAI_SHA_WU_CAI", "伤官格", "cheng", ("官杀",),
       "presence", "shang_dai_sha_wu_cai",
       "伤官带煞而无财", "《子平真诠评注》源L136"),
    _r("BC004.REN.CHENG.BU_JIAN_SHANG_GUAN", "月刃格", "cheng", ("官杀", "财", "印"),
       "presence", "bu_jian_shang_guan",
       "阳刃透官煞而露财印，不见伤官", "《子平真诠评注》源L136"),
    _r("BC004.JIANLU.CHENG.SHA_YU_ZHI_FU", "建禄格", "cheng", ("官杀",),
       "control", "sha_yu_zhi_fu",
       "透煞而遇制伏", "《子平真诠评注》源L136"),
    # —— BC003：忌层「非金水」——唯一 active ——
    _r("BC003.SG.JI.GUANSHA.NOT_JIN_SHUI", "伤官格", "ji", ("官杀",),
       "element", "exclude_both",
       "伤官非金水而见官", "《子平真诠评注》源L140",
       status="active", value=("金", "水")),
)


def records_for(pattern: str, layer: str | None = None,
                item: str | None = None) -> list[dict]:
    """取某格（可按层／十神项过滤）的条件记录；未实现与已实现一并返回。"""
    out = []
    for r in CONDITIONS:
        if r["pattern"] != pattern:
            continue
        if layer and r["layer"] != layer:
            continue
        if item and item not in r["targets"]:
            continue
        out.append(r)
    return out


def evaluate(record: dict, chart_json: dict) -> dict:
    """求一条条件记录：`ok=True/False` 或 `ok=None`（未实现，不得当作通过）。"""
    if record.get("status") != "active":
        return {"ok": None, "reason": "registered（未实现，只登记不消费）",
                "detail": "条件未实现"}
    if record["kind"] == "element" and record["mode"] == "exclude_both":
        pillars = chart_json.get("pillars") or {}
        day_stem = ((pillars.get("day") or {}).get("stem") or "")
        month_branch = ((pillars.get("month") or {}).get("branch") or "")
        day_el = element_of(day_stem) or ""
        month_el = element_of(month_branch) or ""
        excluded = day_el in record["value"] and month_el in record["value"]
        return {"ok": not excluded, "day_element": day_el, "month_element": month_el,
                "detail": f"日{day_el or '—'}·月{month_el or '—'}"}
    return {"ok": None, "reason": f"谓词族 {record['kind']} 未实现", "detail": "条件未实现"}


def filter_ji_hit(pattern: str, ji_items: tuple[str, ...], roles: set[str],
                  chart_json: dict) -> tuple[list[str], list[str]]:
    """按 active 条件过滤 `ji_hit`，返回（仍算忌的项, 条件豁免说明）。

    只处理 `layer=ji` 且 `status=active` 的记录；未实现条件不改变任何判据。
    条件求值为 False 时，该项**不算忌神**，并在 basis 里写明条件豁免。
    """
    hits: list[str] = []
    notes: list[str] = []
    for item in ji_items:
        if item not in roles:
            continue
        excluded = False
        for rec in records_for(pattern, "ji", item):
            res = evaluate(rec, chart_json)
            if res.get("ok") is False:
                notes.append(f"条件豁免:{item}（{rec['quote']}；{res.get('detail', '')}）")
                excluded = True
                break
        if not excluded:
            hits.append(item)
    return hits, notes
