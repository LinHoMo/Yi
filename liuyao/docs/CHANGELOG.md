## 2026-12-14 第九百五十二批（好用化：六爻文档门补齐＋书源版本口径＋旗标与版本）

> 仓级可用性批（八字侧同批见第八百二十六批）。**不改评分权重、expected、split 与判词
> 文案**；金标准指纹零漂移（机械 `bd64dffe1092bfff`／措辞 `1da56f36c9dff8f5`）。

- **六爻文档门补齐（对齐八字 670/753 批范式）**：实测 24 份 references 里 README 只列
  15 份、SKILL 只列 16 份，**6 份两边都没登记**（baseline_amendments／closed_levers／
  oc008_dedupe_shadow／open_conflicts_for_decision／readout_alignment／
  yuanshen_jishen_khyu）——写了等于没写。
  - 新增 `references/liuyao_doc_index.md`：**11 簇主题索引**，每簇标权威件＋从属数，
    覆盖全部 24 份（起卦装卦／断卦方法论／用神口径／应期／书证底本／评测读数／待裁决策／
    边界责任／交付报告／案例库隔离／接口）。
  - 新增 `tests/doc_topic_index_test.py`（完整性门）＋`tests/references_index_test.py`
    （三向对账门），均原生 pytest 可收集＋自带 `--selftest` 四类负例。
  - README 与 SKILL 补登记 6 份漏登记文档＋指向主题索引；SKILL 里一处跨科说明性引用
    `bazi/references/bazi_time_input.md` 改为不带路径的表述（跨科死链，门当场抓到）。
- **L3 报告「书源版本 unknown」误报**：发布包按设计不含 `data/sources`，旧口径把
  「缺席」与「读不了」混成一条 `unknown` 告警，每份报告尾部都印 unknown 加 notice。
  `sources_revision()` 分开两态：**缺席 → `not-shipped`（无告警）**、存在但读不了 →
  仍 unknown ＋告警。实测报告尾部变为 `liuyao.sources@not-shipped` 且零告警。
- **跨科旗标显式拒绝**：`liuyao --gender 男` 此前 rc=0、旗标被静默丢弃。现在 rc=2 并列出
  旗标与用途；判据看原始 argv，避免带默认值的 `--calendar` 误判。
- **`--version`**：印 `dist/VERSION`＋技能包 revision＋规则集版本三口径。
- **登记**：`tests/selftest_two_disc_test.py` 的六爻 tests 自证数 1→3（新增两份门）。
- **判据**：`python -m pytest` **172 passed**；两科 `check.py --fast` rc=0；
  `doc_topic_index_test`／`references_index_test` 正例＋四负例全绿；golden 零漂移。

## 2026-12-13 第九百五十一批（R3 尾项：八字入口文档瘦身＋设计稿入库；六爻侧零改动）

> 仓级文档批（八字侧同批见第八百二十五批）。**六爻侧代码与文档均未改**——
> `liuyao/README.md` 的 references 表仅 16 行（共 24 份），已足够精简，无可迁内容；
> `liuyao/SKILL.md` 不承担全量索引职责。

- **八字侧**：`bazi/README.md` 39,875 → 4,912 字节，179 行目录表迁入
  `bazi/docs/REFERENCES-CATALOG.md`；`references_index_test` 判据改为
  「README ∪ 目录 ＝ 实存」并新增「目录必须贡献引用」负例防线。
- **设计稿入库**：`docs/DESIGN-2026-12-RESTRUCTURE.md`（原 scratch 设计稿）。
- **判据**：`python -m pytest` 全绿；两科 fast 门 rc=0；六爻侧无行为变更。

## 2026-12-13 第九百五十批（R1 移动＋R2 阅读流水线＋R3 智能体门＋R4 性能多端）

> 仓级架构批，**不触两科推演判据与评分**（八字侧同批见第八百二十四批）。承接 949 批
> 的加法面，本批把「真源上收、阅读试点、智能体门、性能多端」四件事做完并全绿。

- **R1 移动（真源上收）**：81 份在册书证复制上收 `library/books/<科>/`；
  `library/sync_library.py` 改为同步器（`--write`/`--check`/`--selftest`，同 sync_kernel
  范式），两科 `data/sources/` 自此为生成物。tzdata **刻意不去重**（理由登记
  `library/README.md`：`STANDALONE_DATA_DIRS` 要求两科各自可拷走运行）。
- **R2 阅读流水线**：`library/reading/prepare.py`（定界，锚点 `Bxxx#Jxx-Cxx-Pxxxx`）、
  `schema/yi-reading.schema.json`（`yi-reading/1`，与 FunnelRead 1.3 互认）、
  `verify.py`（锚点/逐字/处置/隔离四门＋骨架，六类负例自证）。
  **试点**：读《增删卜易》六神章第十八（J01-C017），127 章处置完整、6 条主张
  （2 案例卡＋1 规则卡「六神不单独定吉凶」），`verify.py` 全绿；改一字负例被判红。
- **R3 智能体门**：`devkit/check_agents_contract.py`（AST 声明-行为对拍，五类负例＋
  真盘探针判红）。
- **R4 性能与多端**：
  - **六爻 `scripts/lineage.py`**：`engine_revision` 的 git 结果按「引擎面 stat 签名」
    跨进程缓存（签名不变即复用，变了重新问 git）——实测省掉 100–133ms 的 git 子进程，
    降到 1.5ms；缓存块形态非法即视为未命中。
  - `workspace/bin/yi.py --inproc`（四段同进程，实测 0.83s → 0.41s，2.2×）；
    `--serve`（零依赖只读预览；端到端三路由 200；裸 socket 穿越探针三例均 403）；
    `--port` 可指定端口。**实现写在受跟踪的 `runtime_template/bin/yi.py`**
    （`workspace/` 被 `/workspace/` 锚定忽略，直接改运行区不会入库）。
  - `workspace/bin/bench.py`＋`devkit/check_repo_budget.py`：体积/依赖/性能三门；
    性能预算按实测定标 0.45s（设计稿 0.35s 为未实测估计，按 AGENTS §六.6 改实测定标）。
- **判据**：`python -m pytest` **172 passed**；两科 fast 门 rc=0；三层门 `--full` rc=0；
  根 docs/发布闭包/书证许可/注册面门 rc=0；新增四门全绿。

## 2026-12-13 第九百四十九批（R1 加法：library/ 书证登记册＋对账门＋阅读契约＋protocol/ 智能体解耦面）

> 仓级架构批，**不触两科代码与推演读数**（八字侧同批见第八百二十三批）。本批立
> library/ 第 4 真源区与 protocol/ 解耦声明面，**不移动**两科 `data/sources/` 真源
> （移动批待 owner 确认，设计稿 §十.2）。

- **新增（仓级，全部加法）**：
  - `library/books/registry.json`：40 条底本实扫登记（sha256/bytes/subject/kind）；
    跨科重复件 yiin/yimao 字节一致登记。
  - `library/sync_library.py`（--check/--selftest）：登记册↔盘面对账门，四类负例自证通过。
  - `CONTRACT-READING.md`：阅读五步契约＋六态处置＋三级证据阶梯＋四类卡片；
    schema `yi-reading/1` 与 FunnelRead 1.3 互认。
  - `protocol/agents.json`＋README：四类 agent 能力清单与通信规则。
  - `library/README.md`：第 4 真源区定位。
- **判据**：三层门/根docs门/scratch门/发布闭包门/library对账门均 rc=0。
- **不做**：不动两科代码与推演读数；不移动 data/sources；protocol 只立声明不接运行时。

## 2026-12-13 第九百四十八批（R0 治理：scratch 7 天窗清扫＋滚动预算门＋个人项目租户区＋重组设计稿）

> 仓级治理批，**不触两科代码与推演读数**（八字侧同批见第八百二十二批）。本批把
> 「scratch 是临时的」从纪律变成机器判据，并给个人项目立租户面。重组总设计见
> `scratch/design-yi-restructure-2026-12.md`（R0–R4 分批路线）。

- **改了什么（仓级）**：
  - `scratch/` 按 7 天窗清扫：12,478 件 / 307.5MB 删除，快照与补记登记于
    `workspace/archive/2026-12/scratch-sweep-2026-12-13.json` 与 `-NOTES.md`
    （补记如实登记 2 件非临时件误入窗口：collation 产物可由门 [55] `--recompute`
    现场重生，登记生成器的产物已入库为真源，无数据损失）。清扫后 scratch 余 15 件 / 0.65MB。
  - 新门 `devkit/check_scratch_budget.py`（--selftest 负例自证通过）：件数 ≤200、字节
    ≤10MB、年龄 ≤30 天三判据；实盘 rc=0。
  - L3 新增 `workspace/projects/`（个人项目租户区）：`_index.json`（schema
    `yi-projects-index/1`）＋ README（四步处理流程）；外部仓与资料只登记锚点不搬迁原件。
- **三层门** `--full` 复跑 rc=0；两科 `data/`、`engine/`、评分与 expected 未动。

## 2026-12-12 第九百四十七批（全局审计整改一：规则键面校验、血缘覆盖规则册、时区口径入库）

> 八字侧同批见第八百二十一批。本批**不改评分权重、expected、split 与判词文案**；
> 金标准指纹零漂移。

- **改了什么**：
  - `rules/rule_engine.py`：新增 `RuleSchemaError` 与装载期键面校验 `_validate_registry()`。
    旧口径把未知谓词键、未知覆写条件当「不命中」（`return False`），模板替换失败还原样
    返回模板——`registry.json` 里一个拼错的键会让整条古籍规则永久失效而全仓无人报错
    （AGENTS.md §一.1）。现在：① 装载即校验 `when`／`gates`／`rescue_any`／覆写 `when`／
    `detail_tmpl` 占位；② 求值期遇未知键直接抛；③ 模板替换失败抛错不再印原模板。
    键面真源仍是那两个 if 链本身（`_known_keys()` 从函数源码抽取，不另抄一份表），
    抽取数低于下限即报错（0 结果 ≠ 通过）。两个装载器合并为 `_load_doc()`，校验只跑一次。
  - `scripts/lineage.py`：① `rule_set_version` 扩面——新增 `RULE_GLOBS`
    （`data/rules/**/*.json` ＋ `rules/registry.json`），此前改规则仲裁册的 cap／
    verdict_overrides 不动版本号；② `engine_revision` 加 `-dirty`（源码面＝本科
    scripts/engine/rules/core ＋ `kernel/`），脏净判不了记 unknown 并发告警；
    ③ 磁盘缓存命中时校验 `hash12` 形态（12 位十六进制），坏缓存不采信、现场重算。
  - `scripts/time_tz.py`：新增 `wall_fold_state()`，`resolve_wall_pair()` 带 `fold_state`；
    `scripts/chart.py` 把 DST 切换处的钟面歧义写进 `divination_time.time_base.dst_fold`
    并记 `notice=dst_wall_ambiguous`；`scripts/analyze.py` 提升为顶层 `warnings`
    （新码已登记 `data/rules/warnings.json`，severity=caution）。柱位口径不变（fold=0）。
  - 契约与文档同批：`data/rules/domain/layer_contract.json` 的 chart／analyze 增
    `divination_time` 嵌套白名单（8 键，含 C1 批新增而此前未登记的
    `time_basis`／`time_base`／`notice`），batch 号 947；根 `CONTRACT.md` §四 摘要表、
    §四-quinqu、§四-sexies、§四-ter（**更正「时区条款仅约束八字」的过期表述**）；
    `references/api_spec.md` 元数据面／`time_base`／`notice`／告警表同步。
- **新增测试**（原生 pytest，不入桥接清单）：
  - `tests/rule_registry_keys_test.py`（11 例）：真盘 21 条规则＋7 条覆写键面全认识；
    逐类注入错键（谓词／门键／嵌套 any_of／救应爻键／模板占位／覆写条件）均判红；
    求值期兜底三例。
  - `tests/lineage_coverage_test.py`（8 例）：规则面含 registry.json、内容变化即换版本号、
    坏缓存与 stat 失配都不采信、dirty／clean／判不了三态。
  - `tests/time_tz_test.py`（9 例）：六爻时区双轴**首次入库回归**（此前只有 scratch 探针）——
    默认单轴口径、`--tz` 双轴读数、DST 回拨告警提升、重复／不存在钟面告警与两候选、
    固定偏移不回拨、`--tz` 与 `--utc-offset` 互斥、未知时区名拒绝。
- **判据／读数**（2026-12-12 本机实跑）：
  - `dev_tools/golden.py verify`：288 例，机械 `bd64dffe1092bfff`／措辞 `1da56f36c9dff8f5`，
    **与基线一致，零漂移**。
  - `eval/evaluate.py --split tune`：strict **97.2%**（n=20）、主应期 top-1 **64.7%**；
    `--split holdout`：strict **93.6%**（n=12）、top-1 **50.0%**。四项与
    `dev_tools/check.py` 的 `BASELINE` 逐项持平，无回归。
  - `dev_tools/check.py --fast` rc=0；`check_layer_contract.py` rc=0（batch 947，
    CONTRACT §四 摘要与两科 JSON 逐项同步）；`check_warnings_lineage.py` rc=0（码表 11 条）。
- **口径可比性**：`rule_set_version`／`engine_revision` 取值口径已变，**新旧版本号不可比**
  （AGENTS.md §四.4）；对齐分、权重、expected、判词与指纹口径未动。
- **同批·第三批（报告移动端与可访问性，2026-12-12 续）**：
  - `assets/report.css`：次要文字色 `--ink-light` #8c8271→**#6b6252**、`--gold` #96783a→**#7a5f28**
    （对五种纸色底对比度均 ≥4.88:1，此前 3.08–3.99 不达 WCAG AA 小字 4.5）；
    问句改用可换行的 `.meta-question`，窄屏 media 段取消 `.meta-item` 的 nowrap；
    `.card`/`.svg-container`/`.info-row`/`.info-value` 补 `min-width:0`——**实测截图发现**
    flex 子项默认 min-width:auto 会把卡片撑破视口，只加 overflow-x:auto 不够。
  - `scripts/visualization.py`：重写为宽/窄两版卦盘。宽屏仍是并排 viewBox 700×240（爻位计算逐字不变）；
    窄屏新增上下叠放 viewBox 340×470，标注字号 11px→12px、色改 #6b6252。两版都带
    `role="img"` 与 `<title>/<desc>`，desc 逐爻给「六神/六亲/支/世应/旬空/动静」文字等价。
    `scripts/render.py` 同时输出两版，由 CSS media 切换，**不引入 JS**。
  - `scripts/render.py`：md 与 html 两路新增「口径与告警」节，显示 `lineage` 三版本与顶层
    `warnings`（此前算出来了但报告不显示，版本取不到时读者看不到提示）。
  - `kernel/yishu_core/common/report/html.py`（真源，已 `sync_kernel.py --write` 分发两科）：
    markdown 标题此前用 `pat.sub` 原样插入捕获组，`<`/`&` 不转义；改为经 `_md_inline` 先转义。
  - `runtime_template/bin/yi.py`（L3 入口）：新增 `--fmt md|html` 透传（六爻），报告文件名随格式变；
    八字给 `--fmt html` **rc=2 拒绝**，不静默回落 md。运行区副本同批刷新。
  - 新增 `tests/report_mobile_test.py`（11 例）：对比度按 WCAG 公式逐底算、问句可换行、
    窄屏 media 覆写、卦盘最小宽度与窄屏叠放、SVG 读屏名称与逐爻 desc、viewport meta、
    长问句用可换行类、告警与版本在 md/html 两路可见、markdown 标题转义。
  - **浏览器实测**（headless Edge，iframe 固定 375 CSS px）：修复前整页横向溢出；
    修复后 `innerWidth=375 scrollW=375 clientW=375`、逐元素扫描 0 处越界；
    1200px 桌面版式并排卦盘无回归。截图留在 gitignore 的 `scratch/mobile-shots/`。
- **同批·账台对账（readout_ledger，2026-12-12 续）**：
  - `dev_tools/readout_ledger.py` 三项按 §六.2 立案回挂，**不静默改期望**：
    ① `SKILL 合同路径` 23/23→**24/23**（api_spec 新增契约键 `dst_fold`，条件可见故可达数不变）；
    ② `八字 api 合同键` 64/57→**66/57**（新增 `dst_fold`／`time_base.dst_fold` 两 token，
       新告警码按约定写粗体不入 token 面）；
    ③ `登记×提交 未结案孤儿` 4→**0**：943–946 四条属**既有欠账**（随 38955cc 入库，
       该提交信息写作「（946）」不带「第…批」，机械匹配不到），已逐条结案入 `SETTLED_ORPHANS`
       并写明定位方式（`git log -S`）。
  - **修一处探针缺陷（既有，非本批引入）**：`c_bazi_ext` 只认「运行 N 例（external_holdout」，
    而 820 批引擎缓存命中时打印的是「引擎缓存命中（…）：跳过 N 例」——于是**冷跑绿、热跑红**
    （本批实测抓到）。现两种口径都认，N 同为该集例数。
  - 性能：`engine_revision` 由「rev-parse ＋ diff --quiet」两次子进程合并为一次
    `git status --porcelain=v2 --branch -uno -- <引擎路径>`，实测 96ms→33ms；
    六爻侧同批删除因此不再被调用的 `_git_head()`（不留半接代码）。
- **既有欠账已结（原「只登记待拍板」条，2026-12-13 已真实修复）**：完整 CI 候选池组曾有
  **5 步红**（`cand_mine_shenfeng`／`cand_verify_shenfeng`／`cand_open_bazi`／
  `cand_verify_yingqi`／`cand_open_yingqi`），在 HEAD 干净 worktree 上同样判红，属既有欠账。
  根因两条：① 三个旧复验器拿**现场引擎重算**比历史开卷记录，引擎演进即误判「判卷被改写」；
  ② 神峰池 6 案在开卷后被正式入册，旧口径要求「零同四柱」与「冻结成员」互相打架。
  **现已按 542/546 批范式统一为痕迹自洽复验＋重叠具名登记**，5 步全部 rc=0，
  判卷记录与 result_sha 逐字节未动；逐条做法见本批「应期候选池判卷复验口径归正」与
  `bazi/docs/CHANGELOG.md` 第八百二十一批「候选池 5 项红转绿」。
- **同批·应期候选池判卷复验口径归正（2026-12-13）**：
  - `dev_tools/open_bushi_yingqi_candidates.py` 与 `dev_tools/verify_bushi_yingqi_candidates.py`
    旧实现拿现场引擎重算比历史开卷记录，引擎演进即判红。现统一为 542/546 批范式：
    校验**痕迹自洽**（`result_sha` 覆盖记录行、ID/顺序对齐、指标未改、n<30 无率值、状态同步），
    现场差异由新增 `drift_notes()` 作 NOTE 归因（开卷 commit=359df22 ↔ 现场 HEAD，12 例），
    不判红、不回写记录。开卷器 selftest 重写为 8 项（原 3 项里那条「篡改判卷行」负例
    是**假负例**——它拿篡改后的行重建记录再比自身，恒自洽；现改为篡改记录行但不改 sha，
    并补删记录／二次开卷／伪造率值／偷换指标／状态不符五条负例，另加一条正例：
    引擎演进致现场读数不同但痕迹自洽须放行）。
  - 判据/读数：`verify_bushi_yingqi_candidates`（4 项自证：1 正例＋3 负例）与 `open_bushi_yingqi_candidates
    --verify/--selftest` 均 rc=0；判卷记录与 `result_sha` 未动。
- **已知遗留**：`_eval_predicate` 的键面抽取依赖 `key == "..."` 的写法；若改写成别的比较
  形态，抽取数会低于下限并**报错**（不是静默放行），须同批更新抽取口径。

## 2026-12-12 第九百四十六批（六爻门控并行化＋分析血缘磁盘缓存；八字侧同批见第八百二十批）

> 编排批次；八字侧同批见第八百二十批（八字门控并行化＋CI 结构测试对齐）。承接第九百四十五批门控吞吐优化，本批在六爻侧基础设施落地，
> 判据/评分/expected/案例库/评分口径一律未动。

- **改了什么**：
  - `liuyao/scripts/lineage.py`：版本血缘（rule_set_version／sources_revision／engine_revision）由每例重算改为
    进程级缓存＋跨进程磁盘缓存。磁盘缓存落 gitignore 的 `data/cache/lineage_cache.json`，按 data/rules、
    data/sources 逐文件 mtime_ns+size 快速判段，命中即跳过全量 sha256 与 git 子进程；写用进程唯一 tmp＋原子
    replace，写失败 fail-open 重算。剖析显示血缘三项占单例 analyze 耗时约 89%（git 子进程冷起＋全量重哈希）。
  - `liuyao/dev_tools/check.py`：main() 各独立门由顺序子进程改为线程池有界并行（每门是独立子进程、互不依赖）；
    注册组 34 个 --selftest 门内部并行；写盘门 edition_register（--recompute 非原子写 data/sources/edition_register.json）
    单独串行先跑，避免与并发读门（如 [53] 两次哈希 data/sources）的 TOCTOU 竞态。判据、--only 选择器、
    --fast/--raise 语义、负例自证、crash 兜底全部保留。
  - `liuyao/eval/evaluate.py`：引擎输出加**内容寻址缓存**（与八字侧同构）——键＝git 状态（HEAD＋diff＋status）＋ids＋verbose，任何改动即失效、绝不返回陈旧分；只缓存 engine_out（打分每次重算），落 `data/cache/engine_cache/`（整目录 gitignore、清掉即重生）。命中时跳过整轮起卦→分析（holdout 0.9→0.5s）。
- **判据／读数**（2026-12-12 本机实跑）：
  - 单例 liuyao analyze 热路径 34.12 ms/例 → 3.42 ms/例（约 10×），冷首例 49.0→41.5 ms；50× build_lineage 2.93 s → 0.000 s。
    推演输出与 golden 指纹逐字节不变。
  - liuyao/dev_tools/check.py：--fast 110.73 s → 15.9 s（约 7×），完整（含 tune/holdout 与全部外部集）约 115 s → 18 s（约 6×）；
    连跑 3 次全绿稳定。串行 vs 并行判据行多重集（归一化随机 temp/pid 后）逐条一致（130=130）；--only（含注册组内单门）与坏名 rc=2 均正确。
- **判据／可比性**：评分权重、expected、split、维度 N/A 口径、金标准指纹（机械 bd64dffe1092bfff／措辞 1da56f36c9dff8f5）
  与基线一致；tune/holdout 对齐分 97.2%／93.6% 未动（读数不变属预期，本批只改基础设施）。分数仍是古籍案例对齐分，不代表现实预测命中率（AGENTS.md §一.3）。
- **已知遗留**：八字侧 lineage 未动（其 819 批已有进程缓存；`bazi/tests/write_sites_test.py` 写点逐行登记，新增磁盘写会引入未登记写点，故不动）；八字侧 `check.py` 并行化见第八百二十批；`data/cache/lineage_cache.json` 为可重生派生物。

## 2026-12-12 第九百四十五批（门控吞吐优化；八字侧同批见第八百一十九批）

- **目标澄清**：在不增硬件、不删门、不改判据的前提下提升门控/批量评测吞吐。依据 Amdahl 定律，
  冷启动全量目标为 2–4×；“100×”只适用于代码/规则/案例/文档全部未变的 warm 重复验证，
  且必须 >99% 时间命中内容寻址缓存；T2/T3 能力口径不变（T3 仍不可测、不声称）。
- **实测基线**：六爻 `check.py --fast` 120.6/165.4s、八字 93.55s；CLI 编码门六爻 23.39s、
  八字 25.81–26.75s；六爻 doc_refs 14.87s；八字 run_all_tests 44.82s。
- **CI 编排**：`scripts/ci_common.py` 的 Step 增 `parallel_group`/`cacheable`，同组只读门有界并行、
  按声明顺序汇总；缓存键含 git HEAD、`git diff --binary HEAD`、工作树状态、untracked 文件哈希、
  Python/平台/环境变量，缓存损坏 fail-open 重跑。`ci_fast.py`/`ci_full.py` 与 `.github/workflows/ci.yml`
  改走统一入口；快档删除两科 CLI 编码门的重复独立复跑（check.py 内仍跑）。
- **CLI 编码门**：`devkit/shared/check_cli_encoding.py` 的 `--help` 行为探针改为 4 workers 有界并行，
  `pool.map` 保序；负例自证串行，判据不变。实测 `--selftest` 六爻 23.39→6.66s、八字 25.81→11.41s。
- **评测并行**：`liuyao/eval/case_runner.py` 与 `bazi/eval/evaluate.py` 的逐例 `chart→analyze`
  改 spawn 进程池有界并行（≤4 workers，≤1 例串行），输出顺序与错误结构不变；3 例新旧逐字段对拍一致。
- **禁区未动**：目录同步、分层契约、golden、negative self-test、source provenance、case isolation
  均未删除或放宽；chart→analyze→render 单报告强依赖链未拆。

## 2026-12-12 第九百四十四批（发布包反馈闭包修复；八字侧同批见第八百一十八批）

- **问题**：`scripts/yi_liuyao.py --feedback` 从 `dev_tools.feedback_store` 延迟导入，而
  `devkit/build_release.py` 的排除面明确不含 `dev_tools/`；发布包里这条交互路径必崩。
  原反馈自检只验开发门库函数与两个 CLI，不验交付入口的闭包依赖，故全门长期全绿。
- **修复**：新增 `liuyao/scripts/feedback_store.py`（随 `scripts/` 打进发布包），提供
  `save_feedback` / `extract_yingqi_dates`；判定仍转调 `yishu_core.yingqi.judge_window`，
  不新增第二套窗口表、不参与调参。`yi_liuyao.py` 改从同目录模块导入。
- **门**：共享 `devkit/shared/check_case_isolation.py` 扩交付路径禁边——`scripts/**` 里
  `from dev_tools...` / `import dev_tools` / 动态导入均判红，负例自证由 2 处扩到 3 处；
  两科产物经 `sync_devkit.py --write` 重生成，[13] 全绿。`devkit/build_release.py`
  最小自检新增 `feedback_import_probe`（交付入口无 dev_tools 依赖且落盘器随包），
  负例⑫证明偷依赖会被抓；CI full 与 `scripts/ci_full.py` 接入 `build_release.py --selftest`。
- **测试**：新增 `liuyao/tests/feedback_delivery_test.py`（原生 pytest，临时目录落盘，内核口径命中），
  `python -m pytest -q liuyao/tests/feedback_delivery_test.py` 通过。

## 2026-12-01 第九百四十三批（版本择优台账＋对勘尺重写；八字侧同批见第八百一十七批）

- **六爻这边先要承认一件事**：四部有第二转录链的书里，**只有《火珠林》真能互校**。本批把这件事
  从「499 批一句『其余多抄本不具案例体、不可对拍』」变成逐部实测的登记：
  火珠林 98.6%/99.5%（同本，分歧段 6）；增删卜易 70.6%/88.9%（维基链是**节录**——它的内容 88.9%
  能在 dz 里逐字找到，而 dz 另有 29.4% 在维基里没有对应，分歧段 340）；卜筮正宗 0.0%/0.0%（比对的
  「1:95.5 篇幅悬殊」只是表象，同批追到根：**上游根本没数字化**）；黄金策 5.1%/22.0%、用字重叠
  74.5%（同字不同编排：白文 vs 含注本，是否同源**未定案**）。后三部按 `chain=fragment` 登记并
  各写 `single_chain_risk`，**爻辞与卦例引文只能以 dz 为准，禁止跨链拼接**。
- **旧尺子的两处静默错数**（与八字侧同一个器）：`{| … |}` 表格被当 `{{` 模板吞掉表后正文；
  `{{*|…}}`／`{{annotate|…}}` 注文被整段丢弃。六爻《增刪卜易》维基本用 `﹐﹕﹖` 小形标点、dz 本用
  全角 `，：？`，爻画一边 `′″`、一边 `⚊⚋ㄨ`——不剥标点与爻画，20 字片段几乎必含标点，覆盖率会被
  压到个位数（那是标点差异，不是版本差异）；两链字形体系还不同（dz 简体／维基繁體），本批经 zhconv
  折简后才可比，**此前任何按字形直接比对的结论都不成立**。
- **新尺子**：`devkit/shared/collate_editions.py`（单一真源 → `liuyao/dev_tools/` 分发产物）：
  单向 k-gram（k=20）覆盖率＋分歧段定位（`base_start`/`length`/`text`），丢弃的模板必须计数，
  底本为空直接 `ValueError`，zhconv 折简用私有区掩码护住「乾」（否则卦名被毁）。
- **新增台账** `data/sources/edition_register.json`（12 部／16 份底本，含各书的版本学注记：
  增删卜易取康熙二十九年成书后的康熙三十／乾隆五十年学耕堂本系统；卜筮正宗、黄金策的第二链为片段
  或白文，均已写明不足以校勘）＋ `policy` 四条择优准则。
- **新门 `[55]`**（`dev_tools/check_edition_register.py`）：每份 `data/sources/*.txt` 恰好登记一次、
  底本在盘且 provenance 齐备、dual/fragment 必有 references＋collation、single/fragment 必写
  `single_chain_risk`、`--recompute` 现场重算且与登记值差 >0.01 判红；12 类负例按各自理由判红。
- **第二链归因（同批续做，负例 12→17 类）**：那份 2741 字节的参照本不是「版本异文」，是**抓不出来**——
  provenance 的 `probe.verdict` 早记了四次独立探测的结论：维基文库《卜筮正宗》总页列出的 /卷01–/卷14
  全为 `missingtitle`，在盘只有总页＋/卷前，`--force` 重抓好多少次也不会变多。覆盖率 0.0 与
  「我们抓漏了」在读数上完全一样，所以 `dual`／`fragment` 新增必填 `ref_kind`
  （`digitized`／`not_digitized`／`excerpt`／`glyph_diff`）＋`ref_evidence`，门当场对账两条：
  ① 标 `digitized` 而任一方向覆盖率 <10% 直接判红（要修的是抓取）；② 标 `not_digitized` 必须在该参照本
  provenance 里找得到「未数字化／missingtitle」字样，否则只是一句没人核的自述。新增负例：第二链未归因／
  归因值非法／近乎空却标已数字化／未数字化无凭据／节录不写凭据。
- **同步与登记**：`devkit/MANIFEST.json` `files.shared` +2、`gate_ids` 记 `liuyao 55`；治理表 CURATED
  补两条（门 blocking、内核 tool），地图重生成、账台期望回挂（liuyao 102→104、blk 41→42）；
  跨科反向面（`bazi/tests/cross_disc_reverse_test.py`）补一份裁定：`check_edition_register.py` 的
  `bazi` 字面量只在 MIN_WORKS 计数表里，写调用只落本科登记件。
- **验证**：`liuyao/dev_tools/check.py` rc=0（全测面全过）；`[55]` 双跑 selftest（17 类）＋recompute 均绿；
  `sync_devkit --check` rc=0；liuyao golden 双指纹零漂移。
- **口径**：这些数是「两条链能否互相印证」，**不是**版本优劣分、**不是**预测准确率；真冲突率仍只
  《增删卜易》一本可测（185 批卦面 0/47、判词 1/37≈2.7%）。未改任何 expected／评分／分片，未动引擎推演。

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

## 2026-11-23 · checkpoint（干净克隆可复现性：共享死链门豁免面对齐）

> 配合本地 checkpoint 提交；本轮无编排批次号。八字条目见 `bazi/docs/CHANGELOG.md` 同日段。

- **改了什么**：随 `devkit/shared/check_doc_refs.py` 同步本科学产物——运行时目录豁免补
  `workspace/`；生成物豁免扩到全部 `data/cache/**.json`，并补裸文件名缓存／快照件
  （`eval_*.json`／`source_coverage.json`／`golden_*_before.json`）。只对齐 .gitignore
  已声明的派生物引用面，入库源码与判据阈值未动。
- **实测**：主仓 `liuyao/dev_tools/check.py --fast` rc=0；共享门 `--selftest` rc=0。

## 2026-11-22 第九百四十二批（批次 820：象层卦名表 64 键重排＋体用标签翻译）

> 编排批次 820（与八字批次 820 同轮；八字条目见 `bazi/docs/CHANGELOG.md` 第八百一十三批）。

- **改了什么**：
  - **卦名表键序重排**：`liuyao/data/trigram_symbolism.json#hexagram_names` 64 键按内核
    `hexagram_texts.HEXAGRAMS` 的 (上,下) 契约重排——修复前 48/64 行键序反置、1 行前缀错
    （`巽/震` 误作「雷风益」，归位「风雷益」）；修复后 64 卦不重不漏、0 错配；同文件
    `trigram_directions`／`trigram_symbolism` 两节逐字节未动。
  - **体用标签翻译**：`liuyao/scripts/trigram_symbolism.py` 新增 `TI_YONG_RELATION` 映射与
    `ti_yong_relation_label()`；`liuyao/scripts/xiang.py#build_ti_yong` 出块前经翻译函数
    把用卦视角码翻成体/用方向标签（生→用生体／被生→体生用／克→用克体／被克→体克用／
    比和→比和）；未知码原样返回，不臆造；`trigram_interpretation` 块原码保留（其渲染句已
    限定视角，自成口径）。
  - **实测对照**：before 本卦显示「泽风大过」（应为风泽中孚），`element_relation`「被克」与
    `body_use`「体克用」打脸；after 卦名归位、标签为「体克用」；64/64 组合体用标签与独立
    复算期望零不一致。
- **判据／读数**（2026-11-22 本机实跑）：
  - `python liuyao/dev_tools/check.py --fast` rc=0；`check.py`（不带旗标）rc=0，tune 97.9
    （n=20）／holdout 93.6（n=12）基线不跌，回归 19/19。
  - `python -m pytest tests/divergence_registry_test.py -q` rc=0，11 项全过；
    `python liuyao/dev_tools/golden.py verify` rc=0。
  - 指纹对照：机械 digest `bd64dffe1092bfff` **不变**（结构取值零漂移）；措辞 narrate digest
    `d17de4054c2bf2b3 → 733e2f64b48995ff`，6 条抽样静卦象段卦名归位（中孚／小过／蒙，
    各复合卦＋互卦），已 capture 归因入 `narrate_drift_log`。
- **判据／可比性**：**措辞层新旧不可比**——本次措辞变化是错误卦名被纠正（事实性归位），不是
  断语风格／判词调整；机械层零漂移，评分与 verdict 未受影响。未改 expected／案例库／评分
  口径／判据；未读 `data/cases/`；未改内核 `kernel/` 与两科 `core/` 生成物。
- **已知遗留**：F9 判定为呈现标签视角问题，五行生克内核、体用尊卑约定（下卦为体、上卦为用）
  均未改；新文件未入库。

## 2026-11-22 第九百四十一批（批次 818：open_conflict 五条裁决登记对齐）

> 编排批次 818。八字同批见 `bazi/docs/CHANGELOG.md` 第八百一十一批。

- **改了什么**：
  - 把 `data/rules/open_conflict.json` 中 OC001／OC004／OC005／OC006／OC007 的 `decision`
    文案对齐到 `data/rules/divergences.json` 对应条目 `status`：OC001／OC005／OC006 为
    `frozen_by_user`（已冻结·维持现状，815 批用户裁定结案），OC004／OC007 为
    `settled_by_engine`（已裁·维持引擎现状，OC007 保留官鬼@午）。原有不确定性说明保留；
    `id`／`category`／引文／`affected_fields` 未动。
  - OC003 保持 `部分实施（待确认）` 原样：指代二义（等确认 712 半项实施／等完整分轨拍板）
    登记层无法二选一，按口径诚实纪律 Keep open。
- **判据／读数**（2026-11-22 本机实跑）：
  - `python devkit/check_divergence_registry.py` rc=0；`--selftest` rc=0（十条内存负例全红）；
    `python devkit/build_school_index.py --check` rc=0；
    `python liuyao/tests/profile_selection_test.py` rc=0；
    `pytest liuyao/tests/divergence_registry_test.py` 11 passed、rc=0。
  - 对冲：`divergences.json` open=21／count=35／SHA256 `38A7BCD9…36E952D` 不变；
    `open_conflict.json` count=7 不变，SHA256 由 `B4210A98…7542AF` 变为
    `3C7A68D8…55BAAE`（仅五条 decision 文案改写，条目数与其余字段未动，属预期）。
- **判据／可比性**：本次仅登记层文案对齐，未动引擎行为、装卦取用、评分与 expected；
  读数口径未变，既有案例对齐分新旧可比。
- **已知遗留**：OC003 仍 open；21 条 divergences open 未决沿用在册状态。

## 2026-11-22 第九百四十批（批次 817：步帽实测与超时分级）

> 编排批次 817。八字同批见 `bazi/docs/CHANGELOG.md` 第八百一十批。

- **改了什么**：
  - `liuyao/dev_tools/check.py`：`run(cmd)` 补 `timeout: float = 60` 默认形参（此前无超时，
    子进程挂住会一直等）；新增模块级 `STEP_TIMEOUTS: dict[str, int] = {}`（817 实测全部步
    余量 ≥4.67×，暂无步放宽，表位保留）；包装器同款 `TimeoutExpired` 兜底判红点名，
    `gate_kit` 未动。
  - 串行 standalone 实测 62 步（AST 直接 Call 57 ＋动态展开 5）：无步需要新上调帽；最慢
    `check_cli_encoding.py` max 12.85s（余量 4.67×）。
  - 人为超时负例：包装器级探针 rc=1、墙钟 2.03s 截断；端到端 `--only feedback` rc=1、
    墙钟 2.28s，真实反馈链命令仍通过，仅探针步判红点名；探针与注入段已清理还原
    （`Compare-Object` 0 行差异）。
- **判据／读数**：
  - 817 回执登记：`--fast` 前后 rc=0（73.25s→71.13s）；本批复跑 `--fast` rc=0（61.1s）。
  - 不带 `--fast` 实测 rc=0（62.58s）：tune 97.9（n=20）／holdout 93.6（n=12）；
    [51] 13 个测试全过。
- **判据／可比性**：未改任何门判据、阈值、基线、expected、案例书载真值与引文逐字串；
  未跳过／降级／合入任何门；两科之间无新增 import 或跨科写。读数口径未变，新旧可比。
- **已知遗留**：`STEP_TIMEOUTS` 空表待后续实测超帽再登记；夹具 analyze 测量 rc=2 为独立
  临时目录伪影，门内联跑两模式均绿，非缺陷。

## 2026-11-22 第九百三十九批（批次 814：测试与契约同源——键面零差异＋四条修绿）

> 编排批次 814（本条按入库顺序编号，实施时间早于 816）。八字同批见 `bazi/docs/CHANGELOG.md`
> 第八百零九批。

- **改了什么**：
  - **契约键面对拍**：六爻 chart 7 键／analyze 19 键，对 `data/rules/layer_contract.json`
    `stages.<seg>.allowed` 逐键相符，extra／missing／required 全空；审计文档键数改两段式口径
    （analyze 19/19，当时 16/16，797–803 批口径）。
  - 四条修绿中 F1／F2／F5 落八字侧（见 809 批）；六爻侧本批核对键面与契约相符，未改 allowed 清单。
- **判据／读数**（2026-11-22 归档复核）：
  - 六爻 `python liuyao/dev_tools/check.py --fast` rc=0。
  - 三级评测对拍：六爻 n=441、L1 strict 80.1%、不一致 0（指纹 `877A2A41…A7D8B90`，814 登记值）；
    八字 n=359、L1 100.0%、不一致 0（指纹 `0A3FB033…DE1AEF9`）。
  - 根 pytest 168 passed／2 failed，残留两红唯一根因＝三份规则 JSON 未入库（同 809 批）。
- **判据／可比性**：未改 expected／案例／评分／契约 allowed 清单；读数口径未变，新旧可比。
- **已知遗留**：三份规则 JSON 入库留提交环节；根文档门误报已由主控本日修复（同 809 批注）。

## 2026-11-21 第九百三十八批（批次 816 收口：chart 入参矛盾显式拒绝）

> 编排批次 816。八字同批见 `bazi/docs/CHANGELOG.md` 第八百零八批。

- **改了什么**：
  - **G7 两条残留修复**（`liuyao/scripts/chart.py`）：① `--mode manual` 缺 `--yao`：HEAD 裸抛
    `AttributeError`（rc=1 栈回溯），现入口一致性校验显式 `ValueError`，落到 `main` 既有 `_fail`
    路径 rc=2、纯中文报错「--mode manual 需要 --yao "v1,...,v6"（初爻至上爻）」；② coin/time/number
    模式给 `--yao`：HEAD 静默忽略 rc=0，现显式拒绝 rc=2「--yao 只在 --mode manual 下生效；
    coin/time/number 模式请去掉 --yao」。选 rc=2 而非 warning：矛盾入参被静默吞掉会让调用方误以为
    手动爻值被采用；warning 不阻断，矛盾仍流向下游出盘。
  - **G5 同构核对**：六爻侧无写点登记门与写点参考文档（第九百二十九批裁定），本批不新设；八字侧
    写点逐行比对门见第八百零八批。证据脚本落点、语料变体登记、`[42]` `optional_raw` 缺失跳过均为
    共享／八字侧件，详见 808 批。
- **判据／读数**（2026-11-21 本机实跑，前后对照）：

| 调用方式 | HEAD 旧行为 | 现行为 |
|---|---|---|
| `--mode coin`（无 yao，合法） | rc=0 摇卦 | rc=0 摇卦，未受影响 |
| `--mode time --datetime …`（合法） | rc=0 | rc=0，未受影响 |
| `--mode manual --yao 7,8,9,7,6,8`（合法） | rc=0 | rc=0，未受影响 |
| `--mode manual`（缺 `--yao`） | **rc=1**，AttributeError 裸栈回溯 | **rc=2**，纯中文报错，无栈回溯 |
| `--mode coin --yao 7,8,9,7,6,8`（矛盾） | **rc=0，静默忽略** `--yao` | **rc=2**，显式拒绝 |
| `--mode time --datetime … --yao …`（矛盾） | rc=0 静默忽略 | **rc=2**，显式拒绝 |
| `--mode manual --yao 7,8`（坏爻值，既有路径） | rc=2 中文报错 | rc=2，既有路径未动 |
| `--help` | rc=0 | rc=0 |

- **判据／可比性**：只加入参一致性拒绝，未动起卦算法、装卦、评分与 expected；既有合法组合
  （coin 默认摇卦、time 时间起卦、number 三数、manual 六爻值）行为不变。G12 无参兜底口径变更声明
  （HEAD 无参 rc=0 静默回落当前时刻 → 现 rc=2 显式拒绝；旧依赖兜底的调用方式不可比）在八字 808 批
  登记；六爻无参仍默认 coin 起卦，本批未改该兜底。
- **已知遗留**：新文件未入库。
