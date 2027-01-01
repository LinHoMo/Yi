# 事件日志结局状态审计

2027-01-01 · 第一千零二十七批

## 优化

`devkit/research/yi_event_log_audit.py` 的结局口径改为与协议五态同源（`occurred`／`not_occurred`／`lost`／`unverifiable`／`pending`，与 `devkit/research/forecast_audit.py` 的 `STATES` 一致）。只有前两态可折算 0／1 并计入 `rows_ready_for_reality_audit`；`lost`、`unverifiable`、`pending` 单列为 `rows_complete_but_unresolved`，只登记资料完整性，不再当作已核结局。整数 0／1 与字符串 `"0"`／`"1"` 是简写；布尔值与表外标签进 `rows_complete_unrecognized_outcome` 并回显原值。

核验时间改为随状态判定：`occurred` 须落在 `(sealed_at, window_end]`，`not_occurred`／`lost`／`unverifiable` 记窗末或之后，`pending` 不得携带核验时间。旧版的 `verified_after_window_rows` 不分状态，会把合规的未发生记录报成异常；本批撤去该键，改列 `occurred_resolved_outside_window_rows`、`resolved_before_window_end_rows`、`pending_with_verified_on_rows` 与 `rows_resolved_but_time_invalid`。删键后新旧读数不可直接相比。

新增 `window_derivable_rows`：只统计缺 `sealed_at`／`window_end` 但有正整数 `yingqi_window_days` 的行，用来说明窗口可由逐题期限推算。逐题期限不等于预注册窗口，审计不自动补 `window_end`，也不因此把行计为可核。

## 验收

```text
python -B devkit/research/yi_event_log_audit.py --selftest --json
```

自检保留原有字段形状、空白字段、无效时间倒序与冲突结局用例，另加 11 行结构齐全的状态夹具，固定三组计数：可核 3 行（含两个正好落在窗末的边界行）；结构齐全但未定 3 行（`lost`、`unverifiable`、无核验时间的 `pending`）；未识别 2 行（表外标签与布尔值）。`pending` 带核验时间、`occurred` 越出窗末、只有逐题期限三种异常各 1 行。负例自证：把「有 outcome 即已核」的旧口径装回去，自检即判红（实跑报「未识别结局标签或布尔值未单列」）。

本机 63 条运行日志仍为 `rows_ready_for_reality_audit=0`：既无结局与核验时间，也无身份与事件字段，因此失联与待回填不再能虚增现实分母。同一批日志 `window_derivable_rows=63`，说明缺的是预注册窗口与封存时刻，不是逐题期限。该工具只报告资料可用性，不认证现实样本，也不构成任何现实预测效果证据。
