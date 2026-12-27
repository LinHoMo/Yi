# 易（Yi）· 阅读契约（CONTRACT-READING）

> **本文件是什么**：AI 对书源做「真实有效阅读」的分工与判据本体（R1 加法批）。
> 与四段契约 `CONTRACT.md` 同构：四段管推演，本契约管阅读。
> 与 `AGENTS.md` 冲突时以 `AGENTS.md` 为准；与任何单个学科的 `SKILL.md` 冲突时以本文件为准。
>
> **三件套分工**：
> - 本文件解释「为什么要这样切」；
> - `library/books/registry.json` 声明「书源登记面是什么」（机器可读的 sha256/bytes/subject）；
> - `library/sync_library.py --check` 守「登记面与盘面一致」（实跑 + 负例自证）。
>
> 书源真源在 library/books，分科 data/sources 由 sync_library.py 同步。

---

## §一 阅读五步职责

| 步 | 入口（R2 批落地） | 机器做（代码） | LLM 做（带锚点） | 禁止做 |
|---|---|---|---|---|
| **定界** | `library/reading/prepare.py` | 按卷/章/条目切块，稳定锚点 `Bxxx#Jxx-Cxx-Pxxxx`；沿用 provenance 行号台账 | 无 | 虚构章节、跳段、改写正文 |
| **萃取** | `library/reading/extract.py` | 锚点解析、引文逐字比对 | 逐章写 disposition ＋ claim 卡（原文主张/综合归纳/解读三态；综合与解读必须给 basis 锚点） | 无锚点的主张、把解读冒充原文 |
| **合并** | `library/reading/merge.py` | 双链对账（edition_register）先行；冲突登记 divergences.json | 冲突双侧摘录，不取舍 | 静默取一边、跨版本串用引文 |
| **分层** | `library/reading/layer.py` | — | 书证层（逐字）→规则层（机械判据＋适用条件＋反例）→案例层（候选池，物理隔离） | 把案例混入交付路径 |
| **校验** | `library/reading/verify.py` | 覆盖复算、处置账对账 | 补处置 | 用引用覆盖率冒充阅读覆盖 |

**四条不许越的界**（与四段契约同构）：

1. **定界不许下判断**。切块只产锚点与结构，不产「这章讲什么」的结论。
2. **萃取不许无锚点**。每条主张必须带非空锚点（书 id＋卷/章＋行号或块号）；
   无锚点的主张不得产出，按铁律一处理。
3. **合并不许静默取舍**。跨版本/跨书冲突一律登记 divergences.json（既有注册面），
   卡片只挂「已决」，`status=open` 只作结构提示。
4. **校验不许冒充覆盖**。`citation_coverage` 只作诊断；阅读覆盖以章节处置为准。
5. **主张不许超出引文支持范围（832 批增）**。引文逐字是既有门（`check_source_readings`
   与 quote 卡逐字比对）；本条约束其上的**支持关系**：`read_cited` 卡的每条主张须能在其
   锚点引文里指出「哪一句支持哪一层主张」——引对了句子但主张超出句子语义的处理与
   「无锚点」同档。主张与引文的论证关系（warrant）字段登记为后续批次扩展位；
   本契约不引入 LLM 打分冒充结构校验。

## §二 阅读契约字段（schema `yi-reading/1`）

与 FunnelRead schema 1.3 字段对齐以便互认（同名同义）：

| 字段 | 类型 | 说明 |
|---|---|---|
| `scope` | `full` \| `thematic` | 默认 `thematic`；`full` 必须显式选择 |
| `reading_mode` | `fresh` \| `incremental` \| `legacy` | 生产方式；`legacy` 只用于旧资产标记 |
| `target_chapters` | `Cxxx[]` | `thematic` 的目标章节，必须全部已读；`full` 可为空数组 |
| `target_themes` | string[] | 本次精读的主题 |
| `chapter_disposition_file` | string | 相对结果目录的处置文件路径 |
| `source_manifest_sha256` | string | 源 manifest 的 SHA256，防处置文件与源错配 |
| `inherited_from` | string | `reading_mode=incremental` 时必填 |
| `citation_coverage` | object | 只作诊断：`chapters_with_text`/`chapters_cited`/`cited_ratio`/`uncited_chapters` |
| `reader_status` | `engineering` \| `independent_model` \| `external` | 证据阶梯（见 §四） |

## §三 章节处置（六态）

| 状态 | 含义 | 允许的 scope |
|---|---|---|
| `read_cited` | 已读，并直接支撑至少一个主张 | `full` / `thematic` |
| `read_background` | 已读，作为背景但不直接引用 | `full` / `thematic` |
| `read_excluded` | 已读，判断与本主题无关而排除 | `full` / `thematic` |
| `empty` | 章节无正文（只有标题/空白） | `full` / `thematic` |
| `not_read` | 本版未读 | 仅 `thematic` 范围外 |
| `inherited_unverified` | 继承旧版阅读，本版未逐章复核 | 仅 `thematic` 范围外 |

**判定规则**：
- `full`：所有有正文章节只能是 `read_cited`/`read_background`/`read_excluded`；
  出现 `not_read` 或 `inherited_unverified` 即 critical。
- `thematic`：`target_chapters` 必须非空且全部已读；范围外逐章写 `reason`。
- `read_cited` 必须有非空 `cited_by`，且每个 ID 都能在资产主张里找到。
- 章节集合必须与源 manifest 枚举一致，不能漏章、不能造章。

## §四 证据阶梯（reader_status）

| 等级 | 含义 | 判据 |
|---|---|---|
| `engineering` | 助手初标 | 生成者模型自测；不得冒充人工标注或盲评 |
| `independent_model` | 隔离模型交叉验证 | 答题/判卷 agent 互相隔离、不见生成过程与自测答案；`reader_type`/`scorer_type`=`model_isolated` |
| `external` | 真人盲评 | `reader_status=blind` + `reader_type=human`；脚本不能代劳 |

**口径诚实**：声称 `blind` 却用 `model_isolated` 记录判 critical。质量门禁通过只是
工程通过率，不等于语义正确。对外只能说「隔离模型交叉验证通过」，不得说「真人盲评通过」。

**复核独立取证（832 批增）**：隔离评审 agent（`independent_model`／`external`）必须独立检索、
独立取证，不得复用生成侧的检索结果、引文候选或锚点清单——复用即「假复核」，按 critical 处理
（与 AGENTS §四.8「负例必须落在会被检视的字段上」同族：复核不独立，负例落不到实处）。

## §五 卡片四类（library/reading/pilot/）

| 类 | 内容 | 消费方 | 隔离 |
|---|---|---|---|
| quote | 逐字引文＋行号锚点＋版本链 | 两科规则引用面、书证门 | 无 |
| rule | 机械判据＋书证＋适用条件＋反例 | rule_registry（impl 指针改指真源卡） | 无 |
| case | 古籍案例候选池（expected＋锚点） | 两科 `data/cases/` 候选池 | **与交付路径物理隔离**（铁律二） |
| concept | 术语/概念卡（含异名对照） | 两科 references 术语对齐 | 无 |

每张卡带 `provenance`（书/版本/行号/双链状态/许可）与 `version`（v1/v2…，release 指针
＋原子发布）。

## §六 与四段契约的关系

- 阅读契约管「书→资产」，四段契约管「资产→推演→报告」。
- 阅读产出的已审释义和定位经 layer.py 分发到两科 data/rules/reviewed.json。
- 阅读产出的 case 卡进两科 `data/cases/` 候选池，由评测层消费——**交付路径不得触达**（铁律二）。
- 阅读产出的 quote 卡供 `check_source_readings` 逐字回验——引文必须是底本逐字子串。
- 两科运行时零耦合铁律不破：阅读层是横向真源，靠同步分发，不引入跨科 import。

## §七 变更规程

1. 改阅读契约字段 → 同批改 schema ＋ 本文件 ＋ CHANGELOG；
2. 处置状态枚举只准减不准增；新增须写明「哪一批还」；
3. 本文件不写读数、不写分数、不写「准确率」——口径见 AGENTS.md §一.3。

## §八 逐条复核和对外索引

调候一条规则可对应多个不同月日的主张。规则卡的 `rule.lookup` 必须记录 `month_branch`、`day_stem`、`main`、`assist`，未列佐项填空串。注册表以 `lookup_claims` 逐格反向绑定。交付时只认实际命中的单元格，未审单元格和条件分支不借用同一规则下的其他释义。整条审定另查独立底本证据、主张和执行依赖摘要。

分发时每张规则卡的 rule_id 与规则注册的 claim_id 要双向对应。注册项的 claim_scope 说明该卡仅支持的具体条件。原理、适用范围和例外经复核后仍需对照实际执行代码。整条规则和交付文本的核验记录按 devkit/RELEASE.md 登记。

同一底本在两科重复登记时，资产用 subject 指定所属学科。原文主张的 source_refs 逐一对应 evidence 中的段落，背景阅读记在处置账。全书模式需 completeness_check 记录缺卷、漏章与底本检查，背景和读后排除章逐一给出 reading_anchor。专题阅读只统计涉及章节，通读完成依 full_read 判定。

运行 python library/reading/extract.py --book-id B009 --blind 取得题面，按需追加 --claim-id。独立会话只接收题面与对应原书，自行查找原文。复核结果保存在相应试点 reviews.json 数组，每项复制题面的 claim_id、source_sha256、content_sha256，另填 reviewer_id、review_status（independent_model 或 external）、independent_retrieval（独立检索确认）、decision（accepted、disputed 或 hold）。通过项须有独立白话 summary 与 evidence 数组，每条包含 1 起算的底本 line、逐字 quote 和语义支持说明 warrant。生成者 author_id 与复核者须不同。同书多位整理者按卡填 author_id，缺省继承资产登记。旧工程初标以 legacy 和原提交或试点编号标识其来源，未记录的个人身份保持未知。程序核验凭证、版本和证据对应，独立性与语义由实际评审者负责。改动主张或底本须重审，争议由人工裁决或搁置。

运行 python library/reading/merge.py 查看逐书进度，--cards 仅供本地研究。规则用 rule_id 绑定学科注册项，divergence_ids 关联异说。案例、低置信底本、未审、未注册、缺条件与反例、冻结或未决条目留在研究区。发布仅提供释义与定位，按去标点后连续八字与底本重合的保守判据拦截疑似照录。用 python library/reading/layer.py --subject bazi --out bazi/data/rules/reviewed.json 原子生成分科索引，六爻将两处 bazi 换为 liuyao。换用 --check 核对已生成文件。python devkit/check_reading_pipeline.py 从真源重建并对照两科索引，--selftest 复验负例。
