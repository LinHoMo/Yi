# 农历年表来源与许可（ATTRIBUTION）

## 嵌入数据

`lunar_table.json` 中的月位长／闰月位／春节日编码表，取自下列开源包的在册年表，
本仓仅取其**事实性历法编码**（每月 29/30 天、闰月序、春节公历月日），转换算法由
本仓 `bazi/scripts/lunar_calendar.py` 与 `liuyao/scripts/lunar_calendar.py` 各自独立编写/持有副本，未复制其推演/神煞/宜忌代码。

- **包名**：cnlunar 0.2.5（PyPI `cnlunar`）
- **许可证**：MIT License（全文见 `LICENSE-cnlunar-MIT`）
- **版权**：Copyright (c) 2025 OPN48
- **项目 URL**：https://github.com/OPN48/cnLunar
- **取表日期**：2026-11-23
- **支持范围**：农历 1901-01-01 … 2099-12-31（年表在册年份；表内 2100 年月长数据缺，故不收 2100）

## 底层数据出处

cnlunar 年表底层对照香港天文台《公曆與農曆日期對照表》：

- 香港天文台历法资料：https://www.hko.gov.hk/tc/gts/time/calendar/
- 逐年对照表 PDF：https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/<YEAR>.pdf

## 校验口径

本仓 golden 样例不取自 cnlunar 自生成结果，而取香港天文台对照表／公开万年历的
独立锚点（见 `bazi/dev_tools/check_time_input.py` 与批次回执）。
