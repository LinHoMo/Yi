# 从原问题写解读

先用一句话回答原问，再讲最关键的支持和制约，最后给一条能核实的建议。展开多少取决于用户问什么。DSH 简答、Markdown 和 HTML 来自同一盘。沿用工具给出的事实和时间窗口，不从备查长表重选结论。

| 所问内容 | 应先交代什么 |
|---|---|
| 能否办成 | 概括综合倾向。题类复核不同向时，说明两边各看什么及缺少的条件 |
| 何时有进展 | 说明所问期限及期内候选。只到月就说到月。没有依据指定时间时如实说明 |
| 失物在哪里 | 给可核实的寻找线索，说明不能精确定位。失联寻人应优先联系亲友和警方 |
| 问的是谁还不清楚 | 指出会改变取用的具体关系或对象，保留原卦等补充 |
| 追问依据 | 选与结论直接有关的爻，说明角色、旺衰、动变或限制。古籍原文与推断分列 |

例如，用户问下周能否收到录用通知。若综合倾向偏向有进展，题类复核提示暂缓，就说明目前有哪些推进迹象、哪一项依据仍不足。即便有候选日，也不能据此说当天一定会收到录用通知。追问“为什么”时才解释具体爻位和作用，换成“面试官心里怎么想”则超出原问。

## 从分析文件核对依据

下表中各步骤均在 `thinking_chain` 下。读取一次分析的实际值，不把整段结构或评分过程复制给当事人。

| 内容 | 所在字段 |
|---|---|
| 原问、时间和本卦 | `question`、`divination_time`、`original_hexagram.name` |
| 原爻、动静与世应 | `original_hexagram.yao_lines[]` 中的 `value`、`position`、`is_moving`、`is_world`、`is_response` |
| 变卦和旬空 | `changed_hexagram`、`empty_branches[]` |
| 题意及取用 | `step2_use_god_identification` 的 `question_context`、`use_god_category`、`selected_use_god`、`use_god_basis`、`use_god_policy` |
| 旺衰与暗动 | `step3_strength_analysis` 的 `strength_level`、`hidden_movement` |
| 明动与逐爻作用 | `step4_change_analysis` 的 `moving_count`、`details` |
| 综合判断及调整原因 | `step5_synthesis` 的 `verdict`、`verdict_change` 和 `factor_contributions` |
| 题类复核 | `conclusion.judgment`。未启用、不适用或无方向时，不自行补判 |
| 交付时段 | `conclusion.应期窗口` 的所问时段、候选、候选月。具体日期的规则从 `conclusion.应期明细` 按同一日期查找 |
| 需要展开时 | `advanced_analysis.shi_yao_relation`、`advanced_analysis.hexagram_body`、`xiang.spirit` |

用神取法可查 `references/interpretation_guide.md`，格局说明可查 `references/pattern_reference.md`。不据此另改工具选定的用神或吉凶。
