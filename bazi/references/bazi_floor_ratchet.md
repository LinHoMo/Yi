# 下限表只准前进，要有机器面（734 批）

> 机器断言：`bazi/tests/floor_ratchet_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 账本：`bazi/dev_tools/check_floors.snapshot.json`。

## 一、题目

`check.py` 里有七组下限，全是**字面量**：

| 名称 | 管什么 | 现值 |
|---|---|---|
| `BASELINE` | 均分下限 | tune 100.0／holdout 100.0 |
| `BASELINE_N` | 分母锁定 | 61／279 |
| `DIM_HITS` | 维度绝对命中数 | tune 5 维／holdout 7 维 |
| `FULL_CASES` | 满分例数 | 61／278 |
| `AGENTS_TUNE_FLOOR` | §四.2 硬下限 | 95.0 |
| `FLOOR_REFS` | [44] 文档检视面 | 149 |
| `FLOOR_TESTS` | [44] 测试检视面 | 110 |

AGENTS §四.2 说"只准前进"，§六.2 说"改了判据要回头改登记"。**这两条此前只是口头约定**：
谁都能一行改小，除了人看 diff，没有任何东西拦。

## 二、处置

新增 `bazi/dev_tools/check_floors.snapshot.json` 存**已登记下限**，门每次核三件事：

1. `check.py` 每个值 **≥** 快照值（改小即红，点名哪张表哪个键）；
2. 快照里不许有 `check.py` 已不存在的键（幽灵下限）；
3. `check.py` 的值**大于**快照 → 也判红，提示"抬门槛要同批更新快照"。

第 3 条是刻意的：**悄悄变严**和悄悄放宽一样有害——它让人下次莫名撞红，却找不到是哪批收紧了。

## 三、判据实现

用 `ast.literal_eval` 取模块级赋值，不用正则（731／732 都踩过"正则被字形带偏"）：
`BASELINE_N` 是单行 dict、`DIM_HITS` 是嵌套 dict，正则切块很容易跨块吞数据——
本批第一次生成快照时就真踩到：`BASELINE_N` 的块尾 `}` 在**同一行**，`find("\n}")` 一路吞到
`DIM_HITS`，结果快照里 `BASELINE_N` 存成了 `DIM_HITS` 的两张表。改用 AST 后逐键正确。

负例自证（只改内存）：① `DIM_HITS.holdout.pillars` 改小；② 快照塞幽灵键 `ZZ_GHOST`；
③ `FLOOR_REFS` 改大到 151 而快照仍旧 149；④ 快照文件缺失。四个全红。

## 四、边界

- 本门只核"现值 vs 快照"，不核快照值本身是否合理（那是评审与 CHANGELOG 的事）；
- 快照是**生成物性质的登记文件**，但它**不**由脚本自动重写——刻意要人手改，改的那一刻就是"登记"；
- 它不覆盖 `data/cache` 里的读数（那是缓存，不是下限）；
- 六爻侧同类下限（六爻 `check.py` 的 baseline 表）**未纳管**：跨科，待 owner。
