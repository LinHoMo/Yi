# 文档里的运行期路径，死链门看不见（720 批）

> 真源：`bazi/dev_tools/check_doc_refs.py` 的 `RUNTIME_DIRS`，以及 `references/*.md` 里出现的运行期路径。
> 机器断言：`bazi/tests/runtime_dir_refs_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只读文档与源码文本，不执行、不写六爻目录。

## 一、洞在哪

死链门把运行期目录（`outputs/`、`scratch/`、`logs/`、`assets/`）的引用**整类豁免**——刻意的：那些
东西跑起来才有、跑完可能被清。代价是**文档里写一个根本不存在的运行期路径，也永远不会判红**。

实测（720）：往一份参考文档末尾注入一行，点名 `logs/__no_such_probe.txt` 与
`assets/__no_such_probe.txt`（负例口径）→ 死链门照旧「检视 **2357** 条、0 条指向不存在的文件」——
**连计数都没变**：这两个引用压根没被算进被检视的行里。注入行随即撤掉。

## 二、口径：运行期路径分三类

| 类 | 判据 | 是否要求存在 |
|---|---|---|
| **CURRENT** | 文件名确实是 `bazi/` 源码里出现的字面量（真会被写出来的） | 不要求（跑过才有） |
| **PROBE** | 一次性探针（`_probe*`／`_fix*`／`_reg*`／`_chlog*`／`_entry*`／`_verify*`） | **不要求**——710 批说 `scratch/` 能随手清，它们是历史证据 |
| **EXAMPLE** | 占位写法（`<…>`／`…`／`*`） | 不适用 |

落不进这三类的名字判红：那等于文档在指一个"既不会被代码写、也不是探针、又不是占位"的东西。

实测现状（720）：文档里 **17 种**运行期路径 —— CURRENT **10**、PROBE **5**、占位 **2**、野名 **0**。
CURRENT 里包括 `scratch/_check_crash.txt`、`scratch/_check_run.log`、`logs/check_crash.log`、
`scratch/chart.json`、`scratch/analyze.json` 等；`assets/portal_data.json` 与
`scratch/_ledger_probe_a.json` 是**六爻侧**写的（`liuyao/eval/build_portal_assets.py`、
`liuyao/dev_tools/readout_ledger.py`），单列 `KNOWN_CROSS`。

## 三、判据

1. 野名 0（三类之外的名字一律红）；
2. CURRENT 清单是棘轮：新增要同批登记，消失也要同批改账；
3. PROBE 清单同理（探针会被清，所以只登记、不要求存在）；
4. 扫描面非零，且**必须扫到至少一份 CURRENT**（否则说明扫描面或豁免口径错了）。

## 四、自咬三处

① 取"代码写过的名字"第一版按**整段引号**取（带目录的整串），于是 `scratch/_check_crash.txt` 里的
文件名三份全漏 → 改**子串**口径（先取文档候选，再回源码里查子串）；
② 不排除 `bazi/tests/` 时，本门自己写的断言假名被算成"代码真会写的"，负例②当场判不红 → 排除 `tests/`；
③ 负例① 本来用了一个"代码里没有"的假名，那会落到"野名"分支而不是"未登记 CURRENT"分支 ——
改成"从登记表里临时删一条真 CURRENT"，才真的测到棘轮。

## 五、触发线

若哪天死链门开始校验运行期目录（不再整类豁免），本门与本文件要一起撤——那时"野名"由死链门直接抓。
