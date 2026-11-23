# 六爻·四段契约 API 速查（`chart` → `analyze` → `narrate` → `render`）

> 本文件是六爻侧四段 CLI 与输出键面的速查契约，判据本体是根 `CONTRACT.md`；
> 注册面口径见 `references/liuyao_school_profiles.md`，机械注册表为
> `data/rules/schools.json` 与 `data/rules/divergences.json`。

> **记号约定**：`code`／`value` 等单引号词是**占位符**（调用方替换为实值，不要照抄字面量）；反引号只用于契约键与命令行参数名；枚举值用加粗，如 **coin**。

## 目录

- [通用约定](#通用约定)
- [chart](#chart)
- [analyze](#analyze)
- [narrate](#narrate)
- [render](#render)
- [命令示例](#命令示例)
- [边界与纪律](#边界与纪律)

## 通用约定

- **四段单向流动**：`chart`（装卦排盘）→ `analyze`（结构化推演）→ `narrate`（正文叙述）→ `render`（三视图呈现）；下游只读上游 JSON，不回改。
- **机械运算归代码**：起卦、装卦、世应、六亲、六神、旬空、旺衰、动变、应期由代码完成；象数解读交叙述层。
- 所有 JSON 中文 UTF-8、缩进 2；`-o` 缺省时打印 stdout。
- 失败退出码：参数解析错误沿用 argparse 默认；口径选择拒绝为 **rc=2**（见 analyze 段）。

## chart

输入起卦参数 → chart JSON（装卦排盘层，不产出吉凶断语）：

| 参数 | 取值 | 说明 |
|------|------|------|
| `--mode` | **coin**／**time**／**number**／**manual** | 起卦方式；缺省 **coin** |
| `--question` | 字符串 | 求测问题（一卦一事，换角度请另起一卦） |
| `--datetime` | `"YYYY-MM-DD HH:MM"` | 时间起卦指定时间 |
| `--numbers` | `"a,b,c"` | 数字起卦三个数字 |
| `--yao` | `"v1,...,v6"` | 手动指定六爻值 |
| `--seed` | 整数 | 铜钱摇卦随机种子，可复现 |
| `--longitude` | 数值 | 可选经度；仅记录，**未做真太阳时校正**，盘面按北京时间推算 |
| `--hour` | 0–23 | 手动指定小时，覆盖 `--datetime` |
| `--distinguish-zi-hour` / `--zi-hour-type` | 开关／**early**／**late** | 夜子时／早子时区分 |
| `-o` | 路径 | chart JSON（缺省 stdout） |

## analyze

输入 chart JSON → `chart_summary` + `thinking_chain` + `conclusion`，另带口径元数据块 `profile`：

| 参数 | 类型 | 说明 |
|------|------|------|
| chart_json | 路径 | chart 段输出 JSON（位置参数；缺省跑演示兜底） |
| `-o` | 路径 | analyze JSON（缺省 stdout） |
| `--no-judgment` | 开关 | 不产出结论里的判定块（`conclusion.judgment` 整个不出现） |
| `--profile` | 字符串 | 流派口径 id，取值须在注册面 `data/rules/schools.json` 内；缺省取 default_profile |

`profile` 块字段：

| 字段 | 取值 | 说明 |
|------|------|------|
| `id` | 注册面 profile id | 本次选用口径的 canonical id |
| `source` | **default**／**explicit** | **default**：未传 `--profile`，取注册面默认口径；**explicit**：显式 `--profile` 选用 |
| `implemented` | 布尔 | 该口径注册状态是否为 implemented |
| `decisions` | divergence id 列表 | 该 profile 在 `schools.json` 的 `decisions` 关联的分歧 id |

拒绝口径（**rc=2**，stderr 可读，不回落默认、不混用、不产出 analyze JSON）：`--profile` 给未登记 id；
已登记但未实现（**registered**）的口径被显式选用——提示「该口径尚未实现，不能选用」，列出其
registered 状态与书证 ref；注册面缺失、默认口径不唯一或 default_profile 与 is_default 不一致。

`--profile` 只影响 analyze 段；`chart`／`narrate`／`render` 的既有调用方式、旗标与 rc 语义不变，
render 三视图只读同一份 analyze JSON、不受影响。

### 元数据面：`warnings`／`rule_set_version`／`lineage`（808 批）

analyze 顶层另带三个工程元数据键（chart 段不加；不进评分面、不构成推演结论）：

| 键 | 类型 | 说明 |
|------|------|------|
| `warnings` | 数组 | 结构化告警；无告警给 `[]`，不用 `null` 冒充"无"。元素四字段：**code**（稳定码，取自本科 `data/rules/warnings.json` 注册表，未登记的码不得出现）、**severity**（**info**／**notice**／**caution** 三档，是表述强度、非吉凶断语）、**message**（一句话说明，缺省取注册表含义）、**evidence**（指向受影响块／键，无定位依据给 `null`） |
| `rule_set_version` | 字符串 | `<科>.rules@<hash12>`：`data/rules/` 下全部 `.json` 排序后逐文件 sha256 再哈希前 12 位，可复现；同一输入两次运行逐字节相同 |
| `lineage` | 块 | 三键：`engine_revision`（git HEAD 短哈希；取不到记 `unknown:<原因>` 并发 `ENGINE_REVISION_UNKNOWN` 告警）、`rule_set_version`（与顶层同值）、`sources_revision`（`data/sources` 清单哈希 `<科>.sources@<hash12>`；取不到记 `unknown:<原因>` 并发 `SOURCES_REVISION_UNKNOWN` 告警） |

## narrate

输入 analyze JSON → 正文叙述（narrate 段，唯一交付正文）：

| 参数 | 类型 | 说明 |
|------|------|------|
| analyze_json | 路径 | analyze 段输出 JSON（位置参数；缺省跑演示兜底） |
| `-o` | 路径 | 写出解读文本（缺省 stdout） |

## render

输入 analyze JSON → 三视图报告（呈现层，不改推演结论）：

| 参数 | 类型 | 说明 |
|------|------|------|
| analyze_json | 路径 | analyze 段输出 JSON（位置参数；缺省跑演示兜底） |
| `-f` | **md**／**html** | 输出格式；缺省 **md** |
| `-o` | 路径 | 报告文件（缺省 stdout） |

## 命令示例

| 段 | 命令 |
|------|------|
| chart | `python liuyao/scripts/chart.py --mode coin --seed 42 --question "占事业" -o /tmp/chart.json` |
| analyze | `python liuyao/scripts/analyze.py /tmp/chart.json -o /tmp/analyze.json` |
| analyze（显式口径） | `python liuyao/scripts/analyze.py /tmp/chart.json --profile liuyao.profile.zengshan_yelhe -o /tmp/analyze.json` |
| narrate | `python liuyao/scripts/narrate.py /tmp/analyze.json -o /tmp/narrate.txt` |
| render | `python liuyao/scripts/render.py /tmp/analyze.json -f md -o /tmp/report.md` |

## 边界与纪律

- 本文件不收录吉凶断语；断语与正文模板在 `data/` 与叙述层。
- 仓库内分数一律是古籍案例对齐分，衡量引擎输出与古籍案例要点的吻合度，**不代表现实预测命中率**；医疗、法律、投资、重大决策以专业意见为准。
- 一卦一事：同一问题不重复占卜；换用神、换层面、比较两人等实质角度，应另起一卦。
- 注册为 **registered** 的口径当前引擎未实现，CLI 拒绝选用；登记不等于已支持，不得在叙述层当作已宣传方法。
- **时间输入口径**：六爻只按公历起卦时刻（`--datetime` `"YYYY-MM-DD HH:MM"` 或 `--hour`）起卦，**不做农历换算、不做真太阳时校正**；`--longitude` 仅记录、不参与推算。农历↔公历转换与真太阳时校正是八字排四柱专用能力（见 `bazi/references/bazi_time_input.md`）；两科零耦合，六爻不复制该模块。时辰边界争议用 `--hour` 覆盖，子时口径用 `--zi-hour-type`／`--distinguish-zi-hour` 显式声明。
