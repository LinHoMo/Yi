## 2027-01-01 第一千零三十三批（CI 快档依赖与插件自检路径规范化）

- GitHub `checks` 快档作业补装 `pytest`：两科 `--fast` 仍跑全测面，`*/tests/` 已有 20 个 pytest 原生用例，只装 `zhconv` 时这些用例在 fresh checkout 下全红（`ModuleNotFoundError: No module named 'pytest'`），是 2026-12-12 起每批失败的直接原因之一。
- DSH 与 Codex 插件自检改用规范化临时根（`realpathSync.native(tmpdir())`），消除 Windows 8.3 短名与引擎侧 `Path.resolve()` 长名的逐字比对误红；本地用短名 `TEMP` 复现后修复。
- 六爻推演、案例真值、评分与读数与本批无涉；两科仍未证实超过同题背景基线。

## 2027-01-01 第一千零三十二批（根文档链接深度解析与逃仓判据）

- 共享的根文档活引用门改 markdown 链接解析：按文档自身目录解析，并要求结果仍在仓库内。旧实现 `lstrip("./")` 会剥掉任意层 `../`，使 `docs/` 里的 `../../devkit/x.py` 被重写成仓根路径而误判可达（实踩：上一批 `docs/INTERDISCIPLINARY.md` 逃仓死链全绿通过）。
- 磁盘负例自证已跑：临时探针分别判红「链接逃出仓库」与「链接指向不存在的文件」，还原后复绿；根文档 99 条相对链接重解析后 depth-broken 为 0，不改文档内容。六爻推演、案例真值、评分与本批无涉。

## 2027-01-01 第一千零三十一批（全背景对照与两科研究登记）

- 新增 `devkit/research/strong_background.py`：四臂比较计划背景与全部登记背景，分别报 `plan_gain`、`full_gain` 与背景遗漏。六爻只在 `reply_7d_learned` 上运行，结构列固定为单列 `liuyao_proxy`；直接七日判向与原始出生信息对照不接入。
- 合成反例每科 192 条历史与 192 条预测：代理世界计划臂 24→0、全背景臂 0→0，正对照世界计划臂 18→0、全背景臂 6→0。计划选齐全部字段时两腿必须重合。`research_status.py` 与全量 CI 已登记该模块，两科 `EVENT-PILOT.md`、预测协议、采样操作单与跨学科说明同步。
- 六爻推演、案例、评分与读数在本批无变更；两科仍未证实超过同题背景基线。

## 2027-01-01 第一千零三十批（暗动规则证据绑定回挂）

- `liuyao/dev_tools/rule_evidence.json` 的 `liuyao.andong` 绑定值随执行依赖回挂：第一千零二十三、二十四批改了 `engine/pipeline/step2.py`（关系不明题面停判），该文件是暗动规则登记的执行依赖之一，当批未重算 `binding_sha256`，`check_rule_evidence.py` 因而判红「取证或执行绑定漂移」，全量 CI 的 `ly_rule_evidence` 两步随之为 rc=1。
- 责任方判定：把 `step2.py` 第 1019 批（`a170b27c`）与第 1029 批逐行对拍，唯一差异在 `_unclear_person`（题面关系未明停判）；暗动的实际执行函数 `_use_god_priority`／`compute_an_dong`／`analyze_hidden_movement` 与其余 9 个执行依赖文件逐字节未变，5 处书证与 `scope`／`limit`／`flip`／`assumption`／`execution` 均不改，只把绑定重算到当前实现，属登记回挂而非改口径。
- 门禁：`check_rule_evidence.py` 与 `--selftest` 恢复 rc=0（12 条规则、37 处书证；行号／同义改字／真引文错配／摘除执行依赖／错绑目标／缺行六类负例仍逐个拒绝）。未改推演、案例真值、古籍评分或现实结论。

## 2027-01-01 第一千零二十九批（原始出生信息对照的共享协议登记）

- 共享研究协议、采样操作单与跨学科说明登记八字原始出生信息对照的提取、合成代理反例与另行预注册的边界；`research_status.py` 的八字下一步与研究状态重放纳入该模块，全量 CI 增一自检步骤。六爻推演、案例、评分与读数在本批无变更；两科仍未证实超过同题背景基线。

## 2027-01-01 第一千零二十八批（运行日志单位收据与 subject/event 去重审计）

- `liuyao/scripts/event_logger.py` 增加可选的 `person_key`、`subject_key`、`event_key`、`role`、`source` 登记字段，并以这五项和 `result_hash` 的规范 JSON 计算 `receipt`。重复收据在写入时返回既有事件号，避免同一 subject/event 因重试重复追加；旧日志缺列仍可读取，未提供完整身份字段时不猜收据，缺 `event_key` 时保留空值、不以 `event_id` 代填也不写收据。
- `devkit/research/yi_event_log_audit.py` 复算并披露 `receipt_rows`、漏收据、伪造/格式错误收据、重复收据和重复 `subject_key/event_key` 行。审计只报告结构异常，不自动合并、删除或把重复行当独立现实样本。
- 自检新增完整收据、漏收据、伪造收据和 subject/event 重复负例。未改两科引擎、案例真值、古籍评分或现实结论。

## 2027-01-01 第一千零二十七批（事件日志结局状态与核验时间口径）

- 日志审计的结局口径改为与协议五态同源（`occurred`／`not_occurred`／`lost`／`unverifiable`／`pending`，与 `forecast_audit.py` 的 `STATES` 一致）。只有前两态折算 0／1 并计入 `rows_ready_for_reality_audit`；`lost`、`unverifiable`、`pending` 单列为 `rows_complete_but_unresolved`，不再当作已核结局。整数 0／1 与字符串 `"0"`／`"1"` 为简写，布尔值与表外标签进 `rows_complete_unrecognized_outcome` 并回显原值。
- 核验时间改为随状态判定：`occurred` 须落在 `(sealed_at, window_end]`，`not_occurred`／`lost`／`unverifiable` 记窗末或之后，`pending` 不得携带核验时间。旧 `verified_after_window_rows` 不分状态，会把合规的未发生记录报为异常，本批撤去，改列 `occurred_resolved_outside_window_rows`、`resolved_before_window_end_rows`、`pending_with_verified_on_rows` 与 `rows_resolved_but_time_invalid`；**该键已删除，新旧读数不可比**。
- 新增 `window_derivable_rows`：本地 63 条日志全部有 `yingqi_window_days` 而缺 `sealed_at`／`window_end`，说明窗口可按逐题期限推算，但逐题期限不等于预注册窗口，审计不自动补 `window_end`。可核仍为 0 条，未改推演、案例真值、古籍评分或现实结论。

## 2027-01-01 第一千零二十六批（事件日志字段形状与时间关系审计）

- 日志审计把空白字符串按缺失处理，披露字段形状、`outcome` 类型和值集合、核验时间先后和窗口关系。时间倒序区分相邻有效时间与跨过无效时间后的倒序，异常 JSON 键不会令审计崩溃。
- 现实验证协议明确当前 `event_pilot` 与 `confirmation` 只支持等同于 `unit_kind=person` 的独立匿名单位首件。所问对象或具体事件单位尚未实现，不得改名伪装成人级单位。未改现实结论、案例库或古籍评分。

## 2027-01-01 第一千零二十五批（回退净差占比诊断）

- 确认统计同时披露共同作答净差与回退净差。新增只读 `fallback_net_share`、整数分子／分母和 `fallback_dominates`，明确这是有符号来源诊断，不把它自动当作新的判定门。
- 合成 200 个单位的诊断为共同作答净差 20、回退净差 30、全员净差 50、回退占比 0.6。预注册可事前规定回退占比过高时的复核或停报，结果揭晓后不得临时加门。未改现实结论、案例库或古籍评分。

## 2027-01-01 第一千零二十四批（关系不明题面边界与滑窗登记）

- 补齐消息与归期题的“何时回／何时返回”歧义负例，并把六爻变更日志滑窗和历史索引恢复为连续 15 批。代码只扩大关系不明停判，清晰回复题仍保留原路径。

## 2027-01-01 第一千零二十三批（关系不明题面跨层停判对抗集）

- 将消息回复和归期题的关系不明判别收口到六爻 `step2` 的通用题面规则。代问方、消息对象或代录人混在同一句且未明确唯一所问对象时，统一标记 `relationship_unclear`，判定层输出 `不适用·取用未定`，brief、Markdown、HTML 均停在补充信息，不再泄出方向或候选日期。
- 明确写出“我的消息／我发的消息”等发送者绑定语句仍走原有沟通题路径。新增 7 条歧义负例和 1 条清晰正例，覆盖“何时回／何时返回”等变体的跨层交付。未改案例、expected、评分口径和古籍规则。
- 六爻全量门复核通过，tune 对齐分 98.1%（n=20），主应期命中 70.6%，holdout 仍过门。该批解决的是交付安全边界，不构成现实预测效果证据。

## 2027-01-01 第一千零二十二批（独立单位协议与事件日志审计）

- 收口跨学科现实验证协议的独立单位口径。每人首件仅作资料结构审计的暂行保护规则，最终单位仍须预注册冻结。
- 新增重复观测与 Yi 事件日志审计，明确 63 条本地运行记录目前缺少 outcome、verified_on 和身份／事件字段，不能作为现实确认样本。未改两科引擎、案例真值或评分口径。

## 2027-01-01 第一千零二十一批（预压缩历史分支合并登记）

- 登记预压缩历史分支的主线合并。采用 ours 合并保留当前主线文件，保留历史提交关系，不复活旧分支文件。六爻推演、案例和评分口径未改。

## 2027-01-01 第一千零二十批（历史分支合并登记）

- 登记历史分支与当前主线的合并。采用 ours 合并保留当前主线文件，保留历史提交关系，不复活旧分支文件。六爻推演、案例和评分口径未改。

## 2027-01-01 第一千零一十九批（分清代录、代占和所问人）

- 依据《卜筮正宗》殆知阁本第 1095、1123、2888 行辨名分、所问亲属和交疏之人。对整句主宾明确的两代问病复用关系表，识别问、占、卜。行人括注不再盖过交疏，自己出行仍先按自身。婚姻按《增删卜易》男家占女的关系表，区分婚配女方与女儿。
- 纯代录附注是现代输入约定。原文保留供回显与研究题面核对。明确的独立代录语从推演题意中分离，回指录入人的句子保留关系线索。归期、回信的部分未明称谓与多人歧义沿用内部兜底并要求澄清。未定时规则附录不再先报确定取用。原始五步仍保留内部试算，不能当作对具体人的结论。开放式转述和无标点连写不能保证识别。
- 合成检验覆盖同一问方与同一人只换代录者、真正换对象、亲属问病、婚恋与归期的限制。书证执行绑定按实际文件重验，原引文与审定状态不变。未改案例、期望或评分规则。

## 2026-11-25 · 共享账台登记回挂（八字金标指纹＋api 键面；非六爻行为变更）

- **账台**：`readout_ledger.py` 三项期望值随八字规则链修复批重捕结果回挂——八字金标
  `9527ee48d6581176`／`814390d12a70534c` → `7f00f74111c91424`／`36c6207f753d6128`；
  `CAPABILITY.md` 八字指纹文本回流；八字 api 合同键探针面 49/49 → 64/57（B3 dayun 四键
  入扫描面；7 条 miss 为条件可见的 `time_base` 内层键与 **lunar_date_base_mismatch** 告警码，
  非代码缺键、非契约漏登记）。六爻双指纹 `bd64dffe1092bfff`／`1da56f36c9dff8f5` 本批未动。
- 回挂后账台 bad=0（47/47）；未改六爻 expected／评分／门判据，未刷新封存证据，未 commit。

## 2026-11-25 · 共享编码门扫描面扩至仓根交付入口（C-4 关闭）

- **C-4（编码门长期漏扫仓根入口）**：`check_cli_encoding.py` 原按科根扫四目录，仓根
  `runtime_template/bin/yi.py` 永不进扫描面。`devkit/shared/` 真源新增
  `EXTRA_ROOTS=("runtime_template/bin",)`，按目录现扫（不钉文件名），记名 `../<rel>/<name>`；
  两科副本由 `sync_devkit.py --write` 重生成（手改仍判红）。
- **负例自证（真注入，非空跑）**：临时放一个 GBK 输出的中文 argparse 入口于该目录，
  门同时报「入口缺 UTF-8 守卫（静态红线）」与「CLI 编码退化…stdout 出现非 UTF-8 字节」并点名，
  rc=1；撤销后两科门 rc=0、`sync_devkit --check` 零差异（入口数由命令现数，不抄快照）。
- 本项不新增门、不放宽任何判据，仅补漏扫面。

## 2026-11-25 · 规则链小修批（六爻侧：旺衰双字段显式化／日破口径待裁／时区双轴入口）

> 配合本地 checkpoint；本轮无编排批次号。依据只读审计
> `scratch/audit-liuyao-rules-2026-11-25/{report.md,impact_quant.md}`；未改
> expected／案例库／评分口径／split／书源底本，未调低任何门限。四集合对齐分实测
> tune 97.2(n=20)／holdout 93.6(n=12)／wikisource 79.9(n=50)／prose 70.2(n=69)，
> 与基线持平；读数仍为古籍案例对齐分，不代表现实预测命中率。

- **B2 旺衰档位与终分双字段显式化（方案 B，零行为变化）**：`step3_strength_analysis`
  原把「定档本体分」与「含暗动／三刑加成的终分」混作一个 `effective_score`，两者不同
  源自相矛盾。本批**不动档位与终分取值**，新增 `strength_score_before_mod`（定档所用
  本体分）、`strength_score_final`（含加成终分）、`strength_level_basis="before_modifier"`；
  docstring 注明「档位按本体分定档，与终分不同源，属引擎口径」。隔离 B2 单跑 441 例，
  `strength_level`／终分／verdict 逐例零差异，金标机械 `bd64dffe1092bfff`、措辞
  `1da56f36c9dff8f5` 零漂移。
- **B1 日破：只标记不扣分（方案②，口径待裁，零行为变化）**：审计发现 `compute_an_dong`
  对「休囚静爻受日冲」返回 `is_an_dong=False, an_dong_modifier=0.3`，旧实现该分支乘数未落地。
  本轮**不保留无逐字书证的 0.3 扣分**：乘数应用门仍为 `is_an_dong=True`（真暗动 0.7）；日破
  分支对外乘数回 1.0，0.3 仅作内部待裁标记，不进终分、不进格局标签；reason 中性化（删去
  「无力」字样）；`chain_assembly` 两处暗动标签门改判 `is_an_dong`，日破不挂「格局-暗动」。
  日破定义书证：《增删卜易》L692/L833、《断易天机》2836；**是否扣分、扣多少幅度均无逐字
  书证，现行不扣分，标「引擎口径待裁」**。方案①（日破同轨月破扣分）的实验数据留档于
  `scratch/audit-liuyao-rules-2026-11-25/`（14 例进分支，10 例终分/档位实变、4 例处地板未
  吸收，strict 对齐分逐例不变；当时机械指纹 `b6f3464673484b11`），**不进运行口径**。退回后
  金标机械回到 `bd64dffe1092bfff`、措辞 `1da56f36c9dff8f5`；reg_06／thinking case_06／
  profile_selection 三条夹具红色随之消失。
- **C1 时区双轴入口（六爻自持，不跨科读 bazi）**：新增 `scripts/time_tz.py`
  （IANA 名／固定标准时偏移双入口，离线 tzdata 挂 `sys.path`）；`data/runtime_tz/`
  复制 tzdata-2026.6（Apache-2.0；IANA 时区库 public domain，归属见 `ATTRIBUTION.md`）。
  `chart.py` 加 `--tz <IANA>`、`--utc-offset <分钟>`（标准时偏移、不含 DST）；双轴口径：
  instant 轴（物理瞬间折北京墙钟）定年柱／月柱／月建／交节判定，local 轴（出生地标准
  时、扣 DST）定日柱／时柱；两参数同给 rc=2、坏 IANA 名 rc=2、偏移越界 rc=2。产物回写
  `divination_time.time_basis`／`time_base{tz,utcoffset_min,dst_min,standard_offset_min,
  instant_utc,local_standard_datetime,instant_beijing_datetime}`／`notice`；analyze 透传、
  DST 回拨提升 `dst_normalized` 顶层告警，默认缺省只留 `assumed_tz_cn` 标记。
  `runtime_template/bin/yi.py` 的 `CHART_FLAGS["liuyao"]` 挂两旗标；`readout_ledger.py`
  补 liuyao tzdata 二进制豁免前缀。实测六时区（上海／东京／伦敦／纽约／悉尼／UTC）×
  立春前后 ±1 分钟／跨日 00:00 UTC／DST 窗口：同一物理瞬间年／月柱全同，日／时柱随
  当地标准时，DST 分钟数如实回拨。
- **C-4 编码门扫描面补仓根入口**：`devkit/shared/check_cli_encoding.py` 加 `EXTRA_ROOTS`
  按目录现扫仓根 `runtime_template/bin/`（不再只按科根钉名单），`yi.py` 纳入中文 CLI UTF-8
  守卫面；共享件经 `sync_devkit.py` 同步两科复制件，`--check` 同源绿；门号与判据未改。
- **口径与未做项**：六爻仍不做农历换算、不接真太阳时（`--longitude` 仅记录）；农历
  日期归属口径本批未接入，六爻无农历输入；封存候选池只读未刷新；未新增产品门／视图／
  profile／发布层；未动 `engine_calendar.py` 排柱算法。

## 2026-11-24 · 时间边界正确性批（六爻侧：交节瞬间分柱＋四态歧义；与八字批串行）

> 配合本地 checkpoint；本轮无编排批次号。依据只读审计
> `scratch/audit-liuyao-time-2026-11-24/report.md`、规格
> `scratch/spec-time-boundary-2026-11-24.md` §E/§F/§G；未改 expected／案例库／评分口径／
> split／书源底本。**两套口径（day／instant）读数新旧不可比**，下表 instant 为现行口径实测值。

- **改了什么**：
  - **月建／年柱默认改 instant（交节瞬间分柱）**：年柱边界＝立春交节瞬间，月柱边界＝
    十二月「节」交节瞬间；占卦时刻的 hour/minute 真实参与判定，**去掉旧实现当日 12:00
    正午代理**。节气时刻走内核 `solar_term_instant`（1900–2100 表内 `precision=table`；
    表外回退 Meeus `approx_meeus` 并发 `solar_term_precision_approx`，边界归属按不确定处理）。
    新增 CLI／环境开关 `--boundary instant|day`（env `YI_GANZHI_BOUNDARY` 兜底，默认 instant）；
    选 `day`（交节日整日切换）无古籍明文、属排盘软件惯例，analyze 发 `boundary_day_no_source`。
  - **四态歧义显式标注**：锚点精度分 `minute`／`branch`／`date`／`unknown`；交节瞬间落在
    不确定窗内（minute ±60 秒；branch 时辰两小时窗；date／unknown 当日全天；approx 不论
    窗内一律）→ `calendar_policy.boundary_certainty=ambiguous`，`boundary_ambiguities` 逐条
    给 `kind`（year／month）／`term`／`instant`／`precision`／`window`／`reason`／
    `candidates`（before／after 两候选干支）；确定的柱（如日柱）不置空；不跑全套候选盘派生。
    analyze 挂 `JIEQI_MONTH_AMBIGUOUS` 告警，禁止在两候选间静默取一边。
  - **清理 `explicit_time` 死分支**：`build_hexagram_result` 原 `explicit_time` 直填四柱分支
    全仓无调用方、无文档、无测试，是绕过历法的隐性口径通道；本批删除（不接真值测试），
    签名改为 `(yao_values, question, method, year, month, day, hour, minute=0,
    boundary=None, certainty="minute")`，既有位置传参调用方向后兼容。
  - **日辰／旬空／六神／时支维持现状**：日辰 JDN 取模、夜子默认属当日；旬空随日柱；
    六神随日干；时柱五鼠遁随 hour。底本未立子初／子正与交节粒度条文——这一事实在
    `references/api_spec.md` 粒度登记条如实写出，不充作立法依据。
  - **契约／文档同步**：`layer_contract.json` 两侧加 `calendar_policy` 白名单（6 键）；
    `CONTRACT.md` §四 键数表与 §四-ter 科间口径差异条同步；`SKILL.md`／`cli_usage.md`／
    `api_spec.md` 写明口径、开关、告警码、歧义字段与粒度登记。
  - **day 口径时刻同源修复（复核回抓）**：`--boundary day` 路径原在归属比较之外另用
    Meeus 自算交节时刻，报出 `month_jie_instant` 与 instant 路径表内时刻不一致，且精度标
    规格外枚举 `meeus_day`。修复后 day／instant 两条路径都取 `qualified_term` 同一张表的
    真值瞬间（表内 `table`，表外 `approx_meeus`）；day 只把归属比较换成日期整日，不另算时刻。
    `solar_term_precision` 取值域收敛为 `table`／`approx_meeus`，`meeus_day` 枚举删除。
  - **minute 态月建候选秒精度修复（复核回抓 A-1）**：旧月建 prev 分支把内核交节串
    按 `%H:%M` 回解析，丢掉秒；交节秒数非零时回解析落到分钟边界，`instant±1s` 两侧
    算出同月柱（候选塌同侧，如 1988-02-04 22:43 误报 `癸丑/癸丑`，应得 `癸丑/甲寅`）。
    内核 `GanzhiMoment` 新增 `month_jie_dt`／`li_chun_dt` 两个秒精度原始 `datetime`
    字段对外可取；六爻侧删字符串回解析，归属比较与候选生成一律用该对象；`moment`
    与歧义条目的 `*_instant` 展示串取秒级对象（`YYYY-MM-DD HH:MM:SS`），判断用秒、
    展示不截断。修法在 `kernel/` 真源，经 `sync_kernel.py --write` 重生成两科产物。
  - **内核 bootstrap 修复**：共享 `calendar_check.py` 自检路径补 `core` 父目录（产物副本以
    `yishu_core` 包名导入）；B1 年界探针改贴表内瞬间（Meeus 与表内可有 ±15 分钟差，
    ±1 分钟探针须用引擎实际使用的瞬间）。修法在 `kernel/` 真源，经 `sync_kernel.py --write`
    重生成两科产物，未手改 `<科>/core/`。
- **判据／读数（instant 口径实测，n 与基线同）**：

  | split | day 旧口径（归档） | instant 现行 | 备注 |
  |---|---|---|---|
  | tune | 97.9 / top1 64.7 / rank 1.53（n=20） | **97.2** / 64.7 / 1.53 | 2 例交节日歧义案月建派生维度未决 |
  | holdout | 93.6 / 50.0 / 1.6（n=12） | **93.6** / 50.0 / 1.6 | 持平，未参与调参 |
  | wikisource_holdout | 80.3 / 29.5 / 2.24 | **79.9** / 27.3 / 2.28 | 3 例交节日歧义 |
  | wiki top1/top3 | 29.5 / 61.4 | **27.3** / 59.1 | 同片应期位次 |
  | prose_holdout | 70.4 | **70.2** | 计分例 2 例交节日歧义（另 3 例仅 shadow 片） |
  | prose_direction | 70.5 | **70.5** | 持平 |
  | zengshan_dz | 88.0 / 48.3 | 88.0 / 48.3 | 持平 |
  | bushi_zhengzong | 85.5 / 28.9 | 85.5 / 28.9 | 持平 |
  | yiin | 85.6 / 18.2 / 3.11（n=11） | 85.6 / 18.2 / 3.11 | 持平 |
  | bushi_quanshu | 96.0 / 96.0 | 96.0 / 96.0 | 持平 |
  | yilin | 91.2 / 99.6 | 91.2 / 99.6 | 持平 |

  基线表 `check.py BASELINE` 按 instant 实测重挂；旧 day 值入 `BASELINE_DAY_LEGACY` 归档不判分。
  金标准 288 条机械／措辞指纹零漂移（`golden.py verify` rc=0），未重 capture。
- **16 例交节日歧义登记**（锚点正午合成、书无占卦时辰；书载月支合 day、不合 instant，
  归 `ambiguous`，月建两候选未决；派生旺衰／墓库在 `build_extra_dimensions.py` 的
  `CALIBER_PENDING` 登记，不判同源、不用 instant 引擎输出回填 expected）：

  | ID | 相邻之节 | day 月支 | instant 月支 | 所在 split |
  |---|---|---|---|---|
  | ZS003 | 立冬 | 亥 | 戌 | tune |
  | ZS011 | 立春 | 寅 | 丑 | tune |
  | ZS027 | 立冬 | 亥 | 戌 | excluded（不计分） |
  | ZS028 | 立春 | 寅 | 丑 | excluded（不计分） |
  | BZ0492 | 小寒 | 丑 | 子 | bushi_zhengzong_holdout |
  | WS024 | 大雪 | 子 | 亥 | wikisource_holdout（自带公历锚点，−327.9 分唯一分歧者） |
  | WS046 | 立冬 | 亥 | 戌 | wikisource_holdout |
  | WS048 | 立冬 | 亥 | 戌 | wikisource_holdout |
  | WSD011 | 惊蛰 | 卯 | 寅 | wikisource_direction |
  | ZDP046 | 惊蛰 | 卯 | 寅 | prose_direction |
  | ZDP147 | 大雪 | 子 | 亥 | oc008_core_shadow（shadow-only，不计分） |
  | ZDP069 | 惊蛰 | 卯 | 寅 | oc008_core_shadow（shadow-only，不计分） |
  | ZDP025 | 白露 | 酉 | 申 | prose_direction |
  | ZDP096 | 立冬 | 亥 | 戌 | prose_holdout |
  | ZDP180 | 立冬 | 亥 | 戌 | prose_holdout |
  | ZDP038 | 寒露 | 戌 | 酉 | oc008_core_shadow（shadow-only，不计分） |

  split 归属以 `data/cases/case_splits.json` 台账为准：计分 prose 片为 holdout 2
  （ZDP096／ZDP180）、direction 2（ZDP046／ZDP025）；ZDP147／ZDP069／ZDP038 仅在
  shadow 片，不进对齐分分母。

- **登记不动项**：六爻仍不做农历↔公历换算、不做真太阳时校正；时区／历史 DST／真太阳时
  条款仅约束八字科。交节粒度、子初／子正日界在六爻底本中无立法条文，相关仓库登记口径属
  实现选择，不引为古籍依据。

## 2026-11-24 · 技术修复（审计 P1/P3/P4/P5/P6/P7/P11；流派项与底本瑕疵登记不动）

> 配合本地 checkpoint；本轮无编排批次号。依据只读审计
> `scratch/audit-liuyao-2026-11-23/report.md`、`scratch/audit-time-2026-11-23/report.md`；
> 未改 expected／案例库／评分口径／split／书源底本。

- **改了什么**：
  - **P1 时间口径（时间审计·中）**：遗留入口 `python -m engine` 不再对经度做真太阳时
    换算；`--longitude` 仅记入日志、不参与推算。删除 `scripts/engine_calendar.py` 中不再
    需要的 `apply_true_solar_time`／`_hour_to_shichen` 弱实现（标准经线写死 120°、
    `int()` 截断、跨日只模 1440 不翻日辰、无入参校验）；两科共享干支历内核未动。口径与
    `SKILL.md`／`api_spec.md` 既有边界一致，`references/cli_usage.md` 把遗留入口标注为
    遗留/实验入口、不做真太阳时换算。
  - **P1 纳甲表（六爻审计·低）**：`references/najia_rules.md` 五张地支表（速查表＋四张
    明细表）13 格文档错位，由新同步器 `dev_tools/sync_najia_reference.py` 从内核
    `NAJIA_BRANCHES` 生成回填，并与《卜筮全书》L480-483、《卜筮正宗》L229-237 机读核对；
    新增回归测试 `tests/najia_reference_test.py` 守文档↔内核一致，禁手抄。
  - **P3 旺衰散文**：`najia_rules.md` 休／囚释义互换已纠——休＝生令者（母），
    囚＝克令者；下方四季表与 `util.element_strength_in_month` 未动。
  - **P11 六神异体字**：文档层「腾蛇」统一为内核写法「螣蛇」，首见处括注「书亦作腾蛇／
    縢蛇」；书源底本与案例库逐字引文未改。
  - **P4 引擎入参校验**：`build_hexagram_result` 增加爻值域最小校验（非 6 爻、0／负／
    非整数／bool／域外值 6/7/8/9 之外拒绝并报错）；**P6** number 模式在 chart 入口与
    `number_based_hexagram` 两层拒绝 0／负／非整数；**P7** 删除 `chart.py` 重复的
    `elif mode == "coin"` 死分支。回归测试 `tests/input_validation_test.py`。
  - **P5 口径补注（不改算法）**：`najia_rules.md` 六亲配置节补注——动爻变出之爻六亲仍按
    **本宫卦五行**配属，不按变卦宫另配；主流口径，书源逐条书证待补。
- **判据／读数**：
  - `golden.py verify` rc=0：288 例异常 0；机械 digest `bd64dffe1092bfff` **零漂移**，
    措辞 digest `1da56f36c9dff8f5` 未变；eval／golden／`chart.py` 主路径不经过被删的
    真太阳时实现。`check.py --fast` rc=0；`run_all_tests.py` rc=0（15 测试）。
  - 纳甲同步器 `--check` rc=0；书源核对通过。
- **登记不动项**：
  - **P2 底本瑕疵**：《卜筮全书》L480 坎外卦「申戊子」之「戊」应为「戌」，系底本 OCR／
    字形瑕疵；内核作 申戌子 为正解，**底本按字节核对未改**，仅在此登记。
  - **P8** 疾病／行人／婚姻用神门类映射、**P9** 土行寄旺两派，属流派／口径选择，未动；
    内核两派分存未混用。**P10** 变卦世／应标志位未输出属产物覆盖观察，按约定先报编排方，
    本批未自行加字段。

## 2026-11-23 · checkpoint（措辞门集成接线＋时间口径边界落档）

> 配合本地 checkpoint；本轮无编排批次号。本批只做 Phase D 措辞门的集成收口与时间口径边界
> 声明，不改 expected／案例／评分／既有门基线；八字侧条目见 `bazi/docs/CHANGELOG.md` 同日段。

- **改了什么**：
  - **门挂载定档**：`dev_tools/check_certainty_language.py` 实跑 0.007s（check.py 内 0.018s，
    冷启动 0.28s），归**快档**；接进本科 `check.py` [54] 门表，随 `--fast`／默认完整跑同批
    执行，不进完整档专属区；`ci_fast.py`／`ci_full.py` 沿用调 `check.py` 既有接线，未在 CI
    直呼副本。
  - **账台对账**：`dev_tools/governance_map.py` 中该门由 ondemand 改登记为 blocking 并更新
    guard 文案；重生成 `GOVERNANCE-MAP.json` 后 blocking／软清单计数据实回挂，逐行归因见
    `dev_tools/readout_ledger.py` 注释与回执；未抬期望凑分。
  - **时间口径判定（不复用八字农历／真太阳时）**：六爻起卦只吃公历 `--datetime`／`--hour`，
    `--longitude` 仅记录；梅花易数用公历年月日时数起卦，不排四柱、不依赖节气月柱。在两科
    零耦合禁令下复用须把农历年表＋真太阳时＋时间口径块＋`time` 视图＋时间门整套复制进
    `liuyao/`，价值低（时辰争议已有 `--hour`／`--zi-hour-type` 显式覆盖），判定**不复用**。
    边界写入 `SKILL.md` 起卦时间行与边界条目、`references/api_spec.md` 边界节：六爻只按公历
    起卦时间，不做农历／真太阳时换算。
- **判据／可比性**：未改 expected／案例库／评分口径／split；新门 `--selftest` 负例自证全过；
  机械 digest 与上一批 Phase D 记录一致，未再改生成叙述。
- **已知遗留**：六爻本轮不挂 `--view time`；门计数与账台读数以 `readout_ledger.py` 实跑为准。

## 2026-11-23 · Phase D（L2「必」绝对化措辞治理＋生成叙述绝对化措辞门）

> 配合本地 checkpoint；本轮无编排批次号。八字条目见 `bazi/docs/CHANGELOG.md` 同日段。

- **改了什么**：
  - **盘点**：从 L2 措辞卫生缓存（`data/cache/tiered_eval/liuyao.json`，141 例、488 个「必」token）
    逐条回溯到运行时全文与源文件／行／字段，清单落 `liuyao/scratch/l2-certainty-inventory.json`
    ／`.csv`（盘点器 `scratch/inventory_certainty.py`、分类器 `scratch/classify_certainty.py`，
    均可重跑复核）。
  - **A/B/C 分类**：A 书源逐字引文／案例题面 5 条；B 在册固定断语词条（机械层
    adv_summary／conclusion 收录、带书名或条目依据）147 条；C 生成叙述／建议／断语 336 条。
  - **仅改 C 类生成叙述**（不改判读强度语义之外的结论方向），保留表述替换共 4 个源叶子：
    ① `narrative_templates.json#strength_phrases.极弱`「妄动必凶」→「此时妄动偏向不利」
    （引号内古法引文逐字保留）；② `verdict_texts.json#step5_classical_notes.chong_bian_he.text`
    「离而必合，不看用神亦以吉断」→「有复合之象；此格偏向吉，仍须参看用神」；
    ③ `verdict_texts.json#effect_phrases.month_he_use_success`「事必成就」→「事多可成」
    （样本外附加，不在 488 缓存内）；④ `rules/registry.json` 规则14 `detail_tmpl` 同②口径
    改写。B 类词条实证改写会漂移机械指纹，按铁律回退原文保留。
  - **新门** `dev_tools/check_certainty_language.py`：只扫 5 个生成叙述面 JSON；引文字段按
    字段名白名单整串跳过（不靠文本相似度猜）；B 在册词条走 RETAINED 显式登记表；成语与
    否定／告诫 hedge 豁免。`--selftest` 六类负例：真绝对化叙述判红并点名、逐字引文放行、
    引文字段内「必」放行、「通常／偏向」放行、在册 B 词条放行、否定 hedge 放行。
- **判据／读数**（2026-11-23 本机实跑）：
  - `python liuyao/dev_tools/check.py --fast` rc=0；`golden.py verify` rc=0（288 例异常 0）；
    新门 `--selftest` rc=0、实跑 rc=0，单次运行约 0.007s（快档量级；是否挂 check.py／ci.yml
    留待后续集成统一定档，本批保持 ondemand、未接线）。
  - 指纹对照：**机械 digest `bd64dffe1092bfff` 零漂移**；**措辞 narrate digest
    `733e2f64b48995ff → 1da56f36c9dff8f5`**，仅 2 条 narrate 样本文案变长，rating／verdict／
    采分点判定未变；已 capture 归因入 `data/golden/digest.json#narrate_drift_log`。
- **判据／可比性**：**仅改生成叙述，引文零改动**——书源目录 81 文件 SHA256 前后逐字节一致
  （`scratch/evidence_snapshot.py after`），改写五文件 496 个引文叶子逐字一致
  （`scratch/evidence_quotes.py`）。**新旧措辞不可比**；机械层零漂移，评分与 verdict 未受影响。
  未改 expected／案例库／评分口径／split；未读案例库作解读佐证。
- **已知遗留**：新门未接进 `check.py`／`ci.yml`／devkit 门禁链；B 类保留词条的所本依据登记在
  门内 RETAINED 表；账台 `governance` 八字计数一项由并发八字代理在其科内处理，不在本批边界。
