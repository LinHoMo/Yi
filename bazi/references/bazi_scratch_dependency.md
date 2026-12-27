# `scratch/` 依赖面：它真的可以随手清（710 批）

> 真源：全仓 `.py` 里从 `scratch/` **读文件**的调用节点。
> 机器断言：`bazi/tests/bazi_scratch_dependency_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只读源码文本与 `liuyao` 的登记表，不执行、不写六爻目录。

## 一、为什么查这个

707–709 把产物（`_check_run.log`、崩栈文件）都落进 `scratch/`。而 `scratch/` 的规矩是**工作目录**：
gitignore、可随手清（`AGENTS.md` §三 表的"调试脚本"行、`.gitignore` 第 10 行 `scratch/`）。
一旦有人把它当**数据源**读，"可随手清"就是假话——清完再跑，门会崩在"文件不存在"上。

## 二、实测读数（710）

| 项 | 读数 |
|---|---|
| 读 `scratch/` 的调用（除 `scratch/` 自身） | **2 处 / 2 份文件** |

| 位置 | 读什么 | 谁写的 |
|---|---|---|
| `bazi/dev_tools/check.py:444` | `scratch/analyze.json` | **同一段代码**上一行：`run(["scripts/analyze.py", "scratch/chart.json", "-o", "scratch/analyze.json"])` |
| `liuyao/dev_tools/readout_ledger.py:781` | `scratch/_ledger_probe_a.json` | 它自己的自证分支现场写的探针件 |

两处**都是"同一次运行里先写后读"**。实证：把 `scratch/chart.json`／`scratch/analyze.json` **删掉**再跑 `--fast` →
门绿，两份文件**现场重生**。所以"可以随手清"成立。

两处排除项（`"scratch" not in p.parts`，`cross_disc_test.py`／`flag_registration_test.py`）不算读。

## 三、这条"成立"是靠配对，不是靠约束

`check.py` 那对写读**用的不是同一种写法**：

- 写点：`run(["scripts/analyze.py", …, "-o", "scratch/analyze.json"])`——**相对路径**，靠子进程 `cwd=学科根`；
- 读点：`(DISC / "scratch" / "analyze.json").read_text(...)`——**绝对路径**。

没有任何东西强制两边同名。改一边忘另一边，读点就 `FileNotFoundError`——而那是**崩**（701 批的
`_crash_dump` 会写下来，但不是一条可读的失败）。这道门就是那个"强制"：

1. `check.py` 里每个 `scratch/<x>` 读点，必须在**同文件**里有同名写点；
2. 全仓读 `scratch/` 的调用必须登记在 `SCRATCH_READERS`，并写清"谁写的这个文件"；
3. 扫描面非零。

## 四、负例自证（`--selftest`，只改内存）

① 读点改成没有同名写点的名字；② 未登记的读方；③ 扫描面清空；④ 登记的读方不在盘。

## 五、自咬

`READERS` 里多写了 `json.loads`，导致同一处 `json.loads(…read_text(…))` 被 **AST 的两层节点各数一次**
（4 处 vs 实际 2 处）。去掉 `loads` 并按 `(行, 文件名, 片段)` 去重后归到 2 处——"数多"和"数少"一样是错，
只是方向不同。
