# 易（Yi）· 四段契约（CONTRACT）

> **本文件是什么**：`chart → analyze → narrate → render` 四段分工与层间调用的**唯一判据**。
> 重建于第三百一十批（2026-10-27）：此前这条判据被 5 个模块的 docstring 引用为
> 「CONTRACT §一」，而文件本身已随仓库扁平化消失，只剩引用没有本体（详见本批 CHANGELOG）。
>
> **三件套分工**：
> - 本文件解释「**为什么**要这样切」；
> - `<科>/data/rules/domain/layer_contract.json` 声明「**是什么**」（机器可读的键白名单与禁边表）；
> - `dev_tools/check_layer_contract.py` 守「**守不守得住**」（实跑 + AST + 负例自证）。
>
> **效力**：与 `AGENTS.md` 冲突时以 `AGENTS.md` 为准（AGENTS.md §二 明文）；与任何单个学科
> 的 `SKILL.md` 冲突时以本文件为准。改本文件必须同批改 JSON 与门，三者不同步即视为缺陷
> （AGENTS.md §六.3）。

---

## §一 四段职责

| 段 | 入口 | 输入 | 输出 | 必须做 | 禁止做 |
|---|---|---|---|---|---|
| **chart** | `scripts/chart.py` | 起卦参数（方式/问题/时刻/种子） | 盘面 JSON | 起卦、装卦、定宫、纳甲、世应、六亲、六神、旬空、月破| 吉凶判语、成句评价、用神选取建议 |
| **analyze** | `scripts/analyze.py` | chart JSON | 结构推演 + 定性结论 JSON | 五步推演、结构标签、分数、判词、结论级短建议 | 成段正文、叙述铺陈、重复叙述层措辞 |
| **narrate** | `scripts/narrate.py` | analyze JSON | 成段正文（唯一出口） | 把已产出的结构事实翻成人话、装配交付对象 | 新增任何象数判断（只能读，不能算） |
| **render** | `scripts/render.py` | analyze JSON | Markdown / 单文件 HTML | 排版、图形（卦盘）、章节编排 | 产新事实、新结论、新措辞来源 |

**四条不许越的界**

1. **chart 不许下判断**。盘面可以带"素材"（卦辞爻辞、八卦类象），但不能带"结论"
   （吉凶、宜忌、成败）。判据不看用词看形状：**成句评价即越界**，哪怕不含「吉/凶」二字。
2. **analyze 不许写文章**。允许定性词（大吉/偏凶）与一句结论级建议，不允许段落铺陈；
   成段文字只有一个出口，就是 narrate。
3. **narrate 不许重算**。正文里的每个象数事实都必须能在 analyze JSON 里指回原键；
   指不回去的即"叙述层自造事实"，按铁律一处理。
4. **render 不许当第二个 narrate**。排版层出现断语字面量，等于绕过外置册直接写文案。

## §二 四段职责的通用边界

四段分工是两科**共同判据**，不因推演链形状不同而改变：chart 只产盘面，analyze 只产
结构标签与定性结论，narrate 是成段正文的唯一出口，render 只排版。某一科把推演实现
拆成几步、模块叫什么名字，都是**段内实现**，不构成第二条交付管道。

共同遵守的边界（机器判据见各科 `layer_contract.json` 的 `edges.forbidden`）：

- `core/**` 不得 import `scripts/**` 与 `engine/**`（AGENTS.md §二 单向依赖）；
- `chart` 不得 import `analyze` / `narrate`（起盘段不依赖推演/正文）；
- `analyze` 不得 import `render`（推演段不依赖呈现段）；
- 叙述层不得 import 推演实现内部模块（要数据请走 analyze JSON）。

### §二-bis 各科剖面

| 科 | analyze 段的内部实现 | 对外键 | 说明 |
|---|---|---|---|
| 六爻 | `liuyao/engine/pipeline/step1.py`–`step5.py` 五步链（现状 → 取用神 → 旺衰 → 动变 → 综合），装配在 `liuyao/scripts/chain_assembly.py` | `thinking_chain` | `pipeline/step*` 可互相 import（现状 `step3 → step2`、`step4 → step2`、`step5 → step3/step4`）；`engine/**` 不得 import 叙述层（`narrate_core` / `narrate` / `advice_framework`）；`chain_verdicts` 是数据装载面（断语表），推演段取断语走它不算越界 |
| 八字 | 单体 `analyze.py`：`bazi_factors.strength_and_pattern` → `dayun_table` / `liunian_table` → `conclusion`（格局判定在 `bazi/scripts/bazi_factors/strength.py`，`scripts/pattern.py` 为薄壳转发，属同一 analyze 段） | `conclusion` 等顶层键（**键数不在此钉快照**，现值以 §四 表与 `bazi/data/rules/layer_contract.json` 为准） | 八字**无** `step1`–`step5` 的对应物；不存在可照搬的推演链，也不为对称而克隆（历史架构记录 §六.3）。**638 批**：本格原把键数**写成了字面快照**，与 §四 表的现值早已不符（同 §六.6「现在时文案不钉会变数」），随本批改层界一并去掉，改指 §四 表与契约 JSON |

## §三 层间调用矩阵

```
core/yishu_core ←（唯一允许方向）— engine/**   推演：_core.py 装卦、pipeline/step1~5、classical/ 古籍增强
                ←（唯一允许方向）— scripts/**  机械：engine_* 排盘、chart；数据：chain_verdicts；叙述：narrate*；呈现：render/visualization
```

> **目录口径（第五百零八批升格后，第五百零九批写入本节）**：六爻推演实现已从
> `scripts/engine/`＋`scripts/classical/` 升到 `<学科根>/engine/`，与 `scripts/` 平级；
> 本表按**目录**记段归属，不再按模块名前缀。模块名与 import 名未变（仍是
> `from engine import …` / `step3` / `classical_enhancements*`），故别名改动为零。
>
> **`engine/**` 各行仅适用六爻**：八字**无 `engine/` 目录**，其 analyze 段实现全部在
> `bazi/scripts/`（见 §二-bis 八字行），不为对称补建引擎目录。

| 允许 | 说明 |
|---|---|
| `scripts/** → core` | AGENTS.md §二 的唯一依赖方向 |
| `engine/** → core` | 同上（推演段读内核表） |
| `engine/** → scripts/**`（扁平模块） | 推演段读机械层（`chart_tables`、`effects`、`timing`、`labels_loader`）与数据装载层 `chain_verdicts` |
| `scripts/** → engine/**` | 交付路径调用推演引擎（`analyze.py`、`thinking_chain.py`、`classical_analysis.py`、`chart.py`） |
| `analyze → engine/pipeline/step* / 规则层` | 推演段内部装配 |
| `analyze → narrate?` **否** | 推演段不得为了取文案去 import 叙述层 |
| `narrate → analyze 输出` | 只能读 JSON，不 import analyze 模块 |
| `render → narrate` | 呈现层可以调用正文生成（现状如此） |
| `narrate → narrative_assembly` | 355 批：叙述重建（`reasoning_chain`/`summary_text`）；只消费 analyze JSON 的 step facts，**不 import analyze.py**；`narrative_assembly` 可复用 `chain_assembly` 的事实装配器 |
| `engine.py → output.py` | CLI 输出装配（349 批）；`output.py` 才触 `render`/`engine_format`，`engine.py` 不再直连呈现层 |

**禁边表**（机器判据见 JSON `edges.forbidden`，只准减不准增）：

| 起点 | 终点 | 现状 | 判定 |
|---|---|---|---|
| `thinking_chain.py` / `engine/pipeline/step1..5` | `narrate_core` | 不存在（312 批已还） | **零容忍**：装配函数已搬回 `chain_assembly`，回潮即红 |
| `core/**` | `scripts/**` | 不存在 | 零容忍，任何新增即红 |
| `chart.py` | `narrate*` / `chain_verdicts` / `advice_framework` | 不存在 | 零容忍（`chain_verdicts` 承接原 `narrative_utils` 的断语面） |

> `edges.forbidden` 的历史欠账已归零，余下全是零容忍条目。

## §四 输出键白名单

真值源是各科 `layer_contract.json`：六爻在 `liuyao/data/rules/domain/`，八字在
`bazi/data/rules/`（**无 `domain/` 子目录**），根目录没有此文件。本表是摘要，
键数由 `check_layer_contract.py` 的文档同步门逐项核对（改 JSON 必须同批改本表，§六.3）：

| 科 | chart 顶层键 | analyze 顶层键 | 嵌套白名单 |
|---|---|---|---|
| 六爻 | 8 | 22 | `trigram_interpretation` 35 键／`conclusion` 12 键／`xiang` 10 键／`thinking_chain` 7 键／`lineage` 3 键／`calendar_policy` 6 键／`divination_time` 8 键 |
| 八字 | 11 | 36 | `conclusion` 29 键／`xiang` 4 键／`lineage` 3 键／`time_input` 6 键（另有 `dayun_cheng_bai` 分列读数层，不计入评判键） |

现值以 `python <科>/dev_tools/check_layer_contract.py` 的实跑输出为准。

### §四-ter `input_status` 归属 chart／analyze 两段（789 批·阶段 B）

`input_status` 是**输入规范化状态**，不是推演结论，也不是叙述文案：

- **chart 段装配**：入参归一成 minute／branch／unknown 三态后，在此产出
  `time_precision`／`hour_branch`／`representative_time`／`birth_date`／
  `requires_confirmation`／`candidates`／`warnings`／`assumptions`／`limits`。
  它描述「盘面是凭什么输入排出来的、哪些内容因此不可用」，随盘面一起落盘，
  故归 chart 段（与 `birth`／`calendar_policy` 同属输入回显类元数据）。
- **analyze 段透传**：原样携带 chart 的 `input_status`，仅追加 `unavailable_outputs`
  （unknown 路径列出被缩限的产物；精确／时辰路径为空表）。analyze 不重判输入质量，
  故不新增 nested 键、不改 required。
- **不归 narrate／render**：两段只读 `limits`／`warnings` 装配缩限段措辞，
  状态本体不进叙述层；警告码与候选时支的真值源在 chart／analyze 的 JSON 内。

### §四-quater `profile` 口径选择面（797 批）

`profile` 是 analyze 段产出的**口径元数据块**，不是推演结论、不是叙述文案：它记录本次推演
选用了注册面（各科 `data/rules/schools.json`）的哪一条流派口径，随 analyze JSON 落盘，
narrate／render 只读、不重算、不据它反推结论。

| 字段 | 取值 | 说明 |
|---|---|---|
| `id` | 注册面 profile id | 选用口径的 canonical id（如 `bazi.profile.engine_default`／`liuyao.profile.zengshan_yelhe`） |
| `source` | **default**／**explicit** | **default**：CLI 未传 `--profile`，取注册面 `default_profile`（唯一且 implemented）；**explicit**：显式 `--profile <id>` 选用 |
| `implemented` | 布尔 | 该口径在注册面的 `status` 是否为 implemented；**explicit** 选用未实现口径一律拒绝（见下） |
| `decisions` | divergence id 列表 | 该 profile 在 `schools.json` 的 `decisions` 字段关联的分歧 id 列表（只登记取向归属，不复制 choice 正文） |

**拒绝语义（rc=2，fail-loud，不回落默认、不混用、不产出 analyze JSON）**：

1. `--profile` 给了**未登记**的 id：注册面查无此 id，报错并列出可选 id；
2. 已登记但 `implemented=false`（`status=registered`）的口径被**显式**选用：提示「该口径尚未实现，
   不能选用」，列出其 registered 状态与书证 ref；不得静默回落默认口径，也不得与默认口径混用；
3. **注册面本身缺失／默认不唯一**（`is_default` 非恰一条）／`default_profile` 字段与
   `is_default` 条目不一致：读到不一致即报错，不挑一条默认继续跑。

`--profile` 由 analyze 解析并选择计算路径。`--compare-profile` 要求另一套可用口径，以同一个 chart 分别分析，第二份判断、差异和限制只进 `profile_comparison`。同口径、未登记或尚未实装的请求应明确拒绝。评测须使用对应口径并隔离缓存。

`rule_trace` 记录当次生效的步骤、条件、规则标识与受限原因。直接依据从本科 `data/rules/reviewed.json` 依规则标识关联。缺件和旧记录按证据不足展示，禁止由类别名补造出处。八字的 `question_calendar` 由 analyze 提供问及的公历月与节日换算，narrate 只读本段结果。render 支持 Markdown 和单文件 HTML，按原记录导出时只读保存的分析。

第八百六十八批起，八字分析段按输入精度判定季内分界，调候步骤用 `lookup` 记录月支、日干、主神与佐神，仅引用四项完全相符的审定卡。纯四柱缺公历锚点时，默认大运保留运序，起止年龄与交运时刻为空，流年为空数组。旧档即使存有占位年龄与年份，报告重放也应按缺公历锚点处理。

第八百六十九批起，《千里命稿》流年按年保存 `stem_branch_relation`、`natal_relations`、`use_element` 和 `use_relations`。缺少同期运仍可列原局克合，缺格局用神时用神字段为空，完整流年依据只在流年、用神及同期运齐备时生效。运段关系用 `scope` 区分原局、运对岁及运对原局克合位置。叙述层按现有字段重放旧档。

第九百九十六批起，六爻默认分析的旺衰步骤用 `moving_births_use` 和 `hidden_births_use` 分别标记可传生的明动和暗动原神。静破候解合用 `waiting_for_source` 标记。察变明细的 `support_bound` 保存限制传生的合支，`generates_use` 记录原神传生资格，动变分另计本位作用并扣除已计入救绝的化扶。综合步骤的 `pattern_flags` 记录实际参与的判断，`timing.bound_source_only` 只在专候冲开时出现。日期投影和报告复用原判及其依据，缺少新字段的历史记录按已存内容显示。

第九百九十七批起，六爻取用的 question_context.collecting 只标追收旧欠。易冒在主财已选且可定位世应时写入 step5_synthesis.collection，保存双方位置、地支和应克世判断，遇克再给 collection_note。察变明细 change_growth 只标本位实际成立的长生或绝。默认察变按需记录 retreat_state，near_supported 表示明确短窗得扶，await_fill 表示本变空破候实，bound_source 表示旺退原神合住。化进空破则记 advance_state 为 await_fill，日月失时无动助的用神化进记 await_strength。合住保留 net_effect 本位净分，current_effect 只计当下作用，综合分、极性和判定表均使用后者。增强摘要、格局、日期与引证沿用该判断。旧记录无此字段时按存档呈现。明确问年或月时，分析段在结论应期窗口写入所问单位和分级候选，每项用 token、rule、period 保存候选支、规则及按起卦地换算的节令范围。日级候选留在分析链内。

第八百七十批起，八字按实际执行轨迹区分从儿顺势取用与普通扶抑。真从儿另核提纲、财与印官，条件不足时喜忌留空，调候比较为空。千里口径的 strength.grade 可取次强、次弱、印重待辨。三干同向与字数界限为项目归纳。仅在命中相应分支时引用 ming.cong_er_use 和 qianli.secondary。旧档按已存取法解释。

第九百九十八批起，六爻的 question_context.payer 标明本人还款，兼容原有款项主题键，取用、主答、建议和同盘对照复用该角色。旧档按已存标志显示，缺失时不追补。用神化进的 advance_support 仅在已辨变支临日或日合时标注后续条件，保留当下判词。易冒的 step4_change_analysis.rescue_dispute 保存 positions、without_relief、with_relief，表示变爻日死绝又得月助时，按两种取法计算所得的不同分档。出现此项时暂停判向及取期。

第八百七十二批起，八字 `question_calendar` 按需附公历 `date`、`time` 和 `segments`。每段按北京时 `[start, stop)` 保存交节名、交运标志、所属立春年、年月干支、相对日主的两项十神、同期运及其范围状态、近似标志。分段只由分析层产生。年度表仍按所指定的年号生成，回答公历时段和比较两套口径时优先读分段。旧档不补算。

第一千批起，六爻 `conclusion.应期窗口` 无法确定期限时按需给 `期限限制`（原词、限制），清空结论日期和月份，不把它当成无期限。明确问日时，窗前可重复的值、冲、合支在窗内再次出现才标 `日支复现`。原始近次日仍保存在推演链。日级答复和有期限的反馈均取窗口候选，不能拿明细中的期外日期补位。

离线与插件入口生成新盘时，若未显式指定 `--profile` 或 `--compare-profile`，则向分析段传递 `--auto-review`。只有本科专题口径可用且出现与原问相关的关键分歧，才输出 `profile_comparison` 并标记 `auto_review: true`。复核使用同一原盘，保留主判断，不重复起卦。主动指定单口径只按该口径分析，显式对照仍走完整对照。

这两批的离线与插件入口在 `--save-run` 时读取同一份分析。只要有同盘对照、八字所问分段或六爻明确窗口（含单位、期限限制与日支复现），就先保存 Markdown 和 HTML，再返回记录编号。两种格式在同一目录一起发布。普通单问沿用按需导出。`--from-run` 优先读取该编号下的成品，旧档缺格式时只按已存分析渲染，不能重排或补算缺失字段。

### §四-quinqu `warnings`／`rule_set_version`／`lineage` 元数据面（808 批）

这三键是 analyze 段产出的**工程元数据**，不是推演结论、不是叙述文案，也不进评分面；
`chart` 段**不加**这三键：版本血缘只标识 analyze 所消费的规则集与引擎修订，盘面段不挂规则
版本，避免 chart 面无谓扩张。

- **`warnings`**：结构化告警**数组**；无告警给 `[]`（不用 `null` 冒充"无"）。每元素
  `{code, severity, message, evidence}`：
  - `code`：稳定码，取本科 `data/rules/warnings.json` 注册表条目；**未登记的码不得出现**；
  - `severity`：`info`／`notice`／`caution` 三档，是**表述强度**，不是吉凶断语——条目含义
    与 message 禁出「吉／凶／必／定」一类判词；
  - `message`：一句话人类可读说明（缺省取注册表 `meaning`）；`evidence`：指向受影响的
    块／键（如 `xiang`、`conclusion.judgment`），无定位依据时给 `null`。
- **`rule_set_version`**：字符串 `<科>.rules@<hash12>`；hash 为**引擎实际消费的规则面**
  逐文件 sha256、再对逐行清单哈希取前 12 位；规则面清单的真值源是各科 `scripts/lineage.py`
  的 `RULE_GLOBS`（八字＝`data/rules/**/*.json` ＋ `data/*.json` 顶层判词／模板／取象表；
  六爻＝`data/rules/**/*.json` ＋ `rules/registry.json` 规则仲裁册），可复现——同一输入
  两次运行该值逐字节相同。**口径变更（全局审计批次）**：此前只哈希 `data/rules/`，
  改判词表或规则仲裁册不动版本号，属血缘盲区；扩面后**新旧值不可比**。
- **`lineage`**：三键块，键面固定：
  - `engine_revision` 在技能、离线包和插件中取随包元数据的构建提交前七位。元数据须匹配本科、版本格式与构建时脏净状态，工作树构建带 `-dirty`，缺项发版本未知告警。科名固定，解压目录可改名。源码运行取 git HEAD 短哈希，**引擎源码面有未提交改动时加 `-dirty` 后缀**
    （源码面清单＝`lineage.ENGINE_PATHS`，只含该科 scripts/engine/rules/core 与 `kernel/`，
    文档改动不触发）；取不到、或脏净判不了时记 `unknown:<原因>`，并同步发
    `ENGINE_REVISION_UNKNOWN` 告警——不谎称干净；
  - `rule_set_version` 与顶层同值。规则哈希与技能包同步排除两科 expected 前缀的评测门槛、八字格名见证及案例豁免、六爻封卷登记。与包含这些文件的旧哈希不可比。
  - `sources_revision`：`data/sources` 清单逐文件哈希，格式 `<科>.sources@<hash12>`；
    底本目录未随包分发时标注 `<科>.sources@not-shipped`。目录存在但读取失败时记 `unknown:<原因>`，并同步发 `SOURCES_REVISION_UNKNOWN` 告警。

**只增不改约束**：本批只新增这三键与告警条目，既有键名／类型／语义不动；空值给空数组／空串，
不用 `null` 冒充"无"；新增告警码必须先登记本科注册表（两科各一份，禁跨科共用单表）。
**降级分流**：原本"静默降级"的装配分支改为同时发一条对应告警；原本"直接拒绝 rc=2"的路径
（显式选 registered 口径等）保持拒绝不动，不进 `warnings` 面。

### §四-sexies `time_input` 历法与时间基准面（816 批）

`time_input` 是 **chart 段装配、analyze 段原样透传**的输入回显元数据块，不是推演结论、
不是叙述文案；默认公历、未开校正的盘面**整块不出现**（既有 golden 产物零漂移），仅在
农历输入、显式真太阳时校正或 `--tz` 时区归一产出。键面固定 6 键：

| 键 | 取值 | 说明 |
|---|---|---|
| `basis` | `civil`／`apparent_solar` | 定干支所用时间基准；默认 `civil`，仅 `--true-sun` 显式启用后才 `apparent_solar`，不得静默切换 |
| `calendar` | `solar`／`lunar` | 输入历法；农历先换算成民用公历日期，再做时区／经度修正 |
| `lunar` | `null` 或块 | 原始农历日期、闰月标志、转换后公历、表版本、支持范围、警告；未知时辰不因农历转换伪造时柱 |
| `true_sun` | `null` 或块 | 标准经线／经度差分钟／均时差／地方平时／真太阳时／是否跨日／算法版本与来源；缺经度或缺偏移一律 rc=2 |
| `time_base` | `null` 或块 | IANA 时区归一记录：`tz`／`utcoffset_min`／`dst_min`／`standard_offset_min`／`instant_utc`／`local_standard_datetime`／`instant_beijing_datetime`；DST 已回拨为标准时，柱位按标准时定。**钟面落在 DST 切换处时另挂 `dst_fold`**（见下） |
| `warnings` | 数组 | 时间口径警告（跨民用日、未知时辰无可校正时刻、DST 回拨、DST 切换处钟面歧义、中国 1986–1991 夏令时待复核、农历日与出生地本地日跨日等），只登记不翻盘面 |

**DST 切换处的钟面歧义（全局审计批次）**：同一本地民用钟面按 PEP 495 的 `fold=0/1`
折出的物理瞬间不同时，该钟面有歧义——回拨时**重复出现两次**（`kind="repeated"`），
拨快时**在当地不存在**（`kind="nonexistent"`）。两科 `scripts/time_tz.py` 的
`wall_fold_state()` 判定，`resolve_wall_pair()` 随结果带出 `fold_state`；chart 段
把它写进 `time_base.dst_fold`（`kind`／`chosen_fold`／`candidates` 两候选，每候选给
`utcoffset_min`／`dst_min`／`local_standard_datetime`／`instant_utc`），并发
`dst_wall_ambiguous` 告警。**柱位口径不变**：仍取 `fold=0`（第一次出现），只是不再
静默取一边。无歧义时不产 `dst_fold` 块（默认路径零漂移）。六爻同口径：chart 段记
`divination_time.notice`，analyze 段提升为顶层 `warnings`。

**双时间轴（2026-11-25 批冻结口径）**：同一出生时刻拆两条物理时间轴，不得把「北京
时间节气表」直接与海外本地民用钟面比较——

- **instant 轴**（UTC 物理瞬间；`instant_utc`，折回北京墙钟为 `instant_beijing_datetime`）：
  年柱／月柱／交节判定／大运起运岁／流年窗锚；节气表恒为北京 naive，比较前必须先把
  出生瞬间折到同一物理时间轴。
- **local 轴**（出生地当地标准时＝民用钟面扣 DST；`local_standard_datetime`）：日柱／
  时柱；真太阳时只在 local 轴上校正（标准经线＝标准偏移×15°，EoT 不变），真太阳时跨日
  才影响日柱，沿用既有 `day_crossed` 语义。

`birth.datetime` 回显用户输入钟面＋tz，不得回显被折算后的北京时间；大运／流年读
`time_base.instant_beijing_datetime`（instant 轴），缺省路径回落 `birth.datetime` 保持
旧读数零漂移。农历日期按**中国民用日（北京日历）**解释；折算瞬间后若出生地本地日与中国
民用日跨日，发 `lunar_date_base_mismatch` 警告并同时给出两日，日／时柱按本地日、年／
月柱按物理瞬间，不得静默套用。

管线顺序：农历→民用公历日期 → 民用时刻归一（四态）→（`--tz` 时拆 instant／local 双轴、
先回拨历史 DST 到标准时）→ （仅显式开关）真太阳时校正（仅 local 轴）→ 内核排盘。
日界（夜子时 same-day）与节气边界规则保持原口径；真太阳时跨日只给警告，不擅自改流派。
render 的 `time` 视图只读本块，不二次计算。

### §四-ter 时间边界与不确定度（时间边界正确性批）

**交节分柱口径**：年柱边界＝立春交节瞬间，月柱边界＝十二月「节」交节瞬间；默认
`boundary="instant"`，`t < instant` 取前一年／月。`--boundary day`（交节日整日切换）
**无古籍明文**，属排盘软件惯例；显式选用时必须发 `boundary_day_no_source` 警告，
`calendar_policy.instant_caliber` 记 `day`，不得冒充天文精确口径。

**节气时刻来源**：表内（1900–2100，北京时间整秒，主源 sxtwl）标 `precision="table"`；
表外年份回退 Meeus 截断式，标 `precision="approx_meeus"` 并发
`solar_term_precision_approx`（误差上界 ±15 分钟），该边界归属按不确定处理。

**四态歧义（规格 §C）**：输入精度分 `minute`／`branch`／`period`／`unknown`。
当交节瞬间落在出生时刻的不确定窗口内（minute ±1 分钟；branch 时辰两小时窗；
unknown 当日全天；approx 口径 ±15 分钟），`calendar_policy.boundary_certainty` 置
`ambiguous`，`boundary_ambiguities` 逐条给出 `kind`／`fields`／`term`／`instant`／
`precision`／`window`／`reason`／`candidates`（before／after 两候选干支）。
**已确定的柱不得置空**；analyze 层对依赖年／月柱的派生字段（强弱、格局、喜用、忌神、
大运、流年、胎元、调候）置不可用，写 `conclusion.undetermined_reason`，并在
`conclusion.candidates` 透传每边界两候选；禁止在两候选间静默取一边。

**时区与真太阳时**：`--tz <IANA>` 经 zoneinfo 求历史 utcoffset／dst，拆 instant／local
双轴（见 §四-sexies）：年／月柱与交节判定走 instant 轴，日／时柱走 local 标准时轴（DST
先回拨）；`time_base` 记录 `utcoffset_min`／`dst_min`／`standard_offset_min`／
`instant_utc`／`local_standard_datetime`／`instant_beijing_datetime`，DST 生效发
`dst_normalized`。`--utc-offset` 语义为**标准时偏移（不含 DST）**；中国
1986-05-04…1991-09-15 夏令时窗口内仍给偏移 8 只发 `dst_review_cn`，不改柱。
真太阳时只在 local 轴校正，标准经线＝标准偏移×15°，**不得用夏令时偏移**。

**科间口径差异**：上条「依赖年／月柱的派生字段置不可用、写 `undetermined_reason`」是
八字 analyze 段语义；六爻同口径下 chart 段在 `calendar_policy.boundary_ambiguities`
给两候选并挂 `JIEQI_MONTH_AMBIGUOUS` 告警，**不跑全套候选盘派生**（与八字本批同口径：
候选只到年／月建干支对，不按候选各推完整盘）。六爻不做农历换算与真太阳时校正。

**时区条款适用于两科（全局审计批次更正）**：六爻 `scripts/chart.py` 自 2026-11-25 C1 批
起已支持 `--tz <IANA>` 与 `--utc-offset <分钟>` 的双轴归一（`divination_time.time_basis`
／`time_base`／`notice`），DST 回拨发 `dst_normalized`、钟面歧义发 `dst_wall_ambiguous`，
两者由 analyze 段提升到顶层 `warnings`。此前本行写「时区／DST／真太阳时条款仅约束八字科」
与代码不符（AGENTS.md §六.3），现按实测更正：**时区与 DST 条款两科通用；农历换算与
真太阳时校正仍只有八字**。单位差异：八字 `--utc-offset` 为小时，六爻为分钟。

### §四-bis 摘要键只许投影，不许二次计算（639 批）

`analyze` 的 `chart_summary`（九子项：四柱／日主／命宫／身宫／强弱／格局／喜用／空亡／胎元）
**没有一个是独立事实**：每项要么是另一个键的**副本**（同形同值），要么是它的**投影**
（异形同源，须经映射；其中「喜用」list→顿号串、「胎元」结构体→干支串两处**有损不可逆**）。

真值源是八字科的 `data/rules/summary_projections.json`（逐项声明 `summary` → `source` + `kind`，
并有 `readonly` 段声明 `conclusion.pattern` 是 `strength.pattern` 的只读投影）；
机器判据是该科 `tests/summary_projection_test.py`。**改任一副本或投影，必须同批改该表**。

两条不许越的界：
1. 摘要里的键**不得由引擎二次计算**——只能是取数或格式转换。今天「强弱」「格局」「空亡」与顶层
   恰好同值，是投影的结果，不是两条独立路径碰巧一致；
2. 报告层（`narrate`／`render`）**只读**摘要，不得回写、不得据摘要反推顶层。


**信封 schema（353 批）**：跨科共用的顶级结构由 `devkit/layer_contract.schema.json`
（JSON Schema 2020-12）约束；`check_layer_contract.py` 的
`validate_contract_envelope()` 零依赖校验 required/type/fixtures/stages/edges/
forbidden 条目字段。**各科 stage 键名仍以各自 JSON 的 `allowed`/`required` 为准**，
信封 schema 只管“契约文件本身是不是一份契约”。

**`conclusion.judgment`（第三百二十批新增，optional）**：九格判定的结构化产出
（`direction` 成/滞/不成 × `confidence` 高/中/低，附 `why`／`cites`／`support`／`dissent`／`base_cell`／`overlay`）。
**为什么属于这一段**：它由推演事实（用神旺衰、动变净效、空破、原神忌神、题类）判定，不是文案；
`verdict` 仍是现行引擎的档位，**两者并列对照**——接线期判定器尚未取代判词
（`liuyao/data/rules/domain/judgment_table.json` 的 `implementation.verdict` 在册；八字侧无判定表）。
`judgment_enabled=False`（CLI `--no-judgment`）时**该键整个不出现**，故它不在 `required` 里。

**新增一个键 = 改契约**。同批必须做三件事：改 JSON、改本表、在 `<科>/docs/CHANGELOG.md` 写一句
"为什么这个键属于这一段"。只改代码不改契约，新键会在下一轮被门拦下——这是刻意的：
过去 `analysis_hints` 与 `trigram_interpretation` 就是这样凭空长在 chart 段里的。

## §五 结构层与断语的分界

沿用 AGENTS.md §一.1：结构层只出**标签与数值**；判语字面量进 `<科>/data/rules/domain/*.json`
（现状：`verdict_texts.json` 92K、`scripts_labels.json`）。机械门 `[30]`
（`check_verdict_external.py`），LOCK=0。

本契约不重述该条，只补充一条**归属规则**：一段文字若同时含"事实"与"评价"，
事实归 analyze，评价归 narrate；不要在两段各写半句。

## §五-bis 象层：象与断的分界（第三百六十二批）

**背景**：六爻与八字两科的「象分析」（类象／宫位／六亲／卦爻辞／互体／六神象义／
方位／脏腑）此前**素材在、能力不在**——八卦类象表、卦辞爻辞、六神属性、四柱十神
都在盘面里，正文实测命中数为 0（六爻 1087 字正文里 类象/方位/爻辞/互/六亲 全为 0；
八字 4303 字正文里 宫位/六亲/身体 全为 0）。原因不是缺素材，是缺**装配与出口**：
`analyze.py` 里一行 `category="general"` 让类象永远只出通用档，且象从不进交付面。

四条规定：

1. **象层位置**：象在 analyze 段产出（`xiang` 键，optional——素材不齐或装配失败时
   整块不产，不塞空壳），经 narrate/呈现层进正文与插件结构化输出。
2. **象不进断**：`xiang` 不进 `WEIGHTS`、不进 `verdict`、不改 `conclusion`。
   评分侧模块（六爻 step1–5／timing／judge／classical_*，八字 pattern.py／
   bazi_factors/*）**不得读** `xiang`——象可以进眼睛，不可以进分数。
   两科 `[39] 象层门` 守这一条，负例自证：评分侧偷读即红。
3. **象目带出处**：每个象目必须带非空 `basis`（数据文件名／内核表／算法说明）。
   无出处的象目不得产出。文案进 `data/*.json`（AGENTS §三），代码只留算法。
4. **象不冒充成绩**：象的覆盖度由 `dev_tools/xiang_coverage.py` 读数
   （字段非空率、题类分布），**只报「有没有出」，不报「准不准」**；
   象不进评测维度，因此在八字侧 `check_dim_surface.NON_SCORED_SECTIONS`
   登记「象上看」小节的不评分理由（§六 要求「看到的没在评」必须说明）。

两科象层的范围（逐科登记，不互相套用）：
- 六爻：`category`（题类→象类别，映射表 `data/rules/domain/xiang_layer.json`）／
  `trigram`／`ti_yong`（体用）／`guaci`（卦辞）／`yaoci`（爻辞）／`hu_gua`（互体，
  京房二三四为下互、三四五为上互）／`spirit`（六神象义）／`fangwei`（方位）／`class_image`。
- 八字：`gongwei`（宫位，年为根／月为苗／日为花／时为果）／`liugin`（六亲，
  五类反查内核 `LIUQIN_TO_SHISHEN`，子平分野按性别：男命正财为妻、女命正官为夫）／
  `zangfu`（五行脏腑，**象意提示，非医学诊断**）。

- 八字另设 `dayun_cheng_bai`（**行运成格变格裁决层**，363 批；关闭第九十三批起登记的
  「行运成格变格」欠账）。它把 `dayun_ming_yindong` 已逐字回验的结构引动标签命名为
  `成格引动`／`变格引动`／`填实引动`／`守局` 四类，**纯分列读数**：不赋吉凶分、不覆写
  本命格局成败结论、不进 `WEIGHTS`／`verdict`／`conclusion`。书《子平真诠评注》源L325
  「配之以运，亦有成格变格之要权」只给方向不给量级与优先序，故本层只做结构命名，
  不强行压成单一胜者（多机制可并存多类别）。`check_dim_surface.NON_SCORED_SECTIONS`
  已登记「行运成格变格」小节的不评分理由（§六）。

## §六 已知欠账（本契约尚未满足的条款）

> 355 批起本表为空（0 条）。原 7（`analyze` 吐 `reasoning_chain` 9 条＋`summary_text`
> 354 字）于 355 批关闭：叙述改由 `narrative_assembly` 在 narrate/呈现层从 step facts
> 重建；analyze 只留 `pattern_tags`/`pattern_lines` 与 step1–5 的一句事实摘要。
> `[32]` 的 `thinking_chain` 嵌套白名单同步为 7 键（step1–5／pattern_tags／pattern_lines）。
> 原 1/2/3/4/5/6 关闭记录见下方已关闭项注记。

> **已关闭项**：原 1（chart 段卜象解读迁 analyze）于 350 批关闭——`trigram_interpretation`
> 由 analyze 段产出、CLI 输出层补键，golden 6f70/405b 零漂移；原 2（`analyze` docstring）
> 于 310/346 关闭；原 3（禁边表）于 349/350 关闭——`known` 欠账归零，只剩零容忍条目；
> 原 4＝八字侧键白名单（310 批建成）、原 5＝render 不当第二个 narrate（311 批裁定维持）、
> 原 6＝`narrative_utils` 混装（312 批拆模块）。本表只列**尚未满足**的条款；
> 编号保留原号，避免外部引用失指。

**八字侧契约欠账审计（第三百三十六批 A2-B，逐条问过）**

结论：**八字侧新增欠账 0 条**——这不是"八字干净"的奖状，而是已按同一套判据问过的读数。
336 批时开放项 1／2／3／7 在八字侧实测均 0 条；其中 1／2／3 已于 346/349/350 关闭，
**7 于 355 关闭**；无对应物的 1（`trigram_interpretation`）与 7（`reasoning_chain`）
在八字侧如实标 N/A，不冒充"通过"；已关闭的原 4/5/6 不再重列。
逐条实测与三件套登记见 336 批 `liuyao/docs/CHANGELOG.md` 与 `bazi/docs/CHANGELOG.md`。

**行运成格变格裁决层（第三百六十三批关闭，原第九十三批登记为「可验收欠账」）**：
`evaluate.py` 与 `EVAL-PLAN.md` 长期登记的「运层成格变格裁决层缺失」欠账，于 363 批以
`dayun_cheng_bai` 分列读数层关闭——把 `dayun_ming_yindong` 已回验结构标签命名为
`成格引动`／`变格引动`／`填实引动`／`守局`。
性质：书《子平真诠评注》源L325「配之以运，亦有成格变格之要权」只给方向不给量级与优先序，
故本层**只做结构命名、不赋吉凶分、不覆写本命格局成败结论、不进评分**；主评分语料
`expected` 仍带行运字段 0 例，裁决层不参与对齐分（与 `bazi_dayun_cases.json` 同型，仅作见证与回验）。
门禁：既有的 `[18]` 行运见证集回验器已扩展，新增「引擎 judge_dayun_cheng_bai 裁决类别 == 见证集登记类别」校验，
负例自证（塞一条不符期望必被抓）。不另立 [40]，避免与 [18] 重复守同一批见证集。

**行运键回填（第三百六十五批结项：判定「不可回填」，不是「尚未做」）**：
363 批遗留的尾巴——「运层进评分的前置是回填主评分语料行运键（0/338）」——365 批结项为不可行。
三条证据由 `[18]`⑥ `corpus_gap_check` 现场重跑：① 决定性语汇（顺逆/起运/「N 岁…行运」）
扫 338 例全文 **0 命中** ⇒ 书文侧无书证（广义「运」字仅 9 例，均无干支无岁数）；
② 纯四柱没有公历时间锚点，`start_age` 应为空，起运岁数对这类输入不可评；
③ 顺逆是定义式，回填即自证——实测填 52 例后该维 51/51（100%）而均分 99.5／100.0 一位未动。
⇒ `dayun` 的 N/A 是**真实读数**，不进加权分；运层机械验证由 `[18]` 本体承担（12/12 排运逐字一致）。
`[18]`⑥ 兼作前瞻边界：新收案例若书文真写顺逆/起运，当场判红并要求按书证回填。
证据细节与量级见 `bazi/docs/EVAL-PLAN.md` §五 末注（本文件不重复读数）。

## §七 变更规程

1. 改段界 / 改键面 → 同一批改 **JSON + 本文件 + CHANGELOG**，跑
   `python dev_tools/check_layer_contract.py --selftest`；若动**顶级信封结构**
   （`schema`/`contract`/`batch`/`fixtures`/`stages`/`edges`），同批改
   `devkit/layer_contract.schema.json`，并跑 `devkit/sync_devkit.py --check`；
2. 禁边表条目只准减不准增；新增一条须在本文件 §三 写明"为什么暂时必须"；
3. 欠账条目只准减不准增；新增欠账须写明"哪一批还"；
4. 本文件不写读数、不写分数、不写"准确率"——口径见 AGENTS.md §一.3。
