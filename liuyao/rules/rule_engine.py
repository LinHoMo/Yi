# -*- coding: utf-8 -*-
"""规则仲裁层（registry 执行体）。

阶段0最小闭环：把 detect_direction_caps 里的硬编码 if 判据，迁成 registry JSON 条目，
由本引擎对盘面求值。目标——**纯重构、零输出漂移**：引擎产出的 cap dict 结构与原来完全一致
（rule_id/cap/src/reason_key/detail），step5 无感知。

依赖方向（无循环，规则层物理独立于 rules/）：
    rule_engine ──import──> predicates（共享纯函数库，同目录）
    detect_direction_caps(scripts) ──延迟 import──> rule_engine.evaluate_caps
    direction 不被 rule_engine import（单向依赖 predicates）。

v2 条目 schema（见 docs/RULE-ENGINE-REFACTOR-PLAN.md）：
    {rule_id, when{...}, gates{qcls_not/ug_cat_not/qcls_eq}, rescue_any[...],
     cap, detail_tmpl, source{...}, eval_dim}
when 只表达卦象静态事实；gates 表达适用情境域；rescue_any 表达"满足则解除"。
三者分离——这正是裸 if 里缠在一起的东西。
"""
from __future__ import annotations
import os as _ks_os, sys as _ks_os2, json as _json

_ks_d = _ks_os.path.dirname(_ks_os.path.abspath(__file__))  # liuyao/rules/
_scripts_d = _ks_os.path.join(_ks_os.path.dirname(_ks_d), "scripts")  # kernel_path 所在
for _p in (_ks_d, _scripts_d):
    if _p not in _ks_os2.path:
        _ks_os2.path.insert(0, _p)

from kernel_path import ensure_kernel_on_path as _ensure_kernel  # noqa: E402
_ensure_kernel(__file__)

from yishu_core.symbols import BRANCH_ELEMENTS, SHENG_CYCLE, KE_CYCLE  # noqa: E402
from chain_tables import HEXAGRAM_LIUCHONG, HEXAGRAM_LIUHE  # noqa: E402  六冲/六合卦表（T29 救应格局）
from predicates import (  # noqa: E402  纯函数共享库，无反向依赖
    _world_line, _month_state, _chong, _broken, _he, RANK, HUA_XIONG,
    divination_role,
)


# ── 规则库加载（带缓存）──────────────────────────────────────
_RULES_PATH = _ks_os.path.join(_ks_d, "registry.json")
_cache = {"rules": None, "mtime": None}


class RuleSchemaError(ValueError):
    """registry.json 写了引擎不认识的键／占位——规则写错，必须显形。

    旧口径把未知谓词、未知覆写条件当「不命中」，模板替换失败还原样返回模板：
    一个拼错的键会让整条古籍规则永久失效而全仓无一处报错（AGENTS.md §一.1
    「失败不得手动替代」）。现在装载期校验键面、求值期遇未知键直接抛。
    """


# 容器键与门键：不是谓词，单独在册（与 _eval_when / _eval_gates 的实现同源）
_WHEN_CONTAINERS = ("all_of", "any_of")
_GATE_KEYS = ("qcls_not", "qcls_eq", "ug_cat_not", "ug_cat_eq")
_RESCUE_LINE_KEYS = ("six_relation", "is_moving")
_schema_cache: dict = {}


def _fn_body(start_marker: str, end_marker: str) -> str:
    """取本模块某函数的源码片段（键面真源就是那两个 if 链，不另抄一份表）。

    marker 一律带行首换行：本函数自身的调用串里也写着这些函数名，
    不带锚会先命中调用处而不是定义处（本批实踩）。
    """
    if "src" not in _schema_cache:
        with open(__file__, encoding="utf-8") as f:
            _schema_cache["src"] = f.read()
    src = _schema_cache["src"]
    i = src.index("\n" + start_marker)
    return src[i:src.index("\n" + end_marker, i)]


def _known_keys() -> dict:
    """从求值函数自身抽出可用键面；抽不出来即报错（0 结果 ≠ 通过）。"""
    if "keys" not in _schema_cache:
        import re as _re
        when = set(_re.findall(r'key == "([A-Za-z_0-9]+)"',
                               _fn_body("def _eval_predicate(", "def _eval_gates(")))
        ovr = set(_re.findall(r'key == "([A-Za-z_0-9]+)"',
                              _fn_body("def _ovr_match(", "def evaluate_verdict_overrides(")))
        tmpl_vars = set(_re.findall(r'"([A-Za-z_0-9]+)":',
                                    _fn_body("def _detail(", "def evaluate_caps(")))
        if len(when) < 20 or len(ovr) < 8 or len(tmpl_vars) < 8:
            raise RuleSchemaError(
                "无法从 rule_engine 抽出键面（when=%d／override=%d／模板变量=%d）："
                "求值函数改写后须同步本抽取口径，不得当作「无未知键」放行"
                % (len(when), len(ovr), len(tmpl_vars)))
        _schema_cache["keys"] = {"when": when, "ovr": ovr, "tmpl": tmpl_vars}
    return _schema_cache["keys"]


def _check_when(when: dict, rid: str, known: set, where: str, problems: list) -> None:
    for key, want in (when or {}).items():
        if key in _WHEN_CONTAINERS:
            for i, node in enumerate(want or []):
                _check_when(node, rid, known, "%s.%s[%d]" % (where, key, i), problems)
        elif key not in known:
            problems.append("%s：%s.%s 不是引擎认识的谓词键" % (rid, where, key))


def _validate_registry(rules: list, overrides: list) -> None:
    """装载期键面校验：未知谓词／门键／覆写条件／模板占位一律判错。"""
    from string import Formatter
    known = _known_keys()
    problems: list[str] = []
    for rule in rules or []:
        rid = str((rule or {}).get("rule_id") or "<缺 rule_id>")
        _check_when(rule.get("when"), rid, known["when"], "when", problems)
        for key in (rule.get("gates") or {}):
            if key not in _GATE_KEYS:
                problems.append("%s：gates.%s 不是引擎认识的门键" % (rid, key))
        for i, pred in enumerate(rule.get("rescue_any") or []):
            if "line_exists" in (pred or {}):
                for key in pred["line_exists"]:
                    if key not in _RESCUE_LINE_KEYS:
                        problems.append("%s：rescue_any[%d].line_exists.%s 不是引擎认识的爻键"
                                        % (rid, i, key))
            else:
                _check_when(pred, rid, known["when"], "rescue_any[%d]" % i, problems)
        tmpl = rule.get("detail_tmpl") or ""
        try:
            fields = [f for _, f, _, _ in Formatter().parse(tmpl) if f]
        except ValueError as exc:
            problems.append("%s：detail_tmpl 占位语法非法（%s）" % (rid, exc))
            fields = []
        for field in fields:
            name = field.split(".")[0].split("[")[0]
            if name and name not in known["tmpl"]:
                problems.append("%s：detail_tmpl 占位 {%s} 无对应派生量" % (rid, field))
    for rule in overrides or []:
        rid = str((rule or {}).get("rule_id") or "<缺 rule_id>")
        for key in (rule.get("when") or {}):
            if key not in known["ovr"]:
                problems.append("%s：覆写条件 when.%s 不是引擎认识的条件键" % (rid, key))
    if problems:
        raise RuleSchemaError("registry.json 键面不合法：\n  - " + "\n  - ".join(problems))


def _load_doc() -> None:
    """按 mtime 装载 registry.json 并校验键面；两份清单同批入缓存。"""
    mt = _ks_os.path.getmtime(_RULES_PATH)
    if _cache["rules"] is None or _cache["mtime"] != mt:
        with open(_RULES_PATH, encoding="utf-8") as f:
            _doc = _json.load(f)
        rules = _doc.get("rules", []) if isinstance(_doc, dict) else _doc
        ovr = _doc.get("verdict_overrides", []) if isinstance(_doc, dict) else []
        _validate_registry(rules, ovr)
        _cache["rules"] = rules
        _cache["ovr"] = ovr
        _cache["mtime"] = mt


def _load_rules() -> list[dict]:
    _load_doc()
    return _cache["rules"]


class _Ctx:
    """盘面上下文：预计算派生量，供谓词求值。"""

    def __init__(self, lines, step2, step4, month_branch, day_branch, empty_branches,
                 original_hx="", changed_hx="", question_text=""):
        self.lines = [y for y in (lines or []) if isinstance(y, dict)]
        self.step2 = step2 or {}
        self.month_branch = month_branch or ""
        self.day_branch = day_branch or ""
        self.empty = list(empty_branches or [])
        self.original_hx = original_hx or ""
        self.changed_hx = changed_hx or ""
        self.question_text = question_text or ""
        self.me = BRANCH_ELEMENTS.get(self.month_branch, "")
        self.de = BRANCH_ELEMENTS.get(self.day_branch, "")
        self.qcls = str(self.step2.get("question_class") or "")
        self.ug_cat = str(self.step2.get("use_god_category") or "")
        self.ug_el = str(self.step2.get("use_god_element") or "")
        self.changes = {int(d.get("position", -1)): d
                        for d in ((step4 or {}).get("details") or [])
                        if isinstance(d, dict)}
        self.world = _world_line(self.lines)
        self.wpos = int(self.world.get("position", -1)) if self.world else -1
        self.wb = (self.world or {}).get("earthly_branch", "")
        self.we = BRANCH_ELEMENTS.get(self.wb, "")
        # ── 扩展派生量（阶段1）──
        self.world_six_rel = (self.world or {}).get("six_relation") or ""
        # 与原硬编码一致：changed_six_relation 为空时 fallback 到 changes 里的 changed_relation
        self.world_changed_rel = (
            (self.world or {}).get("changed_six_relation")
            or (self.changes.get(self.wpos, {}) or {}).get("changed_relation") or "")
        self.moving_rels = {str(y.get("six_relation") or "") for y in self.lines if y.get("is_moving")}
        self.changed_rels = {str(y.get("changed_six_relation") or "") for y in self.lines if y.get("is_moving")}
        self.all_rels = {str(y.get("six_relation") or "") for y in self.lines}

    # ── 派生量 ──
    @property
    def world_ct(self) -> str:
        return (self.changes.get(self.wpos, {}) or {}).get("change_type") or ""

    @property
    def world_chg_branch(self) -> str:
        return (self.changes.get(self.wpos, {}) or {}).get("changed_branch") or ""

    @property
    def world_month_state(self) -> str:
        return _month_state(self.we, self.me)

    @property
    def world_broken(self) -> bool:
        return bool(self.wb) and _broken(self.wb, self.month_branch, self.empty)

    @property
    def world_chg_branch_empty(self) -> bool:
        """世爻动变之变爻支旬空（世化官空 / 世化退空等组合判据）。"""
        cb = self.world_chg_branch
        return bool(cb) and cb in self.empty

    @property
    def world_changed_mu(self) -> bool:
        """世爻化墓：世动而变出之支正是世爻五行的墓支（631/632 批）。

        《增刪卜易》忌神化墓即无力（本仓 step4 忌神「化墓 +1.0」同据）；
        世爻自身（兄弟持世占财）化墓者，书直接判「兄弟化入戌墓，不能克也」（BZ0791 断语），
        故求财「兄弟持世」凶格遇此应解除，不再压档。
        """
        import os as _os632
        if _os632.environ.get("YI_SHI_HUA_MU", "1") == "0":
            return False
        cb = self.world_chg_branch
        if not self.wb or not cb:
            return False
        from yishu_core.symbols import TOMB_MAP  # 五行墓支唯一真值源
        return TOMB_MAP.get(self.we) == cb

    # ── 问语文本嗅探（qcls 枚举覆盖不到的问类，如占寿/出行/开店）──
    @property
    def qtext_has_shou(self) -> bool:
        """问句含「寿」字（占寿专属；qcls 枚举无此类，须文本嗅探）。"""
        return "寿" in (self.question_text or "")

    @property
    def qtext_has_chuxing(self) -> bool:
        """问句含「出/行/門门」出行族（占出行专属；qcls 行人侧重归期）。"""
        t = self.question_text or ""
        return any(k in t for k in ("出行", "出外", "出门", "遠行", "远行", "起程", "起身"))

    @property
    def qtext_has_kaipu(self) -> bool:
        """问句含「铺/店/门面」开店经营族（开铺面取妻财，官鬼持世不抬吉）。"""
        t = self.question_text or ""
        return any(k in t for k in ("铺面", "开铺", "开店", "店面", "门面", "开張", "开张", "合伙", "伙计", "伙伴"))

    @property
    def moving_sheng_world(self) -> bool:
        """存在非世动爻五行生世爻（原神动生世；占寿忌之）。"""
        if not self.we:
            return False
        for y in self.lines:
            if not y.get("is_moving"):
                continue
            if y.get("position") == self.wpos:
                continue
            ye = y.get("element") or BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "")
            if ye and SHENG_CYCLE.get(ye) == self.we:
                return True
        return False

    @property
    def day_he_world(self) -> bool:
        """日辰与世爻地支六合（世动逢合之一：日合世）。"""
        return bool(self.day_branch) and bool(self.wb) and _he(self.day_branch, self.wb)

    @property
    def month_he_world(self) -> bool:
        """月建与世爻地支六合。"""
        return bool(self.month_branch) and bool(self.wb) and _he(self.month_branch, self.wb)

    # ── T29 六冲/六合救应格局 ──
    @property
    def original_chong(self) -> bool:
        """原卦为六冲卦（主散）。"""
        return self.original_hx in HEXAGRAM_LIUCHONG

    @property
    def original_he(self) -> bool:
        """原卦为六合卦（主合）。"""
        return self.original_hx in HEXAGRAM_LIUHE

    @property
    def changed_he(self) -> bool:
        """变卦为六合卦（主聚，救应）。"""
        return self.changed_hx in HEXAGRAM_LIUHE

    @property
    def day_ke_world(self) -> bool:
        return bool(self.de) and bool(self.we) and KE_CYCLE.get(self.de) == self.we

    @property
    def day_sheng_world(self) -> bool:
        return bool(self.de) and bool(self.we) and SHENG_CYCLE.get(self.de) == self.we

    @property
    def world_cai_element(self) -> str:
        """本宫之财＝世爻五行所克者（我克者为财）。"""
        return KE_CYCLE.get(self.we, "") if self.we else ""

    @property
    def day_is_world_cai(self) -> bool:
        """日辰即本宫之财（《增删卜易》L2342「得日月作财而合世」例外）。"""
        return bool(self.de) and bool(self.world_cai_element) and self.de == self.world_cai_element

    @property
    def month_is_world_cai(self) -> bool:
        return bool(self.me) and bool(self.world_cai_element) and self.me == self.world_cai_element

    # ── 出现无情（功名）派生 ──
    def _guanfu_lines(self) -> list[dict]:
        return [y for y in self.lines if y.get("six_relation") in ("官鬼", "父母")]

    @property
    def guanfu_exists(self) -> bool:
        return bool(self._guanfu_lines())

    @property
    def guanfu_sheng_he_exists(self) -> bool:
        """是否有官鬼/父母爻持世、或生世、或与世爻六合。"""
        for y in self._guanfu_lines():
            if y.get("is_world"):
                return True
            e = y.get("element") or BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "")
            if e and SHENG_CYCLE.get(e) == self.we:
                return True
            if _he(y.get("earthly_branch", ""), self.wb):
                return True
        return False

    @property
    def guanfu_set_repr(self) -> str:
        """复现原 detail 的 sorted({...}) 字符串表示。"""
        rels = {str(y.get("six_relation") or "") for y in self._guanfu_lines()}
        return str(sorted(rels))

    @property
    def moving_other_ke_world(self) -> bool:
        """其他动爻（非世爻）克世爻五行。"""
        if not self.we:
            return False
        for y in self.lines:
            if y.get("is_moving") and y.get("position") != self.wpos:
                ye = BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "")
                if ye and KE_CYCLE.get(ye) == self.we:
                    return True
        return False

    # ── 元神无力（疾病久病·源绝）派生 ──
    @property
    def yuan_el(self) -> str:
        """元神五行＝生用神者（SHENG_CYCLE 反查）。"""
        if not self.ug_el:
            return ""
        for e, t in SHENG_CYCLE.items():
            if t == self.ug_el:
                return e
        return ""

    def _yuan_calc(self) -> dict:
        if getattr(self, "_yuan_cache", None) is not None:
            return self._yuan_cache
        res = {"exist": False, "weak_q_or_ke": False, "all_broken": False,
               "moved_bad": False, "why": ""}
        el = self.yuan_el
        ylines = [y for y in self.lines
                  if BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "") == el] if el else []
        if el and ylines:
            weak = _month_state(el, self.me) in ("休", "囚", "死")
            quiet = not any(y.get("is_moving") for y in ylines)
            all_broken = all(_broken(y.get("earthly_branch", ""), self.month_branch, self.empty)
                             for y in ylines)
            moved_bad = any(
                (self.changes.get(int(y.get("position", -1)), {}) or {}).get("change_type") in HUA_XIONG
                for y in ylines if y.get("is_moving"))
            ke_month = bool(self.me) and KE_CYCLE.get(self.me, "") == el
            ke_day = bool(self.de) and KE_CYCLE.get(self.de, "") == el
            ypos = {y.get("position") for y in ylines}
            ke_dong = any(
                y.get("is_moving")
                and KE_CYCLE.get(BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), ""), "") == el
                and y.get("position") not in ypos for y in self.lines)
            res = {"exist": True,
                   "weak_q_or_ke": weak and (quiet or ke_month or ke_day or ke_dong),
                   "all_broken": all_broken, "moved_bad": moved_bad, "why": ""}
            tags = [t for t, on in (("休囚", weak), ("静而不动", quiet),
                                    ("被日月克", ke_month or ke_day), ("被动爻克", ke_dong),
                                    ("空破", all_broken), ("动而化凶", moved_bad)) if on]
            res["why"] = "元神" + el + "、".join(tags)
        self._yuan_cache = res
        return res

    @property
    def yuan_lines_exist(self) -> bool:
        return self._yuan_calc()["exist"]

    @property
    def yuan_weak_and_quiet_or_ke(self) -> bool:
        return self._yuan_calc()["weak_q_or_ke"]

    @property
    def yuan_all_broken(self) -> bool:
        return self._yuan_calc()["all_broken"]

    @property
    def yuan_moved_bad(self) -> bool:
        return self._yuan_calc()["moved_bad"]

    @property
    def yuan_why_repr(self) -> str:
        return self._yuan_calc()["why"]

    @property
    def yongshen_first_change_type(self) -> str:
        return next(self.effective_use_changes(), "")

    # ── 变鬼三分支互斥派生 ──
    @property
    def shihua_branch2_active(self) -> bool:
        """分支2：休囚/月破 且 日克/动克（与分支3互斥，原代码 elif）。"""
        weak = self.world_month_state in ("囚", "死")
        return ((weak or self.world_broken)
                and (self.day_ke_world or self.moving_other_ke_world))

    @property
    def world_gui_tag_prefix(self) -> str:
        """分支2 detail 动态前缀：月破/日克/动克/休囚 按原顺序拼。"""
        weak = self.world_month_state in ("囚", "死")
        return ("月破" if self.world_broken else "") + ("日克" if self.day_ke_world else "") \
             + ("动克" if self.moving_other_ke_world else "") + ("休囚" if weak else "")

    # ── 救应格局派生（A1/A2）：动克有根待冲解 / 财生官生世连续相生链 ──
    @property
    def ug_line(self) -> dict | None:
        """用神首爻（六亲匹配）。"""
        for y in self.lines:
            if y.get("six_relation") == self.ug_cat:
                return y
        return None

    @property
    def ug_el_resolved(self) -> str:
        """用神五行：优先 step2.use_god_element，缺则按用神支反查。"""
        if self.ug_el:
            return self.ug_el
        y = self.ug_line
        if y:
            return BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "")
        return ""

    @property
    def ug_month_state(self) -> str:
        """用神月令旺衰（旺/相/休/囚/死）。"""
        return _month_state(self.ug_el_resolved, self.me)

    @property
    def ug_branch(self) -> str:
        y = self.ug_line
        return (y or {}).get("earthly_branch", "")

    @property
    def yongshen_quiet(self) -> bool:
        """用神安静（不动）。"""
        y = self.ug_line
        return bool(y) and not bool(y.get("is_moving"))

    @property
    def yongshen_not_broken(self) -> bool:
        """用神不旬空、不月破。"""
        br = self.ug_branch
        if not br:
            return False
        return (br not in self.empty) and not _chong(br, self.month_branch)

    @property
    def moving_ke_yongshen_exists(self) -> bool:
        """存在能克用的动爻（非世、非用神）。只排除察变已在同一爻明示受制者。"""
        uge = self.ug_el_resolved
        if not uge:
            return False
        for y in self.lines:
            if not y.get("is_moving"):
                continue
            if y.get("position") == self.wpos:
                continue
            if y.get("six_relation") == self.ug_cat:
                continue
            ye = y.get("element") or BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "")
            if ye and KE_CYCLE.get(ye) == uge:
                # 《增删卜易》553、991、3107 行。明动受制或动破待复，不能再当作眼下的克神。
                # 逐位对齐本、变两支。旧盘缺证或错位时仍按原判，别位动克独立检查。
                pos = y.get("position")
                detail = self.changes.get(pos, {})
                changed = y.get("changed_branch") or y.get("changed_earthly_branch")
                if (pos in range(1, 7) and detail.get("position") == pos
                        and detail.get("line_role") == "忌神"
                        and y.get("earthly_branch") and detail.get("original_branch") == y["earthly_branch"]
                        and changed and detail.get("changed_branch") == changed
                        and detail.get("ji_restraint") in (
                            "day_tomb", "weak_control", "await_break_recovery", "change_disabled")):
                    continue
                return True
        return False

    @property
    def yongshen_rooted(self) -> bool:
        """用神有根：月建旺相，或日辰生扶/临日。"""
        uge = self.ug_el_resolved
        if not uge:
            return False
        if _month_state(uge, self.me) in ("旺", "相"):
            return True
        if self.de and (SHENG_CYCLE.get(self.de) == uge or self.de == uge):
            return True
        return False

    @property
    def yongshen_guan_sheng_world_chain(self) -> bool:
        """用神→官鬼→世爻连续相生链（A2 救应）。

        结构：存在官鬼动爻 g，使得
            SHENG_CYCLE[用神五行] == g五行  且  SHENG_CYCLE[g五行] == 世爻五行。
        即"财生官、官生世"——动官为通关之桥。
        """
        uge = self.ug_el_resolved
        if not uge or not self.we:
            return False
        for y in self.lines:
            if y.get("six_relation") != "官鬼":
                continue
            if not y.get("is_moving"):
                continue
            ge = y.get("element") or BRANCH_ELEMENTS.get(y.get("earthly_branch", ""), "")
            if not ge:
                continue
            if SHENG_CYCLE.get(uge) == ge and SHENG_CYCLE.get(ge) == self.we:
                return True
        return False

    def yongshen_moving_lines(self) -> list[dict]:
        return [y for y in self.lines
                if y.get("six_relation") == self.ug_cat and y.get("is_moving")]

    def effective_use_changes(self):
        """压档只看实际所选用爻。近事有扶、空破候填的退形尚未发生。"""
        for change in self.changes.values():
            if change.get("line_role") == "用神" and not change.get("retreat_state") and not change.get("advance_state"):
                yield change.get("change_type") or ""
        # 老版本输入仅有爻位与变化类型，仍按原位置表解析。
        if not any("line_role" in change for change in self.changes.values()):
            for line in self.yongshen_moving_lines():
                yield self.changes.get(int(line.get("position", -1)), {}).get("change_type") or ""

    # ── 主象随自占/代占换位（第九十二批 cap）────────────────────────
    @property
    def role(self) -> str:
        return divination_role(self.question_text)

    @property
    def zhu_line(self) -> dict | None:
        """自占→世爻；代占→应爻；名分不明→None。"""
        flag = {"自占": "is_world", "代占": "is_response"}.get(self.role, "")
        if not flag:
            return None
        return next((y for y in self.lines if y.get(flag)), None)

    @property
    def zhu_xiang_hurt(self) -> bool:
        """主象（世/应）受日月或动爻之克。"""
        zhu = self.zhu_line
        if not zhu:
            return False
        ze = BRANCH_ELEMENTS.get(zhu.get("earthly_branch") or "", "")
        if not ze:
            return False
        attackers = {x for x in (self.de, self.me) if x}
        for y in self.lines:
            if y.get("is_moving"):
                ye = BRANCH_ELEMENTS.get(y.get("earthly_branch") or "", "")
                if ye:
                    attackers.add(ye)
        return any(KE_CYCLE.get(a) == ze for a in attackers)

    @property
    def zhu_branch(self) -> str:
        return (self.zhu_line or {}).get("earthly_branch") or ""

    def line_matches(self, pred: dict) -> bool:
        """某爻是否满足 {six_relation?, is_moving?, earthly_branch?} 谓词。"""
        for k, want in pred.items():
            if k == "six_relation" and self._cur.get("six_relation") != want:
                return False
            if k == "is_moving" and bool(self._cur.get("is_moving")) != bool(want):
                return False
            if k == "earthly_branch" and self._cur.get("earthly_branch") != want:
                return False
        return True


# ── when 谓词求值（平铺键 AND / all_of AND / any_of OR，可任意嵌套组合）──
def _eval_when(ctx: _Ctx, when: dict) -> bool:
    if not when:
        return True
    # 显式容器节点：与平铺键**并存按 AND 合并**（旧实现遇到 all_of/any_of 就
    # 直接 return，会把同 dict 里的平铺门键漏掉——reg_07 变鬼误压即此 bug）。
    result = True
    if "all_of" in when:
        result = result and all(_eval_when(ctx, n) for n in when["all_of"])
    if "any_of" in when:
        result = result and any(_eval_when(ctx, n) for n in when["any_of"])
    # 平铺谓词键（容器键除外）= AND
    for key, want in when.items():
        if key in ("all_of", "any_of"):
            continue
        if not _eval_predicate(ctx, key, want):
            return False
    return result


def _eval_predicate(ctx: _Ctx, key: str, want) -> bool:
    if key == "world_moving":
        return bool(ctx.world and ctx.world.get("is_moving")) == bool(want)
    if key == "world_change_type":
        return ctx.world_ct == want
    if key == "changed_branch_chongs_month":
        cb = ctx.world_chg_branch
        return bool(cb and ctx.month_branch and _chong(cb, ctx.month_branch))
    if key == "yongshen_moving":
        return bool(ctx.yongshen_moving_lines())
    if key == "yongshen_change_type_contains":
        return any(want in kind for kind in ctx.effective_use_changes())
    if key == "world_six_relation":
        return ctx.world_six_rel == want
    if key == "world_changed_relation":
        return ctx.world_changed_rel == want
    if key == "world_month_state_in":
        return ctx.world_month_state in (want or [])
    if key == "world_broken":
        return ctx.world_broken == bool(want)
    if key == "world_chg_branch_empty":
        return ctx.world_chg_branch_empty == bool(want)
    if key == "qtext_has_shou":
        return ctx.qtext_has_shou == bool(want)
    if key == "qtext_has_chuxing":
        return ctx.qtext_has_chuxing == bool(want)
    if key == "qtext_has_kaipu":
        return ctx.qtext_has_kaipu == bool(want)
    if key == "moving_sheng_world":
        return ctx.moving_sheng_world == bool(want)
    if key == "day_he_world":
        return ctx.day_he_world == bool(want)
    if key == "month_he_world":
        return ctx.month_he_world == bool(want)
    if key == "original_chong":
        return ctx.original_chong == bool(want)
    if key == "original_he":
        return ctx.original_he == bool(want)
    if key == "changed_he":
        return ctx.changed_he == bool(want)
    if key == "ug_month_state_in":
        return ctx.ug_month_state in (want or [])
    if key == "day_ke_world":
        return ctx.day_ke_world == bool(want)
    if key == "day_sheng_world":
        return ctx.day_sheng_world == bool(want)
    if key == "moving_other_ke_world":
        # 其他动爻（非世爻）克世爻
        return ctx.moving_other_ke_world == bool(want)
    if key == "moving_relation":
        if isinstance(want, dict):
            return want.get("not") not in ctx.moving_rels
        return want in ctx.moving_rels
    if key == "moving_or_changed_relation":
        if isinstance(want, dict):
            rel = want.get("not")
            return rel not in ctx.moving_rels and rel not in ctx.changed_rels
        return want in ctx.moving_rels or want in ctx.changed_rels
    if key == "any_relation":
        return want in ctx.all_rels
    if key == "day_element_eq":
        return ctx.de == want
    if key == "month_element_eq":
        return ctx.me == want
    if key == "world_changed_mu":
        return ctx.world_changed_mu == bool(want)
    if key == "day_is_world_cai":
        return ctx.day_is_world_cai == bool(want)
    if key == "month_is_world_cai":
        return ctx.month_is_world_cai == bool(want)
    if key == "guanfu_exists":
        return ctx.guanfu_exists == bool(want)
    if key == "guanfu_sheng_he_exists":
        return ctx.guanfu_sheng_he_exists == bool(want)
    # 元神无力专用谓词（见 _Ctx 派生）
    if key == "yuan_lines_exist":
        return ctx.yuan_lines_exist == bool(want)
    if key == "yuan_weak_and_quiet_or_ke":
        return ctx.yuan_weak_and_quiet_or_ke == bool(want)
    if key == "yuan_all_broken":
        return ctx.yuan_all_broken == bool(want)
    if key == "yuan_moved_bad":
        return ctx.yuan_moved_bad == bool(want)
    if key == "yongshen_moving_change_type_in":
        return any(kind in (want or []) for kind in ctx.effective_use_changes())
    if key == "shihua_branch2_active":
        return ctx.shihua_branch2_active == bool(want)
    # ── 救应格局谓词（A1/A2）──
    if key == "yongshen_quiet":
        return ctx.yongshen_quiet == bool(want)
    if key == "yongshen_not_broken":
        return ctx.yongshen_not_broken == bool(want)
    if key == "moving_ke_yongshen_exists":
        return ctx.moving_ke_yongshen_exists == bool(want)
    if key == "yongshen_rooted":
        return ctx.yongshen_rooted == bool(want)
    if key == "yongshen_guan_sheng_world_chain":
        return ctx.yongshen_guan_sheng_world_chain == bool(want)
    if key == "zhu_xiang_hurt":
        return ctx.zhu_xiang_hurt == bool(want)
    # 未知谓词＝规则写错：装载期已校验键面，这里再兜一层（注入式改键也能显形）
    raise RuleSchemaError("未知谓词键：%r（规则写错，不按「不命中」静默放行）" % key)


def _eval_gates(ctx: _Ctx, gates: dict) -> bool:
    g = gates or {}
    if "qcls_not" in g and ctx.qcls in g["qcls_not"]:
        return False
    if "qcls_eq" in g and ctx.qcls != g["qcls_eq"]:
        return False
    if "ug_cat_not" in g and ctx.ug_cat in g["ug_cat_not"]:
        return False
    if "ug_cat_eq" in g and ctx.ug_cat != g["ug_cat_eq"]:
        return False
    return True


def _eval_rescue(ctx: _Ctx, rescue_any: list) -> bool:
    """任一救应条件满足＝规则被解除（不压）。"""
    for pred in (rescue_any or []):
        # 形式A：{"line_exists": {six_relation, is_moving}} —— 某爻存在
        if "line_exists" in pred:
            need = pred["line_exists"]
            unknown = set(need) - set(_RESCUE_LINE_KEYS)
            if unknown:
                raise RuleSchemaError("rescue_any.line_exists 未知爻键：%s" % sorted(unknown))
            for y in ctx.lines:
                ok = True
                for k, want in need.items():
                    if k == "six_relation" and y.get("six_relation") != want:
                        ok = False; break
                    if k == "is_moving" and bool(y.get("is_moving")) != bool(want):
                        ok = False; break
                if ok:
                    return True
        else:
            # 形式B：直接复用 when 谓词（如 day_is_world_cai）——满足则解救
            if _eval_when(ctx, pred):
                return True
    return False


def _detail(rule: dict, ctx: _Ctx) -> str:
    """detail_tmpl 里的 {占位} 用派生量替换。"""
    tmpl = rule.get("detail_tmpl", "")
    mstate = _month_state(ctx.we, ctx.me)
    ctx_vars = {
        "world_branch": ctx.wb,
        "world_month_state": mstate,
        "world_change_type": ctx.world_ct,
        "world_chg_branch": ctx.world_chg_branch,
        "world_moving_phrase": "且发动" if (ctx.world and ctx.world.get("is_moving")) else "安静",
        "guanfu_set_repr": ctx.guanfu_set_repr,
        "yuan_why_repr": ctx.yuan_why_repr,
        "yongshen_change_type": ctx.yongshen_first_change_type,
        "world_gui_tag_prefix": ctx.world_gui_tag_prefix,
        "ug_branch": ctx.ug_branch,
        "ug_cat": ctx.ug_cat or "用神",
        "zhu_branch": ctx.zhu_branch,
        "zhu_role": ctx.role,
        "zhu_branch_pos": "世" if ctx.role == "自占" else "应",
    }
    try:
        return tmpl.format(**ctx_vars)
    except (KeyError, IndexError, ValueError) as exc:
        # 旧写法 `except Exception: return tmpl` 会把带 {占位} 的原模板当成品印出去
        raise RuleSchemaError("detail_tmpl 占位替换失败（%s：%s）：%r"
                              % (type(exc).__name__, exc, tmpl)) from exc


def evaluate_caps(lines, step2, step4, month_branch, day_branch, empty_branches,
                  original_hx="", changed_hx="", question_text="") -> list[dict]:
    """对盘面求值所有 v2 规则，返回命中的 cap dict 列表（结构与旧 detect 一致）。"""
    ctx = _Ctx(lines, step2, step4, month_branch, day_branch, empty_branches,
               original_hx, changed_hx, question_text)
    caps = []
    for rule in _load_rules():
        if not _eval_gates(ctx, rule.get("gates")):
            continue
        if not _eval_when(ctx, rule.get("when")):
            continue
        if _eval_rescue(ctx, rule.get("rescue_any")):
            continue
        entry = {
            "rule_id": rule["rule_id"],
            "src": (rule.get("source") or {}).get("locator", ""),
            "reason_key": rule.get("reason_key", "shi_hua_gui"),
            "detail": _detail(rule, ctx),
            "priority": rule.get("priority", 0),  # T28：priority 仲裁字段（当前全 0，零漂移）
        }
        # cap 档（压 verdict）——可为字符串或 {"moving":..,"still":..}
        if "cap" in rule:
            cap_field = rule["cap"]
            if isinstance(cap_field, dict):
                entry["cap"] = (cap_field.get("moving")
                                if (ctx.world and ctx.world.get("is_moving"))
                                else cap_field.get("still"))
            else:
                entry["cap"] = cap_field
        # score_delta（加进 final_score）——与 cap 互斥或并存
        if "score_delta" in rule:
            entry["score_delta"] = rule["score_delta"]
        caps.append(entry)
    return caps


# ════════════════════════════════════════════════════════════════════════════
# verdict-stage 覆写规则（apply_verdict_overrides 专用）
# ════════════════════════════════════════════════════════════════════════════
# 与 evaluate_caps 的 board-fact 规则不同：这些规则在「verdict 已定档」之后、
# 依据**当前 verdict / final_score / 问语文本 / special_pattern 文案 / pattern_flags**
# 等覆写期上下文做定向覆写（含非 RANK 目标如「下跌」「平/不利」）。
# 数据同存 registry.json 的 `verdict_overrides` 数组，按数组顺序逐条求值，
# 每条命中即更新当前 verdict——忠实复刻旧 if 链的「自上而下、后读前写」语义。

def _load_verdict_overrides() -> list[dict]:
    _load_doc()
    return _cache["ovr"]


def _ovr_match(v: str, when: dict, cv: dict) -> bool:
    """单条覆写规则的 when 条件求值（全部 AND）。cv 为覆写期上下文视图。"""
    if not when:
        return True
    def _has(sub: str, text: str) -> bool:
        return bool(sub) and bool(text) and sub in text
    for key, want in when.items():
        if key == "verdict_eq":
            if v != want:
                return False
        elif key == "verdict_in":
            if v not in (want or []):
                return False
        elif key == "qtext_any":
            if not any(_has(k, cv.get("qtext", "")) for k in (want or [])):
                return False
        elif key == "q_l_any":
            if not any(_has(k, cv.get("q_l", "")) for k in (want or [])):
                return False
        elif key == "sp_any":
            if not any(_has(k, cv.get("sp_pat", "")) for k in (want or [])):
                return False
        elif key == "sp_not_any":
            if any(_has(k, cv.get("sp_pat", "")) for k in (want or [])):
                return False
        elif key == "score_lt":
            if not (cv.get("final_score", 0.0) < want):
                return False
        elif key == "score_ge":
            if not (cv.get("final_score", 0.0) >= want):
                return False
        elif key == "net_effect_lt":
            if not ((cv.get("net_effect", 0.0) or 0.0) < want):
                return False
        elif key == "flag_any":
            if not any(f in (cv.get("pattern_flags") or []) for f in (want or [])):
                return False
        elif key == "flag_not":
            if want in (cv.get("pattern_flags") or []):
                return False
        elif key == "world_relation_eq":
            if cv.get("world_relation", "") != want:
                return False
        elif key == "is_wealth":
            if bool(cv.get("is_wealth")) != bool(want):
                return False
        elif key == "is_travel_return":
            if bool(cv.get("is_travel_return")) != bool(want):
                return False
        elif key == "xhe":
            if bool(cv.get("xhe")) != bool(want):
                return False
        else:
            # 未知条件＝规则写错：装载期已校验，这里再兜一层，不静默当「不命中」
            raise RuleSchemaError("未知覆写条件键：%r（规则写错）" % key)
    return True


def evaluate_verdict_overrides(cv: dict) -> list[dict]:
    """按数组顺序求值覆写期规则，返回命中动作列表（含逐条更新后的 verdict）。

    cv 必须含可变键 verdict / final_score；本函数会就地更新它们，忠实复刻
    旧 if 链的「后条读前条已覆写的 verdict」语义。动作项：
        {rule_id, target, reason_key, score_floor}
    """
    actions = []
    for rule in _load_verdict_overrides():
        v = cv.get("verdict", "")
        if not _ovr_match(v, rule.get("when", {}), cv):
            continue
        target = rule.get("target")
        reason = rule.get("reason_key")
        floor = rule.get("score_floor")
        if target is not None:
            cv["verdict"] = target
        if floor is not None and (cv.get("final_score", 0.0) or 0.0) < floor:
            cv["final_score"] = round(floor, 2)
        actions.append({
            "rule_id": rule["rule_id"],
            "target": target,
            "reason_key": reason,
        })
    return actions
