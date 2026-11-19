# 入册 464 例的考点维度台账：15 个维度、split 五档、两处数据脏（632 批）

> 本批是**仓库数据台账**，不涉古籍引文，故不声明底本（书证门按「非书证型文档」整篇不检视）。
> 机器断言：`bazi/tests/kaodian_ledger_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内，3 组）。

## 一、15 个考点维度（按 `expected` 键计；一例可带多维，故各维之和 > 464）

| 维度 | 例数 | split 分布 |
|---|---|---|
| `pillars` | 225 | holdout 213／witness 11／tune 1 |
| `ten_gods` | 219 | holdout 213／external 5／tune 1 |
| `hidden_stems` | 214 | holdout 213／tune 1 |
| `tiaohou` | 119 | tune 60／holdout 51／external 8 |
| `strength` | 57 | **external 57** |
| `strength_book_category` | 57 | **external 57** |
| `cong_ge` | 38 | holdout 18／**None 19**／tune 1 |
| `from_kind` | 38 | holdout 18／**None 19**／tune 1 |
| `pattern_cheng_bai` | 36 | holdout 36 |
| `hua_type` | 22 | **None 22** |
| `from_type` | 15 | holdout 15 |
| `dayun` | 12 | witness 12 |
| `shensha` | 9 | holdout 5／external 4 |
| `bing_yao` | 2 | witness 2 |
| `pattern` | 2 | external 2 |

**没有一个维度只有 1 例**——这点是健康的；但 `bing_yao`／`pattern` 各 2 例，`shensha` 9 例，属于「有维度、样本薄」。

## 二、split 五档（入册 464 的内部构成）

| split | 例数 | 是否计分 |
|---|---|---|
| `holdout` | 279 | 计（holdout 均分 n=279 即此） |
| `tune` | 61 | 计（tune 均分 n=61 即此） |
| `external_holdout` | 69 | **不计**（外集只报数、不设门槛） |
| `witness` | 14 | **不计**（旁证例） |
| 无（`None`） | 41 | **不计** |

对齐分只算 tune＋holdout＝**340**；余 124（external 69／None 41／witness 14）不进分数。

## 三、两处数据脏（只登记，不改）

### ① `split` 缺省 41 例，其中化格 22 例全部不计分

`split` 为 None 的 41 例：`cong_ge` 19 例、`hua_type` **22 例全集**。
即：**化格维度 22 例一条也不参与对齐分**——化格（383 批 `hua_judge` 实现的那套）在评分上是「有考点、无读数」的状态。

### ② `book` 同书异写

`《神峰通考》` 9 例 ＋ `神峰通考` 2 例＝同一本书两个写法。任何按 `book` 分组的台账都会把它拆成两行；按书名冒号去重的口径也会失配。

另：`book` 为 `None` 的 41 例（与 split=None 同一批）——这 41 例同时缺书名与 split。

## 四、本批不改数据

`expected`／`split`／`book` 都是评测基准与台账字段。补 split 或统一书名属于**改评测口径**（AGENTS §三.4 指标口径变了须写明、§二 禁止按读数改数据），所以本批只把台账量准并锁进测试。

## 五、机器断言

`bazi/tests/kaodian_ledger_test.py` 三组：

1. **维度台账**：15 个维度的例数必须与登记逐项相同；不得出现只 1 例的维度；
2. **split 与脏点**：五档分布必须为 279／69／61／41／14；化格例必须仍是「22 例、全部 None」；`book` 同书异写必须仍是 9／2（若已规范化，登记随之更新）；
3. **变异自证**：往某例 `expected` 塞新维度键、改某例 `split`、给化格例补 `split`——逐个判红，只改内存不落盘。

零行为变更：不改案例、不改 split、不改书名；金标双指纹 `b82a570e322ea235`／`0c42511432477ff4` 零漂移。

## 六、登记待裁

1. **化格 22 例是否补 split**：`hua_type` 是 383 批落地的一套判据，22 例却全部不进分数——补进 holdout 会让 holdout 从 279 变 301，须先声明「新旧读数不可比」（§四.4）。
2. **`book` 是否规范化**：两写法统一成哪一个（有书名号／无书名号）；这类规范化会动「按书统计」的全部台账，须一次做全。
3. `bing_yao`（2 例）／`pattern`（2 例）／`shensha`（9 例）样本薄，是否先补例再谈判据。

## 761 批复算（原表保留）

入册 **466** 例（原 464＋论杂格 2 例）；`pillars` **227**、`cong_ge` **40**、`from_kind` **40**；split holdout **281**（原 279＋2）、其余四档不变。

## 762 批复算（原表保留）

论正官 5 例入册后：入册 **471**、`pillars` **232**、`pattern_cheng_bai` **41**；holdout **286**。

## 763 批复算（原表保留）

入册 **476**、`pillars` **237**、`pattern_cheng_bai` **46**；holdout **291**。
