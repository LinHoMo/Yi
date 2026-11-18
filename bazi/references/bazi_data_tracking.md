# `data/` 侧的干净树自足：没有"在盘、未入库、又没被忽略"的件（691 批）

> 真源：`git ls-files` 三种视图（tracked／`--others --exclude-standard`／`--others --ignored`）＋ `.gitignore`。
> 机器断言：`bazi/tests/data_tracking_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、判据

1. **未入库非忽略件数必须为 0**：`bazi/data/` 下不能有"文件就在盘上、`git` 却不认识它、`.gitignore` 也没挡它"的件。
   这类文件最阴：本机一切正常，全新克隆上要么被门判红、要么直接 `FileNotFoundError`，而且谁都没意识到它没进版本库。
   （683 批在 `data/cache`、690 批在 `data/rules` 上抓到的都是这一族。）
2. **被忽略的件必须落在登记过的生成区**：`data/cache/`（可重生）、`data/collation/`（对拍产物）、`data/feedback/`（真实反馈）、
   `data/cases/eval_*`／`blind_engine_output_*`／`*_summary.json`（评测明细）、`data/sources/*.wikitext.txt`／`*.meta.json`（抓取件）、
   `*_diff.json`（校对衍生件）。出现不匹配的忽略件即红——说明 `data/` 下新开了个"谁也没管"的生成区。
3. **数字自洽**：磁盘文件数 ＝ 入库数 ＋ 忽略数。对不上就是扫描口径漏了目录（"扫了 0 个 ≠ 通过"）。

## 二、实测（691 批）

`bazi/data/`：磁盘 **84** 份 ＝ 入库 **79** ＋ 忽略 **5**，**未入库非忽略 0**。
被忽略的 5 份全部落在登记区：`cache/eval_all.json`、`cache/eval_holdout.json`、`cache/eval_tune.json`（337 批口径）、
`sources/sanming_tonghui_siku.wikitext.txt`、`sources/sanming_tonghui_siku.meta.json`（抓取原始件，校订件才是真源）。

## 三、顺带测到的一件更大的事（本批不处置，只报数）

同一套 `git` 视图往整仓一拉，结果是**八字侧与六爻侧严重不对称**：

| 目录 | 盘上（.py／.md） | HEAD 里 |
|---|---|---|
| `bazi/tests` | **110** | **4** |
| `bazi/references` | **117** | **11** |
| `liuyao/tests` | 9 | 9 |
| `liuyao/references` | 14 | 14 |

即：**`bazi` 侧有 106 份 tests、106 份 references、2 份 dev_tools 从未进过版本库**，而六爻侧完全同步。
换句话说，本段（乃至更早一百多批）的八字产物**只存在于这台机器的磁盘上**——盘坏即全丢，而 `HEAD` 上的
`check.py` 找不到那 100+ 个 bridge 测试、117 份 references 也全缺。

这不是代码缺陷，是**提交边界**：`git add` 200+ 个文件等于替 owner 决定提交范围，本批**不做**（用户的规程是
「不代 commit」，而这一次连"代 add"都会把"哪些批次算一个提交"这件事一并定掉）。此处只留读数，处置留 owner。

## 四、判据边界

- 只判 `bazi/data/`；`tests/`／`references/` 的入库状态见 §三（那是提交边界，不是门该管的事）。
- 不判内容正确性（那是 `check_case_*`／`check_source_*` 一族的事）。
- 忽略白名单硬编码在门里：**新增生成区必须同批登记**，否则第②条判红——这条是刻意的，防止 `.gitignore` 被随手加宽。

## 五、负例自证（`--selftest`，只改内存）

① 注入一条未入库非忽略路径（`data/cases/孤儿案例.json`）→ 点名"本机跑得通、全新克隆不存在"；
② 注入一条不落白名单的忽略路径（示意：`data/` 下某个新目录里的 `x.json`，具体名不入文）→ 点名"新开了一个没人管的生成区"；
③ 让磁盘数比"入库＋忽略"多一条 → 点名"扫描口径有漏"。
