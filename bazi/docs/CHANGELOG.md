## 2026-12-14 · 第八百二十六批（好用化五条：一键初始化／缺性别告警／摘要视图／六爻文档门／版本与旗标）

> 仓级可用性批，**不触推演判据与评分**（六爻侧同批见第九百五十二批）。两科金标准指纹
> 零漂移（机械 `7f00f74111c91424`／措辞 `36c6207f753d6128`；六爻 `bd64dffe1092bfff`／
> `1da56f36c9dff8f5`）。本批全部来自 2026-12-14 对「能用→好用」差距的实测，逐条有复现。

- **① 全新克隆跑不起来（P0）**：实测 `git clone` 后跑 README 首屏第一条命令必然
  `No such file or directory`——`workspace/` 被 `/workspace/` 锚定忽略（`git ls-files
  workspace` 为 0 条），`dist/` 同样不入库，而初始化步骤只写在 `runtime_template/README.md`
  里、主 README 一字未提，全仓也没有任何 init/install 脚本。
  - 新增 **`bin/yi-init.py`**：模板→workspace（已有文件不覆盖、用户配置保留）＋构建
    dist/＋原子安装两科技能包；`--check` 只体检、`--rebuild` 强制重建、`--selftest` 五类
    负例（骨架／幂等／配置保留／技能包缺失／空 dist）。
  - **顺带修掉一个幂等性缺陷**：初版「dist 已完整则跳过构建」只看文件在不在，改了源码后
    重跑 `yi-init` 仍跳过构建 → 装进 L3 的还是旧代码（实测 `_brief_basis` 改了不生效，
    排查会误以为改错文件）。新增 `dist_is_stale()`：任一进包文件比 dist 同名件新即判 stale
    并重建，`--check` 也报。**幂等 ≠ 陈旧也跳过**。
  - README 首屏加「先初始化」一节；`docs/DESIGN-2026-12-RESTRUCTURE.md` 里两处
    `bin/yi.py` 的死路径改回 `workspace/bin/yi.py`（根 docs 活引用门当场抓到）。
- **② 缺性别 → 大运静默消失（P0）**：实测不给 `--gender` 时 `dayun` 为 0 条，而
  `warnings` 里只有一条与性别无关的书源告警，报告正文完全没提——读者会以为此人无大运。
  这违反本仓「未知输入不伪造、按受限读法标注」的同一条纪律。
  - 新告警码 `DAYUN_SKIPPED_NO_GENDER`（severity=caution，登记 `data/rules/warnings.json`），
    `analyze` 在 `dayun` 为空且无性别时发出；
  - `narrate` 正文同步说明「本次未排大运」＋原因＋「四柱/十神/强弱/格局/调候/流年不受影响」
    ＋「补 `--gender` 重跑即得」——JSON 给机器、正文给读者，同一判据两处呈现。
- **③ 摘要视图比默认视图还长（P1）**：实测 summary 4078B > default 1947B。原因是
  summary 把 `verdicts[].basis` 整串照抄，而 basis 常含上百字古籍原文引证。
  - 新增 `_brief_basis()`：切掉书证引证段（`——《`/`——「` 起）、取首句、超 42 字截断；
    summary 降到 2063B。长引文归 evidence 视图（9301B）。
  - **格局主次显式化**：同一盘 summary 里「格局：伤官格」与「从官杀·真从」并列，读者
    不知信哪个。改用既有 `_pattern_layers()`：正格为主、从格/化格标「备参」或
    「（引擎标为未定论，按正格论）」。
  - 缺性别时 summary 的「大运」行由「不可用」改为「**未排**（缺性别…补 `--gender` 即得）」。
- **④ L3 报告每份都印「书源版本 unknown」（P2）**：发布包按设计不含 `data/sources`
  （`build_release.py` 排除面：「古籍底本原始件，运行链不直接读取」），但旧口径把
  「目录整体缺席」与「目录在却读不了」混成同一条 `unknown` 告警——于是每份报告尾部都写着
  unknown 加一条 notice，读者以为软件坏了。
  - `sources_revision()` 分开两态：**缺席 → `not-shipped`（无告警）**；存在但读不了 →
    仍记 `unknown:` ＋ `SOURCES_REVISION_UNKNOWN`（真故障）。两科同改。
  - 实测：L3 报告尾部变为 `liuyao.sources@not-shipped` 且零告警；源码环境仍算真哈希
    （`bazi.sources@e9fda38cd54b`／`liuyao.sources@58d57be4b68a`）。
- **⑤ 版本与旗标（P2）**：`--version` 此前 rc=2（argparse 无此参数）；跨科旗标静默接受
  （`liuyao --gender 男` rc=0、旗标被丢弃）。
  - `--version`：印 `dist/VERSION`＋技能包 revision＋规则集版本三个口径（只印一个会让人
    以为三者同源）。
  - 跨科旗标显式拒绝 rc=2 并列出旗标与用途；判据看**原始 argv**（`_flags_given`），
    不看 argparse 解析结果——带默认值的 `--calendar`（默认 solar）按「值非 None」判会把
    每个 liuyao 调用都误判成给了旗标（首版即踩到）。
- **判据／读数**（2026-12-14 本机实跑）：`python -m pytest` **172 passed**；
  `bin/yi-init.py --check` rc=0；全新克隆 → `yi-init` → 两科 rc=0；两科 `check.py --fast`
  rc=0；两科 golden 零漂移；三层门 `--full`、根 docs 门（full）、scratch/仓库预算/
  智能体契约/书证同步/kernel 同步/devkit 同步/发布闭包门全 rc=0。
- **不做**：不改评分权重、expected、split、判词文案；不动 `engine/`。

## 2026-12-13 · 第八百二十五批（R3 尾项：入口文档瘦身＋设计稿入库）

> 仓级文档批，**不触推演判据与评分**（六爻侧同批见第九百五十批）。

- **改了什么**：
  - `bazi/README.md` **39,875 → 4,912 字节**（240 → 约 60 行）：179 行 references 逐条摘要
    整表迁入 `bazi/docs/REFERENCES-CATALOG.md`（69KB）。README 只留**主题索引指针**＋
    6 条最常问的入口（`api_spec`／`doc_index`／六亲宫位／疾病体质／前世验盘／判准可比性）。
  - **为什么迁到 `docs/` 而不是 `references/`**：`check_source_readings` 扫
    `references/*.md` 全文，会把摘要里的「源L」当成待回验引文——把目录表放进去等于
    给书证门制造 179 行假靶子。`docs/` 是流程/记录区，不在该书证门扫描面。
  - **判据同步改**（`tests/references_index_test.py`）：入口侧由「README ＝ 实存」改为
    「README ∪ 目录文件 ＝ 实存」，并新增「目录文件必须贡献引用」一条（防目录被清空后
    只剩 README 6 条还判绿）。负例①的取样改为「目录 − README 差集」，否则删掉一条
    仍被 README 覆盖的行测不出东西——**首跑即踩到，已修**。
  - `tests/bridge_untracked_ledger_test.py`：上一批（1dd6e47）入库的 8 份原生 pytest
    由 `PENDING_UNTRACKED` 回挂到 `SHIPPED_AT_CHECKPOINT`（登记回挂，不是放宽期望）。
- **设计稿入库**：`scratch/design-yi-restructure-2026-12.md` →
  `docs/DESIGN-2026-12-RESTRUCTURE.md`，并把悬空引用（`library/dispositions/ledger.json`
  尚未建、`mine_*/fetch_*` 尚未迁）按实改为「规划中」，删掉 R1 移动的重复表行。
- **判据／读数**（2026-12-13 本机实跑）：`python -m pytest` 全绿；两科 `check.py --fast`
  rc=0；`references_index_test` 正例＋四负例全绿；`docs_artifacts_test` 7 文件全入库；
  `readme_reconcile` 21 项一致；`entry_docs_test` 真跑四 split 读数不变
  （tune 95.1% n=61／holdout 98.9% n=298／all 98.3% n=359）。
- **不做**：不动六爻 README（其 references 表仅 16 行、共 24 份，已足够精简，无可迁）；
  不动 `bazi/SKILL.md`（753 批已改链式登记，只指向索引）。

## 2026-12-13 · 第八百二十四批（R1 移动＋R2 阅读流水线＋R3 智能体门＋R4 性能多端）

> 仓级架构批，**不触两科推演判据与评分**（六爻侧同批见第九百五十批）。承接 823 批
> 的加法面，本批把「真源上收、阅读试点、智能体门、性能多端」四件事做完并全绿。

- **R1 移动（真源上收）**：
  - 81 份在册书证从两科 `data/sources/` **复制**上收 `library/books/<科>/`（字节一致，
    含 9 份历史入库 wikitext 参照链＋provenance＋edition_register）；
  - `library/sync_library.py` 改为**同步器**（同 `kernel/sync_kernel.py` 范式）：
    `--write` 分发真源→两科 `data/sources/`、`--check` 字节比对（CRLF 归一化）、
    `--selftest` 三类负例；实跑 81 件逐字节一致。
  - `registry.json` 增 `truth_path` 字段；两科 `data/sources/` 自此为**生成物**，
    手改即被判红。gitignore 抓取件（非在册 wikitext、meta.json、collation/）不在同步器
    视野内——它们是原始抓取产物，不是真源分发件。
  - **tzdata 刻意不去重**：`STANDALONE_DATA_DIRS` 要求两科各自可拷走运行，缺
    `runtime_tz` 会静默降级到系统时区库；理由已登记 `library/README.md`。
- **R2 阅读流水线（试点）**：
  - `library/reading/prepare.py`：定界器——按卷/章切块，锚点 `Bxxx#Jxx-Cxx-Pxxxx`，
    产 manifest＋parents.jsonl＋manifest.sha256 侧车；《增删卜易》实跑 127 章 / 3365 段
    （正文起 L177，跳过 TOC）。
  - `library/reading/schema/yi-reading.schema.json`：`yi-reading/1` 信封（与 FunnelRead 1.3
    同名同义）；`library/reading/verify.py` 四门（锚点存在性/引文逐字/章节处置/案例隔离）
    ＋骨架校验，六类负例自证。
  - **试点资产** `library/reading/pilot/B001/`：读《增删卜易》六神章第十八（J01-C017），
    6 条主张（含 2 条案例卡、1 条规则卡：六神不单独定吉凶），127 章处置完整
    （1 read_cited ＋ 126 not_read 带理由）。`verify.py` 实跑全绿；
    真盘负例（改一字「吉→祥」）被逐字门当场判红。
- **R3 智能体解耦门**：`devkit/check_agents_contract.py`——AST 扫描对拍 `protocol/agents.json`
  声明与实际行为：reader 不触案例库、engine 交付路径不触案例库、gate 不写 L1 真源、
  声明面自洽、0 结果判红；五类负例自证＋真盘探针（塞 `bazi/data/cases/...` 字面量）
  当场判红。
- **R4 性能与多端**：
  - `workspace/bin/yi.py --inproc`：四段在本进程内依次跑（四段仍只经 JSON 信封传递）；
    实测 **0.83s → 0.41s（2.2×）**。
    **落地位置更正**：`workspace/` 被根 `.gitignore` 锚定（`/workspace/`），故实现写在
    **受跟踪的 `runtime_template/bin/yi.py`**（L3 骨架唯一真源）再复制到运行区；
    直接改 `workspace/` 不会入库。
  - `scripts/lineage.py`（六爻侧同批）：`engine_revision` 的 git 结果按「引擎面 stat
    签名」跨进程缓存——签名不变即复用，省掉整条 git 子进程（实测 100–133ms → 1.5ms）；
    签名变即重新问 git，不把旧脏净读数当新读数。
  - `workspace/bin/yi.py --serve`：零依赖只读预览（127.0.0.1，`--port` 可指定）；
    端到端实测三路由 200；**裸 socket 穿越探针**（绕过客户端 URL 规范化）
    `/out/../../../AGENTS.md`、`/out/../../../../AGENTS.md`、`/logs/../config/local.json`
    均 **403**。
  - `workspace/bin/bench.py`＋`devkit/check_repo_budget.py`：体积/依赖/性能三判据门。
    **性能预算按实测定标 0.45s**（原设计稿 0.35s 是未实测的估计值，实测达不到；
    按 AGENTS §六.6 改为实测定标并写明构成：启动 0.05 ＋ 导入 0.16 ＋ 计算 0.20）。
- **判据／读数**（2026-12-13 本机实跑）：`python -m pytest` **172 passed**；
  两科 `check.py --fast` rc=0；三层门 `--full` rc=0；根 docs 门 rc=0；
  发布闭包 `--check` rc=0；书证许可门 rc=0（40 份）；注册面门 rc=0；
  新增四门（scratch 预算/仓库预算/智能体契约/书证同步）全绿。
- **不做**：不改两科 `engine/`、评分权重、expected、split；不删 `data/sources/`
  原件（本批是**复制上收**，原件保留为生成物基线）；tzdata 不去重（理由已登记）。

## 2026-12-13 · 第八百二十三批（R1 加法：library/ 书证登记册＋对账门＋阅读契约＋protocol/ 智能体解耦面）

> 仓级架构批，**不触两科代码与推演读数**（六爻侧同批见第九百四十九批）。本批立
> library/ 第 4 真源区与 protocol/ 解耦声明面，**不移动**两科 `data/sources/` 真源
> （移动批待 owner 确认，设计稿 §十.2）。重组总设计见 `scratch/design-yi-restructure-2026-12.md`。

- **新增（仓级，全部加法）**：
  - `library/books/registry.json`（schema `yi-library-books/1`）：从两科 `data/sources`
    实扫生成，40 条底本（含 dz 校订件＋wikitext 参照链）逐条登记 sha256/bytes/subject/kind；
    跨科重复件 `yiin_dz.dz.txt`/`yimao_dz.dz.txt` 实测字节一致，登记于
    `cross_subject_duplicates`。真源仍在各科 `data/sources`，本册是对账登记面。
  - `library/sync_library.py`（--check/--selftest）：登记册↔盘面逐字段对账＋跨科重复件
    字节一致门；四类负例（sha篡改/幽灵/跨科漂移/空集）自证通过；实盘 rc=0。
  - `CONTRACT-READING.md`（根文书）：阅读五步契约（定界/萃取/合并/分层/校验），
    schema `yi-reading/1` 字段与 FunnelRead 1.3 对齐互认；六态章节处置；三级证据阶梯
    （engineering/independent_model/external）；四类卡片（quote/rule/case/concept）。
    R2 批阅读流水线的判据前置。
  - `protocol/agents.json`（schema `yi-agents/1`）＋ `protocol/README.md`：四类 agent
    （reader/engine/gate/review）能力清单（输入/输出/禁触/信封）；agent 间只经 JSON 信封/
    门禁退出码/登记台账通信。R3 批落地 check_agents_contract 声明-行为一致门。
  - `library/README.md`：第 4 真源区定位与三真源同范式说明。
- **判据／读数**（2026-12-13 本机实跑）：三层门 `--full` rc=0；根 docs 门 rc=0；
  scratch 预算门 rc=0；发布闭包门 `--check` rc=0（missing 0）；library 对账门 rc=0。
- **不做**：不动两科 `data/`、`engine/`、评分与 expected；不移动 `data/sources`
  （638 处引用面待 owner 确认移动批）；protocol/ 只立声明不接运行时。

## 2026-12-13 · 第八百二十二批（R0 治理：scratch 7 天窗清扫＋滚动预算门＋个人项目租户区＋重组设计稿）

> 仓级治理批，**不触两科代码与推演读数**（六爻侧同批见第九百四十八批）。本批把
> 「scratch 是临时的」从纪律变成机器判据，并给个人项目立租户面。重组总设计见
> `scratch/design-yi-restructure-2026-12.md`（R0–R4 分批路线）。

- **改了什么（仓级）**：
  - `scratch/` 按 7 天窗清扫：12,478 件 / 307.5MB 删除（含 venv 抓取件、探针、门禁日志、
    批次工作区），快照与补记登记于 `workspace/archive/2026-12/scratch-sweep-2026-12-13.json`
    与 `-NOTES.md`（补记如实登记 2 件非临时件误入窗口：`edition-2026-12/collation.json`
    可由门 [50] `--recompute` 现场重生，`gen_register.py` 的产物已入库为真源，无数据损失）。
    清扫后 scratch 余 15 件 / 0.65MB。
  - 新门 `devkit/check_scratch_budget.py`（--selftest 负例自证通过）：件数 ≤200、字节
    ≤10MB、年龄 ≤30 天三判据；实盘 rc=0。
  - L3 新增 `workspace/projects/`（个人项目租户区）：`_index.json`（schema
    `yi-projects-index/1`，登记 3 项——本重组工程、FunnelRead 外部仓锚点、桌面学习资料
    索引；外部路径一律 `__user__` 占位）＋ README（四步处理流程与边界衔接）。
    外部仓与资料只登记锚点不搬迁原件；与两科 `data/cases/` 隔离铁律互不影响。
  - `workspace/archive/2026-12/` 增 `batch-notes/`（1 份批次工作脚本可逆归档）。
- **为什么是问题**：scratch 实测 12,493 件 / 308MB（11 月批次残留混居），L1 被过程残留
  污染；个人项目（外部精读仓、学习资料）此前无登记位。三层门 `--full` 复跑 rc=0。
- **不做**：不动两科 `data/`、`engine/`、评分与 expected；design 稿属 gitignore 的
  scratch，不入库（AGENTS §三「一次性脚本放 scratch/」），其结论以本条与后续批次登记为准。

## 2026-12-12 · 第八百二十一批（全局审计整改一：失败不静默、血缘覆盖实际规则、DST 钟面歧义显形）

> 六爻侧同批见第九百四十七批。本批只改「失败处理／版本血缘／时间口径显形」，
> **不改评分权重、expected、split 与判词文案**；两科金标准指纹零漂移。

- **改了什么**：
  - `scripts/chart.py`：删掉神煞与命身宫的 `except Exception: []/{}` 兜底。旧写法把任何
    计算失败伪装成「没有神煞／没有命宫」，读者分不清「无」与「算崩」（AGENTS.md §一.1
    「失败不得手动替代」）。现在异常向上抛，由 CLI 报错退出。
  - `scripts/bazi_factors/dayun.py`：删掉求交节失败的 `except Exception: years_decimal = 3.0`。
    3.0 只是**缺出生时刻**（受限读法）的占位起运岁；有出生时刻而算崩时回落同一个常数、
    照常输出 8 步大运，等于用占位读数冒充实算。现在直接抛。
  - `scripts/lineage.py`：① `rule_set_version` 扩面到**引擎实际消费的规则面**——
    新增 `RULE_GLOBS`（`data/rules/**/*.json` ＋ `data/*.json` 顶层判词／叙述模板／取象表），
    此前改 `data/verdicts.json` 不动版本号；② `engine_revision` 在引擎源码面
    （`ENGINE_PATHS`＝本科 scripts/core ＋ `kernel/`）有未提交改动时加 `-dirty`，
    脏净判不了时记 `unknown:worktree-state-unknown` 并发 `ENGINE_REVISION_UNKNOWN`，
    不谎称干净；③ 规则面为 0 份文件时抛错（0 结果 ≠ 通过）。
  - `scripts/time_tz.py`：新增 `wall_fold_state()`（PEP 495 fold=0/1 对比）判 DST 切换处的
    钟面歧义——回拨时**重复出现两次**（repeated）、拨快时**在当地不存在**（nonexistent）；
    `resolve_wall_pair()`／`normalize_to_beijing()` 随结果带 `fold_state`。
    `scripts/chart.py` 把它写进 `time_base.dst_fold`（两候选）并发新告警
    `dst_wall_ambiguous`（已登记 `data/rules/warnings.json`，severity=caution）。
    **柱位口径不变**：仍取 fold=0，只是不再静默取一边；无歧义不产该块。
  - 契约与文档同批：根 `CONTRACT.md` §四-quinqu（规则面／dirty 口径）、§四-sexies
    （`dst_fold` 与新告警）、§四-ter（时区条款两科通用的更正）；`references/api_spec.md`
    元数据面与时区双轴节同步。
- **新增测试**（原生 pytest，不入桥接清单）：
  - `tests/fail_loud_delivery_test.py`（6 例）：注入异常证明神煞／命身宫／顺逆大运求交节
    失败都会抛；正例证明正常路径仍有读数；缺出生时刻仍走**有标记的**占位读法。
  - `tests/lineage_coverage_test.py`（8 例）：规则面含判词册、内容变化即换版本号、
    空面判错、dirty／clean／判不了三态、lineage 仍三键。
  - `tests/dst_fold_test.py`（8 例）：纽约 2023-11-05 01:30（重复）与 2023-03-12 02:30
    （不存在）经**正式 CLI 路径**产出告警与两候选；无歧义路径不产 `dst_fold`。
- **判据／读数**（2026-12-12 本机实跑）：
  - `dev_tools/golden.py verify`：40 例，机械 `7f00f74111c91424`／措辞 `36c6207f753d6128`，
    **与基线一致，零漂移**。
  - `eval/evaluate.py --split tune`：strict **95.1%**（n=61）；`--split holdout`：strict
    **98.9%**（n=298）。两值与 `dev_tools/check.py` 的 `BASELINE` 逐项持平，无回归。
  - `dev_tools/check.py --fast` rc=0；`check_warnings_lineage.py` rc=0（码表 8 条）；
    `check_layer_contract.py` rc=0。
- **口径可比性**：`rule_set_version` 与 `engine_revision` 的**取值口径已变**
  （规则面扩面＋dirty 后缀），**新旧版本号不可比**（AGENTS.md §四.4）；对齐分、权重、
  expected、判词与指纹口径一律未动，故分数与指纹仍可比。
- **同批·第二批（交付面与文档，2026-12-12 续）**：
  - `devkit/build_release.py` 的发布说明原写「当前不支持农历输入」，与八字已支持农历的事实
    不符（AGENTS.md §六.3），改为如实分科表述（八字支持农历/真太阳时，六爻只按公历）。
  - `kernel/sync_kernel.py --standalone` 补齐运行必需 data 子目录：新增 `STANDALONE_DATA_DIRS`
    （rules/golden/ontology/lunar/solar_terms/runtime_tz）。此前缺 `solar_terms` 会让导出包
    全年份回退 Meeus 近似、缺 `runtime_tz` 会改用系统时区库——都是**静默降级**不是报错。
    清单与发布闭包 `INCLUDED_DIRS` 由新测试逐项对拍。
  - Python 版本口径统一：README 由「3.13」改为「3.12–3.14（CI 两端各跑一遍；本机实测 3.14.7）」，
    `.github/workflows/ci.yml` 快档加 `python-version: ["3.12","3.14"]` 矩阵（fail-fast:false）。
  - 新增 `tests/standalone_export_test.py`（3 例）：导出清单 ⊇ 发布闭包 data/*；真导出到临时目录后
    运行必需子目录逐个在包内；包内 `chart.py --help` rc=0。
  - 台账同批回挂：`bridge_untracked_ledger_test.PENDING_UNTRACKED` 逐条登记新测试；
    `selftest_face_test.NO_SELFTEST_N` 92→96（按磁盘实测，非门测试）；
    `scripts_entrypoints_test` 把 `lineage` 从零 import 壳改登记为兄弟辅助库（本批起有测试入边）。
  - CHANGELOG 滑窗按 15 条口径滚出第八百零六批至历史索引。
- **同批·账台与性能（2026-12-12 续）**：
  - `engine_revision` 两次 git 子进程合并为一次 `git status --porcelain=v2 --branch -uno`，
    实测 96ms→33ms（冷 analyze 路径省一次进程启动）；判据与 `-dirty` 语义不变。
  - 六爻账台 `readout_ledger.py` 同批回挂三项并修一处「缓存热即假分家」的探针缺陷，
    逐条归因见 `liuyao/docs/CHANGELOG.md` 第九百四十七批。
- **同批·两处既有门禁缺陷修复（2026-12-13 续）**：
  - `devkit/check_three_layers.py`：L3↔L2 字节对拍把 `data/cache/` 运行态派生件当成
    「L2 未登记件」——跑过一次 `yi.py` 后 `liuyao/data/cache/lineage_cache.json` 落盘，
    本门即判红（本批实测）。现按**目录前缀**豁免 `data/cache/`（全仓声明的可重生产物区），
    并补两条自证：正例豁免该目录、负例仍抓 `data/` 顶层同名野文件（豁免不放大成「凡 cache 皆免」）。
    实测 `--full` 与 `--selftest` 均 rc=0。
  - `bazi/references/book_coverage.md`：台账与现场实算不符（滴天髓 wikitext 被引行 25≠27、
    精确引 21≠27、覆盖 4.22≠4.56，另加自动小结）。该表是工具生成件，按其自身指示
    `book_coverage.py --write` 重写（**未手改任何数字**），复跑 `--reconcile` 逐格相符
    （24 份底本、扫描 539 份文件）。此项在 HEAD 干净 worktree 上同样判红，属既有欠账。
- **同批·候选池 5 项红转绿（2026-12-13，真实修复非改期望）**：
  - **判卷复验口径归正**（`dev_tools/open_candidate_pools.py`）：旧实现拿**现场引擎重算**
    去比历史开卷记录，于是引擎每演进一次（2026-11-24 交节 instant 口径、11-25 规则链修复批）
    历史开卷就判红——把合法演进当成「判卷被改写」。现按 542/546 批
    `open_yilin_candidates.check_open` 已确立的范式改为校验**痕迹自洽**：
    `result_sha` 须覆盖**记录**逐例行、ID/顺序与候选池对齐、冻结指标未被偷换、
    `open_count==1`、n<30 无率值、状态同步；现场重算差异由新增 `drift_notes()` 作
    **NOTE 归因**（点名开卷 commit 与现场 HEAD、列出漂移案例），不判红、更不回写记录。
    实测：神峰池 3 例（SFC073/105/108）现场读数与开卷时（c5a0789）不同，如实披露。
    原有 5 项自证（1 正例＋4 负例）仍全过。
  - **开卷后入册的重叠改为具名登记**：769 批把 SF001–SF005 正式入册后，神峰候选池
    SFC001/007/011/032/067 与在册同四柱（另 SFC052 与 ZC021 同四柱），旧口径直接判红。
    已开卷池的成员与 append-only 判卷记录绑定，**剔案会改写历史**，故改为：
    ① `mine_dts_candidates.enrolled_index()` 新增「四柱 → (在册 id, 出处)」索引；
    ② 挖掘器对**已开卷池既有成员**保留不动并生成 `enrolled_after_open` 声明，池外新案仍按原口径去重；
    ③ 复验器要求重叠**必须具名且属实**（case_id／file 与在册逐一对上），未登记或指错即红；
    ④ 池内 6 案按同一形态**只追加**该声明字段——`open_result` 与 `result_sha`
    （`9e138af337f9b5b5`）逐字节未动，157 案成员与 17 项 excluded 均未变；
    ⑤ `--write` 对已开卷池**拒绝覆盖**（旧实现会抹掉判卷记录）。
    复验器新增 3 类负例（撤声明／指错案／缺理由），selftest 由 14 类增至 **17 类全红**。
  - 判据/读数：`mine_shenfeng_candidates --check`、`verify_shenfeng_candidates`、
    `open_candidate_pools --verify` 均 rc=0；金标准与对齐分未动（本批不碰引擎判读）。
- **已知遗留**：`data/lunar`／`data/solar_terms` 等历法底表不计入规则面（它们是历法数据、
  不是判词规则），其变更由 `sources_revision` 与历法金标门负责；本批不改该分工。

## 2026-12-12 · 第八百二十批（八字门控并行化＋CI 结构测试对齐；六爻侧同批见第九百四十六批）

> 编排批次；六爻侧同批见第九百四十六批（六爻门控并行化＋分析血缘磁盘缓存）。

- **改了什么**：
  - `bazi/dev_tools/check.py`：各只读 `--selftest`／`--check` 门由顺序子进程改为「守护线程异步预计算＋`run()` 记忆化」——先并发跑只读门子进程并缓存 `(rc,out)`，主流程推进到该门时命中缓存直接取；有依赖的 prelude（chart→analyze→narrate）、写盘门（[50] --recompute）、[8] 语料接线、[43] 四库重算、[46] 全测面保持原序。编码证人（ENC_WITNESS）仍在 `run()` 主线程原序计算，`_Tee`／`_crash_dump`／`STEP_TIMEOUTS`／`--fast`／`--full`／`--raise` 全部保留。设计为**纯优化缓存**：未命中回退现场起子进程，行为与串行逐字等价。
  - 既有 CI 结构测试适配第九百四十五批声明式入口（`scripts/ci_fast.py`／`ci_full.py` 的 Step.argv）：`devtools_mount_test`／`ci_surface_test` 增读 Step 目标；`flag_registration_test` 增登并行化后不可静态追踪的调用（DYNAMIC 附理由）；`liuyao_guard_parity_test` 行数登记 1205→1298。
  - 7 个 bazi main-style 测试补 UTF-8 stdout/stderr 守卫（cp936 下打印 `⇒` 等非 GBK 符号会崩，AGENTS §四.9）。
  - `bazi/eval/evaluate.py`：引擎输出加**内容寻址缓存**（与六爻侧同构）——键＝git 状态（HEAD＋diff＋status）＋ids，任何改动即失效、绝不返回陈旧分；只缓存 engine_out（打分每次重算），落 `data/cache/engine_cache/`（整目录 gitignore、清掉即重生）。同批登记 `cache_artifacts_test` 的 `engine_cache` 子目录（ALLOWED_DIRS）与 `write_sites_test` 的 evaluate.py 新增写点（+2 行）。
- **判据／读数**（2026-12-12 本机实跑）：
  - bazi `check.py --fast` 46 s → ≈17 s（≈2.7×），完整 46→16 s（≈2.9×）；判据行多重集（归一化随机 temp/pid）与串行逐条一致；golden 机械 `7f00f74111c91424`／措辞 `36c6207f753d6128` 不变。
  - `bazi/tests/write_sites_test.py` rc=0（45 写方／98 行写操作与登记逐项相符——重构仅改缩进/封装，写操作行 `strip()` 指纹不变）。
- **判据／可比性**：评分权重、expected、split、N/A 口径、对齐分与门判据一律未动；本批只改调度与测试面。
- **已知遗留**：声明式 CI（`ci_common.py`／`ci_fast.py`／`ci_full.py`／`ci.yml`）在第九百四十五批引入（未提交），本批只补其结构测试对齐与 bazi 门并行，不改其编排逻辑。

## 2026-12-12 · 第八百一十九批（门控吞吐优化；六爻侧同批见第九百四十五批）

- 与六爻同批的吞吐优化：CI 编排加有界并行与内容寻址缓存；缓存键纳入 `git diff --binary HEAD`
  与工作树/untracked 摘要，改动 tracked 文件必定 miss；缓存异常 fail-open 重跑，不成为事实源。
- `devkit/shared/check_cli_encoding.py` 的 `--help` 探针有界并行（4 workers、保序），两科产物经
  `sync_devkit.py --write` 重生成；判据/豁免/负例自证未放宽。实测八字 CLI 编码门 25.81→11.41s。
- `bazi/eval/evaluate.py` 的逐例 `chart→analyze` 改 spawn 进程池有界并行（≤4，≤1 例串行），
  输出 cases/errors 顺序与结构不变；3 例新旧逐字段对拍一致。未改 expected、评分口径或案例数据。
- 冷启动全量目标为 2–4×；100× 仅在输入未变的 warm 重复验证且 >99% 步骤缓存命中时成立，
  不得转述为现实预测能力或古籍对齐分提升。

## 2026-12-12 · 第八百一十八批（共享门扩展；六爻侧同批见第九百四十四批）

- 共享门禁 `check_case_isolation.py` 增「交付路径不得依赖 dev_tools/」禁边：发布构建器
  明确排除 `dev_tools/`，两科 `scripts/**` 不得从该目录取运行时实现；负例自证同步扩面。
  本科无受影响交付入口（回归全绿），产物由 `devkit/sync_devkit.py --write` 重生成。

## 2026-12-01 · 第八百一十七批（版本择优台账＋对勘尺重写：两处静默错数、三类转录链登记）

- **旧尺子是错的，不是版本变了**：499 批 `cross_version_collate.py` 用「dz 每 40 字取窗、到
  wiki 里逐字 find」当尺子，本批实测它有三处会静默给错数——① `{| … |}` 维基表格被当 `{{`
  模板，连同**表后正文**一起吞掉（《穷通宝鉴》36,770 字只归一出 10,810 字，命中率因此虚报为
  21.6%）；② `{{*|原注…}}`／`{{annotate|任氏曰…}}` 注文被整段丢弃（《滴天髓阐微》维基本有 265 处，
  正是该书正文的注文，而 dz 本同一段是裸文，于是「一边有、一边被删」，54.0% 是假读数）；
  ③ 40 字定步长对插入不鲁棒：插一行章节名，后面所有窗口整体错位。
- **新尺子**：`devkit/shared/collate_editions.py`（单一真源 → 两科 `dev_tools/` 分发产物）。
  单向 k-gram（k=20）覆盖率，分母恒为底本字数；插入／替换只影响 k 字邻域；底本独有段落成片不被覆盖
  并提取为**分歧段**（`base_start`/`length`/`text`）供人工校勘。归一时剥标点与爻画（两条链标点体系不同，
  不剥则 20 字片段几乎必含标点，覆盖率会掉到个位数），zhconv 折简并用私有区掩码护住「乾」
  （否则 `乾為天`→`干为天`，卦名被毁）。丢弃的模板必须计数，底本为空直接 `ValueError` 不返回 0.0。
- **实测（`[50]` 现场重算，k=20）**：滴天髓阐微 99.3%/100.0%（分歧段 4）、渊海子平 97.4%/93.2%（9，
  参照本更短）、三命通会 97.0%/98.3%（391，dz↔四库）、神峰通考 100.0%/100.0%（0，两链逐字同源＝
  假配对，只作回归哨兵）、穷通宝鉴 92.0%/87.7%（93，同本·局部异文）。**新旧读数不可比**（§四.4）。
- **新增台账** `data/sources/edition_register.json`（18 部／24 份底本）：每部登记
  `work`／`edition`／`base`／`references`／`chain`（dual·fragment·single）／`collation`／
  `single_chain_risk`／`note`，`policy` 写死四条择优准则（同源纯度／可核性／完整性／版本学优先）、
  k 与阈值、归一器口径。单链 13 部不是罪，**假装有链**才是——每部都写明风险（如《子平真诠评注》
  正文与徐注已混编，引文须标层；《易隐》《易冒》是六爻典籍在八字侧的副本，只作书证回指目标）。
- **新门 `[50]`**（`dev_tools/check_edition_register.py`，`[42]` 只证明「文件没被改过」、证明不了
  「文件是不是好书」）：每份 `data/sources/*.txt` 必须**恰好**登记一次（漏登记／幽灵／重复各判红）、
  底本在盘且同名 provenance 齐备、dual/fragment 必有 references＋collation（覆盖率 0~1、verdict 非空）、
  single/fragment 必写 `single_chain_risk`、`--recompute` 用共享内核现场重算且与登记值差 >0.01 判红。
  12 类负例**逐类按各自理由**判红（不是「只要有错就算过」——判红理由不对等于没测到那一义）。
- **第二链归因（同批续做，负例 12→17 类）**：把上面那串数字反过来问了一次——覆盖率 0.0 到底是
  「上游没数字化」还是「我们抓漏了」？这两件事在读数上完全一样，而台账当时按「版本事实」登记了前者。
  为此 `dual`／`fragment` 新增必填 `ref_kind`（`digitized`／`not_digitized`／`excerpt`／`glyph_diff`）
  与 `ref_evidence`，门当场对账两条：① 标 `digitized` 而任一方向覆盖率 <10% **直接判红**——那说明要修的
  是抓取，不是书；② 标 `not_digitized` 必须在该参照本 provenance 的 `probe.verdict` 里找到
  「未数字化／missingtitle」字样，否则只是一句没人核的自述。新增负例：第二链未归因／归因值非法／
  近乎空却标已数字化／未数字化无凭据／节录不写凭据。
- **章节级 diff 改用同一把尺（同批续做）**：`diff_siku_sanming.py` 是仓内最后一把自带尺子的
  正向分类器——40 字定步长窗，分母还挂在 981 个 `{{SK anchor}}` 锚点上。改用
  `collate_editions.coverage(k=20)`：界线按**覆盖率**划（cov 1.0＝逐字一致、cov 0＝dz 本无此段、
  其余＝局部差异），**不能按「分歧段个数」划**——mark 式覆盖下掉一个字只丢 1 个位置的覆盖
  （cov 0.9875 而 `gaps` 为空，因为内核只登 ≥8 字的段），拿 gap_count 判一致会把一字之误
  算成「逐字一致」。短于 40 字的残章退出分母：`辛未土`／`三命通㑹卷三` 这类 20–32 字标题
  连两个 gram 都放不下，cov 0 是「无法判定」不是「无此段」，不排除会让 6 个标题章冒充缺文。
- **新尺的负例自证（`--selftest`，四类）**：第一版是假绿的——周期串（`甲乙丙丁…`×8）里掉一字，
  每个 20-gram 仍在别处命中，覆盖率 1.0，什么也没测到；基串改成**逐字不同**后才摸到真行为：
  掉一字→cov 0.988、失配 1 字（旧尺在 80 字串上只取 1 窗、丢末段，掉在第 40 字的字它看不见）。
  其余三类：同文→identical、整段无对应→missing、短章不入分母（假数据正文行照样缩进全角空格，照真实排版）。
- **旧尺的两处错分类（同批 765 章对跑实测，不是推测）**：① 旧器取窗用 `range(0, len-40, 40)`，
  每章末段 4–39 字从不进任何窗——**40 章**旧判「逐字一致」，而它们的分歧量（1–18 字）全部落在那段
  未检区里；② 40–78 字的短章只够一窗，一窗不中即整章判「dz 本无此段」——**25 章**全冤，新尺下
  它们的覆盖率是 0.408–1.0。旧读数 330 章一致（43.1%）／25 章缺段，新读数 304 章（39.7%）／0 缺段。
- **读数（新旧不可比，§四.4）**：765 章 39.7% 逐字一致／60.3% 局部差异／缺段 0；461 个局部差异章里
  409 章分歧量不到 40 字（中位 9 字、其中 82 章只差 1 字）——即两链差异是**零星字误**而非整段脱漏。
  旧 42.9% 的分母是 981 个 anchor、尺子是 40 字定步长窗，**分母与尺子同时变**，故 42.9%→39.7%
  不可读成「校勘退回」。CAPABILITY ③ 与 `--reconcile` 同步，并新增两条断言（分歧量 <40 字的章数、
  中位字数）：注入 408／中位 8 两个假数当场判红、随即复位。
- **网络取据现状（本批实测，不是待办）**：按「重新爬取并择优替换」试过四条通道，均不可用——
  `web_fetch` 取 zh.wikisource 的 `action=raw` 与条目页返回「未找到任何 URL 内容」、zh.wikipedia
  「请求被中止」、ctext.org 明确禁止抓取（并称对爬虫返回故意错乱的数据），本机 Desktop 无在盘古籍语料。
  **故本批不新增任何转录链、仓内底本未换版**；宁可不补齐，也不拿编造或错乱文本充数（§一.3）。
- **补挂 CI（§六.3 实见）**：两个 `--reconcile`（`cross_version_collate`／`diff_siku_sanming`）的
  docstring 一直写着「挂 CI root-gates」，而 root-gates 已随 558 批下线，此后**没有任何 CI 入口
  调它们**——「声明的验证」与「实际跑的验证」分了家。本批补挂进 `scripts/ci_full.py` D 组，
  `--only collate_reconcile,sanming_diff_reconcile` 实跑 rc=0（后者 77s，深底本重算）。
- **旧器降级为报表**：`cross_version_collate.py` 不再硬编码书目，改写为「读台账、出报表」，
  `--reconcile` 改为 CAPABILITY ③ ↔ 台账 collation 对账（书名清单跨科只读，用于区分「六爻的书写在 ③
  里属正常」与「书名写错」）；selftest 保留了「注文不丢／表格不吞」两条旧 bug 回归哨兵。
- **同步与登记**：`devkit/MANIFEST.json` `files.shared` +2、`gate_ids` 记 `bazi 50`；`sync_devkit --write`
  重生成两科件；治理表 CURATED 补两条（门 blocking、内核 tool），地图与账台期望回挂
  （bazi 66→68、blk 35→36；liuyao 102→104、blk 41→42）；`devtools_edges_test` 登记两条新边
  （门／报表 → 共享内核，防两套尺子）、`generated_source_test` 16 份、`write_sites_test` 新增写方、
  `data_tracking_test` 增 `data/**/__pycache__/` 生成区（`data/runtime_tz/tzdata` 被 import 时的字节码缓存）。
- **验证**：`bazi/dev_tools/check.py --full` rc=0（173 个测试全过）；`sync_devkit --check` rc=0；
  `cross_version_collate --reconcile` rc=0；`diff_siku_sanming --reconcile`／`--selftest` rc=0；
  `check_edition_register --recompute`／`--selftest`（17 类）rc=0；
  devkit 根门（许可／闭包／发布源／分歧注册面／三层／根文档）全绿；golden 双指纹零漂移。
- **口径**：覆盖率**不是**版本优劣分、**更不是**预测准确率——它只回答「两条链能不能互相印证」；
  哪一版更好写在台账 `policy.criteria` 与每部书 `note` 里。未改任何 expected／评分／分片，未动引擎推演。

## 2026-11-25 · 账台登记回挂：金标双指纹与 api 合同键面（登记闭环，非行为变更）

- **账台回挂**（共享账台 `liuyao/dev_tools/readout_ledger.py`，跨科只读）：规则链修复批金标
  重捕后账台三项期望值仍停在旧登记，本批按正式路径回挂——八字金标期望指纹
  `9527ee48d6581176`／`814390d12a70534c` → `7f00f74111c91424`／`36c6207f753d6128`
  （归因 A 桶：B3 dayun 四键＋B1 MP116／MP118／MP212 立春前流年年前移；C=0）；
  `CAPABILITY.md` 八字一对指纹同步回流；api 合同键探针面 49/49 → 64/57。
- **api 键面 +4**：B3 dayun 记录新增 `start_age_years_decimal`／`start_age_months`／
  `start_age_days`／`start_datetime`（缺出生时刻为 `null` 且 `approximate=true`，语义见
  `references/api_spec.md`）。实测 64 token／57 可达；7 条 miss 均为条件可见合同键：6 条
  `time_base` 内层键（默认探针不带 `--tz`，`time_base` 为 `null`、内层键面不可见，契约登记见
  CONTRACT §四 与 api_spec.md）＋告警码 **lunar_date_base_mismatch**（仅农历＋时区跨日样例
  发出），非代码缺键、非契约漏登记；判据未改，49/49 与 64/57 新旧不可比。
- 回挂后账台 bad=0（47/47）；`check.py --full` rc=0；`golden.py verify` 连跑两次 rc=0；
  未改 expected／评分／split，未放宽门判据，未刷新封存证据，未 commit。

## 2026-11-25 · 共享编码门扫描面扩至仓根交付入口（C-4 关闭）

- **C-4（编码门长期漏扫仓根入口）**：`check_cli_encoding.py` 原按科根扫四目录，仓根
  `runtime_template/bin/yi.py` 永不进扫描面。`devkit/shared/` 真源新增
  `EXTRA_ROOTS=("runtime_template/bin",)`，按目录现扫（不钉文件名），记名 `../<rel>/<name>`；
  两科副本由 `sync_devkit.py --write` 重生成（手改仍判红）。
- **负例自证（真注入，非空跑）**：临时放一个 GBK 输出的中文 argparse 入口于该目录，
  门同时报「入口缺 UTF-8 守卫（静态红线）」与「CLI 编码退化…stdout 出现非 UTF-8 字节」并点名，
  rc=1；撤销后两科门 rc=0、`sync_devkit --check` 零差异（入口数由命令现数，不抄快照）。
- 本项不新增门、不放宽任何判据，仅补漏扫面。



> 本批修审计报告 `scratch/audit-bazi-rules-2026-11-25/` 的 B1／B2／B3 三条必修项；
> B4 登记待裁不改。未改 expected／案例书载真值／评分／split／分母，未放宽门判据或
> 门限，未新增门／视图／profile／发布层，未刷新封存证据，未 commit。对齐分仍是古籍
> 案例对齐分，不代表现实预测命中率。

- **B1 流年双锚点错位（修）**：`bazi_factors/dayun.py` `liunian_table` 旧取出生瞬间
  民用公历年作 `year`、干支从年柱步进；立春前出生者两锚点落在不同干支年。最小反例
  `1976-01-15 05:10 男` 旧首条 `1976 乙卯`（乙卯属 1975 干支年）。改后锚点统一到同一
  干支年区间（以立春交节 instant 为界，口径同内核 `year_ganzhi_index`）：出生在当年
  立春后归当年、立春前归上一年；`year` 字段语义＝归属公历年（按立春切），与条目干支
  同锚，api_spec 已写明。300 随机样本（种子 20261125）对拍 lunar-python：立春前 25／
  立春后 275，错位均 0。
- **B2 化格专一性误计年干（修）**：`bazi_factors/congrge.py` `hua_judge` 旧把年干
  五合也计入 `cands` 争一数（partner 选择本已排除年干），致误判「合神不专一·假化」。
  书证《滴天髓·從化論》源 L341 逐字：「如甲日主，生於四季，單遇一位己土，在月時上作合，
  （在年幹不是）」，引文已抄入代码注释。改后 `cands` 只取月／时干；年干五合不参与专一性
  计数。22 例化格见证集前后逐例对比：判定全保持（22/22 命中未变），无靠旧错误规则才对上
  的降分例；主案例集 21 例带 cong_ge／from_kind／hua_type 期望者判读变化 0。
  探针反例 壬寅/壬子/丁丑/戊申 去掉误加的「合神不专一」标记；整盘真／假化仍由化神有力、
  日主生扶等既有条件裁断，本批不代为裁断。
- **B3 起运岁精度与交运时刻（修）**：`dayun_table` 旧只到 0.1 年（≈36.5 天），
  `start_age_months` 算了未输出，无时辰折十天，无交运绝对时刻。改后起运岁给三种表示：
  `start_age_years_decimal`（年·十进制全精度）／`start_age_months`（整年之后整月余数）／
  `start_age_days`（整月之后日余数）；新增 `start_datetime`（交运绝对时刻，instant 轴·
  北京墙钟 `YYYY-MM-DD HH:MM`，时区语义随 `time_base`；缺出生时刻为 `null` 且
  `approximate=true`，不冒充实历）。时辰折十天：四部底本无直接折算表述，**未实现**，
  输出不伪造时／日余数（引擎口径，已在 api_spec 登记）。60 样本对拍 lunar-python：
  中位差 0.0274 年（≈10.0 天）→0.0103 年（≈3.8 天），p95 0.056→0.0249，最大
  0.0619→0.0329；残余差为 oracle 侧整日／整时取整与折算口径差，非余数丢失。
- **B4 待裁（不改）**：丁壬化木通令月支引擎仅寅卯（另四组金申酉戌／水亥子丑／火巳午未／
  土辰戌丑未各 3–4 支）。《滴天髓》源 L341 仅写「丁壬生於春月」未逐字列支；是否补「辰」
  需回检《滴天髓阐微》从化章辰月命例，本批不发明规则。
- **契约／登记同步**：`references/api_spec.md` 写明 B1 年号语义与 B3 新字段；
  `tests/kaodian_impl_map_test.py` 与 `references/bazi_kaodian_impl_map.md` 的
  dayun 记录键面白名单同步为现行 10 键（契约门 [28] 不钻 dayun 条目内层键，未改
  `layer_contract.json`）。
- **金标重捕（本批授权完成）**：capture 前置逐字段 diff 旧快照 `bazi/scratch/golden_ming_before.json`
  vs 新产物，三桶归因 **A 合法语义变化 203 条／B 展示或归一化 0 条／C 未解释或疑似回归 0 条**
  （归因落盘 `scratch/golden_attribution.json`；探针 `scratch/audit-bazi-rules-2026-11-25/golden_attribution.py`）：
  - A-1（B3）：40 例 `dayun_head` 各加 `start_age_years_decimal`／`start_age_months`／
    `start_age_days`／`start_datetime` 四键（160 条），旧键值逐项未变；驱动 40 条 `conclusion_sha`。
  - A-2（B1）：MP116／MP118／MP212 三例立春前出生，流年归属公历年前移一干支年，
    `narrate_sha` 漂移 3 条。
  - A-3（B2）：金标 40 例化格判定零变化（仅 4 例带化格输出：mid_jianlu 不化／MP066 不化／
    MP222 真化／MP118 真化；回退旧写法对拍 type/reason 逐字相同）。唯一 B2 正文指纹漂移是
    yin_cai 见证盘 reason 串（见下测试锁）。
  - 判读字段（strength／strength_score／pattern／pattern_cheng_bai／useful_gods／
    taboo_gods／tiaohou_fuyi_conflict／dayun_len／direction／pillars）40 例全同。
  - 指纹对照（官方 `golden.py capture` 落盘，未手改数字）：

  | 层 | 旧（2026-11-24 instant 基线） | 新（本批） |
  |---|---|---|
  | 机械 digest | `9527ee48d6581176` | `7f00f74111c91424` |
  | 措辞 narrate_digest | `814390d12a70534c` | `36c6207f753d6128` |

  capture 后同一份 golden 连跑两次 `golden.py verify` 均 rc=0（防「capture 即漂移」）；
  `digest.json` 机械／措辞双 drift_log 同批登记理由。
- **测试锁同批更新**（归因同上；四柱／格局／强弱／喜用未变）：
  - `regression_test.py` 三条 conclusion 指纹：`9ef6fb6155211364`（1984-02-10 10:00 男）／
    `2f78f8b9178f4f8a`（1996-11-11 22:00 男）／`e9bcaed19fbd7bd5`（1984-12-08 08:00 女）；
    旧 `a07368ef00db73cc`／`17ea796e268fe13c`／`f60305556c1d21b5`。
  - `profile_selection_test.py` digest 断言改新双指纹（`7f00f74111c91424`／`36c6207f753d6128`）。
  - `yin_cai_tuiwei_test.py` 实证盘（壬子/壬辰/丁酉/甲辰 男）FP
    `('6174','e96b7cf584e943b2','6629','dd7a8c88437eccad')` →
    `('6162','a5ef19d4cff78102','6617','de1b4ae13be71f7f')`；reason 去掉误加的
    「合神不专一（两合相并）」，假化标签／伤官格／偏弱 -4.7 不变；甲日、庚日两盘指纹未动。
- **P4 旧 day 口径归档**：`check.py` 补 `FULL_CASES_DAY_LEGACY`／`DIM_HITS_DAY_LEGACY`
  两个字面量（`metric_semantics=day/legacy`，值逐项抄自 `679fe07:bazi/dev_tools/check.py`），
  **仅供历史对照、不参与现行判分**；现行 instant 门槛数值与门数未动，未新增门。新旧口径边界
  不同（整日切换 vs 交节瞬间分柱），**两套命中数不可比**；下列下调是 instant 口径下交节窗附近
  案例落入「不可判定／冲突子集」所致，**不是性能提升或保持**：

  | 项 | 旧 day（679fe07） | 现行 instant | 差 | 归因 |
  |---|---|---|---|---|
  | FULL_CASES tune | 61 | 58 | −3 | MT455／MT464／MT474（ambiguous，调候） |
  | FULL_CASES holdout | 297 | 289 | −8 | MP100／MP118／MP176／MP178／MP374／MT034／MT035／MT045；另有 ZC014 系书内冲突在册 NOTE，day 口径下即未满分，不计本批回落 |
  | DIM_HITS tune tiaohou | 60 | 57 | −3 | MT455／MT464／MT474 |
  | DIM_HITS holdout pillars | 232 | 227 | −5 | MP100／MP118／MP176／MP178／MP374 |
  | DIM_HITS holdout ten_gods | 213 | 208 | −5 | 同上 5 例（月柱翻转带动十神） |
  | DIM_HITS holdout hidden_stems | 213 | 208 | −5 | 同上 5 例 |
  | DIM_HITS holdout tiaohou | 51 | 48 | −3 | MT034／MT035／MT045 |
  | pattern／cong_ge／shensha 及其余 tune 维 | — | — | 0 | 未变 |
- **day/instant 翻柱清单**（数据源 `scratch/audit-jieqi-impact-2026-11-24/adjudication.json`，
  只读审计件）：19 个交节锚点中 **14 个翻柱**——4 例 decided_ok（MP058／MP060／MP126／MP338）
  未翻；4 例 decided_conflict（MP100／MP118／MP178／MP374）全翻且锚点在交节前；11 例
  ambiguous 中 10 例翻柱，仅 MT030 两口径相同。
- **4 例 decided_conflict 处置**：MP100／MP118／MP178／MP374 定性为**锚点重建口径缺陷
  （数据侧）**——四柱与底本逐字相符，书载四柱在 instant 口径下另有可实现日期（重建时刻落在
  交节窗另一侧）；本轮**不重算 expected**，重建器切 instant 另立批次授权；day／instant
  新旧读数不可比。
- **门状态（本批终验收，2026-11-25 本机实跑）**：`check.py --full` rc=0；tune 加权均分
  95.1%（n=61）、holdout 98.9%（n=298），与 `BASELINE` 95.1／98.9 持平、分母不变；
  本批 B1／B2／B3 未动判分维度与 expected，avg 无点位变化，`BASELINE` 仍成立（未自行改基线）。
  `check_time_input`／`check_layer_contract`／`check_warnings_lineage`／`sync_kernel --check`／
  `sync_devkit --check` rc=0；根 `pytest -q` rc=0。



> 本批只修八字侧时区时间轴口径；六爻不传 tz，接口与读数不动。未改 expected／案例书载
> 真值／评分／split，未放宽任何门判据或门限；对齐分仍是古籍案例对齐分，不代表现实预测
> 命中率。默认路径（无 `--tz`、无真太阳时）读数零漂移：金标机械 `9527ee48d6581176`／
> 措辞 `814390d12a70534c` 复跑一致；六爻金标 `bd64dffe1092bfff`／`1da56f36c9dff8f5`
> 零漂移。

- **真缺陷（修复前实测）**：`--tz` 非中国时区时，实现把本地民用钟面折成北京标准时后
  **四柱全部按北京墙钟排**——年／月柱口径本就在物理瞬间上（六时区立春 ±1 分钟实测一致，
  保留未推翻），但**日柱／时柱被错折到北京日期／钟面**。最小反例：
  `2024-02-04 21:00 America/New_York` 旧出 己亥日／己巳时、`birth.datetime` 回显
  折后 `2024-02-05 10:00`；本地标准时应为 戊戌日／癸亥时。
  `2024-02-04 23:30 Europe/London` 旧出 己亥日／戊辰时；本地应为 戊戌日／壬子时。
- **双轴口径（冻结）**：同一出生时刻拆 instant／local 两条轴——
  instant 轴（UTC 物理瞬间，`time_base.instant_utc`；折北京墙钟
  `instant_beijing_datetime`）出年柱／月柱／交节判定／大运起运岁／流年窗锚；
  local 轴（出生地标准时＝民用扣 DST，`local_standard_datetime`）出日柱／时柱；
  真太阳时只在 local 轴校正（标准经线＝标准偏移×15°，EoT 不变）。
  `birth.datetime` 回显用户钟面＋tz，不再回显折算北京时间。
  改动：`scripts/time_tz.py` 新增 `resolve_wall_pair`（保留 `normalize_to_beijing`
  供既有测试）；`scripts/chart.py` `_finalize_context`／`_build_context` 拆轴分流；
  `bazi_factors/dayun.py` 大运／流年改读 `time_base.instant_beijing_datetime`
  （instant 轴），缺省回落 `birth.datetime`。
- **农历海外归属**：农历日按中国民用日（北京日历）锚定瞬间；出生地本地日与中国民用日
  跨日时发 `lunar_date_base_mismatch` 警告，并在 `lunar.birth_local_date` 给本地日；
  日／时柱按本地日、年／月柱按物理瞬间，不静默按北京套海外本地生日。
- **四态分轴**：仅时辰／仅日期／未知 + `--tz` 时，年月柱歧义窗口按 instant 轴交节瞬间
  算，日时柱近似按 local 轴；不再出现歧义窗口与所用时刻不同轴。
- **入口透传**：`workspace/bin/yi.py` 补齐 `--tz`／`--boundary` 旗标（与
  `runtime_template/bin/yi.py` 逐行一致）；`--tz`＋`--utc-offset` 仍 rc=2，
  `--boundary day` 仍发 `boundary_day_no_source`。
- **门覆盖**：`dev_tools/check_time_input.py` 正例补两条双轴判例（纽约 21:00、
  伦敦 23:30，核对四柱、回显与三轴时间戳）；未新增门、未扩评分视图。
- **未决／不冒充**：海外真太阳时与经度匹配属既有提示口径；流派性差异（命身宫、神煞等）
  本批不动。本批未做 10,000 随机时刻与独立 oracle 的大运对拍（属规则链审计批范围）。



> 本批只做八字侧时间边界改造；六爻侧接口本批不动（另一批处理）。未改 expected／案例书载
> 真值／评分／split，未放宽任何门判据或门限；对齐分仍是古籍案例对齐分，不代表现实预测
> 命中率。**口径新旧不可比**：day（交节日整日切换）与 instant（交节瞬间分柱）是两套边界
> 口径，两组读数不得直接比较。

- **节气时刻接表（A）**：时刻表真源落 `kernel/data/solar_terms/solar_terms_table.json`
  （4,824 条、1900–2100、北京 naive 整秒；主源 sxtwl，附 lunar-python 对拍，ΔT 口径差
  ≤1 分钟）；`kernel/sync_solar_terms.py` 逐字节分发到 `bazi/data/solar_terms/` 与
  `liuyao/data/solar_terms/` 副本（字节比对，手改副本判红）。内核新增
  `yishu_core.solar_terms.qualified_instant(year, index)`：表内标 `table`，表外回退 Meeus
  标 `approx_meeus`（±15 分钟）并发 `solar_term_precision_approx`。Meeus 代码保留不删。
  落位理由：发布包不含 `kernel/`（`devkit/build_release.py` 禁入 kernel），两科运行时不得
  跨科读对方目录，故走「kernel 真源＋两科逐字节副本」，`data/solar_terms` 与
  `data/runtime_tz` 已入 `INCLUDED_DIRS`，两个发布 zip 各自自包含。
- **默认精确交节分柱（B）**：`chart` 默认 `boundary="instant"`，年柱边界＝立春瞬间、
  月柱边界＝十二月「节」瞬间，`t < instant` 取前一年／月；`--boundary day` 保留但发
  `boundary_day_no_source`（无古籍明文、软件惯例）。`dayun.py` 起运岁改走同一瞬间接口；
  `approximate` 仅在 `precision=="approx_meeus"` 时为真，表内 table 实例为 false。
- **四态歧义（C）**：新增 `calendar_policy.boundary_certainty` 与 `boundary_ambiguities`
  （kind／fields／term／instant／precision／window／reason／candidates before/after）。
  minute ±1 分钟、branch 时辰两小时窗、unknown 当日全天、approx ±15 分钟覆盖交节瞬间即判
  ambiguous；确定柱不置空。analyze 层歧义时把依赖年／月柱的强弱、格局、喜用、忌神、大运、
  流年、胎元、调候置不可用，写 `conclusion.undetermined_reason`，`conclusion.candidates`
  透传两候选；不在两候选间静默取一边。
- **时区／DST／真太阳时（D）**：新增 `--tz <IANA>`，zoneinfo 求历史 utcoffset／dst 后先
  回拨标准时再入干支；`time_input.time_base` 记 tz／utcoffset_min／dst_min／
  standard_offset_min，DST 生效发 `dst_normalized`。`--utc-offset` 语义明确为标准时偏移
  （不含 DST）；中国 1986-05-04…1991-09-15 夏令时窗口内给偏移 8 只发 `dst_review_cn`、
  不改柱。真太阳时标准经线＝标准偏移×15°（不用 DST 偏移），透出 `standard_offset_min`。
  随包 `tzdata` 2026.6（Apache-2.0；IANA 库 public domain），归属见
  `data/runtime_tz/ATTRIBUTION.md`。
- **裁决案例登记**（依据 `scratch/audit-jieqi-impact-2026-11-24/adjudication.json`，只读
  审计件，不随包）：八字 18 例——可判定相符 4（MP058／MP060／MP126／MP338）；
  decided_conflict 4（MP100／MP118／MP178／MP374，instant 与书载四柱不符，书侧口径存疑）；
  ambiguous 10（MP176＋MT024／MT030／MT034／MT035／MT045／MT455／MT464／MT474／MT526，
  交节瞬时落在不确定窗内，两候选未决，不得证明任一侧）。前 5 例带书载四柱，已在
  `dev_tools/check_case_pillars.py` 登记为 `CALIBER_PENDING`：不计一致、不判红，未登记
  案例漂移仍判红。
- **契约／文档／测试**：`CONTRACT.md` 增 §四-ter「时间边界与不确定度」；`layer_contract.json`
  补 `time_input.time_base`、`conclusion.candidates`／`undetermined_reason` 白名单；
  `api_spec.md`／`bazi_time_input.md` 同步新参数、口径与警告码。新增
  `tests/time_boundary_test.py`（瞬间翻转 ±1min/1h/1day、四态歧义、DST 归一、标准经线、
  表外回退）。
- **基线与指纹**：金标准 40 例机械／措辞指纹按实测重落（drift_log 记理由：口径切换＋
  起运瞬间口径＋approximate 标记定义；四柱／pattern／strength／useful_gods 判读层未变）；
  回归哨兵 3 例 conclusion 指纹按实测更新，四柱期望未动。
- **下限与金标重落**：`BASELINE`／`DIM_HITS`／`FULL_CASES` 按 instant 实测重登记
  （tune 95.1／holdout 98.9；tune 满分 58、holdout 满分 289；维度命中见 `check.py`），
  旧 day 读数归档于 `BASELINE_DAY_LEGACY` 与本条目，两套不可比；`check_floors.snapshot.json`
  同步重置。金标双指纹按新口径 capture：机械 `9527ee48d6581176`、措辞 `814390d12a70534c`
  （旧 day `e675a905c585dc0e`／`9f66938f8d610790`）。
- **月柱歧义补漏**：歧义清单初版只比对已入节的上一节，漏掉「下一节就在当日」的翻转
  （如立春当日 12:00 对上一节小寒相距近月）；改为前后相邻两节（`prev_jie_before`／
  `next_jie_after`）任一窗口覆盖即出月柱两候选。
- **账台与契约白名单回挂**：六爻 `readout_ledger.py` 按实测回挂——bazi 脚本数 65→66
  （新增 `time_tz.py`；`gen_solar_terms.py` 入工具档，blocking 不变）、holdout 口径读数
  100.0→98.9（instant 口径，旧 day 值归档不可比）、api 合同键面 37→49（并入
  `layer_contract.json` 白名单键面作可达面；枚举值／警告码按约定写粗体）；tracked 完整性
  探针豁免随包 tzif 编译件目录 `data/runtime_tz/tzdata/zoneinfo/`（二进制无扩展名，
  文本表仍照常解码校验）。`layer_contract.json` chart 段补 `calendar_policy` 嵌套白名单
  （含歧义条目内层键）。
- **账台分维／基线元组回挂＋封存池漂移取证（终验收闭环）**：
  - 账台 `readout_ledger.py` 两条八字期望按 instant 实测重挂：分维 pillars 227/232、
    ten_gods／hidden_stems 208/213、tiaohou 48/51、pattern 53/53、cong_ge 19/20；
    基线 tiaohou 94.1／pattern 100.0／先验定答从 100.0／配对 b=39 c=0。旧 day 值
    （232/232、213/213×2、51/51；tiaohou 100.0、b=42）归档不判分，新旧不可比；
    未改 expected／评分／split、未调低门限、未剔案例。
  - `book_coverage` 台账按该器 `--write` 重算：24 份底本行 0 变空／0 改值；仅自动小结
    扫描文件数 502→532（本批新增 tz／节气表／测试件入扫描面）；未归属书名指针 188、
    未路由案例书 7、零引／低引名单不变。
  - 封存池只读诊断（未 `--write`、未重生成封存证据）：dts 池 15/15 成员与四柱／时刻
    零差异；神峰池按源行逐行比对四柱／重建时刻 0 差异，6 条封存案
    （SFC001／007／011／032／052／067）现与在册 SF001／SF002／SF003／SF004／
    ZC021／SF005 同四柱——属封存早于在册去重，**非** instant 口径年月柱翻转；
    `open_candidate_pools` 神峰池 3 行 engine_strength 漂移可归因 instant 口径
    （交节瞬间 day→instant 翻年／月柱，判卷结果仍「不适用·书载无强弱判准」，仅强度
    字段与 result_sha 变）：SFC073（2029-02-03 01:30）day 己酉/丙寅→inst 戊申/乙丑，
    中和→偏弱；SFC105（2068-01-05 17:30）day 丁亥/癸丑→inst 丁亥/壬子，中和→偏弱；
    SFC108（1926-04-05 00:30）day 丙寅/壬辰→inst 丙寅/辛卯，中和→偏旺。六爻应期池
    12/16 行候选漂移（候选 5→6、top1 重排）属六爻引擎侧改动，与八字 instant 口径无关；
    本批未改六爻文件。
  - 兜底字面量清理：`chart.py` `solar_term_precision` 兜底由已删枚举 `meeus_day`
    改为合法值 `table`；`bazi/` 全文无 `meeus_day` 残留，输出枚举仅 `table`／
    `approx_meeus`。
  - **B-1 L3 入口透传收口**：`runtime_template/bin/yi.py` 八字段补挂 `--tz`（IANA 名）
    与 `--boundary {instant,day}` 透传旗标；互斥／校验仍留在 chart 侧（`--tz` 与
    `--utc-offset` 同给 rc=2、`--utc-offset` 脱离 `--true-sun` rc=2），包装层不另写
    第二套口径。新增 `bazi/tests/entry_passthrough_test.py`：临时运行区现打技能包，
    经 yi.py 真实子进程验 `--tz Asia/Shanghai` 透出 `dst_normalized`、`--boundary day`
    透出 `boundary_day_no_source`，互斥负例 rc=2。
- **未决项**：六爻月建／日辰交节口径本批未动；歧义候选的逐份完整因子派生（每候选重跑
  strength／pattern 全链）留待后续批；MT 类仅日期案例不得用于证明任一侧。

## 2026-11-24 · checkpoint（终验收登记滞后收口：六爻行数 parity 对账＋书源覆盖台账小结重写）

> 配合本地 checkpoint；本轮无编排批次号。终验收发现两条 D 类登记滞后，均由前轮新增门／新脚本
> 带来；只更新登记值与官方台账小结，未改 expected／案例／评分／门基线／判据，未跨科写
> 六爻源码。六爻侧同日条目见 `liuyao/docs/CHANGELOG.md`。

- **改了什么**：
  - **D5 六爻门行数 parity**：`tests/liuyao_guard_parity_test.py` 登记常量
    `LIUYAO_LINES` 1171→1205（容许 ±20 不变）。1205 行逐块可指（现行
    `liuyao/dev_tools/check.py` 行号），门脚本串在门表内各出现一次、无重复成对登记：
    - A. 817 步级超时兜底：L29 `import subprocess`；L149–152 `STEP_TIMEOUTS` 表＋三行注释；
      L155–170 `run()` 签名／文档串／查表／`TimeoutExpired` 兜底改写；
    - B. [52] `check_expected_transcription.py` 挂载 L1077–1082；
    - C. [53] `check_warnings_lineage.py` 挂载 L1083–1087；
    - D. [54] `check_certainty_language.py` 挂载 L1088–1092；
    - E. 5cc4aa8 铜钱起卦门负例自证改写 L328–343：`try/except` 包造盘＋dict 级人造坏盘自证。
    `sync_najia_reference.py` 为 ondemand 同步器，经 `liuyao/tests/najia_reference_test.py`
    进门，不在 check.py 门表内，不贡献行数。另修本测试注释里一处跨科指针省略前缀
    （`tests/…` → `liuyao/tests/najia_reference_test.py`），使 doc_refs 门可解析。
  - **D6 书源覆盖台账**：走官方 `dev_tools/book_coverage.py --write` 重写
    `references/book_coverage.md` 标记区间；未手改数字、未触 `data/sources` 书源真值。
    逐格对拍：新增底本行 0、变空格 0、改值格 0；24 份底本逐格不变，唯一变化是自动小结
    扫描基数 496→502（前轮新入仓的时间输入参考文档／农历年表等被扫入）；零引 1 份、
    低引 9 份名单、未归属指针 188 处、未路由案例书 7 例均未变。
- **判据／可比性**：未改任何门判据、阈值、基线、expected、案例书载真值与引文逐字串；
  parity 登记值随现状实值更新并在注释内逐块归因（非抬阈值凑绿）；台账小结由工具按现场
  实算重写。
- **实测**：回执 `scratch/batch-registration-lag-2026-11-24.md`（D5 逐行归因、D6 三数、
  门 rc 表）。


## 2026-11-23 · checkpoint（时间输入功能集成：门挂载对账＋发布纳新＋能力边界落档）

> 配合本地 checkpoint；本轮无编排批次号。本批只做 816 批时间输入功能的集成收口，不改
> expected／案例／评分／既有门基线；六爻侧条目见 `liuyao/docs/CHANGELOG.md` 同日段。

- **改了什么**：
  - **门挂载定档**：`dev_tools/check_time_input.py` 实测 2.07s（冷启动 3.77s），归**快档**，
    随 `check.py --fast`／默认完整跑同批执行，不进完整档专属区；本科 `check.py` [49] 已注册，
    `ci_fast.py`／`ci_full.py` 沿用调 `check.py` 既有接线（门内接线先例），未在 CI 直呼副本。
  - **账台对账（逐行归因，不抬期望凑分）**：`liuyao/dev_tools/governance_map.py` CURATED 补登
    `check_time_input`＝blocking——该门 816 批已被本科 `check.py` 引用，此前漏登记落入被引用
    非 blocking 软清单；重生成 `GOVERNANCE-MAP.json` 后本科脚本／blocking 计数据实回挂。
  - **api 合同键对账**：三层比对（chart／analyze 实出键 ↔ 根 `CONTRACT.md` §四表 ↔
    `data/rules/layer_contract.json`）确认 chart 11 键／analyze 33 键全部在册，代码无越界键、
    契约无漏登记；多出的记号命中为 `time`（视图名）与三个真太阳时警告码
    （`true_sun_day_crossed`／`true_sun_no_time`／`true_sun_meridian_mismatch`，已在
    `data/rules/warnings.json` 注册）。按记号约定这两类应写粗体而非反引号，属**文档记号越界**：
    仅改 `references/api_spec.md` 记号，未改契约白名单、未改 expected。
  - **发布纳新**：`devkit/build_release.py` INCLUDED_DIRS 增 `data/lunar`；bazi
    REFERENCES_ALLOWLIST 增 `bazi_time_input.md`；`NOTICE.md` §1 逐条声明内嵌 cnlunar MIT
    农历表（包内位置／取用范围）。两次构建逐字节对拍一致。
  - **能力边界文档**：根 `README.md`／`CAPABILITY.md` 写清公历／农历、真太阳时适用条件
    （显式经度＋时区偏移）、支持年份（农历 1901–2099，超范围 rc=2）、拒绝情形（闰月歧义／
    缺参／非法经度）、精度（NOAA 截断式 EoT，锚点最大偏差 0.81 分钟）、不解析历史 DST、
    节气边界保留原行为；上一轮「下一阶段独立立项」表述改为「已实现部分＋仍不做部分」逐条对齐。
- **判据／可比性**：契约层门 `check_layer_contract.py --selftest` rc=0；未改 expected／案例／
  评分／门基线；两个新门 `--selftest` 负例自证全过。
- **实测**：L3 重装后七场景实跑（普通公历／农历闰月显式成功／农历缺闰月标志 rc=2 不落盘／
  真太阳时缺偏移／缺经度 rc=2／真太阳时跨时辰／近子时 warning 在位／农历→民用→真太阳时组合），
  读数见回执 `scratch/batch-integration-2026-11-23.md`。

## 2026-11-23 · checkpoint（干净克隆可复现性：gitignore 派生物引用豁免面对齐）

> 配合本地 checkpoint 提交；本轮无编排批次号。

- **改了什么**：
  - `devkit/shared/check_doc_refs.py`（同步两科 `dev_tools/` 产物）：运行时目录豁免补
    `workspace/`（L3 运行区，由 `runtime_template/` 初始化生成）；生成物豁免由
    `data/(cases|cache)/eval_*.json` 扩到全部 `data/cache/**.json`，并补裸文件名形态的
    缓存／快照件（`eval_*.json`／`source_coverage.json`／`golden_*_before.json`）。
  - 八字 `check_source_readings.py` 变体：声明底本缺失时，抓取原始件（`.wikitext.txt`／
    `.meta.json`／`*_diff.json`，.gitignore 不入库）记 NOTE 跳过，不当悬空声明判红。
  - `bazi/tests/skill_routing_test.py`：README 使用者路径里的 `workspace/bin/yi.py`
    运行区入口，按 gitignore 运行区口径豁免存在性检查（负例④幽灵入口仍判红）。
- **判据／可比性**：只对齐 .gitignore 已声明的可重生产物／抓取原始件的引用面；入库源码、
  已提交底本、expected／案例书载真值／评分基线一律未动；三门 `--selftest` 负例自证全过。
- **实测**：主仓两科 `check.py --fast` rc=0；根 `pytest -q` rc=0（170 全过）。

## 2026-11-23 · 第八百一十六批（八字时间输入：农历转换＋真太阳时校正＋`time` 视图）

> 编排批次：本批只动八字侧；六爻、`devkit/`、CI 未改。

- **改了什么**：
  - **农历输入**：新增 `--calendar lunar`／`--lunar YYYY-M-D`／`--leap`。先把农历换算成
    民用公历日期，再走既有四态时间归一；内嵌年表 `data/lunar/lunar_table.json`（1901–2099），
    表取自 MIT 许可的 cnlunar 0.2.5 在册编码，底层对照香港天文台公历农历表，归属与许可证见
    `data/lunar/ATTRIBUTION.md`／`LICENSE-cnlunar-MIT`。闰月必须由用户显式给出：该年该月有
    闰月而未给 `--leap` → rc=2 拒绝（不猜平／闰）；非法日期／超范围／月长不足 → rc=2 且不落盘。
  - **真太阳时**：新增显式开关 `--true-sun`，须同时给合法 `--longitude`（东经为正）与
    `--utc-offset`（出生当时标准时偏移，小时）；缺一或越界 → rc=2。NOAA 截断公式：标准经线＝
    偏移×15°，经度差＝4×(经度−标准经线) 分钟，均时差 EoT＝9.87·sin2B−7.53·cosB−1.5·sinB。
    默认仍用民用时间，只有开关打开才以真太阳时定干支；跨民用日给 `true_sun_day_crossed` 警告，
    经度与标准经线偏离 >120 分钟给 `true_sun_meridian_mismatch` 提示核对；日界／夜子时口径不动。
  - **`time` 视图**：render 新增 `--view time`，展示历法／闰月、转换结果、时间基准、时区／经度／
    均时差／真太阳时、跨日警告、支持范围与来源；旧 `summary/audit/default/full/evidence` 五档
    输出逐字节不回退。
  - **契约同步**：chart／analyze 各增透传块 `time_input`（5 键：basis／calendar／lunar／
    true_sun／warnings）；同批改根 `CONTRACT.md` §四-sexies 与本目录 `layer_contract.json`。
  - 新门 `dev_tools/check_time_input.py`（含 `--selftest` 负例自证）；已挂本科 `check.py` [49]，
    按收口约定**未挂** `devkit/` 与 CI，待集成步骤统一挂。
- **判据／边界**：默认公历、不带新开关的盘面与既有 golden 机械指纹逐字节一致（`time_input` 整块
  不出现）；未知时辰不因农历转换或真太阳时伪造时柱；EoT 截断公式对公开锚点偏差 ≤1.5 分钟；
  不解析 IANA 历史夏令时（用户须给出生当时适用的固定偏移）；节气边界仍按北京时区瞬时比较，
  临界张力保留原行为，未调节气表。
- **支持范围**：农历 1901-01-01 … 2099-12-31；2100 农历年表内月长数据缺，不收。
- **已知遗留**：真太阳时与节气表在大经度偏差下的临界归属存在张力，已如实标注为边界；
  分数仍是古籍案例对齐分，不代表现实预测命中率。

## 2026-11-22 · 第八百一十五批（批次 822：CI 快档／完整档分档＋文档身份归档与 P2 冻结）

> 编排批次 822。

- **改了什么（CI 分档）**：
  - 新增 `scripts/ci_fast.py`／`ci_full.py`／`ci_common.py`；`.github/workflows/ci.yml`
    单文件双 job。快档 `fast`：push（分支）／PR，windows-latest，20 min；5 步＝两科
    `check.py --fast`＋根文档门 fast＋两科 CLI 编码红线证人。完整档 `full`：
    `workflow_dispatch`＋每周一 02:00 UTC 定时＋tag `v*` 发布前，windows-latest，90 min；
    41 步＝两科全量门禁／读数账台／候选池 17／书源对齐 4／三层同步 5／注册面 8／三级评测 2／
    根面 2。
  - **实测耗时**：快档 5/5 rc=0，总 189.8s；完整档 41 步全跑完，总 443.9s，31 绿 10 红。
    10 红归两类：① 未入库新件前置（2 步，同一根因：两科 `eval/tiered_eval.py` 未跟踪）；
    ② 在制脏树候选池／台账与现场底本/规则不一致（8 步）。均非本次分层引入。
  - **未删任何门**：旧 CI 6 组命令逐条平移进完整档，判据／基线／旗标未改；`--fast` 跳过面按
    各科既有实现实测，完整档门项不缺。
- **文档身份改写与历史归档（纯文档，无判据变更）**：
  - 根 `README.md` 重写（离线／可装为技能／双科独立／可复核；使用者走 `workspace/bin/yi.py`、
    产物落 `workspace/out`）；`bazi/SKILL.md` 四态时间改当前事实，农历仍声明未实现；
    `AGENTS.md`／`CONTRACT.md`／`CAPABILITY.md` 纠偏（八字无 `bazi/engine/`、根 pytest
    桥接＋子进程隔离）。
  - 7 件历史文档可逆归档 `docs/archive/2026-11/`（含 `CAPABILITY-BATCH-LOG.md`），根目录
    17→14。
- **P2 冻结**：本批未新增门、未扩 profile、未追 30 条 open。
- **判据／可比性**：CI 只做触发时机分层，未删门、未改判据／阈值／基线／expected／案例书载
  真值；对齐分读数口径未变，既有登记分新旧可比。完整档红项为在制脏树前置，按 §三.4 纪律本批
  不回填 expected／池内容，留待各器 `--write`／正式对账流程重算后复核。
- **已知遗留**：两科 `eval/tiered_eval.py` 及 devkit 注册面各门当前为未跟踪新件，完整档
  F／G 组在干净检出的可复现性以这些文件同批入库为前提；8 步候选池／台账红项不在本批 CI
  分层范围内处置。

## 2026-11-22 · 第八百一十四批（批次 821：发布包瘦身与许可边界＋LAYER 路径逻辑化＋旧残留清除）

> 编排批次 821。

- **改了什么**：
  - **发布包 references 白名单**：`devkit/build_release.py` 新增 `REFERENCES_ALLOWLIST`——
    bazi references 178→21 份入包、liuyao 24→14 份；L1 仓内文件未做任何物理移动，白名单只控
    打包清单。
  - **瘦身前后对比**：dist 登记文件 376→210 件；总字节 4,793,435→3,595,917 B；两次构建
    （仓内 `dist/` 与仓外临时目录 `--allow-outside`）逐字节一致。
  - **包内引用可解析**：包内作用域引用 189 条 0 死链；216 条指向被裁剪 references 件的链接
    降级为文本标记（`UNAVAILABLE_MARK`「本文档不在发布包内」）；裁剪只在打包副本内存生效，
    源树 `references/`／`README.md`／`SKILL.md` 零回写（grep 0 命中）。
  - **LAYER 路径逻辑化**：根／`runtime_template`／`dist` 三份 `LAYER.json` 的 `path` 改仓内
    逻辑相对路径（source `.`、runtime `workspace`、dist `dist`）；`devkit/check_three_layers.py`
    `validate_layer_marker` 拒绝盘符／用户目录绝对路径，判红点名。
  - **许可边界**：`docs/SOURCE-LICENSES.md` 新增第四节「发布排除规则」——29 份 unknown 与
    11 份 declared 转录本均不附原文进包；代码 MIT 许可与书证转录本许可分列、互不替代；
    不得为凑分改填 declared，不伪造合规。
  - **旧残留清除**：`dist/_legacy-791/` 目录已清除。
- **判据／读数**（2026-11-22 本机实跑）：
  - `python devkit/check_release_closure.py --check` rc=0：bazi in_package 46／excluded 47／
    missing 0；liuyao 30／27／missing 0。
  - `python devkit/check_three_layers.py --full` rc=0：两科 L3↔L2 mismatch／missing／extra
    全 0；`--selftest` 11 条内存负例全红。
  - `python devkit/check_source_licenses.py` rc=0：40 份 provenance（declared 11／
    unknown 29）一源一行。
  - 包内路径扫描：本机用户目录 0、盘符绝对路径 0、工程型目录 0 命中。
- **判据／可比性**：判据未改——闭包／三层／许可门只验引用闭包、字节一致与登记边界，不评吉凶、
  不动评分口径；闭合计数随构建物变化，跨构建不可直接比大小；本批无案例对齐分产出。
- **已知遗留**：被排除 references 件在包内不可回链（已知裁剪残留；SKILL 直引 bazi 21/21、
  liuyao 13/14 可解析）；新文件未入库。

## 2026-11-22 · 第八百一十三批（批次 820：报告三档视图＋呈现缺陷修复 F1–F7/F10）

> 编排批次 820。六爻同轮象层纠正见 `liuyao/docs/CHANGELOG.md` 第九百四十二批。

- **改了什么**：
  - **三档同源装配**：`bazi/scripts/render.py` 新增 default／full／evidence 三档同一 analyze
    JSON 装配；legacy `render(a)` 与 summary／evidence／audit 三视图逐字节保留；分层文案外置
    `data/narrative_templates.json#report_views.tiers`，代码只装配、不写断语字面量。格局分层＝
    主判 `conclusion.pattern` ＋备参 `strength.from_kind／from_type／tentative_special`
    （备参标注「备参（试探层，未改主格）」）。实测双格局命例：主判伤官格（破格）、备参从官杀·
    真从；首屏 37 行／573 字，full 109 行／1,422 字，evidence 202 行／3,315 字。
  - **呈现缺陷修复（验收走查 F1–F7）**：
    - F1 入口白名单：`runtime_template/bin/yi.py` 的 `--view` choices 补 default／full，
      入口五档（summary／evidence／audit／default／full）实跑 rc 均 0。
    - F2 限制码／severity 中文映射：非 audit 视图警告行 severity 过 `severity_text` 映射
      （low→低／medium→中／high→高），限制码过 `limits_text` 映射；audit 视图保留码列原样。
    - F3 备参短摘不再截断成残句：短摘只剥 `——` 后书证与定位串，保留内联 `「…」` 条件短语，
      另加悬空连接词兜底；原因文案仍取自引擎既有 `from_basis`，不二次计算。
    - F4 交节信息透传：`bazi/scripts/chart.py` 新增 `_moment_info()`，把内核
      `GanzhiMoment` 的 `month_of_jie`／`month_jie_instant`／`li_chun_instant`／
      `day_of_jie`／`near_midnight`／`boundary` 只读透传进 `calendar_policy.moment`；
      23:00 场景写「夜子时换日两说＋本报告采用口径」；instant（天文交节时刻精算）口径如实标注
      未暴露；unknown（仅日期）与四柱直给路径 `moment=null`，不补造交节信息。
    - F5 branch（仅时辰）档隐藏小数强弱得分：默认档 `show_score=False`，改定性档位＋精度受限
      说明；分值与推导依据在 full／evidence 档完整保留；minute 精度不受影响。
    - F7 首屏喜用行加「取法」标签：标签只从既有 `strength.useful_basis` 派生（从旺/从强→
      顺势；流通→中和流通；扶抑→扶抑；不命中→—），不另造口径。
  - **F10 三命通会胎元锚点逐字回验**：锚点登记底本 `sanming_tonghui_dz.dz.txt` L342
    逐码点比对为逐字命中，**保留原文不降级**；走查当时误判，源于回查了四库渠道
    （`sanming_tonghui_siku.dz.txt`／wikitext 繁体异文、行号不同）；未改 `dayun.py` 该行文案。
- **判据／读数**（2026-11-22 本机实跑）：
  - `python bazi/dev_tools/check.py --fast` rc=0；`--full` rc=1——[46] 全测面 171 个测试
    170 通过／1 红，唯一红为 `ci_surface_test.py`（两科 `eval/tiered_eval.py` 未入库前置），
    属既有脏树状态，非本批改动引入。
  - `report_views_test.py`＋`report_views_default_test.py` 共 17 项 passed；legacy
    `render()` md5 `fec6db475a4395d1af4c281ae34b6f62` 未漂移；audit 仍含 `zi_policy_explicit` 码列。
  - `python bazi/dev_tools/golden.py` rc=0，40 例；机械指纹 `e675a905c585dc0e`、措辞
    `9f66938f8d610790` 均未漂移，异常 0 条。
  - 根 pytest 168 passed／2 failed：两红均为既有状态（`ci_surface_test` 同一前置；六爻子进程
    金标指纹漂移，另一代理在改六爻）。
- **判据／可比性**：未改 expected／案例库／评分权重／规则注册表；analyze／narrate 计算路径与
  键面未改（analyze 顶层仍 32 键）；呈现层只动标签装配、文案映射与既有字段透传，未新增吉凶
  断语。读数口径未变，既有案例对齐分新旧可比。本批所有分数仍是古籍案例对齐分（回归审计用），
  不代表现实世界预测命中率。
- **已知遗留**：`bazi/references/api_spec.md` render `--view` 枚举滞后未含 default／full
  （先前批次遗留，是否补登记主控定夺）；新文件未入库，commit 前跟踪类门保持红。

## 2026-11-22 · 第八百一十二批（批次 819：entry_docs 并发超时修复 · lineage 进程级缓存）

> 编排批次 819。本批修 `bazi/tests/entry_docs_test.py` 在 16 路并发下撞 120s 单测帽
> （rc=124）的红；另对账两条并发 WIP 漂移（见下"范围外对账"）。

- **改了什么**：
  - `bazi/scripts/lineage.py`：`rule_set_version()`／`sources_revision()`／`engine_revision()`
    三个纯函数加进程生命周期缓存。版本号是静态树的内容哈希／git HEAD，同进程内树不变；
    旧版每例 `analyze()` 都重跑一遍（再起一次 git 子进程、全量重哈希规则/底本文件），
    剖面占单例 analyze 约 138ms/142ms。缓存只在本进程存活期有效，跨进程确定性对拍不受影响。
  - `bazi/tests/entry_docs_test.py`：4 路 `evaluate.py` 子进程评测合并为进程内一批真跑——
    `run_ids` 真起 chart→analyze、`run_eval` 真打分，函数与 CLI 入口同源；消除 359 例次
    重复 `all` 重跑与 3 次多余解释器冷启动／JSON 重装载；集合结构改为 id 级 `tune∩holdout=∅`、
    `tune∪holdout=all` 校验；`all_set_ok`／`external_ok` 纯谓词原样保留。负例⑤靶子字面量
    随 README 现行格同步（`cong_ge` 19/20 95.0%，旧 17/18 94.4% 已不在盘，旧 replace 空转）。
- **判据／读数**（2026-11-22 本机实跑）：
  - standalone 3 次 min/median/max＝**1.69／1.69／1.71s**（修复前整测 125.87s、并发 rc=124）；
    并发余量 120s/1.71s≈70×。
  - `run_all_tests.py` 16 路并发 **171/171 rc=0**（70.17s）；`check.py --fast` rc=0（67.38s）；
    `check.py --full` rc=0（145.11s，[46] 171/171）；根 pytest 连跑 2 遍均 **170 passed/0 failed**
    （140.99s／143.56s）；`entry_docs_test.py --selftest` 12 负例全红 rc=0。
  - Golden 指纹零漂移：机械 `e675a905c585dc0e`／措辞 `9f66938f8d610790`；评测下限
    tune 100.0% n=61／holdout 100.0% n=298 未变。
- **范围外对账**（并发 WIP 中间态与登记脱节，非本批改动引入；只同步登记/文档常数，未改判据）：
  - `tests/single_source_candidates_test.py` 读者数按 5 文件静态扫描实测回补
    （`chart_summary 10 / strength 18 / xunkong 3 / conclusion 9 / tai_yuan 3 / pillars 18`，
    `ming_shen_gong 0` 不变）；归并结论未改。
  - 根 `README.md` 补回六爻源码直跑 `cd liuyao` 命令块（`scripts/chart.py`，在盘实测 rc=0），
    满足 `skill_routing_test.py` 路由可达性判据。
- **判据／可比性**：未抬任何超时帽、未跳过/降级/缩面；未改 expected、评分权重、案例书载真值
  与引文逐字串；评测为进程内真跑（非 mock、非缓存造绿）。读数口径未变，既有案例对齐分新旧可比。
  本批所有分数仍是古籍案例对齐分（回归审计用），不代表现实预测命中率。
- **已知遗留**：六爻 `scripts/lineage.py` 为零耦合独立副本，未同步本缓存优化；工作树仍有
  130+ 项未提交 WIP，上述读数只对本次实跑状态负责。
