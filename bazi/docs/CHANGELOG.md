## 2026-11-20 · 第七百八十七批（入口文档现盘数回流：entry_docs 的 279／340 改为 298／359）

`bazi_entry_docs.md` 的 §三-sexies／§三-septies／§六 仍写着 681／682 批真跑时的
`n=279` 与 `340 ＝ 61 ＋ 279`，而 772 批起 `BASELINE_N` 已是 holdout 298、all 359。
同一文件第 21 行早就写了 298，前后自相打脸（AGENTS §六.3）。本批只改文档与 README
描述，不改常量、不改评分。

- `references/bazi_entry_docs.md`：holdout 样本行 279→298；`all` 加法 340→359
  （61＋298）；§六 零行为变更段 279→298。
- `README.md` 的 `bazi_entry_docs` 条目：把「现 61／291」改为「676 批登记时 61／291；
  现行 `BASELINE_N` 为 61／298，以常量与 `evaluate.py --split holdout` 实跑为准」。
- `entry_docs_test.py` 真跑：tune n=61、holdout n=298、all n=359，全对；零行为变更。

## 2026-11-20 · 第七百八十六批（CHANGELOG 滑窗补洞：784 误覆盖 783 标题，恢复后 15 条连续）

784 批插入新条目时把 783 的标题行一起替换掉了，正文未丢但批号断链；`chlog_window_test.py`
报「第784批 后是第782批」。本批只补标题与窗口，不动代码、案例、评分。

- 在 784 条目尾部重新插入 783 标题行（正文原样保留），滑窗恢复 784→770 共 15 条连续。
- 同批把 785 的读数声明回流补登进 CHANGELOG（785 提交时漏登），并把 770 滚入历史索引。
- `chlog_window_test.py` 复跑：滑窗 15 条、索引 419 条、无相交、紧邻差 1。

## 2026-11-20 · 第七百八十五批（八字读数声明回流：CAPABILITY/门注释 279→298、36/36→53/53）

- `CAPABILITY.md` T2 八字段按 769 批扩样后的现盘更新：holdout 279→298、
  pattern 36/36→53/53、cong_ge 17/18→19/20；旧 McNemar 显著性只保留为 187 批历史样本，
  不再搬到 53 例新分母；满分例数 278/279→297/298。
- `bazi/dev_tools/check.py` 顶部注释同步同一组数；`DIM_HITS`／`FULL_CASES`／`BASELINE_N`
  常量值未动（只改注释，零门槛变化）。
- 不改案例、不改 expected、不改引擎、不改评分器；复现读数见 `evaluate.py --split holdout`。

## 2026-11-20 · 第七百八十四批（条件位台账同步：active 3／总表 17 的文档与断言对齐，零行为变更）

承接 783 批的 BC001/BC002 接线。本批不改判定、不改案例、不改 expected、不改金标；
只清 783 后留下的「文档仍写唯一 active」与「测试未钉 active 计数」两处欠账。

**一、文档与代码对齐**

- `references/bazi_open_conflicts_for_decision.md` BC004 行：删「唯一 active 在 BC003 的忌层」，
  改为「783 后 active 3 条＝BC003 忌层＋BC001 月刃无官煞＋BC002 煞刃印透；BC004 的 12 条成条件仍全 registered」。
- `scripts/bazi_factors/pattern_conditions.py` 顶部 docstring：从「782 批只激活一条」
  改为「782 立表、783 扩到 3 条 active；总表 17＝active 3＋registered 14」。
- `tests/cheng_condition_test.py` 同步 782/783 的口径，并在 ② 增加两条机械断言：
  `len(CONDITIONS)==17`、`active==3`——文档再退回「唯一 active」时测试先红。

**二、读数与门**

- 零行为变更：`cheng_condition_test.py`、`pattern_cb_test.py` 均绿；未跑评分、未 capture 金标。
- CHANGELOG 滑窗 784→770，769 滚入历史索引（只留标题行）。


## 2026-11-20 · 第七百八十三批（BC001/002：月刃缺失型败条件接上，煞刃印透条补「有食伤则护」）

承接 611（月刃缺失败）与 618（煞刃印透方向冲突），把两条从「登记待裁」落到条件表。
本轮不推广为十格通例：只接月刃一条缺失败，并把煞刃条的条件边界说准。

**一、BC001：正格月刃「无官煞」→破格**

- `pattern_conditions.py` 新增 `BC001.YR.CHENG.GUANSHA_REQUIRED`：
  `layer=cheng`、`kind=presence`、`mode=required`、`status=active`、
  `effect=fail_pattern`、`fail_when=false`、`include_hidden=True`、
  `only_zheng_ge=True`、`skip_from=("真从",)`。
- 官杀**连四支藏干一起看**：透干无官杀但藏干有（如 SF005 丑藏辛七杀）不算「无官煞」。
- 真从／从强盘跳过：ZC006／ZC007／QL004 三例无官杀但已判真从，不按正格成败论。
- 正格实证盘 丙午／甲午／丙寅／庚寅：783 前「救应成格」，783 后「破格」，
  basis「…败条件:阳刃无官煞，刃格败也——《子平真诠评注》源L140…」。
  真从盘丙午／甲午／丙寅／甲午仍「成格」（`cheng_wu_ji`），不被缺失败误伤。

**二、BC001 两条条件性忌：只登记未消费**

- `BC001.YR.JI.SHISHANG.WITH_QISHA_OR_HE_GUAN`：书说「官煞制刃带伤食而贵者」，
  又说「不喜伤食合官」；需「煞轻重」「合官」谓词，当前 `registered`。
- `BC001.YR.JI.CAI.GEN_SHEN_ZHUAN`：书说「阳刃用财，格所不喜」，但同句下半
  「财根深而用伤食，以转刃生财…亦可就富」；需「财根深」谓词，当前 `registered`。
- 月刃 `ji` 仍是（食伤、财）两常忌；`filter_ji_hit` 不求值 registered 条件，不改变判据。

**三、BC002：煞刃「印透化煞」条从写死搬进条件表，并补边界**

- 583 行旧写死分支撤除：`if pattern == "偏官格" and _has_yang_ren(...) and "印" in roles: 破格`。
- 新记录 `BC002.SHA_REN.YIN_HUA_SHA`：`active`、`fail_pattern`、`fail_when=true`、
  `require_yang_ren=True`、`absent_targets=("食伤",)`、`basis_key="sha_ren_yin_po"`。
- 语义：偏官格＋阳刃＋印透，且**无食伤以护** → 破格（ZP031 仍破格）；
  有食伤 → 按源L146「阳刃用官煞带伤食，而重印以护之」不判此败，走救应
  （对照盘壬子／戊申／甲子／丁卯：783 前破格、783 后救应成格）。
- ZP031 仍是「在册案例例外」：引文底本不可逐字回验、最长连续 6 字、豁免册在册；
  不冒充《子平真诠》通例。旧写死分支撤除后，359 例只有 ZP031 命中，仍破格。

**四、判官接线**

- `judge_pattern_cheng_bai` 增 `from_type: str | None = None`；`strength.py` 传
  `from_type or ""`。`from_type is None` 的直接调用不启用缺失败（避免测试 mock 盘误判）。
- 新增 `fail_pattern_records()`：只消费 `layer=cheng`、`active`、`effect=fail_pattern`
  的记录；`only_zheng_ge`／`skip_from`／`require_yang_ren` 三个上下文开关；
  `fail_when=false`（缺失型）与 `true`（存在型）分开判。

**五、逐例读数与金标**

- 359 例逐例比对：**标签翻转 0、pattern 0**；basis 仍只有 782 的三例
  （`ZP011`／`ZP017`／`MT548` 条件豁免），783 无新增 basis 漂移。
- 金标双指纹**未漂移**：机械 `e675a905c585dc0e`／措辞 `9f66938f8d610790`。
- 评分八维不动：holdout n=298／100.0%、tune 61／100.0%、pattern 53/53、
  pillars 232/232、ten_gods 213/213、hidden_stems 213/213、tiaohou 51/51、
  cong_ge 19/20、shensha 5/5。**读数不动属预期**（评分集不评 pattern，§四.7）。

**六、测试与门**

- `yangren_ji_source_test.py` 重写第③④组：两条条件忌必须 `registered` 且有源L；
  真从盘仍成格、正格盘破格、SF005 藏干七杀不触发；变异改为「给正格盘补官杀」。
- `sha_ren_test.py` 重写：条件记录字段／旧写死分支不存在／ZP031 破格／
  带食伤对照盘救应／豁免册与 6 字回指；变异「抽记录」「去 absent_targets」。
- `cheng_condition_test.py`：BC004 的 12 条仍全部 registered；成层 active 只能是
  `effect=fail_pattern` 的 BC001／BC002；`fail_pattern_records` 已接线。
- `shangguan_ji_source_test.py`：总数断言改为 BC003/BC004 子集 13 条，不混算 783 的 4 条。
- `jiu_condition_test.py`：更正旧实证盘（子藏癸正官，并非无官煞）；真从盘仍救应。
- `bazi/check.py --full` 162/162；`liuyao/check.py` 9/9；账台 47/47 bad=0。

**七、文档**

`bazi_yangren_ji_source.md`（611 立／783 接：§一表、§四、§六、§七、§八）、
`bazi_sha_ren_source.md`（618 立／783 改，全文重写）、
`bazi_open_conflicts_for_decision.md`（BC001／BC002 状态）、
`bazi_cheng_condition_source.md`（总表 17 条、成层 vs 败条边界）、
`bazi_shangguan_ji_source.md`（子集 13 条不混算）、`bazi_pattern_ji_layer.md`、
`bazi_ji_table_source.md`（783 行）、`bazi_jiu_condition_source.md`（§四更正含藏干口径）、
`bazi/README.md` 三行同步；CHANGELOG 783 入窗、768 滚入历史索引。

## 2026-11-20 · 第七百八十二批（BC003/004 条件位 schema：13 条登记，只激活「伤官非金水」）

承接 613／614 同一缺口：书里成／忌句几乎都带条件，而 `PATTERN_CB_RULES` 每格只有
`cheng`／`ji`／`jiu` 三键、值一律裸十神类名，**没有写条件的位置**。本批不改三键形状，
另立并列表，把条件位先立起来；**只激活一条**，其余只登记。

**一、schema**

- 新增 `bazi/scripts/bazi_factors/pattern_conditions.py`：`CONDITIONS` 13 条记录，
  每条＝「格／层／十神项／谓词族／书证／状态」；七族谓词
  `relation／strength／position／root／presence／control／element`。
- `evaluate()`：`registered` 返回 `ok=None`（**不得**当作条件成立或不成立）；
  `active` 才求值。`filter_ji_hit()` 只过滤 `layer="ji"` 的 active 条件，
  条件为 False 的项不算忌神，basis 写「条件豁免:…」。
- 登记构成：BC004 的 12 处成条件全部 `registered`；BC003「伤官非金水而见官」1 条
  `active`（`BC003.SG.JI.GUANSHA.NOT_JIN_SHUI`，`element/exclude_both`，值 `金／水`）。

**二、唯一激活的条件**

- 语义：伤官格见官杀时，若**日干五行与月支五行同属金水**，官杀不算忌神
  （源L140「伤官非金水而见官」的反面；渊海源L179「金水伤官要见官」、通会源L1744 同诀）。
- 实证：丁酉／壬子／庚申／丙子 → **成格**，basis「条件豁免:官杀（…日金·月水）」；
  壬申／癸丑／丙戌／癸巳 → 仍**破格**，basis「忌神透:官杀」。
- `SHANGGUAN_CHENG_WITH_GUANSHA` 仍未读取；第②③条（生财带煞／佩印伤轻）仍无谓词。

**三、逐例读数与金标**

- 359 例逐例比对：**标签翻转 0 例、pattern 0 例**；basis 变 3 例——
  `ZP011`／`ZP017`（金水伤官佩印）与 `MT548`（金水伤官，比劫干合救应）
  的「忌神透:官杀」改为「条件豁免:官杀」，结论档位不变。
- 金标双指纹**未漂移**：机械 `e675a905c585dc0e`／措辞 `9f66938f8d610790`
  （40 例内无金水伤官见官盘，capture 未触发）。
- 评分集八维全数不动：holdout n=298／100.0%、tune 61／100.0%、pattern 53/53、
  pillars 232/232、ten_gods 213/213、hidden_stems 213/213、tiaohou 51/51、
  cong_ge 19/20、shensha 5/5。**读数不动属预期**（评分集不评 pattern，§四.7）。

**四、测试与门**

- `shangguan_ji_source_test.py` 重写为八组：三条败因逐字／schema 13 条与七族齐备／
  金水成格＋非金水破格／书内互证／死常量零消费／第②③条仍不可达／案例覆盖／
  五类变异（改底本、改条件值、撤 active、塞 ji、抽第三句）。
- `cheng_condition_test.py` 补 782 断言：成层 12 条全部 `registered`、求值 None、
  `filter_ji_hit` 已接线；原有「只读 roles＋strength」「有冲仍成格」「月刃齐透仍成格」
  继续守。
- `check.py --full` 162/162；`basis_audit_test.py` 仍 53 键／26 字面量（条件求值字段
  用 `detail`，不污染 basis 字典计数）。

**五、文档**

- `bazi_shangguan_ji_source.md`：§一／§二／§三／§四／§五／§七／§八／§九 改 782 状态，
  §十一新增 schema 与激活细节；`bazi_cheng_condition_source.md`：§四／§七／§八 改，
  §九新增 12 条 id 对照表；`bazi_pattern_ji_layer.md`、`bazi_ji_table_source.md` 补 782。
- `bazi_open_conflicts_for_decision.md`：BC003 改「已立 schema＋第①条」、BC004 改
  「已立 schema，12 条 registered」；「改判据≠改分数」段改成「未必动读数，逐例比对」。
- `bazi/README.md` 两行同步；本条目入窗，767 滚入历史索引。


## 2026-11-20 · 第七百八十一批（BC005 救应路径解结：忌神透先判救应，通用路径三格→九格）

承接 615 批登记的「`jiu ⊆ cheng` 且成条件先判 ⇒ 七格通用救应分支恒不可执行」。本批只解
**路径死结**：不动 `jiu` 表值、不补条件项、不补「合去／会合」，也不读 `pillar_relations`。
**评分二分类零变更，标签 39 例「成格→救应成格」。**

**一、判定顺序**

- 在三条书明言特判（煞刃破格、伤官带煞透印成格、770 伤官比劫合煞）之后、裸成条件之前，
  加「`ji_hit and jiu_hit` → 救应成格」预判：忌神一透，本盘已落入败段候选；救应神即使与
  成条件神同字，书意也是「败中有成，全凭救应」，不能先判成格。
- 财格两格把「有正官或食伤 → 成格」加前提：忌神与救应同时透时不先判成，留给
  `cai_jiu_sha`／`cai_jiu_shi_hua` 按书意判救应；`qi_sha`／`bi_jie` 支补「正官」救应口。
- 伤官格保留书明言「带煞透印成格」例外（源L136「伤官带煞而透印，格之成也」），
  不并入通用救应；通用 `if ji_hit:` 尾支的旧 `jiu_hit` 回退删除（预判支已覆盖）。

**二、可达性**

- 表层 `jiu ⊆ cheng` 七格仍在（规则表未动）；用 mock 十神盘调真实判定函数：
  **九格返回「救应成格」**（正官／偏官／食神／财格两格／建禄／印格两格／月刃），
  伤官格在「官杀＋印」组合下仍返回「成格」（书明言例外）。
- `jiu_condition_test.py` 的可达性从「表集合 ⊆」改为「模拟判定」：顺序一退即红；
  新增第 5 条变异（关掉预判支）判红。

**三、读数与金标**

- 359 例逐例比对：**39 例「成格→救应成格」，0 例「破格」翻转**；评分二分类不变——
  `pattern` 53/53、holdout n=298／100.0%、tune 61／100.0%、其余七维逐位未动。
- `golden.py capture`：机械层 `6a8d036580f046c9` → `e675a905c585dc0e`；
  措辞层 `9db7fbd4bf577c1b` → `9f66938f8d610790`。金标 40 例内 7 例漂移
  （`strong_jianlu`、`corpus_MP064/066/098/214`、`corpus_ZC003`），全部是成败标签与叙述随动，
  四柱／pattern／strength／useful_gods／dayun 未动。
- `tests/regression_test.py` 第二例（1996-11-11 建禄格）哈希按实测更新；
  `check.py --full` 162/162。全测面并发偶发 `PermissionError`（Windows 瞬时锁
  `_common.py`），`congge_huage_test.py` 的源码扫描从只捕 `FileNotFoundError` 扩为
  兼捕 `PermissionError`，不改变该门判据。

**四、文档与口径**

- `bazi_jiu_condition_source.md`：§三 改为「615 时七格死代码／781 解结」，
  §六 原第③问落地，§七 断言与变异同步；`bazi_pattern_jiu_layer.md`、`bazi_ji_table_source.md` 补 781。
- `bazi_cheng_bai_basis.md`：39 例改档使 2 例理由由结构标签改指 `jiu_cheng`（源L142），
  出身 9／33／11 → **11／31／11**；`bazi_citation_scope.md`：B2→4、引注 9→11，
  C 类 7 例（ZC028／ZC029 与 SF005 一并纳入自报检查）。
- `bazi_geju_gaodi_test.py`／`bazi_geju_gaodi.md`：把「成败二元」改写为「成/败两档，
  救应成格是成子类」，两例实证仍在中和档内。
- `bazi_open_conflicts_for_decision.md` BC005 改「已解路径（781）」；
  `bazi_cheng_bai_mapping.md` 注明 BC005 路径已解、条件仍未做；README／CAPABILITY／账台同步。

**五、余留**

- 救应的**条件项**（前提格、护得住）与**手段**（合去／会合解冲）仍未做，属 BC003/BC004 的
  条件位 schema；本批不碰「会合」，`congrge.py` 仍 0 命中、仍不读 `pillar_relations`。
- BC001–BC004、BC016 B/C、OC008 主切、B8 隐私授权不在本批。


## 2026-11-20 · 第七百八十批（BC006 用神仲裁改名实：调候 vs 扶抑；佐神对称参比）

承接 621 批登记的「名为调候 vs 格局、实比调候 vs 扶抑」。本批按 BC006 的建议走
**改名实**，不升三方仲裁；同时补上分歧分支的佐神参比。**分数零变更。**

**一、改名实**

- 内核真源 `kernel/yishu_core/common/conflict_resolution.py`：
  `resolve_tiaohou_vs_pattern` → `resolve_tiaohou_vs_fuyi`（旧名只留 import 别名）。
- 结果字段：`pattern_perspective` → `fuyi_perspective`；新增 `scope="tiaohou_vs_fuyi"`。
- `conclusion` 键：`tiaohou_pattern_conflict` → `tiaohou_fuyi_conflict`；
  `verdicts[].code` 同步；文案「调候格局关系」→「调候扶抑关系」。
- 格局 `ji` 仍不进场：本层只比调候与扶抑；格局与扶抑的直接冲突（建禄忌印／扶抑喜印）
  作为已知边界登记，不冒充已裁决。

**二、佐神对称参比（621 的第二个缺口）**

「主神落扶抑忌」分支原只看主神。现补：
- 佐神也落忌 → `主神与佐神皆分歧`；
- 佐神落喜 → `主神分歧·佐神一致`；
- 佐神未匹配 → `主神分歧·佐神未匹配`；
- 无佐神 → `调候与扶抑分歧`。

实证盘 壬午／戊寅／甲申／庚午（建禄格·偏弱 −2.3）：主丙（食伤）落扶抑忌、
佐癸（印）落扶抑喜 → `主神分歧·佐神一致`；格局 `ji` 的那个「印」仍在格局层，未并入仲裁。

**三、门与契约**

- `yongshen_arbitration_test.py`：断言函数名／scope／`fuyi_perspective`、两分支佐神对称、
  三种标签齐全；变异自证新增第 4 条（把三分支标签压回一个）。
- `bazi/data/rules/layer_contract.json` 的 `conclusion` 白名单键同步改名（仍 27 键）。
- `devkit/shared/variants/golden.bazi.py` 的逐字段行同步，`sync_devkit.py --write` 已落。
- 账台 `liuyao/dev_tools/readout_ledger.py` 的「集合互斥泄漏」项同步跳过 915 批新增的
  `*_shadow`（与 `check_split_ledger.py` 的 active 口径同源），账台恢复 47/47。

**四、读数与金标**

- 评分不变：holdout n=298／100.0%，tune 61／100.0%；八维逐位不动。
- `golden.py capture`：机械层 `c5368f8a1acfceae` → `6a8d036580f046c9`；
  措辞层 `9db7fbd4bf577c1b` **未变**（只改 conclusion 形状与字段名，叙述未动）。
- `tests/regression_test.py` 三例 conclusion 指纹按实测更新（四柱／pattern／strength／
  useful_gods／dayun 未动）；`check.py --full` 162/162。

**五、余留**

BC006 ③「扶抑是否从 `conclusion.useful_gods` 降格为取运参考」未裁；升三方仲裁未做。
BC001–BC005、BC016 B/C、OC008 主切、B8 隐私授权不在本批。


## 2026-11-20 · 第七百七十九批（BC007 从旺／从强用神对齐：喜印／比劫，忌克泄耗）

承接 620 批登记的层间冲突（从格层判「真从·从旺」、用神层却给克泄）。本批按「顺其势」
落地 BC007，只改 `useful_gods`／`taboo_gods`／`useful_basis`，不改强弱分、不改格局成败、
不改三档固定表。**分数零变更。**

**一、规则**

- 条件：`from_type == "真从"` 且 `from_kind in ("从旺", "从强")`。
- 喜：`["印", "比劫"]`（同气）；忌：`["官杀", "食伤", "财"]`（克泄耗）。
- basis 改为「从旺／从强格顺其势：同气（印/比劫）为喜，克泄耗（官杀/食伤/财）为忌——
  《滴天髓·从象》任注『从其旺神』」。
- 不看 `pattern`：月刃／建禄盘若同时被判真从·从旺，同样顺其势（书证 ZC007「四柱皆刃……可顺而不可逆」）。
- 不覆盖专旺五格（曲直／炎上／稼穑／从革／润下）与假从盘；留作后续另证。

**二、实测翻转六例**

`ZC006`／`ZC007`／`QL004`／`ZE002`／`ZE010`／`SFC137`——六例均从「喜官杀／食伤／财、
忌印／比劫」翻为「喜印／比劫、忌官杀／食伤／财」。评分集八维不带 `useful_gods` 期望，
holdout 仍 n=298／100.0%、tune 61／100.0%；**不得读作能力提升**。

**三、门与登记**

- `useful_gods_test.py` 从「断言冲突仍在」改为「断言已对齐」：两盘喜忌必须为印／比劫，
  basis 必须标「顺其势」；新增第 4 条变异（把喜忌打回旧组）+ 从旺盘换非从盘。
- `yangren_ji_source_test.py`：月刃实证盘同判从旺，620 批登记的「用神仍列官杀」层间冲突
  随本批解除，旧断言撤销；BC001 的缺失型败条件缺口仍保留。
- `bazi_strength_citation_audit.md` 的行锚随 `strength.py` 插入行同步（430→440、432→442、434→444）。

**四、读数与金标**

- `golden.py verify`：40 例机械 `c5368f8a1acfceae`／措辞 `9db7fbd4bf577c1b` **未漂移**——
  六例不在 40 例金标语料内；若将来纳入须重新 capture。
- `check.py --full` 162/162；`useful_gods_test`、`yangren_ji_source_test`、
  `strength_citation_anchor_test` 均绿。

**五、余留**

专旺五格是否也顺其势、假从盘是否另有取用、L1615 两条限缩、中和档存废仍未动；
BC001–BC006、BC016 B/C、OC008 主切、B8 隐私授权不在本批。


## 2026-11-20 · 第七百七十八批（BC012 档位映射规则落地：写案例三级判＋既有门扩权）

承接 763 批「评分二分类（成／败）」裁定。本批只落**写案例的映射规则**与机械门，
不改引擎输出、不回改 758 批登记的旧档、不动任何读数。**数据、引擎、评分、金标零变更。**

**一、规则（`bazi/references/bazi_cheng_bai_mapping.md`）**

- 评分口径不动：`成格`／`救应成格` → 成，`破格` → 败；「救应成格」是成的子类，
  不是独立第三档。
- 写案例按顺序判：书明言破 → `破格`；书有救应语且最终成 → `救应成格`；其余书明言成格
  → `成格`；书未明言成破 → 不写该键，不得由引擎回填（§三.4）。
- 救应语词表：`成中有败`、`败中有成`、`救应`、`佩印`、`印护`、`取清`、
  `合…去`／`合…存`、`去煞存财`。词表是下限；新同义语先补词表与门，再标案例（§四.3）。

**二、旧档例外（grandfather）**

- 成格带救应语 14 例：`ZP003`／`ZP004`／`ZP005`／`ZP006`／`ZP007`／`ZP010`／
  `ZP018`／`ZP024`／`ZP025`／`ZP028`／`ZC020`／`ZC021`／`ZC025`／`ZC027`；
  救应成格无救应语 1 例：`SF005`。
- 763 批已裁定不为统一标签回改旧档，本批据实登记豁免；豁免名单只许缩不许加，
  要加须先在待裁清单立条并补书证。

**三、机械门（既有门扩权，不新增测试文件）**

- `bazi/tests/cheng_bai_basis_label_test.py` 增两条断言：
  ① `成格` 且 `source_quote` 命中救应语、不在豁免名单 → 判红；
  ② `救应成格` 而 `source_quote` 无救应语、不在豁免名单 → 判红。
- `--selftest` 由 4 条负例扩到 5 条（新增「新例成格带救应语」），5/5 判红；
  正例 53 条理由仍全部自报出身、9 条引注逐字命中。
- 现行 53 例标签分布：成格 39／破格 9／救应成格 5。

**四、读数与门**

- 评分集仍 **359 例**；holdout n=298、100.0%，tune 61 100.0%，各维逐位不变；
  金标双指纹 `c5368f8a1acfceae`／`9db7fbd4bf577c1b` 不动属预期。
- `cheng_bai_basis_label_test.py` 正例与 `--selftest` 均绿；`check.py --full`、
  六爻 `check.py`、账台见提交前实跑。本批只改规则文档、登记与测试，无数据写入。

**五、待裁清单余项**

BC001–BC007、BC011（进行中）、BC016 B/C，以及六爻 OC008 主切、B8 隐私授权仍未动；
BC012 的评分口径已结，余留的只是旧档标签（本批登记为不再回改）。


## 2026-11-20 · 第七百七十七批（待裁清单收口：BC009／BC010 归档，BC017 按 A 结案并立 SMT001 禁入门）

承接 776 批 BC008 结案。本批不是改判据，而是按 §六.2「改实现必须回头改登记」清理三条
状态与代码脱节的待裁项；另把 BC017 的裁定落成机器门，防止将来用错误格名假命中。
**数据、引擎、评分、金标均零变更。**

**一、BC009：数据项早已修完（659），状态停在待裁**

- 659 批已修三项：`己丑` 别名「为天将之火」去系词为「天将之火」；`戊子`／`己丑` 两格
  补入同句「又曰神龙之火」；`nayin_alias_policy_test.py` 已逐条守「别名三件套」。
- 本批裁定剩余部分：`别称` **仍不进叙述层**。它只作旁证，进报告会改 276／340 盘文字、
  动措辞指纹；无新证据不为此重开（§六.5）。状态改「已修（659）／已判负（777）」，
  不再计待裁。

**二、BC010：648 批已判负「维持现状」，状态停在待裁**

- 648 批影子对照已证：按书改格名全库要动 10 例**无书证**推断，最保守口径也要动 10 例；
  648 批已写入 `bazi_closed_levers.md`。
- 本批把待裁行同步为「已判负（648／777 归档）」，与负结果台账一致；不再计待裁。

**三、BC017：按推荐 A 结案，只登记不入分**

- SMT001（己丑／戊辰／壬辰／庚子）书判「骑龙走冲，不成格」，是**壬骑龙背特殊格的变体**；
  引擎现判「偏官格·破格」。若只填 `pattern_cheng_bai=破格`，会因错误格名假命中（§三.4）。
- 裁定 A：**不补壬骑龙背格名、不改引擎、不填 expected、不入评分集**；证据保留在
  `bazi_bai_ge_scan.md` §四／§4.5。
- 门 [45]（`dev_tools/check_level_boundary.py`）新增 `SMT001_CHART` 禁入断言：
  该盘一旦以任何案例身份进入评分集，直接判红并点名「壬骑龙背变体、不得以错误格名入分」。
  第 4 条负例（把 SMT001 以「偏官格·破格」塞进评分集）已在 `--selftest` 自证。
- B（先补格名再入册）保留为将来项：须先补新格名与书证规则，再同批撤销禁入断言并重跑两集；
  不得只改 expected。

**四、读数与门**

- 评分集仍 **359 例**；holdout n=298、100.0%，tune 61 100.0%，各维逐位不变；金标双指纹
  `c5368f8a1acfceae`／`9db7fbd4bf577c1b` 不动属预期。
- `check_level_boundary.py --selftest`：4 个负例全部被抓（层次键／神峰盘入册／破格档清空／
  SMT001 入册）。
- `check.py --full` 与六爻 `check.py`、账台见提交前实跑；本批只改门与登记，无数据写入。

**五、待裁清单余项**

BC001–BC007、BC011（进行中）、BC012 余留档位映射、BC016 B/C，以及六爻 WS014／WS022／
WSD027、OC008 去重、B8 隐私授权仍未动；本批不替 owner 裁这些项。

## 2026-11-19 · 第七百七十六批（BC008 方案 A 落地：调候乙类 6 格补入，114→120/120）

承接 773 批乙类影子核算与 775 批换书结案。本批按建议 A 落地乙类 6 格，全部标 `season`；
同时修「十一二月」月词误判与两条季段句式，**不改任何 expected**（§三.4）。

**一、补了哪 6 格**

| 格 | 主／佐 | 书句（wikitext） | 源行 | `via` |
|---|---|---|---|---|
| 巳·己 | 癸／丙 | 「三夏己土……取癸为要，次用丙火」 | L1192 | `取X为要次Y(season)` |
| 午·己 | 癸／丙 | 同上 | L1192 | `取X为要次Y(season)` |
| 未·己 | 癸／丙 | 同上 | L1192 | `取X为要次Y(season)` |
| 子·戊 | 丙／甲 | 「十一二月严寒冰冻，丙火为专，甲木为佐」 | L1105 | `X为专Y为佐(season)` |
| 丑·戊 | 丙／甲 | 同上 | L1105 | `X为专Y为佐(season)` |
| 子·丁 | 庚／甲 | 「三冬丁火微寒，耑用庚甲」 | L836 | `耑用XY(season)` |

- 子丁同段 L867 另有「三冬丁火，甲木为尊，庚金佐之」。本批**不取**甲／庚：10丁／12丁
  两格与评分案例 MT537 的既有期望都是庚／甲；只改子丁会让同季三格自相矛盾，且 MT537
  立刻从 100% 掉到 0。L867 作并存异说登记，不另立主从；若将来要改，须三格＋MT537 同批改。

**二、抽取规则（两条句式＋一处正则修复，均为通用规则，无案例私有分支）**

- 新增 `取X为要，次用Y`：书证 L1192「取癸为要，次用丙火」；原「先取…次…」句式不匹配，
  单干模式只能取到癸、丢掉丙。
- 新增 `X为专，Y为佐`：书证 L1105「丙火为专，甲木为佐」；「为专」不是「为用」或「为尊」。
- 修 `MONTH_TOKEN_RE` 由 `(?<!十)` 为 `(?<![十一])`：原式只挡「十二月」里的「二月」，
  挡不住「十一二月」里的「二月」，导致 L1105 被误判含月词、整句被季段兜底跳过。
- 季段兜底条件由「该格无精确月头」放宽为「该格抽不出主神」：月头正文若是从格特例
  （十一月丁火「弃命从杀」）或解析不出，允许季段总论兜底并强制标 season；月度专属规则
  已解析出主神时绝不被季论覆盖。

**三、读数与影响**

- `data/tiaohou_quotes.json` 与内核 `TIAO_HOU`：**120/120**，季节兜底 **17 格**；
  `tiaohou_gap_test.py` 口径改为 **120 实有／0 空／17 season**，变异测试改「删一格再补回 +1」。
- holdout **n=298、100.0%**，`tiaohou` **51/51**；tune 61 仍 100.0%；pillars 232/232、
  pattern 53/53、cong_ge 19/20 不变。
- 评分集 **7 例**（MP208／MP210／MP212／MP224／MP226／MP228／MP230，均 datetime 起盘）
  落在新补 6 格，`expected.tiaohou` **全为空** ⇒ 该维仍 N/A，未回填分数。773 批说的
  「评分集 0 例」只指四柱字典样本，按 datetime 起盘另有这 7 例，本批按实更正。
- 金标 **2 例**漂移：MP230（巳·己）、MP212（子·戊）由「无明文」变季段总论；已
  `golden.py capture` 并写明归因。机械层 `6524ef20f499531a`→`c5368f8a1acfceae`，
  措辞层 `8ea9e1f74011c87c`→`9db7fbd4bf577c1b`。
- 这是**覆盖扩张**，不是能力提升；114/120 与 120/120 的覆盖水位不可直接比较
  （§四.4／§四.7）。

**四、没做的**

- 未回填任何 `expected.tiaohou`；未改 10丁／12丁／MT537；B 方案「维持 114/120」随 A 落地失效。
- BC017、BC016 B/C、BC001–BC007、BC009、BC010、BC012 档位映射、六爻待裁项均未动。

**五、门与收口**

- `check.py --full` 全绿（162/162）。全测面首跑曾因并发竞态红 `congge_huage_test.py`：
  `check_unused` 用 `rglob` 扫 `scripts/`／`core/` 时撞上别的测试 `unlink` 临时探针
  （`_probe627`／`_probe629`／`_probe630`），`read_text` 抛 `FileNotFoundError`；
  该处已补 `FileNotFoundError` 跳过瞬时文件，`lazy_read_inventory_test` 的对应
  「未兜底裸读」登记随之撤销（否则成幽灵登记）。此后连续复跑全绿。
- 六爻 `check.py` 9/9；账台 `readout_ledger.py` **47/47 全一致**——`bazi.golden`
  期望与 `CAPABILITY.md` T1 声明均已同步到 776 新指纹（旧值只留作历史归因）。
- `kernel/sync_kernel.py --check` 同源；`sync_tiaohou_engine.py --check` 120 格／17 season；
  `build_tiaohou.py --check` 可复现。

## 2026-11-19 · 第七百七十五批（换书找带盘败例：滴天髓 0／三命通会 1；SMT001 只登记）

承接 764 批 `bazi_bai_ge_scan.md` §二.2「要补败格例只能换书」，本批扫《滴天髓阐微》
与《三命通会》，**只登记证据，不改数据、不加案例**。

**一、滴天髓：513 个带盘块，0 个明判破格**

- 按竖排命造块解析（四柱 4 行＋大运 6–8 行＋判语行），带盘块 **513**；
- 判语含 `破格｜不成格｜格破｜败格` 的 **0**；
- 含 `成格｜格成` 的 **12**，其中 **7** 例同时带凶终／败终判语（格成炎上／从革／顺局／假从财）；
- 含负向词的 **313** 条，但多为「先败后发」「单运不利」「晚运凶」，不是 313 个纯败例。

7 例「格成凶终」已列成表（源 L1418／1632／1652／6328／9423／10131／10177），
归 **BC015 边界**：只能作「成格≠命贵」的锚，不能填 `pattern_cheng_bai=破格`。

**二、三命通会：853 处四柱串，1 个带盘「不成格」**

- `破格｜不成格｜格破｜败格` 判语 16 处（10 破格＋6 不成格）；
- 逐条读后，带完整四柱且判败的只有 **1** 例：`SMT001`＝己丑／戊辰／壬辰／庚子，
  源 L1818「此為騎龍走衝不成格也一命己丑戊辰壬辰庚子甲子舉人戊辰年乙卯月死
  正是巳官煞太旺尅壬為㐫」；其余 15 处是规则句／条件句或贵例（L1820 樊继祖尚书、
  L1824 高拱阁老）。
- SMT001 是壬骑龙背变体，不是普通十格。引擎探针现判「偏官格·破格」；若只填
  `pattern_cheng_bai=破格`，会以错误格名假命中。**不入册**，只登记为 BC017 待裁：
  A 只登记不入分（推荐）／B 先补壬骑龙背格识别再入册／C 放弃。

**三、三本书总账**

《子平真诠》0／《滴天髓阐微》0／《三命通会》1（特殊格）——**没有「普通十格＋带盘＋
明判破格」的现成命例**。继续补败格只有两条路：接受「条件句→无法评」，或为特殊格补格名。
本批建议前者＋SMT001 只登记；不为凑一个败例改引擎（§四.3）。

**四、门**

纯文档批：`check.py --full` 全绿（162/162）；六爻 9/9、账台 47/47 未动。

## 2026-11-19 · 第七百七十四批（活文档旧读数收口：entry_docs／kaodian／from_type／BC011）

773 批扫到四处「活文档写着旧分母」，逐条核后只改读数、不改判据：

- `bazi_entry_docs.md`：`BASELINE_N` holdout 279→**298**；`DIM_HITS` 表补 tune `pillars 1`，
  holdout 改为 **232／51／53／19／213／213／5**（772 实值）；shensha 例子 `n/a=274`→**293**（298−5）。
- `bazi_kaodian_impl_map.md`：计分语料 340→**359**（tune 61＋holdout 298）；把逐维对照表明确标为
  「754 批时快照」，现行读数以 `evaluate` 现场打印为准。
- `bazi_from_type_label.md`：652 批的「holdout 279」改写成「652 批时 279，现 298，ZC014 仍是唯一非满分」，
  保留历史语境，不把旧分母当现值。
- `bazi_open_conflicts_for_decision.md` BC011 行：`classical 340` 标为「754 批时」，补「769 后 359」。

本批纯文档：`check.py --full` 全绿（162/162）；六爻 9/9、账台 47/47 未动。

## 2026-11-19 · 第七百七十三批（梳理报告现状读数同步；BC008 乙类 6 格影子核算，只读不改数据）

**一、报告现状同步**

`梳理报告-2026-11-18.md` 的「一句话结论」与 §二 读数表停在 768 批（holdout 293／161 测试），
与 772 批实盘分家。本批只改文档，不动代码：

- holdout **298 100.0%**；pattern **53/53**、pillars **232/232**、tune 61 100.0%；
- 全测面 **162** 个测试；
- 工作区 **1308** ＝ 已跟踪 **894** ＋ 被忽略 **414**，未跟踪 0；
- 「两个读数陷阱」的 holdout 例子改为 298 例（297 满分＋ZC014 98.1%）。

**二、人工清单去重**

`§四附` 原把 **B4（OC005 占坟分轨）** 列为「需逐例读问句」；六爻 `OC005` 已在 815 批
按「两说实例并存」结案（687／714 实测判负），不再需要人工核问句。本批把 B4 标为已结案，
并把 BC008 甲类已补（772）、BC012 已裁（763）、BC016 A 已落地（771）写回清单；
BC011 读数改为 holdout 281→298、769 批 5 例已入册。

**三、BC008 乙类 6 格影子核算（只读）**

`bazi_tiaohou_gaps.md` 增 §八，给出「如果补」的拟主佐／书句／源行／season 标注：

- 巳己／午己／未己 → 癸佐丙（三夏己土，L1192）；
- 子戊／丑戊 → 丙佐甲（十一二月严寒，L1105）；
- 子丁 → 甲佐庚（三冬丁火，L867）。

影子影响：**评分集 0 例**落在乙类 6 格（`tiaohou_gap_test` 的 `empty_hit` 为空，772 锁）；
**金标 2 例**（MP230 巳己／MP212 子戊）会由无明文变季段总论，须 capture 2 条。
即补乙类**不改分数**、只动金标与覆盖水位；建议 A「补并全部标 season」，但需 owner 明确
「按 A 补」后才动数据。**本批未改 data／kernel／core。**

**四、门**

纯文档批：`check.py --full` 全绿（162/162）；六爻 9/9、账台 47/47 未动。

