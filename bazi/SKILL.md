---
name: bazi
description: 八字四柱命盘推演技能。依据出生公历时刻与性别机械排盘，输出四柱、藏干十神、空亡、强弱、格局结构、调候、大运对照、六亲宫位等结构因子，供命局结构解读与验盘使用。当用户提到八字、四柱、命盘、出生信息、十神、格局结构、调候、大运对照、六亲宫位、验盘时使用本技能。
---

# 八字科 SKILL

## 能力

**能力与边界（状态：机械推演已立，非命运断言）。** 输出四柱、藏干十神、天干十神、空亡、强弱、格局、
喜用神、大运 8 步、流年干支对照；**不做**格局吉凶定论、大运流年批断、命运断语。

| 命令 | 作用 |
|---|---|
| `scripts/chart.py` | 出生公历/干支 → 四柱盘（含空亡、天干十神） |
| `scripts/analyze.py` | 强弱/格局/喜用/大运/流年机械推演 |
| `scripts/narrate.py` | 因子正文（明确非命运断言） |
| `scripts/render.py` | 因子报告 |
| `dev_tools/check.py` | 契约完整性 + 冒烟 + 金标准 |

**边界（操作版；全文见仓库根 `AGENTS.md` §一）：**

- LLM 不得心算四柱、十神、格局或强弱（铁律一：机械运算归代码）。
- 不得在 narrate 里编命运结论（必富必贵、某年一定）。
- 不得把机械推演说成「命已算准」或现实预测命中率。
- 医疗、法律、投资、重大决策一律提示以专业意见为准。

## 意图路由

本科只处理**命局与一生结构**类问题；**具体一事**的占问归六爻，两科相互独立、零耦合，不存在合参层，也不得互相抢答。

- 问「一生格局 / 命运趋势 / 宜何业」→ 本层给机械因子与趋势骨架；解读归 LLM 转述，禁止宿命断言。
- 问父母 / 配偶 / 子女 / 家里人、「家庭氛围」→ 读 `references/bazi_liuqin_gongwei.md`
  （宫位与星双参；不断生死、不数人数、不判离婚）。
- 问体质 / 身体哪一路要留心 / 老毛病 → 读 `references/bazi_jibing_tizhi.md`
  （五行配脏腑、虚实、取伤重；**不诊断、不预测生死、一律建议就医**）。
- 问「你先说我以前 / 我这盘准不准 / 出生时辰记不清」→ 读 `references/bazi_qianshi_yanpan.md`
  （定时辰与已过往运反推；两件对不上就承认这张盘可能不是他）。
- 问**具体一事**（这件事能否成、失物、出行、诉讼、考试、某一段感情的单次走向等）→ 走卜科
  （**六爻** `liuyao`），本科不越位。
- 「算一卦」「起一卦」「起卦」「摇卦」「断卦」「纳甲」「应期」类问法**只属六爻**，不得进八字路由。
- 「算命」「看看我的命」等泛词：先判用户意图——问一生结构、命局骨架走本科；问具体一件事走六爻；
  不凭泛词直接绑定本科。
- 用户同一轮既问命局又问具体事件 → 拆成两个任务分别起盘；不在本科内交叉解读六爻之事。

## 最少必要输入

机械排盘所需的最少字段：

- **出生公历时刻**：年、月、日、时（分钟或时辰）；当前 chart 入口以公历为准。
- **性别**：定大运顺逆。

以下字段**不是**排盘必填项（隐私最少必要原则）：

- 姓名、曾用名、去世状态：排盘不依赖身份字段；若某个主题确需相关上下文，应单独说明用途并允许跳过。
- 出生地 / 经度：缺真太阳时开关时只用于记录；显式 `--true-sun` 路径才参与校正。

时间与历法口径：

- **未知时间不得默认当前时刻，也不得默认中午十二点**；缺时刻就按受限读法标注，不静默补一个占位时柱。
- 时间精度四态（精确到分钟 / 仅时辰 / 大致时段 / 完全未知）均已在 chart 入口实现：
  大致时段只给候选时支、不产唯一盘；完全未知时，时柱及依赖时柱的字段不产出，不塞空壳。
- 农历与闰月输入经 `--calendar lunar --lunar YYYY-M-D`（闰月另给 `--leap`）离线换算；
  闰月歧义（该年该月有闰月而未给标志）拒绝不猜；支持农历 1901–2099，超范围 rc=2。
- 真太阳时须显式 `--true-sun` 并同时给经度与 `--utc-offset`（标准时偏移、不含 DST）或
  `--tz <IANA>`；`--tz` 按历史规则扣除 DST 后归一标准时。默认仍按民用时间，不静默校正。

## 一次确认

跑脚本前，把规范化后的输入向用户**确认一次**即可：日期、时间精度、性别、时区 / 地点、子时口径、
本次分析目的。确认只发生一次，不做九轮逐字段追问；信息缺失就按上一节标明受限读法，不静默补值。

## 四段调用

固定 `chart → analyze → narrate → render` 四段（契约本体见根 `CONTRACT.md`）。普通运行经
运行区入口 `workspace/bin/yi.py` 调用，产物自动落 `workspace/out/`；直接调脚本时，
产物路径填运行区可写目录，不写回源码树：

```bash
python scripts/chart.py --datetime "YYYY-MM-DD HH:MM" --gender 男 -o <运行区>/chart.json
python scripts/analyze.py <运行区>/chart.json -o <运行区>/analyze.json
python scripts/narrate.py <运行区>/analyze.json -o <运行区>/正文.md
python scripts/render.py <运行区>/analyze.json -o <运行区>/报告.md
```

- `chart` 只产盘面事实，不下吉凶判断；`analyze` 只产结构标签与定性结论；成段正文唯一出口是 `narrate`；
  `render` 只排版，不当第二个 narrate。
- narrate / render 只读 analyze JSON，不得回写或自行新增象数判断。

## 报告与异常处理

- **排盘异常**：脚本失败时重试一次；仍失败则如实告知「排盘异常」，**不得**由 LLM 手算或心算替代排盘。
- **案例库物理隔离（铁律二）**：`data/cases/` 的命例只供评测层与用户明确要求的事后校验使用；
  解读交付前禁止打开案例库、提及命例编号、以命例类比佐证。
- **口径诚实（铁律三）**：本仓库分数一律是**古籍案例对齐分**（引擎与古书案例要点的吻合度），
  **不是现实命中率**；不得出现「预测准确率 X%」，报数必带集合名 + n + 是否未参与调参；
  凶象用「偏向 / 有…信号 / 结构上」，不用「注定 / 一定」。完整读数与限制见根 `README.md` 与
  `docs/EVAL-PLAN.md`。

## 运行边界

- 本技能包由源码仓库可复现生成（`Yi/` 工程真源 → `dist/` 发布包 → `workspace/skills/` 安装副本）；运行时不要回写工程真源。
- 用户出生信息与成稿报告只落本机运行区 `Yi/workspace/`，不写回 `Yi/` 源码目录。
- `dist/` 是生成物、不可手改；案例库与真实反馈记录不进发布包，包内副本可由发布面重生，不当真源。
- 三层目录映射与永不公开清单见根 `docs/ARCHITECTURE-THREE-LAYERS.md`。

## 流派口径（profile）

- 异说与流派注册面说明：`references/bazi_school_profiles.md`；异说台账真源
  `data/rules/divergences.json`，profile 决策真源 `data/rules/schools.json`；分类索引见根
  `docs/SCHOOL-INDEX.bazi.md`。
- 默认口径 id：bazi.profile.engine_default（`implemented`，输出于 analyze 产物的 `profile.id`）。`analyze --profile <id>` 仅可显式选已实现口径；
  `registered`（登记未实现）口径**不可选**：显式选用 rc=2，列出未实现状态与书证，不回落默认口径、不落盘产物。
- `status=open` 的未决异说只作结构提示，不写成确定断语；所有分数仍是古籍案例对齐分，不代表现实预测命中率。

## 主题资料索引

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
