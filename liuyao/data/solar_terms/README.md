# 二十四节气精确时刻表

供八字／六爻引擎按**交节瞬间**定年柱、月柱时查表使用；内核 `qualified_instant`
表内取本表、表外回退 Meeus 近似（标 `approx_meeus`）。

## 覆盖与口径

- 覆盖 **1900-01-01 … 2100-12-31**：201 年 × 24 节气 = **4,824 条**。
  两端各留一年缓冲，供 1 月初的月柱回查上一年冬至／小寒。
- 时刻为**北京时间（UTC+8）naive datetime**，整秒；格式 `YYYY-MM-DDThh:mm:ss`。
- 主源 sxtwl 2.0.7，校核源 lunar-python 1.4.9；来源、版本、许可与口径声明见
  `ATTRIBUTION.md`，许可全文见 `LICENSE-sxtwl.txt`、`LICENSE-lunar-python.txt`。

## 文件清单

| 文件 | 内容 |
|---|---|
| `solar_terms_table.json` | 时刻表本体（UTF-8 紧凑 JSON，约 184 kB） |
| `ATTRIBUTION.md` | 主源／校核源版本、条数、表 sha256、口径与复跑说明 |
| `LICENSE-sxtwl.txt` | sxtwl BSD-3-Clause 许可原文 |
| `LICENSE-lunar-python.txt` | lunar-python MIT 许可原文 |
| `bazi/dev_tools/gen_solar_terms.py` | 唯一构建／校验生成器（仓根相对路径） |

## 表结构

顶层元数据：

| 字段 | 含义 |
|---|---|
| `schema` | 表结构版本 `yi-solar-terms-table/1` |
| `timezone` / `utc_offset` / `naive_datetime` | 时区口径：Asia/Shanghai，+08:00，naive 无时区对象 |
| `year_start` / `year_end` | 覆盖年份闭区间（1900 / 2100） |
| `entry_count` | 条目总数 4,824 |
| `term_order` | 年内节气时序（索引即 `index`）：小寒 0 … 冬至 23 |
| `entry_fields` | 条目数组列序：`["index", "name", "instant", "ab_diff_sec"]` |
| `primary_source` / `check_source` | 主判据源与独立校核源的包、版本、许可证、URL、角色 |
| `caliber_note` | ΔT 与跨源残差口径说明 |

`terms`：键为公历年字符串（`"1900"` … `"2100"`），值为该年 24 条四元数组，
顺序与 `term_order` 一致：

```json
"1900": [
  [0, "小寒", "1900-01-06T02:03:57", 0],
  [1, "大寒", "1900-01-20T19:32:25", 0],
  ...
  [23, "冬至", "1900-12-22T14:37:13", 0]
]
```

条目列语义：

| 列 | 类型 | 含义 |
|---|---|---|
| `index` | 整数 0–23 | 年内时序序号，与 `term_order[index]` 对应 |
| `name` | 字符串 | 节气名（与 `term_order[index]` 一致） |
| `instant` | 字符串 | 交节瞬间（北京 naive，整秒） |
| `ab_diff_sec` | 整数 | 主源整秒 − 校核源整秒（秒，带符号）；0 表示两源整秒一致 |

## 消费约定

- 取数：按 `(year, name)` 或 `(year, index)` 定位条目；同一公历年内 24 条时刻严格递增。
- 分柱口径：`instant` 是交节瞬间本身；交节**之后**归新节／新年，交节之前仍属旧柱。
  精确到分钟的输入必须按瞬间比较，不得按日期整日切换。
- **越界策略**：`year < 1900` 或 `year > 2100` 表内无条目；调用方**不得**用旧表
  时刻或线性外推兜底，须显式返回「时刻超出历法表覆盖范围」并标记不确定。
- 本表只含交节时刻；不含农历月长、不含真太阳时换算、不含神煞与断语。

## 校验与复跑

生成器在隔离 CPython 3.11 环境运行（依赖 `sxtwl==2.0.7`、`lunar-python==1.4.9`）：

```
python bazi/dev_tools/gen_solar_terms.py            # dry-run：重算并自检，不写盘
python bazi/dev_tools/gen_solar_terms.py --write    # 重生成表（确定性，逐字节可复现）
python bazi/dev_tools/gen_solar_terms.py --check    # 在盘表 ↔ 两源重算逐项对拍
```

- 缺第三方包时生成器明确报错，退出码 2；不会用本仓内核自算结果回填。
- 序列化无时间戳、键序固定；同一依赖版本下两次 `--write` 产物逐字节一致。
- `--write` 后须重算表 sha256 并回填 `ATTRIBUTION.md`（见该文件「复跑与重算」）。

## 精度与残差口径

- 4,824 条上主源↔校核源整秒差：最大 55 秒、中位 0 秒、平均约 15.6 秒；残差源于
  两库 ΔT 表取值差异，属历书口径差，表内时刻以主源为准。
- 本表是历算机械时刻表，用于回归审计与排盘取时；**不存在「预测命中率」口径**，
  不得把表内对齐读数表述为现实断事准确率。
