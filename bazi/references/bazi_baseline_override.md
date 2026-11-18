# 本地基线覆盖只能"抬"，且不许夹带元信息（735 批）

> 机器断言：`bazi/tests/baseline_override_guard_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 前序：`bazi_floor_ratchet.md`（734 批把字面量锁进快照）。

## 一、题目

`check.py` 允许用本地文件 `check_baseline.json`（gitignore 第 20 行，`--raise` 的写点）抬高基线。
734 把**字面量**锁进了快照，但**覆盖文件这条侧门**此前没核：

1. 覆盖文件写低值会不会被拒？
2. `--raise` 往里写的东西，是不是只有"基线键"？

第 1 条**实测有守卫**：`value < floor` → `SystemExit`，提示"要下调改本文件字面量（进 git diff）并在
`docs/CHANGELOG.md` 登记理由"。
第 2 条是**真缺口**：`--raise` 把 `measured` 整个 `update` 进覆盖文件，而 `measured` 在扩样时含
`_note`（"n≠登记，均分未登记"）——`_note` 不是 float，降值守卫不管它，`merged` 里就多出一个无下限的键。
它不影响判据，但让"这份覆盖到底改了什么"说不清——**账本里混进了说明，账本就不好对了**。

## 二、处置（零行为变更）

- `_effective_baseline()`：遇到 `BASELINE` 没有的键 → `SystemExit`（"覆盖文件只许覆盖已登记基线键，
  别夹带元信息"）；
- `--raise`：只写不以 `_` 开头的键。

正常路径（n 等于登记值时 `measured` 里没有 `_note`）一字未变。

## 三、现场取证（真盘，临时占用覆盖文件后删除）

写入 `{"tune": 99.0, "holdout": 100.0}` 跑整门 → 第 8 行：

```
× check_baseline.json 把 tune 基线从登记值 100.0 降到 99.0——本地覆盖文件不得放宽门槛。…
```

退出码 1；随后删除覆盖文件，`check_baseline.json` 确认不存在。

## 四、判据

1. `_effective_baseline` 有"低于登记值"比较、有 `SystemExit`、提示里同时有「字面量」与 `CHANGELOG`；
2. 同函数有"未知键 → `SystemExit`"分支；
3. `--raise` 写点过滤 `_` 开头的键。

负例自证（只改内存）：① 去掉降值守卫；② 去掉未知键守卫；③ 去掉 `_` 过滤；④ 提示里删掉 CHANGELOG 指向。四个全红。

## 五、边界

- 本门判"守卫在不在"，不判覆盖文件此刻是否合法（那要真读文件，`--raise` 与 `[7]` 都在跑）；
- 734 的快照管字面量，本门管覆盖文件，**两套账各管一侧**，都不许放宽；
- 六爻侧同类覆盖机制**未核**（跨科，待 owner）。
