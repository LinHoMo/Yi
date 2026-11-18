# 维度的"尺子长度"也只准增（737 批）

> 机器断言：`bazi/tests/dim_applicable_floor_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 前序：`bazi_denominator_sync.md`（736 集级分母）、`bazi_floor_ratchet.md`（734 快照）。

## 一、题目

`[7]` 判维度用的是**绝对命中数** `DIM_HITS`（`full >= need`）。`applicable` 只被打印，从不比较。
两个后果：

- **尺子变短**：某维适用例数从 60 掉到 30，命中数照样够下限，但结论的底薄了一半；
- **尺子变长**：适用例数变多时 `rate` 被稀释（`cong_ge` 17/18 这种非满分维尤其明显），
  而 `full` 不动 → 门照绿。

736 修的是**集级**分母（`splits` 例数＝实评 `n`＝`BASELINE_N`）；这一批修的是**维级**分母。

## 二、处置

新增 `DIM_APPLICABLE`（逐维登记"这只尺子量了多少例"）：

| split | 登记值 |
|---|---|
| tune | tiaohou 60／ten_gods 1／hidden_stems 1／cong_ge 1／pillars 1 |
| holdout | pillars 213／tiaohou 51／pattern 36／cong_ge 18／ten_gods 213／hidden_stems 213／shensha 5 |

`[7]` 里双向核：`applicable < 登记` → 红（"尺子变短，命中数够也不能算过门"）；
`applicable > 登记` → 红（"扩样稀释 `rate`，要同批改 `DIM_APPLICABLE` 并登记 CHANGELOG"）。
734 的快照同步收进这一组（现 8 组），`floor_ratchet_test.py` 的 `NAMES` 加 `DIM_APPLICABLE`。

## 三、判据

1. `DIM_APPLICABLE` 的键**覆盖** `DIM_HITS` 的每个 split／每个维度（有下限却没登记尺子长度＝那条下限无底）；
2. 每维登记值 **≤** `BASELINE_N`（尺子不可能比案例集还长）；
3. `[7]` 有 `applicable != reg_app` 与 `< reg_app` 两个比较，文案分别点明"尺子变短"与"稀释"；
4. 缓存可用时实测 `applicable` 与登记值逐格相等；缓存不在盘则记"未证"，不判红。

负例自证：① 去掉比较分支；② 少登记 holdout 的 `shensha`；③ tune `tiaohou` 登记 99（超过 `BASELINE_N`）；
④ 喂假实测 59（差 1）。四个全红。

## 四、自咬

负例①第一版只把 `if applicable < reg_app:` 换成 `if False:`，**判不红**——因为判据是**文本**级，
判红文案里那句"尺子变短"还在源码里，文本命中照样成立。改成同时抽掉外层 `applicable != reg_app`
的比较，并且判据改成认 `applicable < reg_app`／`!= reg_app` 这两个**比较表达式**本身，
才测到"没有比较分支"。这是 727／732 同族：**判"有没有做"要认语法结构，不能认文案里的字**。

## 五、边界

- 本批只登记**当前实测值**，不改任何计分口径、不动权重、不动案例集；
- `applicable` 与 `rate` 的关系不设门槛（`rate` 由 `full/applicable` 推得，管住两端就等于管住它）；
- 六爻侧维度结构仍未核（跨科，待 owner）。
