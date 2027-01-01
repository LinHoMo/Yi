# 事件日志单位收据与去重审计

2027-01-01 · 第一千零二十八批

## 变更

六爻事件日志可在调用方提供稳定的人员、所问对象、具体事件、角色和来源键时写出 `receipt`。收据绑定规范 JSON 中的 `person_key`、`subject_key`、`event_key`、`role`、`source` 与 `result_hash`，不包含可变结局字段。相同收据重试写入时返回原事件号，避免重复追加。调用方未提供 `event_key` 时该列保持空值，不用 `event_id` 代填，因此不写收据，也不把两次无事件键的写入合并。

`yi_event_log_audit.py` 不把相同 `result_hash` 当作同一事件，也不擅自合并行。它在完整身份行上复算收据，分别披露漏收据、格式/摘要不匹配、重复收据和重复 `subject_key/event_key`。这些指标是资料结构门，不认证身份表完整、现实结局或样本独立性。

## 验收

```text
python -B devkit/research/yi_event_log_audit.py --selftest --json
```

自检包含同一主体/事件的重复行、漏收据和伪造收据负例。当前仓内历史日志仍缺少稳定身份登记字段，因此不能因新增审计字段而追溯补造现实收据。
