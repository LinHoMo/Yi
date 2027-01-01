# 事件日志字段审计

2027-01-01 · 第一千零二十六批

## 优化

`devkit/research/yi_event_log_audit.py` 现在把只含空白的字符串按缺失处理，并额外披露字段形状、`outcome` 类型和值集合、`verified_on` 与运行时间的先后、`sealed_at` 与 `window_end` 的先后，以及 `verified_on` 晚于窗口结束的记录。

时间倒序分成相邻有效时间倒序和跨过无效时间后的倒序，避免坏时间戳被跳过后制造无法定位的异常。重复 `person_key`、`subject_key`、`event_key` 仍只做提示，不自动判错。非标量 JSON 字段会被计数，审计不会因数组或对象作为事件键而崩溃。

## 验收

```text
python -B devkit/research/yi_event_log_audit.py --selftest --json
```

自检覆盖空白字段、无效时间、时间倒序、窗口关系、非标量字段和冲突结局。当前本地 63 条日志仍为 `rows_ready_for_reality_audit=0`，因为没有结局、核验时间和身份／事件字段。该工具只报告资料可用性，不认证现实样本。
