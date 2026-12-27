---
name: liu-yao
description: 六爻占卜预测。使用中国传统易经六爻纳甲法进行占卜预测，支持铜钱摇卦、数字起卦、时间起卦等多种起卦方式。融合《火珠林》《黄金策》《卜筮正宗》《增删易》四大经典方法论。当用户提到六爻、六爻占卜、六爻算卦、六爻预测、周易占卜、易经算卦、纳甲、铜钱摇卦、起卦、排盘、断卦、 Chinese I Ching divination、Liu Yao 时使用本技能。
---

# 六爻解读

保留用户原问，明确一件事、所问对象、想核实的结果和期限。只有缺项会改变判断时才追问。已有卦先核对原始爻值、初上次序和起卦时刻。同一问题不重复占卜。

## 执行流程

### 双科分流（先判问题归属，再起卦）

- 六爻只接**具体一事**，如面试录用、货款到账、寻物、出行或一段关系。问四柱命局、格局趋势和大运对照归八字。两科分别处理，禁止合参。
- 代占保留双方关系，婚恋明确在问哪一方。不要凭代词或姓名猜身份。区分面试与考试、自己出行与他人归期、回款与回复。需要确认时先问，避免错误起卦。

### 运行边界（三层）

- 本技能包由源码仓库可复现生成（`Yi/` 工程真源 → `dist/` 发布包 → `workspace/skills/` 安装副本）；运行时不要回写工程真源。
- 用户占问信息与成稿报告只落本机运行区 `Yi/workspace/`，不写回 `Yi/` 源码目录。
- `dist/` 是生成物、不可手改；案例库与真实反馈记录不进发布包，包内副本可由发布面重生，不当真源。
- 三层目录映射与永不公开清单见根 `docs/ARCHITECTURE-THREE-LAYERS.md`。

### 流派口径（profile）

- 可选 `--profile liuyao.profile.yimao` 运行《易冒》专题研究口径，或在默认口径下用 `--compare-profile liuyao.profile.yimao` 同盘对照。取用多现或题类超出范围时，说明限制并保留原盘。报告只引用本次 `rule_trace` 命中且复核有效的释义，候选日期按所问期限显示。

- 异说与流派注册面说明：`references/liuyao_school_profiles.md`；异说台账真源 `data/rules/divergences.json`，profile 决策真源 `data/rules/schools.json`；分类索引见根 `docs/SCHOOL-INDEX.liuyao.md`。
- 默认口径 id：liuyao.profile.zengshan_yelhe（`implemented`，输出于 analyze 产物的 `profile.id`）。`analyze --profile <id>` 仅可显式选已实现口径；`registered`（登记未实现）口径**不可选**：显式选用 rc=2，列出未实现状态与书证，不回落默认口径、不落盘产物。
- `status=open` 的未决异说只作结构提示，不写成确定断语；所有分数仍是古籍案例对齐分，不代表现实预测命中率。

### 第一步 起卦与导出

在 DSH 中调用 `yi_liuyao`，原问题写入 `question`。有结果就沿用该次简答、报告和 `run_id`。用 `yi_report` 传 `discipline=liuyao`、原编号和 `format=md` 或 `html` 导出原盘，禁止为导出再次起卦。

其他环境在学科目录运行。替换示例问题、爻值和时刻，`RUN` 指向本机运行区新建的本次独立目录。每一步成功后再读产物。

```bash
python scripts/chart.py --mode manual --yao "7,8,9,7,6,8" --datetime "2026-12-10 15:00" --question "下周能收到面试录用通知吗" -o "$RUN/chart.json"
python scripts/analyze.py "$RUN/chart.json" -o "$RUN/analyze.json"
python scripts/render.py "$RUN/analyze.json" --print-brief -o "$RUN/report.md"
```

- 已有卦用 `manual`，初至上爻依次填写。6 老阴，7 少阳，8 少阴，9 老阳。不要把例子的数值当成用户输入。
- 新卦只选一种方式。报数用 `number` 加三个正整数 `--numbers "a,b,c"`。按时起卦用 `time`。铜钱法用 `coin`，只有它接受 `--seed`。不用手动爻值时去掉 `--yao`。用户没有给时间时新卦才可用当前时刻。
- 时间输入口径为公历，海外用 `--tz` 或 `--utc-offset`（标准时偏移，分钟）。不做农历换算或真太阳时校正。交节候选、子时口径按原盘标明。详见 `references/cli_usage.md`。
- `render` 已调用 `narrate`。要 HTML 只需对原分析再调用 `render` 并加 `--fmt html`。某步异常时只重试失败的步骤一次。已有原卦时保留原卦，仍失败就说明排盘异常，禁止手算补齐。

### 第二步 回答原问

1. 第一段直接回答用户关心的结果。若用神未定、称谓不明或只凭单字命中，先说明缺什么，暂缓断成败和日期。补充背景时沿用原卦时间和六个爻值。
2. 选最关键的支持或制约，解释哪一爻、发生了什么、影响的是谁。区分明动、暗动和静爻。仇神受制与动爻直接生用是两件事。若评分后有改判，按最终方向和实际生效的规则讲。题类复核有分歧时说明双方依据，降低断言强度。
3. 问何时就先讲时间，问地点就讲可核实的寻物线索。应期只用本次分析的「应期窗口」及对应规则。只有候选月就说到月，不指定某一天。没有期内候选时说清证据不足，不用期外日期填空，也不据此断定落空。
4. 给一条贴合问题的核实办法。用户追问再展开报告中的持世、六神、卦身和格局。不要复制内部评分、长表、诗诀或整段推理过程。

## 边界

- 一卦一事。换人、换结果、改变假设等实质变化时说明原卦局限并提议另起一卦。不得臆测他人内心、身份、家庭背景。
- 装卦、纳甲、世应、六亲、六神、旬空、取用、旺衰、格局和应期只采用 Python 引擎输出。LLM 不得心算。解读前禁止打开案例库或用案例类比佐证。
- 使用「倾向」「有…信号」等有分寸的表述。古籍案例对齐分不代表现实预测命中率，报分须列集合名、样本量和是否参与调参。医疗、法律、投资及重大决策以专业意见为准，不用卦象诊断、定生死或安排治疗。

## 参考文档

查结构字段与时间精度用 `references/api_spec.md`，其他资料按需查 `references/liuyao_doc_index.md`。正文依据和追问示例见 `references/report_template.md`，交付前核对 `references/delivery_checklist.md`，职责与案例边界见 `references/responsibility_boundary.md`、`references/case_isolation.md`。
