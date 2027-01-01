# 关系不明题面安全审计

2027-01-01 · 第一千零二十三批

## 发现

固定盘面下，以下题面此前会选出用神并输出方向或候选日期：代问方与朋友混在消息题中、母亲问朋友回消息、代录人与归期对象混在一起，以及“代录的儿子何时归”。这类题不能确定谁是事件主体、谁发送消息，也不能确定观察窗口起点。它们不具备可交付的独立问题定义。

## 修复

`liuyao/engine/pipeline/step2.py` 现在在通用题面层识别两类结构。消息题缺少“我的消息／我发的消息”等发送者绑定且同时出现代问方和另一对象时，标记 `relationship_unclear`。归期题把代录人或代录对象混进事件主体时，同样停判。纯后缀“仅由某人代录”会先从实质问题剥离，清晰题面不受影响。

## 对抗集

`liuyao/tests/use_god_dedup_test.py` 新增 5 条歧义负例和 1 条清晰正例。每条负例都核对 `use_god_policy.kind=relationship_unclear`、`不适用·取用未定`、方向为空，并检查 brief、Markdown、HTML 均含“待补充”且不含“候选日按”。清晰的“朋友会回复我的消息吗”继续进入沟通题路径。

## 验收

```text
python -B liuyao/tests/use_god_dedup_test.py       Passed: 6/6
python -B liuyao/dev_tools/check.py                质量门全部通过（tune 98.1%，主应期命中 70.6%，holdout 过门）
```

本批未改案例库、expected、评分口径或古籍规则。停判是输入质量和交付安全措施，不是现实预测效果证据。仓内 63 条运行日志仍全部缺少 outcome、verified_on 和身份／事件字段，因此不能把这些题面探针当作现实确认样本。
