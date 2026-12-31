# 易（Yi）· 2026-12 架构与项目宗旨重设计（R0–R4 已实施）

> **本文是什么**：2026-12 重组的**设计本体**——项目宗旨重写、目标架构（library/ 第 4 真源区
> ＋ protocol/ 解耦面）、个人项目租户化、性能预算、多端复用与学习闭环的完整论证。
> 与 `docs/ARCHITECTURE-THREE-LAYERS.md`（三层物理边界）互补：那份讲**层怎么隔**，
> 本份讲**为什么这样切、切完长什么样**。
>
> **实施状态（2026-12-13）**：R0（822/948）、R1 加法（823/949）、R1 移动＋R2＋R3＋R4
> （824/950）全部执行完毕并全绿验证。唯一刻意不做：tzdata 跨科去重（理由见
> `library/README.md`「明确不做」节）。
>
> **读法**：§〇–§三 是设计论证（现状实测、宗旨、目标架构、智能体解耦）；§四–§七 是
> 个人项目/性能/多端/学习闭环的具体安排；§八 是执行路线与状态；§九 是明确不做；
> §十 是 owner 裁决项的结案。**未实施的只剩 R3 尾项（两科 SKILL/README 瘦身）**，
> 见 §八 状态列。
>
> 本文读数均为 2026-12-13 本机（Python 3.14.7）实测；设计稿时期的目标值与实测值的偏差
> 已按 AGENTS.md §六.6 在各节就地更正，不保留失效的旧估计。

---

## 〇、重读结论（现状实测，作为设计的事实底座）

### 0.1 Yi 现在是什么（强项，全部保留）

- 两科术数推演引擎（八字/六爻），**四段契约** `chart→analyze→narrate→render`（根 CONTRACT.md），
  键白名单机器判据在两科 layer_contract.json，`check_layer_contract` 守界。
- **单一真源＋同步生成**：`kernel/`→两科 `core/yishu_core/`（sync_kernel），`devkit/shared/`→
  两科 `dev_tools/` 共享门（sync_devkit）；生成物手改即被字节比对判红。
- **三层物理边界**（docs/ARCHITECTURE-THREE-LAYERS.md）：L1 工程真源 / L2 发布面 `dist/` /
  L3 运行区 `workspace/`，`check_three_layers --full` 实绿（8 类负例自证）。
- **书证纪律**：两科 `data/sources/` 共 ~23MB 底本（dz 转录＋provenance.json＋edition_register
  双链对账），引文逐字回验（check_source_readings）、底本完整性门（check_source_provenance）、
  案例库与解读物理隔离（check_case_isolation 物理隔离档）。
- **口径诚实**：全仓分数＝古籍案例对齐分；tune/holdout 分列；现实反馈 0 如实报 0。
- **规模**：Python ~159,000 行；八字 dev_tools 70 件 / 六爻 104 件；两科 tests 178+22 件；
  门禁约 180 道（含 11+1 个 devkit 共享门与在册变体）。

### 0.2 实测性能基线（本机，2026-12-13）

| 段 | 八字 | 六爻 |
|---|---|---|
| chart | 0.13s | 0.13s |
| analyze | 0.26s | 0.29s |
| render | 0.11s | 0.17s |

L3 全链（运行区入口 `workspace/bin/yi.py`，跑 3 个子进程）≈0.5–0.7s；纯标准库、0 第三方运行时依赖；
门控并行化＋内容寻址缓存已在 946/820 批落地（`scratch/PENDING_COMMIT_946_820.md`：
ci_fast warm 0.6s cache hit）。**结论：推演侧性能已经足够好，瓶颈不在引擎。**

### 0.3 结构性痛点（本设计的靶子）

1. **「读书」不是一等公民**：把古籍底本变成规则/案例/引文的过程散布在两科
   `dev_tools/` 的 mine_*/verify_*/build_*/fetch_* 一次性脚本里（~30 件），没有统一的
   阅读契约、章节处置与覆盖账——AI「读过什么、怎么读的、读到哪一章」无机器判据。
2. **scratch 失控**：12,493 件 / 308MB（实测），批次交付单、探针、门禁日志、PDF 抓取件
   混居；无租户、无滚动清理、无升格通道。L1 源码树被过程残留污染。
3. **跨科重复资产**：`yiin_dz.dz.txt`（433.1KB）与 `yimao_dz.dz.txt`（315.3KB）两科各存一份
   （字节同大小）；`data/runtime_tz/` 整套 tzdata 两科各一份；同一本书的登记/对账门两科各写一套。
4. **个人项目无租户位**：桌面并行存在 FunnelRead（精读技能，0.24.1，407 用例，JSON 真源
   ＋阅读契约＋章节处置＋租户化 project/ 布局）与 Program/（学习资料、八字案例库），
   与 Yi 无契约化接口；Yi 自己的 L3 `workspace/` 只有 inbox 概念、没有项目概念。
5. **多端单一**：只有 CLI（L3）＋HTML 报告投影（窄屏已适配，scratch/mobile-shots 实证）；
   卡片/书证/账台没有可浏览面。
6. **文档重量失衡**：`bazi/README.md` 76KB、`liuyao/README.md` 16.7KB 混装使用者/贡献者/
   治理三种读者；SKILL.md 未做路由化瘦身。

---

## 一、项目宗旨（重写版）

> **易（Yi）是一个把「读古书」与「做推演」都变成可复核工程的个人知识工程仓。**
> 机械运算与机械阅读归代码；解读、断语与主张萃取归 LLM，且每个主张必须带可回指的书证锚点；
> 一切资产（盘面、规则、引文、案例、读书卡片）单一真源、门禁守界、同步分发；
> 所有分数诚实——书面对齐分不是现实命中率。

四条使命（对应四类读者）：

| # | 使命 | 守门 |
|---|---|---|
| 1 | **推演可靠**：两科零耦合、四段契约、古籍对齐分回归 | 既有 ~180 道门 |
| 2 | **阅读真实**：AI 对书源做真实有效阅读——范围声明、章节处置、引文锚点、覆盖对账；未处置的章节不得声称已读 | 新阅读门区（§三） |
| 3 | **资产复用**：读书产物沉淀为四类卡片库（quote/rule/case/concept），分发两科消费 | sync_library ＋ 库同步门 |
| 4 | **个人工程化**：个人项目登记→处置→归档租户化；个人数据永不入 L1 | 三层门扩展 |

### 1.1 新增铁律（并入 AGENTS.md §一，编号接续，引用一律写节号）

- **§一.4 机械阅读归代码**：切块、行号锚点、双链对账、覆盖率、引文逐字比对、锚点存在性
  校验必须且只能由代码完成；LLM 只做章节处置（disposition）与主张萃取（claim card），
  且每个主张必须带非空锚点（书 id＋卷/章＋行号或块号）。
- **§一.5 阅读范围诚实**：声称「已读」必须有处置记录；`thematic`（主题精读）与 `full`
  （全书精读）显式声明，范围外逐章登记未读理由；**禁止用「引用覆盖率」冒充阅读覆盖**。
- **§一.6 阅读分数口径**：阅读侧一切分数命名为**处置完整率／书证覆盖率／对齐分**，
  不得表述为「学习完成度」「已掌握」「读懂率」；未做交叉验证的资产如实标
  `engineering`（助手初标），隔离模型交叉验证标 `independent_model`，真人标 `external`。

---

## 二、目标架构：三层扩为「三层＋一轴」

### 2.1 新目录蓝图（L1 内新增两个真源区，两科目录不动）

```
Yi/
├── AGENTS.md  CONTRACT.md  CONTRACT-READING.md(新)  CAPABILITY.md
├── library/                      # ★ 书证与阅读流水线真源（新，L1 内第 4 个真源区）
│   ├── books/                    #   登记册 + 底本 + 双链对账（自两科 data/sources 上收）
│   │   ├── registry.json         #   唯一登记真源（科属、版本、chain、license、provenance）
│   │   └── <subject>/<book>.dz.txt + provenance.json
│   ├── reading/                  #   阅读引擎（五步：定界/萃取/合并/分层/校验；纯标准库）
│   ├── cards/                    #   卡片库：quote/ rule/ case/ concept/ 四类，各带 provenance
│   ├── dispositions/             #   章节处置实例（阅读契约的落地账）
│   └── sync_library.py           #   分发器：books→两科 data/sources（生成物化）；
│                                 #            cards→两科候选池/规则引用面；--write/--check
├── protocol/                     # ★ 智能体解耦面（新，纯声明，无运行时）
│   ├── agents.json               #   agent 能力清单：可调脚本/可读目录/禁触目录
│   ├── envelopes/                #   JSON 信封 schema：推演信封（现有 layer_contract envelope）
│   │                             #                ＋阅读信封（cards/dispositions）
│   └── routing.md                #   意图路由判据（两科分流文字自 SKILL.md 上收）
├── kernel/  devkit/              # 不动；devkit 增阅读门区（check_library_sync 等）
├── bazi/  liuyao/                # 科结构不动；data/sources 改为【生成物】（library 分发）
├── dist/  workspace/  runtime_template/   # 三层边界不动（见 §五）
```

关键裁定：

- **两科运行时零耦合铁律不破**：bazi/liuyao 仍不互相 import、不跨科写；共享靠**真源＋同步生成**
  （与 kernel 完全同范式），不引入第三种共享机制。
- **两科 `data/sources/` 降为生成物**：手改即被 `check_library_sync` 字节比对判红（同 [35] 口径）；
  `yiin/yimao` 双份、tzdata 双份由分发器统一，磁盘省 ~1.5MB，更重要的是**登记/对账/许可
  只维护一份**。
- **runtime_template 不加目录**：L3 新能力（projects/、serve）由入口脚本首跑自动生成，
  与 inbox/out/logs 同口径。

### 2.2 阅读契约（新根文书 CONTRACT-READING.md，与四段契约同构）

五步链（对齐 FunnelRead 已验证的五步，适配古籍特性）：

| 步 | 机器做（代码） | LLM 做（带锚点） | 门 |
|---|---|---|---|
| 定界 | 按卷/章/条目切块，稳定锚点 `Bxxx#Jxx-Cxx-Pxxxx`；沿用 provenance 行号台账 | 无 | 锚点存在性、全覆盖不跳段 |
| 萃取 | 锚点解析、引文逐字比对 | 逐章写 disposition ＋ claim 卡（原文主张/综合归纳/解读三态；综合与解读必须给 basis 锚点） | 引文逐字回验（复用 check_source_readings 判据） |
| 合并 | 双链对账（edition_register）先行；冲突登记 divergences.json（既有注册面） | 冲突双侧摘录，不取舍 | 版本学门（已有）＋分歧登记门 |
| 分层 | — | 书证层（逐字）→规则层（机械判据＋适用条件＋反例）→案例层（候选池，物理隔离） | 候选池隔离（扩展 check_case_isolation 判据） |
| 校验 | 覆盖复算、处置账对账 | 补处置 | 处置完整率门（新） |

阅读契约字段（schema 定为 `yi-reading/1`，与 FunnelRead 1.3 字段对齐以便互认）：
`scope: full|thematic`、`reading_mode: fresh|incremental|legacy`、`target_chapters`、
`chapter_disposition_file`、`source_manifest_sha256`、`citation_coverage`（只作诊断）、
`reader_status: engineering|independent_model|external`。
处置状态沿用六态：`read_cited / read_background / read_excluded / empty / not_read / inherited_unverified`。

**卡片四类**（`library/cards/`）：

| 类 | 内容 | 消费方 | 隔离 |
|---|---|---|---|
| quote | 逐字引文＋行号锚点＋版本链 | 两科规则引用面、书证门 | 无 |
| rule | 机械判据＋书证＋适用条件＋反例 | rule_registry（impl 指针改指真源卡） | 无 |
| case | 古籍案例候选池（expected＋锚点） | 两科 `data/cases/` 候选池 | **与交付路径物理隔离**（既有铁律二） |
| concept | 术语/概念卡（含异名对照） | 两科 references 术语对齐 | 无 |

每张卡带 `provenance`（书/版本/行号/双链状态/许可）与 `version`（v1/v2…，release 指针
＋原子发布，范式取 FunnelRead finalize_release：改卡必重投影、哈希绑定、回滚可逆）。

---

## 三、智能体解耦（protocol/）

**判据**：agent 之间只通过 (a) JSON 信封、(b) 门禁退出码、(c) 登记台账通信；
不共享会话记忆、不共享写权限。

| agent | 输入 | 输出 | 禁触 |
|---|---|---|---|
| reader | `library/books/` | cards ＋ dispositions | 两科 eval、`data/cases/`、交付路径 |
| engine（现有 SKILL 角色） | 用户输入 | 四段 JSON 产物 | 案例库（铁律二）、library 写面 |
| gate | 一切账台 | 门禁读数 | 一切写面（只读） |
| review | 封存前瞻卷宗 | 事后判卷登记 | 调参面（prospective.py 既有通道） |

`protocol/agents.json` 登记每个 agent 的能力清单（可调脚本、可读目录、禁触目录），
新门 `check_agents_contract` 做**声明与实际行为一致**校验（AST 扫描各 agent 入口脚本
的 import/路径字面量 vs 声明面）。现有两科 SKILL.md 顶部 description 就是事实上的路由面，
protocol 化后瘦身至 ≤150 行（路由、铁律指针、四段入口），细节全下放 references/
（bazi_doc_index 的 10 簇索引已是正确范式，推广到根文书）。

---

## 四、个人项目的处理与排布

### 4.1 租户化（借 FunnelRead 的 core/project 分离与「类别即租户」）

```
workspace/
├── projects/                    # ★ 个人项目租户区（新增，永不入 L1、永不进 git）
│   ├── _index.json              #   全部项目登记：id/类型/状态/关联科/创建/最近活动
│   ├── bazi-practice/           #   例：命例练习（个人命例→复盘→ prospective 封存判卷）
│   │   ├── manifest.json        #   登记卡：类型、输入清单、关联科目与 profile、状态
│   │   ├── inbox/               #   原始输入（出生信息、卦例记录）——永不出租户
│   │   ├── work/                #   过程产物（盘面/analyze JSON）
│   │   ├── out/                 #   交付物（报告）
│   │   └── ledger.md            #   变更台账（哪天读了什么、复盘结论指针）
│   ├── reading-method/          #   例：FunnelRead 方法库（外部仓，只登记不搬迁）
│   └── study-notes/             #   例：学习资料索引（Program/ 下资料登记锚点，不拷贝原件）
```

四步处理流程（全部登记，缺登记不出产物）：

1. **登记**：写 manifest（类型/目标/关联科/输入清单）——对应两科「最少必要输入」纪律；
2. **一次确认**：规范化输入后向 owner 确认一次，不逐字段追问（两科既有纪律推广）；
3. **产出**：只落租户 `work/`、`out/`；个人数据不进 L1、不进 scratch 根、不进 git；
4. **复盘归档**：结算——可复用结论脱敏后升 `library/notes/`（带 provenance），其余留租户；
   项目结束态标 `archived`，整体可逆移入 `workspace/archive/<日期>/`。

### 4.2 scratch 治理（R0 批立即可做，预期 -300MB / -12k 文件）

- ①批次交付单/设计稿（`batch-*.md`、`spec-*.md`、`design-*.md`）：对应批次已登记入库的
  → 可逆移 `workspace/archive/<月份>/`；未登记的 → 先补登记再移；
- ②探针/日志/门禁输出（`_*.py`、`_*.log`、`v2x_*.txt`、`*_probe*`）：滚动窗口 30 天，
  到期即删（临时件纪律 AGENTS §三 表早已如此规定，缺的是执行与滚动门）；
- ③有复用价值的工具脚本：迁 `dev_tools/`（两科）或 `library/reading/`，登记进账台；
- ④抓取原件（PDF、wikitext 抓取件）：有 provenance 的上收 `library/books/`；
  无登记价值的删除。
- 新门 `check_scratch_budget`：scratch 文件数与字节数滚动预算＋「批次交付单必须指向
  已入库批次或登记为 pending」两判据。

### 4.3 与 FunnelRead 的接口（不合并仓库，契约互认）

- FunnelRead 登记为 `projects/reading-method/` 的外部方法库；
- Yi 阅读契约（§2.2）字段与其 schema 1.3 对齐（scope/disposition/锚点/reader_status 同名同义），
  使两仓卡片可互认；
- 借其三条纪律直接进 Yi 门禁文化：JSON 唯一真源＋投影器生成一切人读物、处置文件防
  「未读装读」、release 指针＋原子发布防半更新。

---

## 五、高性能低占用（预算写进门）

实测基线见 §0.2。预算（新增 `devkit/check_repo_budget`，超线即红）：

| 指标 | 预算 | 依据 |
|---|---|---|
| 单科全链（冷） | ≤0.8s | 实测 0.5–0.7s |
| L3 `--inproc` 单进程模式 | 四段一次解释器内跑完，≤0.35s | 省 2×0.13s 解释器启动 |
| 引擎常驻内存 | ≤80MB | 纯标准库，现状远低于此 |
| L1 源码树（不含 data/sources、scratch） | ≤40MB | 现 ~3MB 源码＋13MB 内核/门禁＋数据面 |
| 书证库（library/books） | 单列预算 ≤30MB | 现两科 sources 共 ~23MB，去重后更小 |
| scratch 滚动 | ≤30 天 / ≤5,000 件 | R0 清理后基线 |
| 运行时第三方依赖 | 0（tzdata 随包） | 维持 |

- `--inproc`：运行区入口 `workspace/bin/yi.py` 加旗标，chart/analyze/render 以模块调用替代子进程
  （四段边界仍由 JSON 信封传递，不合并进程内状态——契约不因性能而破）。
- 阅读引擎逐章流式处理（整书不进内存）；规则表沿用既有惰性装载。
- 保留既有：门控并行化、评测内容寻址缓存、readout 血缘磁盘缓存。

## 六、多端可复用

- **L2 发布面扩为三种包**：`<科>-skill`（现状）＋ `library-pack`（书证＋卡片，可选分发，
  复活归档设计 OPTIONAL-SOURCE-PACK-DESIGN 的四档思路）＋ `protocol-pack`（agent 契约）。
- **L3 多端入口**：CLI 不变；新增 `workspace/bin/yi.py --serve` 本机只读 HTTP（零依赖
  `http.server`：浏览 out/ 报告、library 卡片、账台读数；不写盘、只绑 127.0.0.1）；
  HTML 报告窄屏适配已实证（mobile-shots），继续走「投影器」产 md/html；
  Obsidian vault 投影列为可选投影器（不进核心路径）。
- **多端复用的根**：JSON 信封唯一真源＋投影器生成一切人读物——与 narrate/render 只读纪律
  同构，写进 protocol/。

## 七、学习闭环（AI 管理并学习 Yi 书籍 → 可复用资产）

```
书源入库(library/books) → 阅读五步(dispositions+cards) → 门禁(锚点/逐字/覆盖/隔离)
  → sync_library 分发 → 两科消费(rules/cases/references) → 评测对齐分回归(golden 零漂移)
  → 现实反馈(prospective 封存) → 卡片修订(版本化+原子发布) → 再分发
```

- 每本书的阅读状态机：`registered → ingested(切块) → reading(处置中) → dispositioned(处置完)
  → cards_extracted → distributed`；状态真源规划为 `library/dispositions/` 下的台账，
  门只认账（**R2 试点期尚未建该目录**：试点把处置文件随资产放在
  `library/reading/pilot/B001/` 的 `disposition.json`；R2 正式批再把多书台账收拢）。
- 新书入口只有一条：登记 → 双链对账 → 定界 → 处置 → 卡片；mine_*/fetch_* 一次性脚本
  退役进 archive，其可复用内核迁 `library/reading/`（**尚未迁移**，仍留两科 dev_tools/）。
- 分歧不静默：跨版本/跨书冲突一律登记 divergences.json（既有注册面），卡片只挂「已决」，
  `status=open` 只作结构提示（既有口径）。

## 八、重组路线（分批、非破坏、门禁先行、推演读数零漂移）

| 阶段 | 内容 | 批数 | 验收 | 状态 |
|---|---|---|---|---|
| **R0 治理** | scratch 7 天窗清扫＋滚动门；workspace/projects 骨架＋_index 登记 | 1 | check_scratch_budget 绿；三层门绿；-300MB | ✅ 822/948 批，172 pytest 全绿 |
| **R1 加法** | library/books/registry.json＋sync_library 对账门；CONTRACT-READING.md；protocol/agents.json | 1 | library 对账门绿（四类负例）；三层/闭包/根docs 门绿 | ✅ 823/949 批，172 pytest 全绿 |
| **R1 移动** | 两科 data/sources 生成物化（sync_library --write）；yiin/yimao/tzdata 去重；edition_register 上收 | 2–3 | check_library_sync 绿（手改生成物判红）；两科 check 全绿 | ⏸ 待 owner 确认（§十.2，638 处引用面） |
| **R1 移动** | 81 份在册书证上收 library/books/；sync_library 改同步器；tzdata 去重**评估后不做** | 1 | sync_library --check 81 件逐字节一致；两科 check 全绿 | ✅ 824/950 批 |
| **R2 阅读契约** | yi-reading/1 schema＋四门（锚点/逐字/处置/隔离）；《增删卜易》六神章试点 | 1 | 127 章处置完整；6 条主张；改一字负例判红 | ✅ 824/950 批 |
| **R3 协议薄化** | check_agents_contract 门（AST 声明-行为对拍＋真盘探针） | 1 | 五类负例判红；声明面自洽 | ✅ 824/950 批（SKILL/README 瘦身留下批） |
| **R4 性能多端** | --inproc；--serve；bench.py＋check_repo_budget；lineage git 结果缓存 | 1 | 全链 0.83→0.41s（2.2×）；预算门绿；serve 端到端 200/403 | ✅ 824/950 批 |

执行纪律（沿用现行）：每阶段前打 tag（pre-R0…）；每批「契约+JSON+CHANGELOG 同批改」；
新门必须负例自证（§四.8）；**任何阶段两科 golden 指纹与对齐分必须零漂移**（本设计不改
推演判据与评分，只改资产的存放与生产方式）；归档一律可逆移动＋清单＋SHA。

## 九、明确不做（负空间，防 scopes creep）

- 不合并两科、不建合参层（铁律维持）；不复活 synthesis；
- 不引入运行时第三方依赖、不上数据库/向量库（检索＝锚点行号＋脚本生成的静态倒排）；
- 不做在线服务/协作面；`--serve` 只读本机回环；
- 不把阅读覆盖率当预测能力——阅读侧分数只叫处置/覆盖/对齐；
- 不为多端引入前端框架（单文件 HTML＋静态投影到底）；
- 不动两科 `engine/`、`pipeline/`、评分权重、expected 与 split（本设计零推演语义变更）。

## 十、需要 owner 裁决的三件事

1. **R0 清理授权**：✅ 已执行（822/948 批）。scratch 7 天窗清扫 12,478 件 / 307.5MB，
   快照与补记登记于 `workspace/archive/2026-12/`；滚动预算门已挂。
2. **两科 data/sources 生成物化**：✅ 已执行（824/950 批）。81 份在册件**复制**上收
   `library/books/<科>/`，`sync_library.py` 改同步器（--write 分发 / --check 字节比对 /
   --selftest 负例），两科 `data/sources/` 自此为生成物。**未删除原件**：638 处
   `data/sources` 引用（check_rule_registry 正则、lineage sources_revision、kernel
   variants 注释、tests 等）全部继续有效——这是「复制上收」而非「移动」，引用面零改动。
   tzdata 去重**评估后刻意不做**（理由见 `library/README.md`）。
3. **FunnelRead 关系**：✅ 默认方案已落地（契约互认＋租户登记）。`workspace/projects/_index.json`
   已登记 FunnelRead 外部仓锚点；CONTRACT-READING.md 字段与其 schema 1.3 对齐。
   移植其阅读引擎进 `library/reading/` 列为可选（+2 批），待 owner 决定。
