# 生成物追得到真源（726 批）

> 真源：`kernel/MANIFEST.json`、`devkit/MANIFEST.json`（本门按它们现算，不写死清单）。
> 机器断言：`bazi/tests/generated_source_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、为什么再管一次

`bazi/core/yishu_core/`（15 份）与 `bazi/dev_tools/` 里的共享门（12 份）都是**生成物**：
`kernel/sync_kernel.py` 与 `devkit/sync_devkit.py` 从 `kernel/`／`devkit/shared/` 分发过来。
`[35]`／`[37]` 会按字节比对，手改必红——但红的是"字节不一致"，**不会告诉你该去哪改**。
一个只喊"不一致"的门，用户的实际动作往往是把产物改回"看起来对"的样子，而不是去改真源。

725 批把"我是生成物"写进了 `bazi_cases.json` 自己身上。这一批把同一件事做到 27 份生成物上：
每份都能报出**它的真源路径**，并断言盘上两处字节一致。

## 二、真源怎么定位（不写死）

从两份 manifest 现算：

- `kernel/MANIFEST.json`：`files.common`（10）→ `kernel/yishu_core/common/<名>`；
  `files.bazi_only`（1）→ 同一目录；`variants`（4）→ `kernel/yishu_core/variants/<名>.bazi.py`
  分发给 `bazi/core/yishu_core/<名>`。合计 **15**。
- `devkit/MANIFEST.json`：`files.shared`（12）；其中 4 份的真源**不在** `shared/<名>`
  而在 `shared/variants/<名>.bazi.py`（两科逻辑不同的在册分叉），查找口径是"shared 优先、variants 兜底"，
  门会把这条兜底**打印出来**。按产物去重后 **12**。

实测（726）：27 条映射，**逐条字节一致**。四份兜底真源是 `golden.py`、`baselines.py`、
`feedback_store.py`、`check_source_readings.py`。

## 三、判据

1. 每条映射的真源在盘、产物在盘（缺一即红，且**点名**是哪个文件、真源在哪）；
2. 两者字节一致（不一致时提示"改真源，别改产物"）；
3. 两侧数量与登记相符（`core` 15／`dev_tools` 12）——新增或消失都要同批登记；
4. 映射非空（0 结果 ≠ 通过）。

负例自证（只改内存）：① 真源缺失；② 字节不一致；③ 条目数变了；④ 扫描面清空。四个全红。

## 四、自咬

负例①第一版注入的产物路径与清单里已有的**重复**，被"按产物去重"的 `seen` 过滤掉了，
负例等于没测、判不红。改成注入一个清单里从未出现的产物名（`<__no_such_out>.py` 口径）。

## 五、边界

- 本门判"生成物 ↔ 真源"的一致性，**不判**跨科分发的正确性（那是 `[35]`／`[37]` 的事）；
- 它不改任何文件：真要同步，跑 `kernel/sync_kernel.py --write` 与 `devkit/sync_devkit.py --write`
  （两科一起动，属 owner 的批次）；
- `bazi/dev_tools/` 里另有 40 余份**八字专有**脚本（不在 manifest 内），本门不管。
