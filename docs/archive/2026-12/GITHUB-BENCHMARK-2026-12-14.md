# GitHub / PyPI / 引用核验 同类项目与古籍精读工程对标报告（2026-12-14）

> 调研范围：①术数排盘/推演引擎开源库（八字、六爻、多体系）2026 冬新批次；②**引用核验 / 引文对账 / 古籍精读流水线**类项目（与 L1 仓阅读流水线同初心）；③本仓公开发行树（LinHoMo 系）对账与 Skill/MCP/DSH 插件生态收录现状；④上轮（2026-11-20）遗留建议的落地对账。
> 本报告**只做调研与对标**，不改仓库实现、数据或契约；不复制第三方代码、规则表与断语。
> 口径声明：外部项目分数/能力描述均来自其仓库自述与可核验文件，"未核到"如实标注；Yi 仓库内一切分数仍是**古籍案例对齐分**，不代表现实预测命中率；医疗、法律、投资与重大决策以专业意见为准。

## 0. 回执摘要

- **报告路径**：`docs/GITHUB-BENCHMARK-2026-12-14.md`（本文件）；抓取件在 `scratch/bench/2026-12/`（不入库，11 份）。
- **核验规模**：三条并行调研线——引擎类 12 仓、引用核验/古籍精读类 8 仓、公开发行树 3 仓 + 生态面 4 渠道（Smithery / glama.ai / mcp.so / awesome-dsh-plugin）；主线程另直核 6 项（PyPI JSON、外部基线文档、算法审计文档、来源校勘记录、ai-eval 规范、yaomancy 复核）。
- **上轮对账结论**：上轮 10 条建议中 **P1-1／P1-2／P1-3（808 批）与 P2-2（809 批）已落地**（结构化警告、规则版本与 lineage 三元组、三级评测 L0 否决项），P1-4 部分落地（六爻侧互斥条已有），P0-2 已落地（NOTICE §1 + `docs/SOURCE-LICENSES.md` 机读块），P0-1 部分落地（dist manifest 排除面机器清单在，逐条断言面以现行门为准），P2-1／P2-3 未落地。
- **本轮最重要发现**：
  1. **支持性判定层缺口**：四个引用核验项目（veriquote / citefact / verbatim-citation-gate / LettuceDetect）都在"引文逐字"之上有一层"引文是否**支持主张**"的判定，且强制该层携带逐字证据、失败报 unverified 不静默通过——Yi 逐字回验门已强，支持性层缺位，是本轮暴露的最主要缺口。
  2. **来源校勘语义层**：destiny-core 的来源校勘记录（底本索书号、异文不静默替换、缺文登记不伪造补文、第二底本不可合并的记录）是 `check_source_provenance` 物理层之上缺的语义层。
  3. **公开面落后本地至少 5 项**：主仓 README 未提 yi-init／阅读流水线／protocol／library 书证真源／172 pytest；两个插件发行仓停在 2026-10-27 且与主仓目录互相矛盾；生态面四处零收录。
  4. **差异化优势确认**：同赛道 12 个引擎项目无一具备"案例库物理隔离 + tune/holdout 分出分 + 门禁负例自证"体系；公开量化"LLM 心算 vs 挂工具"差距的评测集（nhatnguyet ai-eval）与 Yi 口径互补。
- **采纳表**：新增 13 条（采纳 4 / 部分采纳 6 / 拒绝 3），见 §3；最小可采纳集 P0 2 项、P1 3 项、P2 4 项，见 §6。

## 1. 调研方法与可信度边界

1. **通道**：GitHub 限流期间以仓库 HTML、raw README、atom 订阅源、PyPI JSON API（`pypi.org/pypi/<name>/json`）取数；`platform_search`（GitHub 垂直）与 web 搜索并用；三个子代理并行核验后主线程抽重点对象复核关键文件原文。
2. **事实卡字段**：真实 URL、许可证（LICENSE 文件有无及类型）、创建/最近提交、活跃度、测试与 CI、目录结构、确定性（LLM 在链路什么位置）、流派处理、书证可追性、发布通道、数据来源、可借鉴点。
3. **不做的事**：未安装、未运行任何候选项目；未复制其代码、表或断语；各仓自述的基准数（如 823 项门禁、600+ 回归）按"项目自述"标注，未经 Yi 基准集复验。
4. **与上轮的关系**：上轮 9 个候选仓本轮不重复开卡（divicast 近况单独复核见 §2.4）；本轮候选与上轮零重叠，均为 2026-09 以后新建或上轮搜索未触达的项目。

## 2. 事实卡

> 本节整段描述外部候选仓，其中路径字样（如 `tests/`、`docs/…`）均指**外部仓**内结构，不是对本仓的声明。

### 2.1 术数引擎类（12 仓）

总表（详情卡留存于抓取件）：

| 项目 | 许可 | 最近提交 | star | 有无测试 | LLM 位置 | 书证锚定 | 发布通道 | 一句话定位 |
|---|---|---|---|---|---|---|---|---|
| YiShouDi/liuyao-mcp | MIT（仅罩规范文档） | 2026-12-08 | 0 | **无代码在仓** | 解读层（引擎已出 verdict） | 七典点名，回指未核到 | 远程 MCP 直连 | 闭源神经符号六爻 MCP，仓内只有发布壳 |
| wang-er-1-2003/comprehensive-shushu-engine | **GPL-3.0** | 2026-10-28 | 2 | 无 | 无 LLM | 公版逐句数字化，回指未核到 | 仅源码 | 35 体系古籍复原机判 Electron 仓 |
| Brhiza/mingyu | MIT | 2026-12-14 | 651 | 有 tests+CI | 提示词消费侧（另 INT8 意图路由） | 每条依据可核验+审计文档 | Web+MCP+Release+API | 48 术数排盘 + AI 提示词工作台，同类最大 |
| personalxz000001-debug/white-whale-bazi | MIT | 2026-11-15 | 2 | 有 tests+CI | 解读层（Schema 约束口径） | 公版 130 组检索带原文核对 | pip+MCP+Smithery | 真太阳时八字底座 + 反和稀泥协议 |
| fzhmi18/destiny-core | **AGPL-3.0**/商业双协议 | 2026-12-13 | 1 | vitest+门禁报告入库 | 无（Skill SOP 先核验后解读） | 来源校勘记录+缺文标注 | npm+MCP+Skill | 确定性多体系内核，图哈希+双协议 |
| red-fire-99/mingli-oracle | MIT | 2026-11-04 | 5 | 157 断言+512 例双实现对拍+CI | Skill 消费脚本输出 | 未核到（自撰文案库） | Pages+源码 | 零依赖纯 stdlib 双科排盘 |
| chancelu/iching-changing-lines | MIT | 2026-12-14 | 0 | 有 test/（8 canonical vectors） | 无 LLM | 朱熹七法（无逐条引文） | npm | 极小反幻觉变爻引擎 |
| Nhat-Nguyet/nhatnguyet-lunar-ziwei-bazi-numerology | MIT / CC BY / CC BY-NC | 2026-12-08 | 41 | **17,291 共享向量**+CI | 无计算参与，四件套喂 LLM | **by book and chapter**+pd_basis | npm+PyPI+HF+DOI | 天文级 13 国历法 + 最强书证与向量集 |
| Stardustll/yijing-divination | MIT | 2026-12-14 | 3 | node:test+selfcheck+CI | 解读层（按需显式开启） | research 考据卷 | Docker+Release+APK | 三派六爻工作台 + 记验卦 + 按需 AI |
| qq250113397-dotcom/mingli | MIT+CC BY-SA 文本 | 2026-06-21 | 2 | vitest（无 CI） | 无 LLM | **每文件 Frontmatter 来源** | CF Workers 站点 | 有来源古籍检索的紫微馆 |
| xiaoy-sec/MeihuaYISHU | **无 LICENSE** | 2023-05-05 | 9 | 无 | 无 LLM | 无 | 仅源码 | 已死仓，相关度低 |
| rushwei/xuan | **无 LICENSE** | 2024-05-10 | 7 | 无 | 无 LLM | 无 | 源码+在线站 | 已停仓，相关度低 |

重点卡一：**Nhat-Nguyet（全场质量最高，与 Yi 初心重合度最高）**

- 书证面：359 万张开放命盘的解读"quote the classics **by book and chapter**"；373 部公版古籍全文数据集（72.7M 字），每部带 `pd_basis` 字段说明公版依据；知识集 894＋1,589 条古籍引文按单元挂原文。
- 评测面：`ca-kiem/` 共享测试向量 17,291 核心用例（输入 `vao`、期望 `ra` 双列文件），TypeScript 与 Python 每次推送全过；提出 **Port Challenge**——任意语言重写引擎过全部向量即自证等价；`doi-chieu/` 与 iztro、lunar-javascript 做 19 万图全量对账，差异逐条归因（时区/置闰/子夜平局三类）。
- **ai-eval 集**：1,520 题（626 难题逐条带 `hard_case_reason`），量化"LLM 心算错误率 vs 挂 MCP 工具后正确率"；答案全部由引擎重算生成，评分器经术语集做三语干支名归一化；发布面留了空表——"结果只从真实运行来"。
- 流派面：school options 六项，"书有分歧时：默认取一种、**写明跟哪本书**、允许切换"，每选项有独立测试向量。
- 许可：代码 MIT；历法数据/术语/向量/古籍 CC BY 4.0；解读与知识数据集 CC BY-NC 4.0（商用需许可）——**数据资产不引用**。

重点卡二：**Brhiza/mingyu（最大体量，审计文档化最完整）**

- `docs/ALGORITHM-AUDIT.md`（主线程已读原文）：48 方法全覆盖——月相对 USNO 逐年对照（1900/2000/2024/2050 各约 50 事件，均值 15–16 秒；**2100 年 47 次超一分钟如实保留，不按样本平移硬修**，测试分列 60/120 秒上限）；星历对 JPL Horizons 三时刻（0.43–1.66 角秒）；农历对香港天文台 73,049 天逐日（73,019 天一致，5 段差异逐条列明）；ΔT 表链 IERS 公告；规则修正（周易变占取《易学启蒙通释》次序、八字岁运补齐三合三刑）均挂书源链接；`temporal-integrity` 测试固定参考时刻逐项检查 48 入口 × 5 档提示词共 240 组（周岁/虚岁/时间窗口径，含 2024-02-29 闰日回归）。
- 流派取证顺序机制：44 项支持初排流派选择，勾选次序决定各法取证顺序；`GET /api/prompts` 可查每法可用流派。
- 第三方数据许可逐目录分离标注（维基文库 CC BY-SA 的周易经文、MIT 的星历）。
- 与 Yi 门禁对比：它是**文档化审计面**（人读 + 可复跑命令），Yi 是**机器门禁面**（门+负例自证）；两者互补，Yi 缺的恰是"外部对照源+样本量+差异记录"这一层人读文档。

重点卡三：**white-whale-bazi（警告回执与反和稀泥的工程化范本）**

- `compare-solar` 命令：平太阳时钟表直排 vs 真太阳时校准逐柱对照，直接输出"日柱/时柱发生实质翻转"偏差诊断表——警告结构化的最直观样本。
- protocol/ 内"反和稀泥 JSON Schema"：把口径诚实铁律机器化成 LLM 输出约束（唯一肯定句、禁止两头讨好、禁止顺杆改口）。
- 开源边界明牌分表：历法底座开源、四脉裁决链与 823 项门禁锁线上闭源——**闭源部分的一切分数不可核**。
- 隐私面：零浏览器本地存储、盲态加密、一键物理焚毁（对 Yi 暂无直接映射，形态可观察）。

重点卡四：**destiny-core（来源校勘与发布验收证据）**

- `docs/v1.3-sources.md`（主线程已读原文）——**来源校勘语义层**的现成范式：
  - 底本登记到索书号与页码（1946 竹林本，台湾大学图书馆 NTUL 索书号，PDF 页码逐段对应内容）；
  - 异文不静默替换：己丑=8／癸亥=7 保留 1946 底本值，"现代转写本常用 7/6，那些替换不被静默做出"；
  - 缺文登记：21 钱歌诀底本缺文记 `witness_omission`，给结构指引条目、**不伪造补诗**，"这是显式的版本缺口，不是宣称 21 钱计算无效"；
  - 第二底本（哈佛藏本，起 11 钱的另一种重量/歌诀方案）经目验**不可合并**，理由记录在案；
  - 校勘状态分级：`pending_collation` 如实自报"不是校勘本"；384＋92 签文全部标 `external_edition_adapter_required`，无一伪造书名/古诗/出处标记。
- graphHash：DAG 计算图哈希进结果身份（换流派=换哈希）；`gates.json` 门禁报告作为发布验收证据入库。
- 许可 AGPL-3.0-only + 商业豁免双协议——**Copyleft，只读参考，不引入代码**。

### 2.2 引用核验 / 古籍精读类（8 仓）

总表：

| 项目 | 许可 | 最近提交 | 核验架构 | 确定性占比 | 接口形态 | 一句话定位 |
|---|---|---|---|---|---|---|
| rickintoplace/veriquote | MIT | 2026-11-17 | Parse→Match→Judge 三步，合并分取 min | 高 | npm 库+CLI+Agent Skill | 让 LLM 先带逐字引文再写答案 |
| hearthresearch/citefact | MIT | 2026-09-15 | 三查最便宜优先：Citations→Quotes→Claims | 2/3 层确定 | CLI+report.json CI 门 | 对整份稿件审计引用/逐字/支持 |
| tonydzi/verbatim-citation-gate | MIT | 2026-12-14 | verbatim gate→skeptical judge 两段 | gate 全确定零 token | pip 纯函数库 | 抓捏造/错置引文的零成本门，fail-closed |
| MidnightDarling/collate | Apache-2.0+CC-BY-4.0 | 2026-11-28 | OCR 流水线 8 步+五步校对+四态自审；引用审计靠 kaozheng 技能 | 机械层确定 | Claude Code 等多宿主插件 | 中文历史文献 OCR 校对工作台，人终审 |
| yujh129/dsh-literature-agents | MIT | 2026-12-02 | 工具链+专家团；verify_citation 仅题录层 | 检索确定 | DSH 插件 | DSH 文献研究工作台 |
| KRLabsOrg/LettuceDetect | MIT | 2026-12-14 | token 分类→span 检测（无引文协议兜底） | 模型为主 | pip+HF+REST | 事后 span 幻觉定位，7 语言含中文 |
| interedition/collatex | **GPL-3.0** | 未核到（3,234 commits） | token 对齐→variant 表 | 100% 确定 | Java/Python 库 | 经典校勘学引擎 |
| zhaiyx2005/guwen-collation-agent | **未核到** | README 至 2026-10-19 | 纯检索出处识别→LangGraph 六节点+独立复核+弃权 | 指标 100% 确定 | FastAPI+CLI | 手写古籍校勘智能体，GA 溯源率作核心指标 |

重点卡一：**verbatim-citation-gate（确定性层最严格）**

- gate 零依赖零 token：NFKC+casefold+同形字折叠（刻意保守）+连字符修复+数字记法保全（上标/分数/比较符保为独立 token）→ **连续子串**匹配（拒绝 bag-of-words，frankenquote 必败）+ 词/数边界检查（"28" 不得命中 "28.5"，"indicated" 不得命中 "contraindicated"）。
- 三态 found / **misattributed**（真引文但在别的文档，单独暴露）/ not_found；fail-closed：空引文、坏 doc id 永不 found；judge 输出不可解析即 fail-closed；span 越界**拒绝而非裁剪**。

重点卡二：**guwen-collation-agent（与 Yi 阅读流水线初心最接近）**

- 出处识别零 LLM（纯检索），校勘推理与复核用 LLM；每处改动带【书名·篇名·朝代·版本】文献依据。
- **GA/GA_meta 双指标**：GA（出处可溯源率）只验证"目标字确实在引用 chunk 里"＝字面支持；GA_meta 验证书名/篇名/朝代/版本一致——明说"GA≠语义同源"（GA=1.0 与语义吻合度极低可同时成立），与 Yi"对齐分≠命中率"同一口径纪律。
- **复核独立检索硬约束**：复核节点必须独立检索，不复用校勘节点结果——否则"独立复核"是假的。
- 消融实证：无检索时 GA=0.0000（所有文献依据都是编的），有检索 GA≈0.98——**书证门的触发条件（有没有查）比阈值（分够不够）更决定行为**。
- 评估集设计：1,200 条三元组 + 200 抗过度校正保护样本 + 100 弃权样本；八项指标全部由编辑距离等确定性算法得出，"禁止任何模型调用"。

重点卡三：**veriquote / citefact（合并分与证据契约）**

- veriquote：合并分 = min(match 分, 支持分)——judge 错误永不抬高分数；引文协议 EVI1 在答题前就要求带引文附录（生成端预防，与 Yi 事后校验互补）；matcher 基准"按构造知答案"，正是 Yi 书证逐字回验门负例自证（AGENTS §四.8）的同构范式。
- citefact：引用归属显式成步（300 字符邻窗归属引用）；引文改过给词级 diff；LLM 判词**强制携带逐字 evidence 引文**；LLM 调用失败记 unverified 不静默丢弃；源被截断标 `source_truncated` 判词降级 provisional。

### 2.3 公开发行树与生态对账（LinHoMo 系）

**主仓 LinHoMo/Yi**：MIT；创建 2026-09-30，最近提交 2026-12-12（945 批在场改动）；star/fork 0；**无 Release 无 Tag**。README 已含三层架构（runtime_template、dist/、workspace/bin/yi.py、`docs/ARCHITECTURE-THREE-LAYERS.md` 全文在库）；最近提交含节气秒级时刻表（4,824 条）、IANA 时区/DST 双轴、六爻 `--tz`、tune/holdout 对齐分（95.1/98.9，自述为对齐分非命中率）。

**yi-plugins / yi-claude**：均 MIT；均创建于 2026-10-27 且当日后零推送；yi-plugins 仅 v1.0.0"五宿主首版"，yi-claude 无 Release；yi-claude README 内"309 批真机验证通过"与"未做真机验证"两处口径并存。

**清单① 公开面 vs 本地 2026-12 重构差距**（只列 README/Release 可见证据）：

1. 两个插件发行仓停在 10-27：无三层架构、无 yi-init、无阅读流水线字样。
2. 主仓 README 未核到：yi-init（架构文档反而写"无独立初始化脚本"，与本地 `bin/yi-init.py` 现状矛盾）、阅读流水线、`protocol/agents.json`、library 书证真源、172 pytest（公开提交写 168 项）。
3. 主仓 0 Release/0 Tag：三层架构文档承诺 dist 只经 Release/Tag 发布，公开面无兑现痕迹。
4. yi-plugins README 称"源在主仓 `plugins/`"，主仓 main 树**无该目录**（与本地树一致——本地根目录亦无 plugins/），两仓互相矛盾。
5. 公开 README 未提：yi-init 一键初始化、阅读流水线、protocol/agents.json、library 书证真源表述、172 pytest。

**清单② 生态收录现状**：

| 渠道 | 术数类可见情况 | LinHoMo/Yi |
|---|---|---|
| Smithery | 有术数 server 上架（cantian-ai/bazi-mcp、deeppath-ai/mcp-chinese-fortune 经搜索核到）；平台 2026-10-31 起转型 Arcade | 未核到 |
| glama.ai | bazi/liuyao 30+ server 活跃；只读纯计算型至少 5 个与 Yi 定位接近（mingjing-me/bazi-engine"pure computation / no fortune judgments"、yuanzi-bazi-agent-kit、XuanSeal、shunshi-liuyao-mcp 等） | 未收录 |
| mcp.so | bazi 18 条（含远程免费型与老牌 Cantian 407 star） | 未收录 |
| awesome-dsh-plugin | 全量 8,248 条实测检索：术数/占卜类约 15 个（dsh-xuanji 功能面与 Yi 最重叠）；无 LinHoMo | **零命中** |

注意项：WEIWEI0614/bazi-ziwei-engine 自述"回测历史预测、返回 hit rate"——与 Yi"对齐分≠命中率"口径正面相反，对外叙事时值得点名对比。

### 2.4 主线程直核补充

**0xf3cd/bazi（PyPI 同名包，单科但工程深度全场最高之一）**

- PyPI：v3.0.0（2026-11-19 发布），Python ≥3.11，零运行时依赖（标准库+随包数据），MIT+`THIRD_PARTY_NOTICES.md` 权利分列。
- 仓库有 `AGENTS.md`、`API_CONTRACT.md`、`EXTERNAL_BASELINE.md`、CLAUDE.md——与 Yi 的契约/门禁思路同构。
- `API_CONTRACT.md`（已读原文）：公开接口契约细到"哪些名称不属公开 API、repr 不属兼容承诺、错误消息前缀约定"；判据目录（criteria）显式区分 `premise`（关联条目完整前提）与 `condition`（只判局部事实）；结果状态六因枚举，`UNKNOWN`（缺坐标/流运不可用）与 `NOT_SATISFIED` 显式分开，`scope_complete` 标志完整性——与 Yi input_status/warnings 的口径同族且更细。
- `EXTERNAL_BASELINE.md`（已读原文）——**外部排盘基线差分**的完整范式，比上轮 P2-1 想法走得更远：
  - 16 合成输入 × 3 个外部排盘器（lunar-python 两流派、China95、Iwzwh）+ 自家 12 种配置；
  - 每条观测带 `captured_on_utc` 与证据指纹（`evidence_kind` 区分本地记录/原始响应正文）；独立指纹固定已准入的外部值；
  - 差异逐案登记（立春分钟相等、晚子时、闰二月、起运年份标签口径），明说"逐案例匹配不保证整个来源有同一个匹配配置""排盘器一致本身不裁定命理规则"；
  - 起运数据分字段保存（duration/start/labels 分开），"不将分量加到出生日期上伪造来源未报的时间戳"。
- 中文 API 面向中文用户（`八字`/`命盘`/`十神` 类型别名），CLI 输出颜色码处理、知识条目"来源、前提与读法"齐备。

**yaomancy/liuyao-engine 复核（上轮存疑项关闭）**：上轮 §2.2.1 标"未复核到 90% 覆盖率门槛原文"——本轮 README 出现原文：`pytest` "含对 najia 的差分校验，覆盖率门槛 90%"，存疑项关闭；另确认新增 `build_reading(category=...)` 入口与 yaomancy.com 产品链接；新增 `docs/DESIGN.md` 设计取舍专文（"凡进核心，必可被独立交叉验证"主线）。发布面仍无 PyPI、无 GitHub Release（tag v0.1.0）。

**divicast 近况**：PyPI 最新 0.2.4（2026-09-18）后 3 个月无发版，但 GitHub 12 月高密度提交：六爻三个新起卦入口、统一 Tyme 1.5.1、真太阳时+逐盘起运折算、PR #10"按盘选择计算规则+原局/运程/流时查询接口"——从"排盘输出"转向"可查询 API"，与 PyPI 已脱节。

## 3. 经验 → Yi 现状 → 采纳决策对照表

> 图例：采纳＝可直接落地；部分采纳＝取其一层、限定边界；拒绝＝不引入，附风险判断。编号续上轮 #12。

| # | 外部经验（来源卡） | Yi 现状 | 决策 | 理由与风险判断 | 落地建议 |
|---|---|---|---|---|---|
| 13 | **共享测试向量文件 + Port Challenge**：nhatnguyet `vao`/`ra` 双列文件让任意实现跨仓对拍自证等价（§2.1） | Yi 案例库已有机读面（`*/data/cases/` + eval 装载器），tune/holdout 分出分；但案例集未以"输入/期望"双列文件形态对外发布 | 部分采纳 | 形态借鉴零风险：holdout 案例本就可机读，发布成双列文件可让外部实现（yaomancy、nhatnguyet、shunshi 等）与 Yi 对拍。红线：案例库物理隔离（AGENTS §一.2）不因发布放松——发布面与解读路径隔离由 manifest 排除面守住；书证逐字照录字段不进公开向量文件（引文回指责任在 Yi 侧门） | P2：`eval/` 增导出器，把 holdout 案例转 `vao/ra` 双列文件样例；先只导结构因子（干支/纳甲/世应），不导断语 |
| 14 | **支持性判定层**：引文逐字之上判"是否支持主张"，判词强制携带逐字证据、失败报 unverified（veriquote/citefact/verbatim-gate/LettuceDetect，§2.2） | Yi 有逐字回验门（check_source_readings / check_case_quotes / B002 主张卡逐字引证），但"引文是否**支持**该主张"无对应门——引对了句子但主张超出句子语义，现行门不拦 | 采纳（设计稿先行，暂不设硬门） | 这是本轮最重要缺口。硬门成本高（支持性判定本质是语义任务，机器化易假绿），先在阅读流水线 verify 增**软层**：主张卡写卡纪律补"引文支持关系"自查清单；未来可探索"LLM 判词+逐字证据回填+人工抽验"半自动层。红线：不引入 LLM 打分冒充结构校验（上轮 #10 同款红线） | P1：`CONTRACT-READING.md` 或阅读流程文档增"支持性"纪律节；B002 类卡补 warrant（论证关系）字段 |
| 15 | **verbatim 报因细分 + 边界级匹配**：misattributed 单独成态；"28"不命中"28.5"、词内不误命中；span 越界拒绝不裁剪（verbatim-citation-gate，§2.2） | Yi 逐字门报"未命中/行号越界/邻域未含"三类；misattributed（引对了书但引错条目）未单独成态；数字边界无显式判据 | 采纳（低成本登记） | 纯报因细化，无行为改变风险；两科引文门与阅读 verify 的报错明细可按此扩枚举 | P2：两科 `check_*_quotes` 报因扩 misattributed 档；引用卡若带字符偏移，越界拒绝不裁剪 |
| 16 | **复核独立检索硬约束**：复核节点不复用校勘节点检索结果，否则假复核（guwen-collation-agent，§2.2） | Yi 阅读五步的复核环节无此明文约束 | 采纳（流程文本级） | 零成本、只改流程文本；与 AGENTS §四.8"负例必须落在会被检视的字段上"同族（假复核=负例落不到实处） | P1：`CONTRACT-READING.md` 复核节补一句硬约束 |
| 17 | **GA/GA_meta 双指标**：字面可溯源率与书名/篇名/版本一致率分开报，明说"字面支持≠语义同源"（guwen-collation-agent，§2.2） | Yi 口径纪律已同构（对齐分≠命中率，报告带集合名/n/holdout）；阅读侧引文回指有 file[:line] 层，无"书/篇/版本三层一致率"指标 | 部分采纳 | 指标命名与分层思路可借鉴；Yi 现行 provenance 门已核 sha256/bytes/行数，语义三层一致率属阅读流水线统计面，非本批硬门 | P2：阅读流水线台账增回指三层（书/篇/行）一致率统计（不设门槛，只报数） |
| 18 | **偏差诊断回执**：compare-solar 逐柱对照+翻转标记直出（white-whale，§2.1）；0xf3cd 结果状态六因枚举（§2.4） | Yi 已有 input_status/warnings 码表（808 批）+ 渲染层显示（全局审计批），口径同族 | 部分采纳 | "未校准 vs 校准逐柱对比"是八字科真太阳时相关告警的直观呈现形态；Yi 八字暂无真太阳时校正入口（海外时区已在六爻落地），暂无直接挂点；0xf3cd 的 UNKNOWN/NOT_SATISFIED 分离已对齐 | 观察：八字科未来做真太阳时入口时，同步设计 compare 式回执 |
| 19 | **反和稀泥输出约束**：JSON Schema 强制 LLM 唯一肯定句、禁两头讨好（white-whale，§2.1） | Yi 断语在结构层外置（verdicts.json），Skill 层有口径纪律；未把"禁两头讨好"机器化进 L3 技能面 | 部分采纳 | 形态可借鉴但直接搬 Schema 有风险：Yi 口径是"凶象用偏向/信号表述"而非"唯一肯定句"（AGENTS §一.3），强制肯定句与"不确定就说不确定"的诚实口径可能冲突 | 观察：L3 技能文档措辞对照其清单自查，不引入硬 Schema |
| 20 | **外部排盘基线差分**：合成输入矩阵 × 多外部排盘器观测，带采集指纹与准入快照，差异逐案登记（0xf3cd EXTERNAL_BASELINE，§2.4）；mingyu USNO/NASA/HKO 对照（§2.1） | 上轮 #6/P2-1 建议未落地；Yi 现无对外部实现差分 | 部分采纳（重申） | 0xf3cd 的"指纹固定+准入快照+采集日期+差异逐案"比上轮设计更完整；mingyu 的"远期差异如实保留不硬修"正是 Yi"实证证明不可改进的不强改"（§六.5）的同类表述。红线不变：外部库先过许可审计，差分只作结构旁证，不回填 expected | P2：维持上轮 P2-1 登记，范式升级为 0xf3cd 形态（准入快照+指纹）；先历法/旬空锚点 |
| 21 | **来源校勘语义层**：底本索书号、异文保留、缺文登记不伪造、第二底本不可合并记录（destiny-core v1.3-sources，§2.1） | Yi 有 provenance 物理门（sha256/bytes/行数/干支对统计）+ 书证许可台账；**语义层**（该底本有哪些异文/缺文/边界）无登记面 | 采纳（试点先行） | 试点一本底本（如《火珠林》或《增删卜易》）建 `collation-notes` 面：异文、缺文、与现行引擎取值的关系；与 collate 的"异体/避讳只标不改"原则一致。红线：登记不改字——底本字节不动（check_source_provenance 守住），语义层是**注记**不是改文 | P2：library/ 增试点底本校勘注记；登记到两科 CHANGELOG |
| 22 | **ai-eval 集**：量化"LLM 心算 vs 挂工具"差距，难题带原因，答案由引擎重算，结果表只收真实运行（nhatnguyet，§2.1） | Yi 无此类公开集；对内评测为古籍对齐分 | 部分采纳 | 与 Yi 口径互补不冲突：对齐分衡量引擎读数与古籍要点吻合，ai-eval 衡量"人/模型绕过引擎时错多少"——后者恰是 Yi 对外叙事"必须挂工具"的量化证据。风险：出题口径须显式声明流派约定（nhatnguyet 每题写 conventions 是对的） | P2：未来出两科 ai-eval 小集（100 题级），与 #13 共用导出面 |
| 23 | **算法审计文档化**：48 方法逐项外部对照+样本量+差异记录+复跑命令（mingyu ALGORITHM-AUDIT，§2.1）；yaomancy DESIGN.md 设计取舍专文 | Yi 门禁是机器面（门+负例自证），人读的"外部对照源与样本量"文档面缺；设计取舍散在 CHANGELOG 批次里 | 部分采纳 | 补一份 `docs/` 级审计摘要（历法对照源、案例基准构成、已知边界），不重复机器门的职责；写法遵守 §六.6（不钉快照数，给取数口径） | P2：`docs/` 增审计摘要页，链向两科门与 eval 台账 |
| 24 | **公开面对账**：主仓 README 与本地现状差距 5 项；插件发行树停在 10-27 且目录矛盾；生态四处零收录（§2.3） | 本地已全部演进（yi-init、阅读流水线、protocol、library、172 pytest）；公开 README 与发行树未跟上 | 采纳（工作项，超出调研范围） | 公开面是发布承诺的一部分（三层架构文档承诺 Release 发布）；矛盾处（"无独立初始化脚本"、plugins/ 目录指向）按 §六.3 属"文档说的和代码做的不一致"，优先级等同缺陷。生态收录（glama/mcp.so/awesome-dsh）与上轮 #2 P2-3 的 MCP 只读出口预留位合并考虑 | P1：公开面对账批（改主仓 README、修发行树矛盾、决策生态收录）；本报告不执行 |
| 25 | **拒绝：Copyleft 与闭源不可核** | — | 拒绝 | comprehensive-shushu-engine（GPL-3.0）、destiny-core（AGPL-3.0）、CollateX（GPL-3.0）只读参考，不引入代码（CollateX 若未来用于多底本对齐，须子进程/CLI 隔离）；liuyao-mcp 闭源引擎宣称 600+ 基准不可核验，仅作形态观察；guwen-collation-agent 许可未核到，同只读处理；抄表/断语照旧禁止（上轮 #12 延续） | 不落地 |

## 4. 上轮建议落地对账（P0–P2 逐条）

| 上轮项 | 状态 | 证据 |
|---|---|---|
| P0-1 发布包最小化复核 | 部分落地 | dist manifest 排除面机器清单在（`python devkit/build_release.py --subject both` 后读 `dist/manifest.json` 的 `files`/`excluded`，条目数以实跑为准不钉死）；逐条"案例库不入包"断言面以 `devkit/check_release_closure.py`／`check_release_sources.py` 现行门为准 |
| P0-2 许可证与血缘登记盘点 | 已落地 | NOTICE §1（cnlunar MIT 逐项登记）+ `docs/SOURCE-LICENSES.md` 机读块 40 份书证（unknown 29 如实登记） |
| P1-1 结构化警告枚举 | 已落地（808 批） | 两科 `data/rules/warnings.json` + analyze 顶层 `warnings` 键 + 门 [48]/[53] `check_warnings_lineage` |
| P1-2 输入与规则口径元数据 | 已落地（808/816 批） | analyze 顶层 `rule_set_version`（内容哈希）、`lineage` 三元组、`time_input`；chart 段不扩面有门 |
| P1-3 lineage 三元组输出 | 已落地（808 批） | `build_lineage()` + `sources_revision`；unknown 时强制随附告警码 |
| P1-4 Skill 描述消歧 | 部分落地 | 六爻 SKILL.md 已有"八字科→本技能不接"互斥条；八字侧反向条与路由消歧夹具本轮未核到 |
| P2-1 跨实现差分夹具 | 未落地 | 无 crosscheck 面；本轮 #20 升级范式后维持 P2 |
| P2-2 评测分层 L0 否决项 | 已落地（809 批） | 两科 `eval/tiered_eval.py`：L0 结构否决（契约规格）→ L1 对齐分 → L2 扫描，共享层 `devkit/tiered_eval.py` |
| P2-3 MCP 只读出口预留位 | 未落地 | devkit/README 与打包清单未见 MCP 表述；与 #24 生态收录合并决策 |

## 5. 许可证可执行结论

### 5.1 可借鉴概念（如复制代码/表值，须履行署名义务）

| 项目 | 许可 | 概念借鉴范围 | 义务 / 限制 |
|---|---|---|---|
| Nhat-Nguyet 系 | 代码 MIT；数据 CC BY 4.0；readings/knowledge **CC BY-NC 4.0** | 共享向量文件形态、school options"默认+书名+可切换+独立向量"、ai-eval 集设计、pd_basis 字段 | 代码借鉴走 MIT 义务；**其 readings/knowledge 数据资产（CC BY-NC）不引用**；古籍文本 CC BY 4.0 允许但 Yi 书证自源，不引入 |
| Brhiza/mingyu | MIT | 算法审计文档化形态、流派取证顺序机制、数据许可逐目录标注 | MIT 署名义务；不复制其表值与提示词 |
| white-whale-bazi | MIT | compare-solar 偏差诊断回执形态、开源边界明牌分表 | MIT 署名义务；其线上闭源裁决链无义务也不可引入；不复制反和稀泥 Schema 文本（口径不同） |
| 0xf3cd/bazi | MIT（THIRD_PARTY_NOTICES 权利分列） | 外部基线差分范式（指纹+准入快照）、判据目录 premise/condition 区分、UNKNOWN/NOT_SATISFIED 分离、中文 API 别名设计 | MIT 署名义务；不复制其规则表与知识条目 |
| veriquote / citefact / verbatim-citation-gate | MIT | 合并分取 min、三查成本分级、misattributed 成态、fail-closed 语义、证据携带契约 | MIT 署名义务；不复制其 normalize 实现与提示词 |
| mingli-oracle / yijing-divination / mingli(qq) / iching-changing-lines | MIT（mingli 文本 CC BY-SA） | 双实现对拍、记验卦+自检、Frontmatter 来源、canonical vectors 形态 | MIT 署名义务；维基文库文本 CC BY-SA 不引入（Yi 书证自源） |
| collate | Apache-2.0（资料 CC-BY-4.0） | diff-review 四态自审、异体/避讳只标不改、kaozheng 主张-证据四项 | Apache 义务（NOTICE/署名）；不复制其校对清单文本 |
| dsh-literature-agents | MIT | 数据源 ✓/✗ 行、未检得明说、CBDB 只读+降级三件套 | MIT 署名义务 |

### 5.2 只读参考、不可抄代码

- **Copyleft 三仓**：comprehensive-shushu-engine（GPL-3.0）、destiny-core（AGPL-3.0+商业）、Collatex（GPL-3.0）——概念可读，代码不进仓；CollateX 未来若用，须子进程/CLI 隔离并评估传染面。
- **许可不明两仓**：guwen-collation-agent（未核到 LICENSE）、youandi（license 字段 null）——默认不引入。
- **闭源不可核**：liuyao-mcp（仓内无代码）、white-whale 线上母库（823 项门禁锁闭源）——宣称的基准数一律不引用。

### 5.3 默认不引入

- GPL/AGPL/SSPL：本轮候选集发现 3 个，全部按 5.2 处理。
- 任何现代校评/整理本解读、外部 AI 评注、CC BY-NC 数据集：不作为书证入库（AGENTS §二 引文条延续）。

## 6. 最小可采纳集（按投入产出排序）

### P0（防污染、低成本，先做）

| 序 | 动作 | 对应表条 | 产出判据 |
|---|---|---|---|
| P0-1 | **公开面对账批**：主仓 README 按实更新（yi-init／阅读流水线／protocol／library／pytest 数以取数口径写）；修"无独立初始化脚本"矛盾句；决策 yi-plugins/yi-claude 矛盾的修复或下线声明；评估生态收录（glama/mcp.so/awesome-dsh）与 MCP 只读出口预留位 | #24 | 公开 README 与本地树对得上；矛盾句清零；生态收录有明确决策记录 |
| P0-2 | **引文报因细分登记**：misattributed 档 + 数字边界判据进两科引文门待办台账（登记，不立即实现） | #15 | 两科 CHANGELOG 有登记项，触发条件写清 |

### P1（契约与流程补强）

| 序 | 动作 | 对应表条 | 产出判据 |
|---|---|---|---|
| P1-1 | **支持性判定层纪律**：`CONTRACT-READING.md` 增"引文支持主张"自查纪律节；B002 类主张卡补 warrant 字段 | #14 | 写卡纪律可执行；verify 面不引入 LLM 硬门 |
| P1-2 | **复核独立性硬约束**：阅读流程复核节补"复核必须独立检索/独立取证，不复用上游结果" | #16 | 流程文本一句话改动，红线明确 |
| P1-3 | **P1-4 收尾（上轮遗留）**：八字 SKILL.md 补"六爻科不接"反向互斥条；路由消歧夹具（可定+歧义两类问法）立项 | #24/上轮#9 | 跨科互斥双向齐备 |

### P2（高成本或前瞻，暂缓）

| 序 | 动作 | 对应表条 | 产出判据 |
|---|---|---|---|
| P2-1 | **外部基线差分（范式升级）**：按 0xf3cd 形态（准入快照+采集指纹+差异逐案），先历法/旬空锚点；外部库过许可审计 | #20 | 差分失败先判责任方；不回填 expected |
| P2-2 | **来源校勘语义层试点**：一本底本建异文/缺文/版本边界注记面 | #21 | 底本字节零改动；注记与引擎取值关系写清 |
| P2-3 | **holdout 案例共享向量导出器**：`vao/ra` 双列文件样例（结构因子，不含断语） | #13 | 外部实现可对拍；案例隔离红线不破 |
| P2-4 | **两科 ai-eval 小集**：100 题级，量化"心算 vs 挂工具"，口径约定随题声明 | #22 | 与 #13 共用导出面；结果表只收真实运行 |

## 7. 留存与未决项

### 7.1 抓取留存（`scratch/bench/2026-12/`，不入库）

11 份：`0xf3cd-bazi__{pypi.json, EXTERNAL_BASELINE.md, API_CONTRACT.md}`、`nhatnguyet__{README.md, ai-eval-README.md}`、`white-whale-bazi__README.md`、`yishoudi-liuyao-mcp__README.md`、`shushu-engine__README.md`、`destiny-core__v1.3-sources.md`、`mingyu__ALGORITHM-AUDIT.md`、`yaomancy-liuyao-engine__README.md`。子代理事实卡全文见各子代理交付（本报告 §2 已浓缩）。

### 7.2 未核验 / 存疑清单

1. GitHub API 认证额度中途耗尽：部分仓库的 star/issues/CI 运行状态取自 HTML 内嵌 JSON 或搜索摘要，卡片已标注"未核到"。
2. Smithery 站内搜索 JS 渲染 + registry API 500：全量清单未核到，术数上架情况经搜索引擎兜底，可能有遗漏。
3. guwen-collation-agent 许可证未核到；youandi license 字段 null——两仓只读处理。
4. 各仓自述基准数（823 项门禁、600+ 回归、17,291 向量、157 断言等）来自其 README，未经 Yi 基准集复验；nhatnguyet 向量集形态经 README+ai-eval 文档双源印证，可信度较高。
5. Smithery 2026-10-31 起转型 Arcade 的公告为其站方横幅自述，未独立核验。

### 7.3 本报告边界

- 本报告不构成对任何外部项目正确性的背书；外部引擎"排盘是否准确"须以 Yi 自有古籍基准与未来差分夹具复验为准。
- 报告未改动两科实现、kernel/、devkit/、library/ 任何实现与数据；唯一新增文件为本报告与 `scratch/bench/2026-12/` 留存件；根 `NOTICE.md` §2 增补本轮概念借鉴登记行。

### 7.4 2026-12-14 执行批复核补记（832/959 批）

- **P1-4 结论修正**：`bazi/SKILL.md` 意图路由节已含反向互斥条（"具体一事走六爻、本科不越位"、"算一卦等只属六爻、不得进八字路由"）；双科路由消歧夹具已在库（788 批 `skill_routing_test.py` 五判据＋负例自证，809 批 `skill_routing_matrix_test.py` 数据驱动互斥＋三负例）。§4 表"部分落地"与 §2.3 清单①第 5 条的"未核到"系首轮检索词未覆盖"不越位"等措辞所致，按实修正——P1-4 实为**已落地**。
- **主仓 README 差距修正**：本地 README 已含 yi-init（826 批）与 pytest 数（828 批登记）；§2.3 清单①的"yi-init／pytest 数未核到"两条是公开 GitHub 面（2026-12-12 时点）与本地面的时间差，非本地差距。832 批补上实际缺的一项：README 增「阅读流水线与书证真源」一节。
- **`plugins/` 指针定性修正**：git 历史实考——`plugins/` 曾在主仓（307 批发行），497 批删四家适配器与发行树、557 批瘦身为纯代码备份时删除。yi-plugins README 的"源在主仓 plugins/"是**过期引用**而非同期矛盾；发行树修复/下线属对外发布面操作，登记待 owner 处置。
