# 正文写作骨架、数据读取与输出模板

> 本文收录第三步综合解读的写作骨架、禁止事项、核心数据 JSON 路径表、输出模板示例，以及三类强制叙事要素（六神临用／六亲持世／卦身）的正文渲染规则。
>
> **用途**：把脚本输出翻译成当事人看得懂的正文时对照使用——正文是「翻译」不是「重写」，解读参照 `references/interpretation_guide.md` 与 `references/pattern_reference.md`。

---

### 第三步：综合解读（基于 JSON 直接输出正文）

**本步的目标只有一个：** 把脚本输出翻译成当事人看得懂的文字——像懂行的人当面把卦讲清楚，不要字段报表，不要第二张「人话解读」皮。

解读时参照 `references/interpretation_guide.md` 中的用神取法、旺衰规则、动变分析与应期推断，以及 `references/pattern_reference.md` 中的十二大经典格局。需要引用经典原文时，注明出处（《火珠林》/《黄金策》/《卜筮正宗》/《增删卜易》）。

#### 3.1 写作骨架

1. 接住问题，亮明结论（对于所问之事，顺 / 不稳 / 先观望）
2. 说清卦象与用神状态——旺衰译成"对这件事意味着什么"
3. 讲动变与格局时，用叙述句（谁在帮、谁在拖、古书怎么说）
4. 应期用自然语言（近日 / 窗口偏长 / 留意某几日）
5. 给 2–4 条可执行建议
6. 适度免责：医疗、法律、重大决策以专业意见为准

#### 3.2 禁止事项

- ❌ 设「人话解读」「古典解读」并列两张皮
- ❌ 把引擎 JSON 字段或评分公式原样贴进正文
- ❌ 只为「显得专业」而堆砌古奥句式

#### 3.3 核心数据读取

所有解读数据必须来自脚本输出的 JSON，路径如下：

| 需要的数据 | JSON 路径 |
|-----------|----------|
| 本卦名 / 宫 / 世代 | `original_hexagram.name` / `palace` / `generation` |
| 各爻干支、六亲、六神、动静 | `original_hexagram.yao_lines[]` |
| 世/应位置 | `yao_lines[].is_world` / `is_response`（`true` 的那条即对应） |
| 旬空 | `empty_branches[]` |
| 月建日辰干支 | `divination_time.month_stem_branch` / `day_stem_branch` |
| 动变分析（进退、合冲、三合） | `advanced_analysis.advance_retreat` / `clash_harmony` / `triple_combo` |
| 伏藏 / 暗动 / 月破 | `advanced_analysis.hidden_spirit_analysis` / `hidden_movement` / `monthly_break` |
| 变卦信息 | `changed_hexagram` |
| **主/次应期及其法则** | `thinking_chain.step5_synthesis.timing.timing_rules[]`（`{token, rule}`，第一条即主应期） |
| 应期日历日 | `thinking_chain.step5_synthesis.yingqi_dates.dates[]`（`{date, branch, rule, description}`） |
| 应期窗口（第一百九十二批） | `conclusion.应期窗口`（`{候选(名次前3日期), 起, 止, 跨日}`）——从应期明细纯派生的结构事实，无概率无吉凶；正文可给窗（"X 日内/至 X 日间"），不得升格为"必应" |
| 全部候选（仅备查） | `thinking_chain.step5_synthesis.timing.candidates_all[]`——**禁止**当作"重点应期"念给用户 |


#### 3.4 输出模板示例

```markdown
# 六爻占卜：[问题关键词]（数据来自脚本 `original_hexagram.name`）

## 起卦信息
- 起卦时间：[公历] [干支来自 `divination_time`]
- 起卦方式：铜钱摇卦 / 数字 / 时间
- 旬空：来自 `empty_branches`
- 六合/六冲属性：来自 `advanced_analysis.clash_harmony`

## 本卦信息
- 卦名：[卦名]（[宫名]宫）
- 卦象：[上卦名]上[下卦名]下
- 世/应：世在第 [世爻 position] 爻，应在第 [应爻 position] 爻

## 排盘详表（数据全部来自 `original_hexagram.yao_lines`，按上→下顺序）

| 爻位 | 六神 | 六亲 | 地支 | 动静 |
|------|------|------|------|------|
| 上爻 | [six_spirit] | [six_relation] | [earthly_branch] | 静/动→变地支 |
| ... | ... | ... | ... | ... |

## 正文解读

[按 3.1 骨架展开，全文人话，不输出完整字段值或评分公式]

## 推演过程（备查）

仅附 `thinking_chain` 推理链摘要与格局标签（如有），仅供复核，不要求用户此节。数据仍须全部来自脚本 JSON，LLM 严禁自行排盘。
```


#### 3.5 强制叙事要素（不可省略）

以下三类数据在工具输出中已结构化生成——LLM 必须将它们渲染为**自然语言叙述**，融入正文解读。每一类都有明确的作用，不能只放在"推演过程"备查中当报表处理：

| 要素 | JSON 路径 | 正文中的作用 |
|------|----------|-------------|
| 六神临用 | `thinking_chain.step5_synthesis.spirit_adjustment_reasons[]`（或在 `factor_contributions[]` 中 `name==="六神辅助"` 的 `reason` 字段） | **必须**作为判断辅助语义在正文中叙述——如"用神临勾陈，事带迟滞"，而非只说"-0.18" |
| 六亲持世 | `thinking_chain.step5_synthesis.factor_contributions[]` 中 `name==="持世"` 的 `reason` 字段（或 `classical_rule` 字段）；如思维链已生成 `scenario_interpretation` 字段，也必须在正文中反映 | **必须**将持世六亲结合当前占问语境在正文中释义——如"兄弟持世测感情，古籍云'兄动婚来必有妨'，有争竞之象" |
| 卦身 | `thinking_chain.step5_synthesis.hexagram_body_note` | **必须**作为辅助判断融入正文或结论——如"卦身临财，本在利禄"，而非只在末尾注脚 |

**示例——正确的正文叙述（含六神+六亲持世）：**

> 「卦中六亲持世为**兄弟**——占感情古籍有言'兄动婚来必有妨'，这表示感情路上存在竞争或阻力信号，不是判终散。用神上爻临**勾陈**——六神中勾陈主事缓、有牵制，配合阴日事缓，表明事情不会快速明朗，需耐心经营。」

**反例——禁止的省略写法：**

> ❌ "六神辅助：-0.18，勾陈临用阴日事缓"（只贴数字）
> ❌ "持世评分已计入"（不解释含义）
> ❌ 末尾单独一行"卦身临财"（与正文脱节）

**规则：** 三类要素在工具输出里已能完整取到（`spirit_adjustment_reasons` 已是对白化文本"勾陈临用，阴日事缓"），直接嵌入正文即可，不需要模型自己重新推理出来。
