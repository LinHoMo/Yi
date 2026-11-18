# 八字科 SKILL

**状态：机械推演已立（非命运断言）。** 输出四柱、藏干十神、天干十神、空亡、强弱、格局、
喜用神、大运 8 步、流年干支对照；**不做**格局吉凶定论、大运流年批断、命运断语。

## 意图路由

- 问「一生格局 / 命运趋势 / 宜何业」→ 本层给机械因子与趋势骨架；解读归 LLM 转述，禁止宿命断言。
- 问「父母 / 配偶 / 子女 / 家里人」「家庭氛围」→ 读 `references/bazi_liuqin_gongwei.md`
  （宫位与星双参；不断生死、不数人数、不判离婚）。
- 问「体质 / 身体哪一路要留心 / 老毛病」→ 读 `references/bazi_jibing_tizhi.md`
  （五行配脏腑、虚实、取伤重；**不诊断、不预测生死、一律建议就医**）。
- 问「你先说我以前 / 我这盘准不准 / 出生时辰记不清」→ 读 `references/bazi_qianshi_yanpan.md`
  （定时辰与已过往运反推；两件对不上就承认这张盘可能不是他）。
- 问具体一事 → 走卜科（**六爻** `liuyao`），不越位。

## 能力

| 命令 | 作用 |
|---|---|
| `scripts/chart.py` | 出生公历/干支 → 四柱盘（含空亡、天干十神） |
| `scripts/analyze.py` | 强弱/格局/喜用/大运/流年机械推演 |
| `scripts/narrate.py` | 因子正文（明确非命运断言） |
| `scripts/render.py` | 因子报告 |
| `dev_tools/check.py` | 契约完整性 + 冒烟 + 金标准 |

## 禁止

- LLM 心算四柱或十神（铁律一）。
- 在 narrate 里编命运结论（必富必贵、某年一定）。
- 把机械推演说成「命已算准」或现实预测命中率。

## 参考文档（读法层，均带源L逐字回验）

`references/` 下的文档已按 **10 簇**编成主题索引：**`references/bazi_doc_index.md`**。
每簇标一件**权威件**（先读权威，再从属件查细节）。索引的完整性由机器门
`tests/doc_topic_index_test.py` 保证——每份文档在索引里出现且**恰好一次**，漏登记、重复登记、
权威不在簇内、从属数写错，四种都判红；`tests/references_index_test.py` 再保证
「README ＝ 索引 ＝ 实存」。**所以下表不再逐份罗列**，只留最常被问到的几份。

**一、最常问的（按问题查，不按文件名查）**

| 问什么 | 读哪份 |
|---|---|
| 父母／配偶／子女／家庭氛围 | `references/bazi_liuqin_gongwei.md` |
| 身体、体检该留意什么 | `references/bazi_jibing_tizhi.md` |
| 「我以前」、校出生时辰 | `references/bazi_qianshi_yanpan.md` |
| 术语对不上（十神、六亲叫法） | `references/bazi_shishen_terminology.md` |
| 排盘口径有疑（五虎遁／五鼠遁／月支格局） | `references/bazi_yue_shi_ge.md` |
| 格局取法、体用扶抑、病药 | `references/bazi_ditian_sui.md` |
| 成格破格的书证原句 | `references/bazi_ziping_zhenquan.md` |
| 凭什么判从格／化格、阈值是不是书上的 | `references/bazi_congge_huage.md` |
| 凭什么判病药、「病」是不是书的原话 | `references/bazi_bingyao.md` |
| 调候用神怎么来的、为什么不全看调候 | `references/bazi_tiaohou.md` |
| 《三命通会》怎么说、纳音总断 | `references/sanming_tonghui.md` |
| 拿古籍断语对引擎输出之前 | `references/judge_comparability.md` |
| 模块之间能传什么键、输出字段有哪些 | `references/api_spec.md` |

**二、其余按簇查**（簇名与成员以 `references/bazi_doc_index.md` 为准，下表只给入口）

| 簇 | 权威件 | 什么时候去这一簇 |
|---|---|---|
| 格与格局 | `references/bazi_geju_gaodi.md` | 格名、成败、高低、兼格、会支／透干改格 |
| 调候 | `references/bazi_tiaohou.md` | 调候 120 格与空格缺口 |
| 用神・强弱・病药 | `references/bazi_yongshen_arbitration.md` | 喜用仲裁、强弱权重、病药四病四药 |
| 十神・六亲・宫位 | `references/bazi_liuqin_gongwei.md` | 十神定义式、藏干十神、命宫身宫、胎元 |
| 干支关系・纳音・岁运 | `references/bazi_dizhi_guanxi.md` | 合冲刑害会、半合拱合、纳音、大运起例 |
| 神煞 | `references/bazi_shensha_qili.md` | 某神煞怎么起、取哪一柱、书间异说 |
| 案例与数据 | `references/bazi_case_anchor_census.md` | 案例锚、书源字段、数据入库口径 |
| 门禁与账 | `references/bazi_doc_audit.md` | 某道门跑不跑、读数怎么来的、**改门之前** |
| 书与底本 | `references/bazi_ziping_zhenquan.md` | 某条判据出自哪本书哪一行 |
| 体例与接口 | `references/api_spec.md` | API 契约、文档放哪儿、入口文档口径 |

> 工程款（门禁说明、批次台账、运行期路径）都在「门禁与账」簇，**不再挤进本表**——
> 调用者要的是「问什么读哪份」，不是「哪一批修过什么」。改门、查账时直接进那一簇。

## 另两条铁律（操作版；全文见仓库根 `AGENTS.md` §一）

- **铁律二（案例库物理隔离）**：`data/cases/` 的命例只供评测层与用户明确要求的
  事后校验使用；解读交付前禁止打开案例库、提及命例编号、以命例类比佐证。
- **铁律三（口径诚实）**：本仓库分数一律是**古籍案例对齐分**（引擎与古书案例要点的
  吻合度），**不是现实命中率**；不得出现「预测准确率 X%」，报数必带集合名 + n +
  是否未参与调参；凶象用「偏向/有…信号/结构上」，不用「注定/一定」。
  完整读数与限制见 `README.md` 与 `docs/EVAL-PLAN.md`。
