# 二十四节气时刻表 · 来源与许可（ATTRIBUTION）

## 嵌入数据

`solar_terms_table.json` 中的交节时刻，取自下列两个开源历算包的在册解算结果；
本仓只取其**事实性交节时刻**（北京时间、整秒），未复制其推演、神煞、宜忌代码。

| 角色 | 包 / 版本 | 许可证 | 项目 URL | 说明 |
|---|---|---|---|---|
| 主判据（A） | sxtwl 2.0.7（PyPI `sxtwl`） | BSD-3-Clause（全文 `LICENSE-sxtwl.txt`） | https://github.com/yuangu/sxtwl_cpp | 寿星天文历族 C++ 历算，VSOP87 精算 + ΔT；表内 `instant` 取自该源，小数秒四舍五入到整秒 |
| 独立校核源（B） | lunar-python 1.4.9（PyPI `lunar-python`） | MIT（全文 `LICENSE-lunar-python.txt`） | https://github.com/6tail/lunar-python | 独立 Java/Python 历算实现，自带 ΔT 表；`ab_diff_sec` = A 整秒 − B 整秒（秒，带符号） |

- **取表日期**：2026-11-24。
- **覆盖范围**：1900-01-01 … 2100-12-31，201 年 × 24 节气 = **4,824 条**；两端各留一年缓冲，
  供 1 月初的月柱回查上一年冬至／小寒。
- **表文件**：`solar_terms_table.json`（UTF-8，紧凑 JSON）。
- **表 sha256**：`C8C91C3D6530ACB893898E20D5375578898F7830D33055828615C05037CD20E6`
  （188,324 字节；重跑生成器后须按新表重算并回填本行，见下「复跑」）。

## 口径声明

- **时区**：时刻为**北京时间（UTC+8）naive datetime**，不带 tzinfo；表内 `instant`
  格式 `YYYY-MM-DDThh:mm:ss`。
- **ΔT**：两源内部均已含 ΔT（力学时−世界时差）修正；本表**不再单独做 ΔT→UT 换算**，
  也未在表内保留 TT/UT 中间量。
- **跨源残差**：A、B 两源在 4,824 条上的整秒差最大 55 秒、中位 0 秒、平均约 15.6 秒，
  源于两库 ΔT 表取值差异，属**历书口径差**，不代表任一源时刻错误；表内时刻以主源 A 为准。
- **精度边界**：本表是整秒民用时刻表，不替代星历级计算；表外年份（1900 之前、2100 之后）
  **无条目、不得外推**，调用方须显式报错或标记不确定（见 `README.md` 越界策略）。

## 复跑与重算

生成器：`bazi/dev_tools/gen_solar_terms.py`（argparse；dry-run / `--write` / `--check`）。
第三方依赖须装在隔离 CPython 3.11 环境（本机审计 venv：CPython 3.11.17，
`sxtwl==2.0.7`、`lunar-python==1.4.9`）；裸 3.13 环境缺包时生成器明确报错并以退出码 2 结束，
不用本仓内核自算结果回填。

```
python bazi/dev_tools/gen_solar_terms.py            # dry-run：重算并自检，不写盘
python bazi/dev_tools/gen_solar_terms.py --write    # 重生成表（确定性，逐字节可复现）
python bazi/dev_tools/gen_solar_terms.py --check    # 在盘表 ↔ 两源重算逐项对拍
```

`--write` 重生成后，须重算 `solar_terms_table.json` 的 sha256 并回填本文件「表 sha256」行；
序列化无时间戳、键序固定，同一依赖版本下两次生成逐字节一致。

## 与本仓旧自算的关系

本表替换的候选对象是内核 `ganzhi_calendar.solar_term_instant` 的 Meeus 低阶截断自算
（旧口径自报 ±15 分钟，1901–2099 对 sxtwl 中位偏差约 3.0 分钟、最大 13.0 分钟；
只读审计见 `scratch/audit-solarterm-2026-11-24/report.md`）。本轮**未改动引擎接线**：
表已落库，消费侧切换属后续批次。
