# 回退净差诊断审计

2027-01-01 · 第一千零二十五批

## 问题

全员主项允许一臂或两臂在模型弃权时回退历史多数。原有分解已经分别报告共同作答 `net` 与回退 `fallback_net`，但没有直接提示回退是否构成全员净差的主要来源。若只看总净差，回退带来的表面增益可能被误解为术数特征的增量。

## 实作

`devkit/research/confirmation_counts.py` 新增只读 `fallback_diagnostic`。当全员净差为正时，报告有符号的 `fallback_net_share = fallback_net / (net + fallback_net)`、整数分子和分母，并报告 `fallback_dominates`。占比可能大于 1 或小于 0。全员净差不为正时，占比及其分子分母记 `null`，避免对非正分母作没有解释力的比例。该诊断不自动改变决定，也不硬编码新的覆盖率门槛。

`confirmation.py` 的最终审计同时带出该诊断。预注册方案可以事前规定回退占比过高时的停报或复核规则，结果揭晓后不能临时加门。

## 合成验收

构造 200 个单位，100 个共同作答单位的净差为 20，另外 100 个回退单位的净差为 30。输出为全员净差 50、`fallback_net_share=0.6`、`fallback_dominates=true`。这个例子说明主项超过实用门槛时仍必须看净差来源。

```text
python -B devkit/research/confirmation.py --selftest --json
```

结果为 `selftest=ok`，其中 confirmation counts 自检通过。该诊断仍是合成和流程审计，不是现实预测效果证据。仓内日志缺少结局与身份字段，尚无可用于现实确认的样本。
