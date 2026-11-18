# 分母的三方对账（736 批）

> 机器断言：`bazi/tests/denominator_sync_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 前序：`bazi_floor_ratchet.md`（734 快照）、`bazi_baseline_override.md`（735 覆盖文件）。

## 一、题目

734／735 把"下限"从字面量、快照、覆盖文件三个方向锁住了，但**分母**这条侧门没核。

`[7]` 的 `n` 来自 `gate_kit.eval_metrics`：它**先删旧落盘再重跑**，所以 `n` 不会是旧值冒充。
这一层没有问题。缺口在别处：

`splits` 里若有**孤儿 id**（指向 `cases` 里不存在的例），评测会静默跳过它。于是：

- `n` 比登记少 → `n < BASELINE_N` 判红，文案说"删例属口径变更"；
- 但真实原因是 `splits` 写了一个不存在的 id——**责任方判错了**，下一步就容易去改登记、
  而不是修 `splits`。

## 二、处置（不改任何计分口径）

`[7]` 先算 `n_ids = len(ids)`，`n != n_ids` 即判红：

```
× tune 分母对不上：splits 61 vs 实评 60
  → splits 与 cases 不同步（孤儿 id 会被静默丢弃），先跑 dev_tools/book_coverage.py --reconcile 或核 examples
```

它只核"登记了多少例、实际评了多少例"，**不碰分数、不碰基线、不碰权重**。

## 三、判据

1. `check.py` 有 `n_ids = len(ids)`、有 `n != n_ids` 比较、比较后 `continue`、文案点明
   "splits 与 cases 不同步"；
2. `bazi_classical_cases.json` 的 `splits` 例数与 `BASELINE_N` 逐键相等（实测 61／279）；
3. `BASELINE_N` 的键与 `splits` 的键集合一致——有 split 没登分母、或登了分母没 split，都算漏。

负例自证（`--selftest`）：① 抽掉比较分支；② holdout 按 278 比对；③ 塞幽灵 split `external_holdout`。
三个全红。

## 四、边界（本次**没有**做的取证）

- **未做真盘孤儿 id 取证**：那要往 `data/cases` 的 `splits` 塞一个不存在的 id，属案例集改动
  （`data/cases` 只允许 metadata 变更，口径变更归 owner）。本批只做源码级＋跨文件判据，
  并且在本地不伪造案例集。想验这条判红，可在一份隔离副本里给 `splits.tune` 追加
  `"__no_such_case__"` 再跑整门——那时会看到上面那行。
- 扩样（`n > BASELINE_N`）时均分仍**不作门槛**（`AGENTS_TUNE_FLOOR` 95.0 只用来核
  `BASELINE` 字面量本身 ≥95）：给扩样均分设下限等于改计分口径，**未获批准前不动**，
  已登记为待裁项。
- 六爻侧分母机制（六爻 `check.py` 的 baseline／n）**未核**：跨科，待 owner。
