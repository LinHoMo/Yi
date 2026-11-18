# 有适用例的维度不许"只在旁边看"（733 批）

> 机器断言：`bazi/tests/dim_floor_coverage_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、题目

`[7]` 判维度时的写法是 `for dim in sorted(set(want) | seen)`：`want`＝`DIM_HITS[split]`，
`seen`＝缓存里 `applicable` 非零的维度。于是有个静默区：**`seen` 里有、`want` 里没有**的维度
只打印「本次未设下限；扩样后请把实测命中数登记进 `DIM_HITS`」——**它回落多少都不判红**。

733 实测（`data/cache/eval_tune.json`）：

| split | 维度 | 满分/适用 | 本批前有下限？ |
|---|---|---|---|
| tune | `tiaohou` | 60/60 | 有 |
| tune | `ten_gods`／`hidden_stems`／`cong_ge` | 1/1 | 有 |
| tune | **`pillars`** | **1/1** | **没有** ← 本批补 |
| tune | `pattern`／`shensha`／`dayun` | 0/0 | 不适用，不设 |
| holdout | 7 维 | 见下 | 都有 |

holdout：`pillars` 213/213、`tiaohou` 51/51、`pattern` 36/36、`cong_ge` 17/18、
`ten_gods` 213/213、`hidden_stems` 213/213、`shensha` 5/5。

## 二、处置

`DIM_HITS["tune"]` 补 `"pillars": 1`（等于实测值，§四.2 只准前进）。这是**收紧门**：
以后 tune 的 `pillars` 从 1 掉到 0 就判红，以前只打印一句"未设下限"。

`pattern`／`shensha`／`dayun` 在 tune 的适用例为 0，不设下限——但一旦有了适用例，
本门会立刻判红，逼同批登记。

## 三、判据

1. `DIM_HITS` 的键必须是 `evaluate.py` 权重表里的维度名（不许设野名下限）；
2. 缓存可用时：每个 split 里 `applicable > 0` 的维度**都**必须在 `DIM_HITS` 有下限
   （733 抓到的正是这条）；反过来，有下限却 `applicable == 0` 也判红（幽灵下限）；
3. `FULL_CASES` ≤ 同 split 的 `BASELINE_N`（满分例数不可能多于案例数）；
4. 缓存不可用（干净克隆）时降级为只跑第 1、3 条，并在输出里写明哪一条没跑。

负例自证（只改内存）：① 删掉 tune 的 `pillars` 下限；② 塞一个 `zz_dim` 野名；③ `FULL_CASES`
tune 改 99；④ 缓存里换成 `applicable=0` 却仍有下限。四个全红。

## 四、自咬

负例②第一版拿 **`dayun`** 当野名——判不红。查下去发现 `dayun` 在 `evaluate.py` 的 `WEIGHTS`
里（权重 12，第 89 行），只是两科暂无适用例。**判据没红是对的**，错的是"以为它不在权重表"
这个印象；换成真正不存在的 `zz_dim` 才测到判据。

这条与 731 的"注释把分母说错"同源：都是**凭印象写数**，而不是去读机器口径。

## 五、边界

- 本门读的是 `data/cache/eval_*.json`（生成物、整目录 gitignore）；缓存不在盘时自动降级，
  不会把"没缓存"当成"没缺口"；
- 它不重跑评测（那是 `[7]` 自己的活），只核"下限有没有覆盖到有适用例的维度"；
- 六爻侧 `liuyao/dev_tools/check.py` 的维度下限同类结构**未核**（跨科，待 owner）。
