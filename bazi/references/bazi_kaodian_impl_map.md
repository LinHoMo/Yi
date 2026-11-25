# 考点 → 实现的映射表：15 个 expected 键走三条通道，`dayun` 顺逆分支是双端死路径（633 批）

> 本批是**代码与方法学核对**，不涉古籍引文，故不声明底本（书证门按「非书证型文档」整篇不检视）。
> 机器断言：`bazi/tests/kaodian_impl_map_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，5 组）。

## 一、三条承载通道

### A. 进对齐分：8 个加权维度（`WEIGHTS` 之和 100）

| expected 键 | 维度（权重） | 比对口径 |
|---|---|---|
| `pillars` | `pillars`（24） | 四柱逐柱 6 分 |
| `ten_gods` | `ten_gods`（16） | 逐位比 |
| `hidden_stems` | `hidden_stems`（8） | `factors[pos].hidden_stems` **本气** |
| `tiaohou` | `tiaohou`（16） | 主神 10 ＋ 佐神 6；书只给主神则分母只算 10 |
| `pattern` ／ `pattern_cheng_bai` | `pattern`（12） | 格名 8 ＋ 成败 4；只记一项则分母只算该项 |
| `cong_ge` ／ `from_kind` ／ `from_type` | `cong_ge`（4） | 布尔 2 ＋ 类 1 ＋ 真假 1 |
| `shensha` | `shensha`（8） | 期望集合的命中比例（多出不算错） |
| `dayun` | `dayun`（12） | 顺逆 8 ＋ 起运 4 —— **见第二节，双端死路径** |

### B. 不进对齐分，但各有独立回验通道（三条）

| 考点 | 例数 | 通道 |
|---|---|---|
| `strength` ／ `strength_book_category` | 57（全 external） | `strength_tally` ＋ `print_strength_reading`：**report-only**，不设门槛 |
| `bing_yao` | 2（witness） | 见证集，不参与对齐分 |
| `hua_type` | 22 | **门 [18] 第六层「化格命例回验」**：逐例比对 `hua_judge()`，下限 `HUA_CASE_FLOOR = 22`（22/22 才算过） |

632 批记「化格 22 例 split=None 不计分」。本批补上另一半：**它有另一条验证通道，不是无人管**——先前的读数容易被误读成「化格完全没在测」。

### C. 无任何承载：**空集**

15 个键全部落在 A 或 B。

## 二、`dayun` 是一条双端死路径

评分器（`eval/evaluate.py`）的这一段：

```python
x_dir, x_age = exp.get("dayun_direction"), exp.get("dayun_start_age")
if not _na(x_dir) or not _na(x_age):
    ...
```

**数据端**：全库 `dayun_direction`／`dayun_start_age` **0 例**；12 例（DY001–DY012）写的是
`dayun: {排法, 运序, 书判, 流年, 成格变格}` 这种结构化字典。两套键名互不相交 ⇒ `if` 永不成立，`dims["dayun"]` 永不出现。

**引擎端**：现场跑 `analyze` 取证——输出顶层没有 `dayun_direction`；`dayun_table()` 的记录只有
`index／ganzhi／start_age／start_age_years_decimal／start_age_months／start_age_days／start_datetime／end_age／ten_god／approximate`，**没有 `direction` 字段**。
即便有人按 `dayun_direction` 补期望，`eng.get("dayun_direction")` 恒 `None` ⇒ 顺逆**必判 ×**。

**三头都不接**：代码有分支、数据无对应键、引擎不产该键。

真实的行运验证走在门 [18] 二层（12/12 排运与书列一致），对齐分这一维按 365 批关账保持 N/A。

**风险**：现状静默无害；一旦有人在这里补期望，正确案例会被永久判错，而且分数上看不出来（分母只是从 N/A 变成有小分母）。这属于「必须先裁后动」。

## 三、顺带核到的两处文档陈旧（不判红，只登记）

`eval/evaluate.py` 的注释里仍写着「主评分语料 338 例（tune 60／holdout 278）」时代的维度计数：
`pillars·ten_gods·hidden_stems 各 214`、`tiaohou 113`、`cong_ge·from_kind·from_type 各 15`。

现在计分语料是 **359 例**（tune 61 ＋ holdout 298，772 批实值）；下表是 **754 批时**的逐维快照，
只作「注释值 vs 实测」的历史对照，现行逐维读数以 `eval/evaluate.py` 现场打印为准（AGENTS §六.6）。

| 键 | 注释值 | 实测 |
|---|---|---|
| `pillars`／`ten_gods`／`hidden_stems` | 214 | 214／214／214（相符） |
| `tiaohou` | 113 | **111** |
| `cong_ge`／`from_kind` | 15 | **19／19** |
| `from_type` | 15 | 15（相符） |
| `shensha` | 5 | 5（相符） |

这是「现在时数字不钉会变数」（AGENTS §六.6）的老病，注释不是判据、门也不判它，故只登记。

## 四、本批不改代码

修 `dayun` 要动评分口径：要么把 12 例的 `dayun` 结构化键拆成 `dayun_direction`／`dayun_start_age`，要么给 `analyze` 顶层加 `dayun_direction`、并让 `dayun_table` 记录带 `direction`。两者都动评分面，须按 §四.4 声明「新旧读数不可比」、§六.2 改完回头改登记。**先裁再动。**

## 五、机器断言

`bazi/tests/kaodian_impl_map_test.py` 五组：

1. **权重组**：`WEIGHTS` 8 维取值与和＝100；入册 `expected` 键集恰为那 15 个；每个键的归属维度必须真实存在于 `WEIGHTS`；
2. **`dayun` 双端**：`expected.dayun` 恰 12 例、`dayun_direction`／`dayun_start_age` 恰各 0 例；**现场跑 `analyze`** 断言顶层无 `dayun_direction`、记录无 `direction`、记录键面恰为登记的 10 个；
3. **三条独立通道仍在位**：门 [18] 的 `HUA_CASE_FLOOR = 22` 与 `expected.hua_type` 读取；`evaluate.py` 有 `strength_tally` 且**零处** `hua_type`；
4. **白名单**：`analyze` 白名单 28 键，评分器要读的 7 个引擎键全在其中；
5. **变异自证**：权重改成 101（和断言须看见）、补一个 `dayun_direction` 期望（键面计数须变）、往引擎输出注入 `dayun_direction`／`direction`（谓词须报「存在」）——只改内存不落盘。

零行为变更：不碰 `evaluate.py`、不碰 `analyze`、不碰案例；金标双指纹 `b82a570e322ea235`／`0c42511432477ff4` 零漂移。
