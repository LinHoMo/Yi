# 六爻 · 纳甲断卦引擎

程序在本地完成起卦、装卦、推演及 Markdown 或独立 HTML 报告。AI 可协助澄清问题、解释结果和追问。使用方法见 `SKILL.md`。

`data/rules/reviewed.json` 是由原书与复核记录重建的只读索引。`claim_id` 标识主张，`rule_id` 绑定执行步骤，`summary` 是已核释义，`locations` 标明卷章段落和底本行号，`source_sha256` 与 `review_sha256` 分别标识底本和复核凭证。旧记录缺少凭证时会显示限制。

方法论依《火珠林》《黄金策》《卜筮正宗》《增删易》，体系为汉代京房纳甲。
**纯标准库、零第三方依赖**。

## 现在的真实水平（本表数字以 `dev_tools/readout_ledger.py` 真值为准，由 `dev_tools/readme_reconcile.py` 逐项对账；下表的「门内基线」取自 `dev_tools/check.py` 的 `BASELINE`）

| 集合 | 对齐分 | n | 主应期 top-1（名次） | 门内基线 |
|---|---|---|---|---|
| tune（参与过调参） | **98.1%** | 20 | **70.6%**（1.47） | ≥97.2／≥64.7／≤2 |
| holdout（未参与调参，同属古籍案例） | **94.3%**（第九百九十六批实测） | 12 | 62.5%（1.5） | ≥93.6／≥50／≤1.7 |

思维链和古籍回归分别运行 `python tests/thinking_chain_tests.py`、`python tests/regression_test.py`。两门都要求全部用例通过。古籍回归另列方向逐字对齐与可接受区间。
reg_07 已于第一百六十二批按书二分对齐（伏神子水不空，凶条不适用，书载「行人可望其归」），改 expected 为吉、**零引擎改动、金标准指纹不变**——旧「唯一不可接受项」已消除。
固定盘的机械与措辞指纹见 `data/golden/digest.json`。在本科目录运行 `python dev_tools/golden.py verify` 复核。第九百七十三批修正了题类复核、应期与正文，新旧指纹不可比。

外部集（**已参与调参**——181–309 批用它做 ±0.1 取舍，故不再带"泛化"意味；315 批起每集
切出 test 半（25／11 例）封存，门 `check_test_sentinel.py` 只给红绿、不给分数，开卷须预注册）：

| 集合 | 对齐分 | n | 主应期 top-1 | 全池覆盖零基线¹ |
|---|---|---|---|---|
| wikisource_holdout（维基文库原本，纳甲/卦变/世应三方校验） | **80.0%**（天气题只计有书载依据的维度） | 50 | **31.8%**（名次 2.09） | 34.1%（池均值 4.1/12；308 批） |
| zengshan_dz_holdout（增删卜易 dz 底本直抽，八道门＋同案去重） | **88.9%** | 29 | **48.3%**（名次 1.91） | 29.6%（全池随机，308 批口径） |
| wikisource_direction（同书无可靠验期，按可用方向和取用评分） | **76.5%** | 31 | — | — |
| yingqi_holdout（转写本，过六道自洽门） | 90.5% | 2 | —（名次 5.0） | n 过小，只作参照 |
| suigui_holdout（《增删卜易》随鬼入墓章真例） | 44.5% | 2 | 50.0%（名次 2.0） | n 过小，只作参照 |
| huozhulin_holdout | 通道活：全库扫得评分候选 **2 例**、定性参考 5 例（`huozhulin_qualitative` 已登记） | 2（<5 未入集） | — | 《火珠林》系理论书非占验集，可评素材天然稀——第一百九十六批补 selftest 八件证明「网无盲」后按 too_weak 政策如实挂空集；此前「未跑成＝未覆盖」表述失准，更正 |
| bushi_zhengzong_holdout（卜筮正宗 dz 表格段直抽，408 批建、409/410/412/413 批扩样、414 批单位归属修正、417 批用神简写扩样；八道门＋同案去重） | **84.6%** | 38 | **31.6%**（名次 2.17） | 用神 11/14（支 7/10）；吉凶 22/36；随机期望 36.4%（408 批口径） |
| bushi_quanshu_holdout（《卜筮全书》dz 表格段直抽） | 96.0% | 4 | 50.0%（名次 2.0） | n 过小，只作参照 |
| yiin_holdout（《易隐》dz 直抽，九道自洽门） | 85.3% | 53 | 27.3%（11 例有应期，9 例可定位，平均第 2.67 位） | — |
| yilin_buyi_holdout（《易林補遺》直抽） | 91.2% | 7 | 33.3%（名次 3.0） | — |
| zengshan_dz_prose_direction（增删卜易散文·方向） | 70.5% | 59 | — | — |
| zengshan_dz_prose_holdout（增删卜易散文·评分） | 70.0% | 69 | 36.2%（名次 1.91） | — |

第九百九十六批按原神受制条件调整取时。内部保留集 HO001 与散文集 ZDP107 是同一书例，分数须分集阅读。《易隐》YI031 的原神旺动与日合仍有异说。方向集的升降和样本归因见本批 CHANGELOG。

> ¹ **全池覆盖零基线**＝「随机列同样多候选即全覆盖」期望（308 批实测池均值 4.1/12→34.1%；原记池≈3.7 支→31.1%），它是 **loose/池覆盖**
> 的对照，不是 top-1 的对照。第一百七十一批前把 top-1 与它直接并排并称"低于随机"，属**基线类别错配**，
> 第一百八十一批按实测更正（此为读数口径更正，不是新增预测证据）。
>
在参与过调参的 wikisource_holdout 开发集上，50 例中 44 例有可判的书载应期地支。首选对齐 14 例，前三候选覆盖 29 例。全池覆盖与首选各有对照。按 `python dev_tools/window_report.py --splits wikisource_holdout` 复核。

古籍案例对齐衡量与书载内容的吻合度，现实反馈按前瞻封存判卷通道单独登记。
事件定义与时间窗先于结果冻结、哈希链拒绝事后改写、删失/旧口径/小样本全部显形——通道就绪，在册仍 **0** 条。
到期回访机制在册（`list --due --json` 队列，第一百七十八批建成、门 [28] 在环）；排程对接已于第两百五十二批如实撤销——真实运行侧按用户决定悬置，机件保留、不冒充在跑。在册 0 条时如实报 0。
占天候客观任务面台架已落成（第一百八十批，`docs/TIANHOU.md`＋`dev_tools/tianhou.py`：裁决表有书证、
判据阈值先冻结、弃权不强断、离线显形降级；**真实运行待授权**）。规则边际贡献消融台架已落成
（第一百八十二批，`dev_tools/ablation.py`，配对 McNemar；首批归因读数与含义见 `docs/CHANGELOG.md`
第一百八十二批：判词微调层贡献趋零，信号密度在择支与排序）。
一行规则基线同屏对照已落成（第一百八十三批，`dev_tools/baselines.py`）：引擎同单位池 top-1
31.8%/33.3%（wiki/dz，308 批）＞最强基线「用神值支」**25.0%**/19.0%（344 批按恢复标签后实测；
183 批旧值 18.2%）＞日辰/月建/频率猜测 ≈ 随机之下——
应期阶梯与排序相对择支的净增量为正、两独立语料同型；配对 McNemar 读数（**p=0.549/0.453**，
双侧 exact，344 批按 25.0 基线重算；183 批 18.2 基线时为 p=0.34/0.45）未达显著，
「优于择支基线」不声称、「分离于随机/频率零」成立——见 CHANGELOG 第一百八十五批与第三百四十四批。
版本冲突率（同书两转录链，第一百八十五批 `dev_tools/version_collate.py`）：卦面 0/47、判词 1/37≈2.7%
——**外部集 75.8% 的缺口不是版本噪声所限，主要归因引擎/规则侧**（308 批读数，原 62.4；现行 80.3 见上表，本节 p 值与名次均属 308 批口径，不与现行值混读）。
33 条规则全量消融扫掠已落成（第一百八十六批，`ablation.py --sweep`，注册表锚点驱动）：
两语料判卷面上**无一条规则单点边际贡献达显著**（零贡献 13/有影响 11 全 p≥0.375/结构依赖 4/
不可单切 4/域外未触发 1）；去留决定另批连书证逐条做，全表见 CHANGELOG 第一百八十六批指针。
流派裁决表已落成（第一百八十八批，`data/rules/domain/adjudications.json`）：7 项四书互驳处逐字书证＋
引擎立场＋三态状态（含 1 项 open_conflict＝应期动爻主位与书自证的已知偏差，#33 的正式户口）——
**任何「与古书吻合」引用此后须能指回本表行**。
自注毕业管道已落成（第一百八十九批，`dev_tools/graduate_verifications.py`）：242 条按案块界重判
三态——**restorable 43／partial 待人工 39／unrestorable 160**（401 批 parser 重建；旧 18/63/161
为 189 批口径，新旧不可比）；管道经双器复核（201 批首测 10 共识/8 待裁；377 批 C 类 13 条逐条
裁清；**401 批重建 32 共识/0 待裁**）与草稿化（204 批 10 条已判不升）。401 批 43 条处置：
已在册 30（403 批把其中 5 条建器阻塞候选入册：L550→ZD194、L561→ZD195、L661→ZD196、
L2084→ZD214、L2431→ZD222）／非单点 3／不升 3／待回原文 3／新候选·日期不可重建 4。
403 另收 3 条（ZD197/205/221），dz 外部集 **21→29**。411 批把 6 条日期阻塞逐条核原文结案：
4 条日期不可重建（L1032/L1515/L3338 缺日干、L1741 缺月建；按 §六.5 不高置信补数据）、
2 条改判非单点（L2324 卯/巳/未、L3559 次年/巳/午），`new_date_blocked=0`。
《卜筮正宗》dz 表格式建器已于 408–410 落地：`bushi_zhengzong_holdout` 0→38；
414 批修正 BZ0462 的应期单位归属（卯年→卯日，书以「应卯日时者」自答），排除册 125 条补 offset；
417 批把用神「X为用」简写纳入直取，6 例由 N/A 转明示（用神 11/14、支 7/10）。
名次键预注册实验已完成（第一百九十批，`dev_tools/rank_experiment.py`）：四键锁死、tune 选择、
外部一次性报数——现行阶梯序 64.7% 严格胜过用神/日辰/动爻简单前置（35.3%/5.9%/47.1%），
**声明空间内无更优键**，排序问题结案回 #33。
弃权分型读数已完成并结案（第一百九十一批，`dev_tools/abstain_report.py`）：预声明假设被反证——
静卦/乱动等「该弃权」桶吻合最好（90.5%/63.6%），丢分在常规卦的普通判断（外部 B0 仅 21–28%）；
**不接弃权输出**，外部失分定性为普通判断系统性弱（与 185/190 三角互证）。
> 本节此前只列 tuned 集、未列外部集，读起来像"整体已经很好"——那是文档的失真，已改正。

分数口径与逐次变化见 `docs/CHANGELOG.md`。

## 目录

| 路径 | 内容 |
|---|---|
| `core/yishu_core/` | 学科私有内核副本：干支历法、纳甲、六十四卦表、旺衰等（与八字科各自独立、互不 import） |
| `engine/_core.py` | 装卦排盘聚合入口（包入口，CLI 用 `python -m engine`）：纳甲、世应、六亲、六神、旬空、变卦 |
| `scripts/chart.py`·`analyze.py`·`narrate.py`·`render.py` | 四段契约薄适配层（包装既有引擎） |
| `scripts/thinking_chain.py` | 五步思维链聚合入口 |
| `engine/pipeline/step1.py`…`step5.py` | 五步思维链实现：现状 → 取用神 → 旺衰 → 动变 → 综合（508 批升格到 `engine/pipeline/`）；`scripts/analysis_steps.py` 是纯转发 facade（`thinking_chain.py` 经它取 step 函数），不是第二份实现 |
| `engine/classical/classical_enhancements*.py` | 古籍增强族 8 文件（508 批升格；模块名不变，由 `sys.path` 转发） |
| `scripts/classical_analysis.py` | 31 段经典深度分析（`advanced_analysis`）：伏藏、暗动、月破、三合、进退、反吟伏吟、独发独静、方位、纳音……（实跑枚举为准，`enhance_reading` 产出键即真值） |
| `scripts/analyze.py` | 结论层含 `应期窗口` 结构键（第一百九十二批，纯派生；正文给窗不升格必应） |
| `eval/` | 评测层（356 批起物理隔离）：`case_runner.py`（案例装载/时刻还原）、`evaluate.py`（唯一评分器）、`build_portal_assets.py`（门户/样例报告）；`scripts/` 下同名兼容 shim 已于 521 批删除，入口统一为 `python liuyao/eval/evaluate.py ...`（与八字科同口径） |
| `data/cases/` | 古籍案例 + tune/holdout/external_holdout 分层 |
| 现实反馈三通道（第一百九十五批划界，均不并入古籍评分面） | `feedback_store.py`＝一键闭环（yi_liuyao）落的**应期反馈记录**（schema 在内核 feedback.py）；`outcome.py`＝**回填与统计出口**（Wilson、n<30 拒判），读 events 不写封存；`prospective.py`＝**前瞻封存判卷**（哈希链、口径现算、门 [28]）。三者职责正交、当前均不合并；合并须带迁移与回归另批议。运行 `python dev_tools/prospective.py report` 核对实际登记。到期事项按题类和封存版本另列弃权及未知结果的上下界。 |
| `data/rules/`·`data/sources/` | 判据表与古籍底本（引文逐字可回查书源） |
| `dev_tools/` | 质量门（`check.py` 一条命令跑全部） |
| `tests/` | 思维链用例、古籍回归、冒烟（由 `check.py` 调度） |
| `references/` | 纳甲规则、断卦方法论、格局、经典综合、书源台账、案例库（黑箱用） |
| `docs/CHANGELOG.md` | 现行口径登记与指标读数 |

## 参考文档

**先按「问什么」查主题索引**（11 簇，每簇标权威件）：`references/liuyao_doc_index.md`。
下表只留**最常被问到的几份**；全量 24 份的归属与权威件以索引为准（机器门
`tests/doc_topic_index_test.py` 保证每份恰好出现一次，`tests/references_index_test.py`
保证入口侧与索引不脱节）。README 是入口第一屏，不承担逐份罗列职责——与八字侧
`README.md` 同口径（2026-12-14 好用化批）。

| 文件 | 内容 |
|---|---|
| `references/liuyao_doc_index.md` | **主题索引**（11 簇）：按「问什么」找，不按文件名找 |
| `references/najia_rules.md` | 纳甲装卦完整规则（八宫次序、纳支口诀、世应定位、六亲六神推演、旬空、十二长生） |
| `references/interpretation_guide.md` | 断卦方法论详解（用神取法、旺衰体系、动变规则、应期推断） |
| `references/liuyao_open_conflicts_for_decision.md` | **待裁清单**：必须由人拍板的口径冲突 |
| `references/odd_questions.md` | 奇问杂占读法（该不该用卦回答） |
| `references/source_ledger.md` | 在库书源实测状态（可得性 / 哈希 / 行数） |
| `references/api_spec.md` | 四段契约对外键面 |
| `references/case_library.md` | 案例库（黑箱用，严禁预测时引用做类比） |
| `references/liuyao_yingqi_rules.md` | **应期取舍判据表**（576 批）：《增删卜易》应期总注章 18 条逐字＋与引擎规则族对照（缺 3 条）＋远近错位机制的否证 |
| `references/liuyao_use_god_two_present.md` | **用神两现取舍对账**（577 批）：《卜筮正宗》第十七问／《增删卜易》两现章逐字＋六例逐案表＋「世先于应」为何不接线 |
| `references/api_spec.md` | chart / analyze / narrate / render 四段契约 API（含 analyze `--profile` 口径选择面与 rc=2 拒绝语义） |
| `references/responsibility_boundary.md` | LLM 职责边界：铁律一禁令明细＋正面清单（七件事＋一律不做＋划线理由） |
| `references/cli_usage.md` | 四种起卦方式、报告导出、时间输入与取用依据 |
| `references/report_template.md` | 原问题、解读依据、应期窗口与追问示例 |
| `references/interpretation_patterns.md` | [格局详释] 要素逐条渲染规则、示例与禁止项 |
| `references/delivery_checklist.md` | 同盘、题意、用神、分歧与应期自检 |
| `references/case_isolation.md` | 案例库隔离协议：三种允许场景、交付前禁止项与解读内容来源 |
| `references/practice_lessons.md` | 实践箴言六条＋注意事项六条（一卦一事／象与判／出路叙事／能讲不能讲／另起一卦／用语控制） |
| `docs/CASE-LIBRARY-AUDIT.md` | 案例库应期抽取审计 |
