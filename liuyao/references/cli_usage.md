# 起卦命令与四段链路用法

> 本文收录六爻第二步起卦的各方式命令示例、脚本输出核对口径、五步思维链调用、一键闭环、四段契约（chart→analyze→narrate→render）入口、历法口径默认值，以及用神所本与取错处理说明。
>
> **用途**：起卦时照此调用脚本；LLM 不得自行手工排盘、用神选取或旺衰计算，所有象数结论以思维链 JSON 为准。

---

### 第二步：起卦

> **入口口径**：`python -m engine` 是**遗留/实验入口**（508 批升格后 `engine/` 与
> `scripts/` 平级）；四段契约的正式起卦入口是下方 `scripts/chart.py`。两个入口都
> **只按公历时刻起卦，不做农历换算、不做真太阳时校正**；`--longitude` 仅记入日志、
> 不参与推算（口径见 `SKILL.md`「时间输入口径」、`api_spec.md` 时间输入条目）。
> 海外占卦用 `--tz <IANA>` 或 `--utc-offset <分钟>` 归一：年／月柱按物理瞬间轴，
> 日／时柱按当地标准时（扣 DST）；两参数不得同给。

遗留入口排盘示例：

```bash
# 自动铜钱摇卦
cd <skill-path> && python -m engine --mode coin --question "用户的问题"

# 时间起卦
cd <skill-path> && python -m engine --mode time --datetime "2026-09-18 14:30"

# 数字起卦（用户指定三数）
cd <skill-path> && python -m engine --mode number --numbers "3,5,7"

# 手动指定六次摇卦结果（7=少阳 8=少阴 9=老阳(动) 6=老阴(动)，从下往上）
cd <skill-path> && python -m engine --mode manual --yao "7,8,9,7,6,8"
```

**验证脚本输出**：chart 段必须确认返回有效 JSON 且含 `original_hexagram`、`divination_time`；`advanced_analysis` 属 analyze 段产物，在 analyze JSON 中核对，不在 chart 输出里找。脚本失败时重试一次；仍失败则告知用户排盘异常，**不得手动替代排盘**。

同时运行五步思维链以获得中间过程结构化数据。**此步骤不允许跳过**——LLM 不得自行手工排盘、用神选取或旺衰计算，所有象数结论以思维链 JSON 为准。

```bash
python scripts/thinking_chain.py <result_json_file>
```

需要交付报告时**一键闭环（M3.2）**，不必分步：

```bash
python scripts/yi_liuyao.py "所问之事" --when "2026-09-18 14:30" -o outputs/report.html
python scripts/yi_liuyao.py "所问之事" --mode manual --yao "7,8,9,7,6,8" -f md   # 手动起卦 / Markdown
```

内部固定 chart→analyze→render（同一份 analyze JSON 出报告，不另行断卦）；
缺省 `--mode time` 用 `--when` 时刻，不给 `--when` 用当前时刻。旧引擎入口
`engine.py --format html --save-html` 的 HTML 分支同样走 render 单一出口。

**四段契约入口（八字科 `bazi` 与本科同构）**：六爻已提供
chart→analyze→narrate→render 薄适配层，包装既有引擎、不引入新断法：

```bash
python scripts/chart.py --mode time --datetime "2026-09-18 14:30" \
       --question "用户的问题" -o scratch/chart.json      # 起卦（排盘 JSON）
# 海外占卦：--tz 按历史规则扣 DST 回拨标准时；与 --utc-offset（分钟，不含 DST）二选一
python scripts/chart.py --mode time --datetime "2026-09-18 14:30" \
       --tz America/New_York -o scratch/chart.json
python scripts/analyze.py scratch/chart.json -o scratch/analyze.json   # 推演（含 conclusion）
python scripts/narrate.py scratch/analyze.json -o scratch/正文.md      # 正文
python scripts/render.py scratch/analyze.json -o outputs/report.md     # 报告
```

analyze 输出的 `conclusion`（方向/应期/所本）与 `chart_summary`（卦名/用神/旺衰/动爻）
即六爻交付所需的全部结构化数据；narrate/render 是**薄装配**：正文一律用
`format_reading_output` 生成，不允许 LLM 在 narrate 里另起炉灶重新断卦。

历法口径默认值（改动会使断卦结果不同，非必要不动）：年柱／月建按交节瞬间分柱（**instant** 默认；
`--boundary day` 为交节日整日切换，无古籍明文、属软件惯例，analyze 发 `boundary_day_no_source` 告警）；
夜子时不作次日（换日派需显式 `--distinguish-zi-hour --zi-hour-type late`）。交节瞬间落在占卦时刻
不确定窗内时，盘面在 `calendar_policy.boundary_ambiguities` 给两候选并标 `JIEQI_MONTH_AMBIGUOUS`。
未给 `--tz`／`--utc-offset` 时时刻按 Asia/Shanghai 标准时解释（`time_basis=assumed_asia_shanghai`，
notice=`assumed_tz_cn`）；给时区后年／月柱按物理瞬间轴、日／时柱按当地标准时轴。

**用神的所本（禁止由 LLM 另判一遍）：** 思维链的 `step2_use_god_identification` 同时给出
`use_god_category` 与 `use_god_basis`。basis 有四种前缀，各说实话，如实转述即可：
- 「《增刪卜易》：…」——原书明写的取用法则（关系优先层，`data/rules/domain/use_god_relations.json`，
  每条带逐字引文与偏移量可回查），或问题词典中**有引文族**的条目（会带「（问题词典·族名）」）；
- 「覆盖规则「…」·《增刪卜易》：…」——代码消歧层的命中且该层有逐字层引文
  （`data/rules/domain/question_use_gods.json` 的 `layer_citations`，7 类）；
- 「覆盖规则「…」（消歧层，无逐字引文）」或「问题词典推断（族名·无古籍逐条出处）」——
  **没有古籍逐条出处的推断**，正文里要如实说明这是推断/消歧取法，不要伪装成古籍定论；
- 「问题词典默认（…）」——三层都未命中的兜底（默认取世爻），同样如实说明。

用神取错时不要由 LLM 心算改判（那违反铁律一，也没有可核对的产物）。缺的是信息就补信息：
求测者性别与身份会改变用神（女家占婚取官鬼、男家占婚取妻财；占夫为妻占、占妻为夫占），
`input` 里没有就把这些字段填上重跑一次，让引擎自己换到正确的法则上。
`references/interpretation_guide.md` 的用神总表用于向当事人解释"为什么取这一爻"，
不是用来另起炉灶推翻引擎。

思维链中间结果（推理链、因子贡献表）不直接照搬到正文，但解读必须基于思维链的数据和格局判定——正文是"翻译"不是"重写"。
