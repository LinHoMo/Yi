---
name: bazi
description: 八字四柱命盘推演技能。依据出生公历时刻与性别机械排盘，输出四柱、藏干十神、空亡、强弱、格局结构、调候、大运对照、六亲宫位等结构因子，供命局结构解读与验盘使用。当用户提到八字、四柱、命盘、出生信息、十神、格局结构、调候、大运对照、六亲宫位、验盘时使用本技能。
---

# 八字解读

先明确用户在问命局中的哪一部分。保留原问题和时间精度，排一次盘，先给能直接回答的部分。
DSH 中优先调用 `yi_bazi`。已经有本次结果时沿用它，无需另跑脚本。其他环境按下文调用本科脚本。

## 能力

四柱、藏干十神、空亡、强弱、格局、喜用、调候、大运与流年由 Python 计算。只解释结构，禁止心算替代或作命运断言。

| 命令 | 作用 |
|---|---|
| `scripts/chart.py` | 出生公历/干支 → 四柱盘（含空亡、天干十神） |
| `scripts/analyze.py` | 强弱/格局/喜用/大运/流年机械推演 |
| `scripts/narrate.py` | 因子正文（明确非命运断言） |
| `scripts/render.py` | 因子报告 |

## 意图路由

- 问命局结构、十神、格局、调候、大运流年或验盘，用八字。问单次事件、起卦、摇卦或断卦，用六爻。泛称「算命」时先分清这两种意图，不把两科合参。
- 问父母、配偶或子女时，按 `references/bazi_liuqin_gongwei.md` 只讲相关宫位与星，不推人数、身份或生死。核对生时可查 `references/bazi_qianshi_yanpan.md`，不为迎合经历倒改盘。
- 体质取象见 `references/bazi_jibing_tizhi.md`，不得据此诊断。医疗、法律、投资及重大决策以专业意见为准。

## 最少必要输入

姓名、曾用名均非必填。只问会改变本题判断的缺项，有歧义时一次问清。

- 已知公历出生时刻用 `--datetime "YYYY-MM-DD HH:MM"`。只知日期用 `--date YYYY-MM-DD`，**未知时间不得默认当前时刻，也不得默认中午十二点**。
- 只知时辰可在日期后给 `--hour-branch`，说明按代表时刻估算。只有上午等宽泛时段用 `--period`，如返回多个候选时支，先请用户核实，不替用户选。缺时柱只读三柱，强弱、格局、喜用、行运不定。
- 农历用 `--calendar lunar --lunar YYYY-M-D`，闰月加 `--leap`。真太阳时须显式 `--true-sun`、经度及 `--tz` 或 `--utc-offset`（标准时偏移，单位为小时），不自行假设出生地。
- 只知时辰且真太阳时校正跨日或跨时支时，按补充提示列出可能范围，请用户核实时分。不得用代表值代选，也不得将分钟占比当作个人概率。
- 性别用于大运顺逆。缺少时仍可看确定的命局字段。遇交节歧义并列前后候选，年柱和月柱取同一侧，不把两边拼成一张盘。

## 排盘与回答

DSH 中将原问题传给 `question`。问指定流年时传 `year`，与出生年份分开。只说今年、明年等相对年份时，工具会按运行地公历年换算，回复中写明实际年份。比较多年的问题按年分别取数。工具返回简答、报告路径和 `run_id`。需要再次导出时用 `yi_report`，传 `discipline=bazi`、原编号和 `format=md` 或 `format=html`。

直接调用时在学科目录中执行，替换以下示例输入。将 `RUN` 指向本机运行区新建的本次独立目录。未指定年份时省略 `--year`。前一步失败时不要继续读旧文件。

```bash
python scripts/chart.py --datetime "1990-05-20 12:00" --gender 男 --question "2026 年走哪一步大运" -o "$RUN/chart.json"
python scripts/analyze.py "$RUN/chart.json" --year 2026 --auto-review -o "$RUN/analyze.json"
python scripts/render.py "$RUN/analyze.json" --print-brief -o "$RUN/report.md"
```

`render` 已调用 `narrate`。按简答先说结论，再用一两条命局事实解释，最后说明影响判断的限制。需要细节再查同一份分析或报告。

日常直调用 --auto-review 在同一原盘按原问复核。两侧都有依据且强弱相反或所问运段有差异时，先说明默认依据，再列《千里命稿》专题的相反条件或交运折算差异。无提示不表示两套口径都认可。指定口径或要求完整对照时以显式参数为准。

- 问格局先交代主格和取格依据。备选从格、化格不能替代主格，格局成败不能推成现实事件成败。
- 问喜用要区分调候和扶抑。两者冲突时分别讲清取法和分歧，不自行合并或选优。
- 问某年时按当年立春至次年立春对照。只谈重叠的大运，遇年内交运分段说明。不能拿出生初年的默认流年表回答当下，也不能把大运干与流年干的十神混作日主十神。
- 指定公历日期、月份或季度时，先读 `question_calendar.segments`。按北京时分段，起点计入，终点归下一段。交节或交运当天要说清交界前后，1 月可能仍属上一个立春年。年表和月中取样都不能代替分段，时段超出已排大运时不延用末运。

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

## 导出与核对

- 重新导出独立网页时，在同一条 render 命令中使用 --fmt html，输出文件名以 .html 结尾。DSH 的 yi_report 可传 format=html。
- 问身强身弱时先解释日主受支持与受牵制的相对关系，并说明其与身体健康的区别。核对 rule_trace 中实际生效的规则，引用限于 evidence 所列复核释义与定位。旧报告缺少记录时如实告知。
- 可在 analyze 命令中加 --compare-profile bazi.profile.qianli_minggao。同盘对照查看 profile_comparison，独立推演用 --profile。DSH 对应 profile 与 compare_profile。研究口径标记为 maturity=research，仅在专题范围内试用。强弱中间档、正官格以外的成败和调候没有明确裁定时，应保留未定。

## 流派口径（profile）

- 异说与流派注册面说明：`references/bazi_school_profiles.md`；异说台账真源
  `data/rules/divergences.json`，profile 决策真源 `data/rules/schools.json`；分类索引见根
  `docs/SCHOOL-INDEX.bazi.md`。
- 默认口径 id：bazi.profile.engine_default（`implemented`，输出于 analyze 产物的 `profile.id`）。`analyze --profile <id>` 仅可显式选已实现口径；
  `registered`（登记未实现）口径**不可选**：显式选用 rc=2，列出未实现状态与书证，不回落默认口径、不落盘产物。
- `status=open` 的未决异说只作结构提示，不写成确定断语；所有分数仍是古籍案例对齐分，不代表现实预测命中率。

## 主题资料索引

查资料从 `references/bazi_doc_index.md` 按主题选读。参数与精度见 `references/api_spec.md`，大运顺逆和交运折算见 `references/bazi_dayun_qili.md`。
