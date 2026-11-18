# devkit 分发一致性：清单、真源字节、两科产物三点对齐（668 批）

> 真源：`devkit/MANIFEST.json`（分发表 ＋ 变体 ＋ 门号登记）＋ `devkit/shared/`（8 件）＋
> `devkit/shared/variants/`（4 变体 × 2 科 ＝ 8 份）。
> 机器断言：`bazi/tests/devkit_manifest_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 本批**只读复算**：不改 devkit、不改两科产物、不改清单。

## 一、为什么不直接读 `sync_devkit.py --check` 的结论

那个门自己报「12 个共享件与 devkit/shared/ 字节级完全相同」。可「门说它绿」和「盘上真的绿」是两件事——
本批用**独立复算**再核一次：自己算 sha256、自己数文件、自己还原清单语义。这类「独立复算」是本仓既有范式
（同 650 `dayun` 取证、655 表锚复算），目的不是替代那道门，而是让「清单」这一层也有人对。

## 二、先要说清的一个语义（此前没写下来）

`files.shared` 有 **12** 条，而 `devkit/shared/*.py` 只有 **8** 个——差的 4 个是**变体**：
`check_source_readings.py`／`golden.py`／`baselines.py`／`feedback_store.py` 两科逻辑不同，实现放在
`devkit/shared/variants/<stem>.<科>.py`，但**名字仍登记在分发表里**（分发时按科取对应变体）。
所以正确读法是：`files.shared` ＝ 分发表 ＝ 实存 8 ＋ 变体 4；两科各得 12 件产物。
本批把这条读法写成断言，免得后来人把「12 vs 8」当成清单错了去改清单（改它会**改变分发范围**，是行为变更）。

## 三、判据四条

1. **结构**：`files.shared` 恰等于「`shared/*.py` 实存」∪「`variants` 的键」；每个变体键都登记在分发表内、
   都有非空 `variant_reasons`、都只登记两科、且两科 `dev_tools/` 里真有这份产物；`targets` 两科齐全。
2. **字节**：逐件复算 sha256——普通件比 `shared/<f>`，变体件比 `shared/variants/<stem>.<科>.py`，与
   `<科>/dev_tools/<f>` 必须全同；任一不同即红（手改产物或分发漏跑）。
3. **门号**：`gate_ids` 的键必须是 `check_*.py` 且在分发表内，两科各有一个正整数号。
4. 计数非零：共享件 ≥ 6、变体 ≥ 2、产物比对 ≥ 16 组。

## 四、「号 ↔ 文件」精确对拍为什么不做

两科 `check.py` 风格不同：八字是 `run(["dev_tools/x.py", "--selftest"])` 单行、头部另起 `# [N]` 注释；
六爻有成片的元组表。本批探针实测两种启发式都会误判——按「最近出现的 `[N]`」取号时，八字 `# [28] 分层契约`
段里混着**散文「旧 [21] 式」**，于是把 `check_layer_contract` 判成 21；按「往上 8 行找标题注释」时，六爻
的元组表离标题太远，9 个门全部取不到号。**结论：这个对拍不能靠文本启发式**，精确对拍留给
`sync_devkit.py` 自己的结构性判据；本门只锁「键集合合法、号是正整数」。

## 五、实测

- 分发表 **12** 件 ＝ 实存 **8** ＋ 变体 **8**（4 变体 × 2 科）；两科各 12 件产物，**24 组** sha256 全同。
- `gate_ids` **9** 个共享门号登记合法（键为 `check_*.py`、都在分发表内、两科号为正整数）。
- `sync_kernel.py --check` 同批复核：liuyao 19 文件／bazi 17 文件与 `kernel/` 字节级完全相同，变体 4 个在册。

## 六、负例自证（`--selftest`，只改内存）

① 篡改 `baselines.py` 在 bazi 产物的哈希 → 「产物与真源字节不同」；② 从 `files.shared` 删一项 →
「files.shared 与实存不符」；③ 给变体多登记一个不存在的科 → 「登记了不存在的科」。

## 七、零行为变更

不碰 devkit、不碰两科产物、不碰清单；tune 100.0%（n=61）／holdout 100.0%（n=279）与金标双指纹不动属预期。
