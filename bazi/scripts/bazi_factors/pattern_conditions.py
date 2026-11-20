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

**782 批只激活一条，783 批扩到三条 active**：`伤官格·ji·官杀` 的「非金水」条件（源L140）
仍是唯一 active 的**忌层**条件；783 批另把 `月刃格·cheng·官杀` 的「无官煞」与
`偏官格·cheng·印` 的「印透化煞」两条**败条件**接进 `fail_pattern_records`。因此当前
总表 17 条＝active 3＋registered 14；BC004 的 12 条**成层附加条件**仍全部 `registered`。
这不是「条件已经做完」，而是把**条件位**先立起来，避免继续用裸十神冒充条件；
BC004 的其余条件与 BC003 的②③条仍待后续批按同一 schema 逐条实现。

**纪律**：本表不判吉凶，只登记「书要求什么」与「引擎是否已实现」；未实现的条件
不得静默当作通过（`ok=None` 必须原样保留）。
"""
from __future__ import annotations

from yishu_core.relations import element_of

from ._common import _element_of_stem, _god_detail, _role, _role_of_elem

# 七族谓词（用于测试计数与文档对账）
KINDS = ("relation", "strength", "position", "root", "presence", "control", "element")


def _r(cid: str, pattern: str, layer: str, targets: tuple[str, ...], kind: str,
       mode: str, quote: str, source: str, status: str = "registered",
       value: tuple[str, ...] = (), **extra) -> dict:
    rec = {"id": cid, "pattern": pattern, "layer": layer, "targets": targets,
           "kind": kind, "mode": mode, "value": value, "quote": quote,
           "source": source, "status": status}
    rec.update(extra)
    return rec


# 614 的 12 处附加条件（成层全部 registered）＋ 613 的「非金水」（忌层 active）
# ＋ 783 的两条败条件（成层 active、effect=fail_pattern）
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
    # —— BC001（783 批）：月刃格缺失型败条件 + 两条条件性忌（登记未实现）——
    # 书说「阳刃无官煞，刃格败也」——缺席型；必须把藏干也算进来，且只作用于
    # 正格月刃。真从／从强盘（ZC006／ZC007／QL004 等）不按正格论成败，跳过本条；
    # `from_type is None` 的直接调用也不启用（由调用方显式给 "" 表示正格）。
    _r("BC001.YR.CHENG.GUANSHA_REQUIRED", "月刃格", "cheng", ("官杀",),
       "presence", "required",
       "阳刃无官煞，刃格败也", "《子平真诠评注》源L140",
       status="active", effect="fail_pattern", fail_when="false",
       include_hidden=True, only_zheng_ge=True, skip_from=("真从",),
       basis="《子平真诠评注》源L140「阳刃无官煞，刃格败也」"),
    # 食伤：书说「官煞制刃带伤食而贵者」（印护／煞太重裁损），又说「不喜伤食合官」；
    # 引擎目前只有裸十神，没有「煞轻重」「合官」谓词，故只登记不消费。
    _r("BC001.YR.JI.SHISHANG.WITH_QISHA_OR_HE_GUAN", "月刃格", "ji", ("食伤",),
       "presence", "conditional",
       "官煞制刃带伤食而贵者；但不喜伤食合官耳",
       "《子平真诠评注》源L570／源L576"),
    # 财：书说「阳刃用财，格所不喜」，但同句下半「财根深而用伤食，以转刃生财…亦可就富」；
    # 「财根深」需根气轻重谓词，故只登记。
    _r("BC001.YR.JI.CAI.GEN_SHEN_ZHUAN", "月刃格", "ji", ("财",),
       "root", "cai_gen_shen_zhuan",
       "更若阳刃用财，格所不喜；然财根深而用伤食，以转刃生财…亦可就富",
       "《子平真诠评注》源L574"),
    # —— BC002（783 批）：煞刃格「印透化煞」破格 ——
    # 来源是 ZP031 的案例引文「是干透庚，偏印化煞……则偏印为破格」；底本不能逐字回验，
    # 属在册案例例外（不是《子平真诠》L140/L187 的通例，L187 只说「煞刃逢食」）。
    # 本条只是把原写死特判搬进条件表，行为不变；`require_yang_ren` 由判官上下文给出。
    _r("BC002.SHA_REN.YIN_HUA_SHA", "偏官格", "cheng", ("印",),
       "presence", "present",
       "是干透庚，偏印化煞……则偏印为破格",
       "ZP031 案例引文（底本不可逐字回验；豁免册在册）",
       status="active", effect="fail_pattern", fail_when="true",
       require_yang_ren=True, absent_targets=("食伤",),
       basis_key="sha_ren_yin_po",
       note="印透化煞且无食伤以护才破；有食伤时按源L146「重印以护之」不判此败"),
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


def _dry_roles(chart_json: dict) -> set[str]:
    return {_role(g["god"]) for g in _god_detail(chart_json)}


def _all_roles(chart_json: dict) -> set[str]:
    """透干十神类 ＋ 四支藏干十神类；缺失型「无官煞」必须连藏干一起看。"""
    roles = _dry_roles(chart_json)
    pillars = chart_json.get("pillars") or {}
    day_stem = ((pillars.get("day") or {}).get("stem") or "")
    day_el = _element_of_stem(day_stem)
    for pname in ("year", "month", "day", "hour"):
        for hidden in ((chart_json.get("factors") or {}).get(pname) or {}).get("hidden_stems") or []:
            role = _role_of_elem(day_el, _element_of_stem(hidden))
            if role:
                roles.add(role)
    return roles


def evaluate(record: dict, chart_json: dict, context: dict | None = None) -> dict:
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
    if record["kind"] == "presence":
        roles = _all_roles(chart_json) if record.get("include_hidden") else _dry_roles(chart_json)
        target = record["targets"][0] if record.get("targets") else ""
        if record["mode"] == "required":
            return {"ok": target in roles, "hit": target in roles,
                    "detail": f"{target}{'在' if target in roles else '不在'}"
                              f"（{'含藏干' if record.get('include_hidden') else '仅透干'}）"}
        if record["mode"] == "present":
            absent = [t for t in (record.get("absent_targets") or ()) if t in roles]
            if absent:
                return {"ok": False, "hit": False,
                        "detail": f"{target}透，但{'/'.join(absent)}亦透（不触发本败条）"}
            return {"ok": target in roles, "hit": target in roles,
                    "detail": f"{target}透干" if target in roles else f"{target}不透"}
        return {"ok": None, "reason": f"presence 模式 {record['mode']} 未实现",
                "detail": "条件未实现"}
    return {"ok": None, "reason": f"谓词族 {record['kind']} 未实现", "detail": "条件未实现"}


def fail_pattern_records(pattern: str, chart_json: dict,
                         context: dict | None = None) -> list[dict]:
    """取当前盘命中的「败条件」记录（只在判官显式给上下文时启用）。

    记录字段：
    - `fail_when="false"`：条件求值为 False 即败（缺失型，如月刃无官煞）；
    - `fail_when="true"`：条件求值为 True 即败（存在型，如煞刃透印）；
    - `only_zheng_ge`：`context["from_type"]` 为 None（调用方未声明）时跳过；
    - `skip_from`：从格层已判某类真从时跳过（正格成败不与从格混判）。
    """
    ctx = context or {}
    out: list[dict] = []
    for rec in records_for(pattern, "cheng"):
        if rec.get("status") != "active" or rec.get("effect") != "fail_pattern":
            continue
        if rec.get("only_zheng_ge") and ctx.get("from_type") is None:
            continue
        if ctx.get("from_type") in (rec.get("skip_from") or ()):
            continue
        if rec.get("require_yang_ren") and not ctx.get("has_yang_ren"):
            continue
        res = evaluate(rec, chart_json, ctx)
        if res.get("ok") is None:
            continue
        fail_when = rec.get("fail_when", "false")
        hit = (res["ok"] is True) if fail_when == "true" else (res["ok"] is False)
        if hit:
            out.append({**rec, "eval": res})
    return out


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
