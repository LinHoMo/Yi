# NOTICE

本文件随 Yi 发布包分发，与根目录 `LICENSE`（MIT）一并置于各 `<科>-skill/` 包内。

## 1. 内嵌第三方代码 / 数据表声明

除下列农历年表外，Yi 仓库**未内嵌**任何第三方开源项目的代码、规则表、卦爻辞/断语文本或其他
数据文件；两科排盘、纳甲、六亲、六神、旬空、旺衰等机械表均由本仓内核真源维护。

| 数据 | 上游 | 许可证 | 包内位置（两科包） | 取用范围 |
|---|---|---|---|---|
| 农历月位长／闰月位／春节日编码表（1901-01-01 … 2099-12-31） | cnlunar 0.2.5（OPN48，https://github.com/OPN48/cnLunar） | MIT（全文随包 `data/lunar/LICENSE-cnlunar-MIT`） | `bazi/data/lunar/`、`liuyao/data/lunar/` | 仅取事实性历法编码（每月 29/30 天、闰月序、春节公历月日）；转换算法由本仓独立编写，未复制其推演/神煞/宜忌代码；署名与出处见同目录 `ATTRIBUTION.md` |

## 2. 仅概念借鉴的外部项目

下列项目仅作为**工程概念与结构组织**的对标参考（分层职责、输出模型组织、边界警告写法、
证据分层思路等）。Yi **未复制其代码、表值、断语或案例**；其许可证义务不因概念借鉴而
转移到本仓。对标核验记录：第一轮见 L1 仓 `docs/archive/2026-11/GITHUB-BENCHMARK-2026-11-20.md`，
第二轮见 L1 仓 `docs/archive/2026-12/GITHUB-BENCHMARK-2026-12-14.md`。

### MIT 许可

| 项目 | 仓库 URL | 借鉴范围 |
|---|---|---|
| divicast | https://github.com/wangsquirrel/divicast | 标准 JSON 输出模型组织、输入口径元数据、schema 与模型同步维护 |
| openfate-ai/bazi-engine | https://github.com/openfate-ai/bazi-engine | 版本化回执结构、原始关系层不带裁决的纪律、交互拓扑 ID 设计 |
| openfate-ai/openfate-mcp | https://github.com/openfate-ai/openfate-mcp | 引擎与接入层分离的适配结构 |
| Johnson-Jia/liuyao-divination | https://github.com/Johnson-Jia/liuyao-divination | 引擎 / Skill / 报告三分目录组织 |
| ruthless-coder-ai/four-pillars-claude-skill | https://github.com/ruthless-coder-ai/four-pillars-claude-skill | 事实/解读双区输出、置信分层、边界警告数组写法 |
| Nhat-Nguyet/nhatnguyet-lunar-ziwei-bazi-numerology | https://github.com/Nhat-Nguyet/nhatnguyet-lunar-ziwei-bazi-numerology | 共享测试向量文件形态（Port Challenge）、流派选项"默认+书名+可切换+独立向量"、ai-eval"心算 vs 挂工具"评测集设计、书证 pd_basis 公版依据字段（仅概念；其 CC BY-NC 数据资产不引用） |
| Brhiza/mingyu | https://github.com/Brhiza/mingyu | 算法审计文档化形态（外部对照源+样本量+差异记录）、流派取证顺序机制、数据许可逐目录标注 |
| personalxz000001-debug/white-whale-bazi | https://github.com/personalxz000001-debug/white-whale-bazi | 真太阳时偏差逐柱诊断回执形态、开源/闭源边界明牌分表（其反和稀泥 Schema 不复制，口径不同） |
| 0xf3cd/bazi | https://github.com/0xf3cd/bazi | 外部排盘基线差分范式（采集指纹+准入快照+差异逐案）、判据目录 premise/condition 区分、UNKNOWN 与 NOT_SATISFIED 分离 |
| rickintoplace/veriquote | https://github.com/rickintoplace/veriquote | 引用核验合并分取 min（模型层不抬高确定性层）、生成端引文协议、按构造知答案的负例自证范式 |
| hearthresearch/citefact | https://github.com/hearthresearch/citefact | 三查成本分级（最便宜优先）、LLM 判词强制携带逐字证据、unverified 不静默丢弃 |
| tonydzi/verbatim-citation-gate | https://github.com/tonydzi/verbatim-citation-gate | verbatim 报因细分（misattributed 单独成态）、数字/词边界级匹配、fail-closed 语义 |
| zhaiyx2005/guwen-collation-agent | https://github.com/zhaiyx2005/guwen-collation-agent | 复核独立检索硬约束、字面可溯源率与版本一致率双指标分层（许可未核到，仅概念参考） |
| Stardustll/yijing-divination | https://github.com/Stardustll/yijing-divination | 记验卦持久化 + 概率/古例自检的门类划分 |
| red-fire-99/mingli-oracle | https://github.com/red-fire-99/mingli-oracle | 双实现逐字符一致性对拍思路 |
| yujh129/dsh-literature-agents | https://github.com/yujh129/dsh-literature-agents | 数据源 ✓/✗ 逐行状态声明、未检得明说 |

### Apache-2.0 许可

| 项目 | 仓库 URL | 借鉴范围 |
|---|---|---|
| yaomancy/liuyao-engine | https://github.com/yaomancy/liuyao-engine | 差分预言机结构、契约文件组织、神煞不进核心的边界划分、设计取舍专文（DESIGN.md）形态 |
| SihyeonJeon/legend-saju | https://github.com/SihyeonJeon/legend-saju | 证据/claim 分层、缺失维度标注、blocked 路径结构（**仅代码部分**；其数据资产未引用） |
| AmsonntagChow/zhiji-bazi | https://github.com/AmsonntagChow/zhiji-bazi | 四层可信度划分、局限自陈写法、时差方程处理说明 |
| MidnightDarling/collate | https://github.com/MidnightDarling/collate | 校对改动四态自审（unanchored=无依据改动单独成态）、异体字/避讳字只标不改原则、主张-证据-warrant-截断风险审计四项（资料 CC-BY-4.0 文本不引用） |

## 3. 书证来源性质

包内**不含**古籍底本原始件（`data/sources/` 属排除面，不进发布包）。L1 仓内书证转录本
的逐条许可登记见 `docs/SOURCE-LICENSES.md`，口径摘要：

- **古籍原作**：均为明清及更早著作，原作文本属公有领域；
- **转录/校点贡献**：维基文库渠道转录本按站点标注的 CC BY-SA 4.0 提供；
  殆知阁（daizhigev20）志愿转录本上游未附许可证文本，授权状态登记为 `unknown`，
  判定所需材料见该表各行 note；
- 本仓对书证只做逐字回验引用，未改写原文；现代校评/整理本解读、外部 AI 评注不作为书证入库。

## 4. 能力边界

包内读数仍是机械结构因子；古籍案例对齐分不等于现实预测命中率。医疗、法律、投资与
重大决策请以专业意见为准。
