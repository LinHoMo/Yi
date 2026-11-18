# 运行期路径的拼法：只认 `/` 运算链（722 批）

> 真源：`bazi/dev_tools/`、`bazi/eval/` 里用 `/` 拼出来的运行期路径。
> 机器断言：`bazi/tests/runtime_path_ast_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只解析文本与 AST，不执行、不写六爻目录。

## 一、为什么要换 AST

720、721 两批都在**正则**上摔过：

- 按"整段引号里的名字"取：`DISC / "scratch" / "_check_run.log"` 这种分段拼法漏掉（720 首版漏三份）；
- 按"目录名附近 3 行内的文件名"配：把**不相干的字符串**配成一对——实测把 `crash_survival_test.py`
  里另一句的 `"check_crash.log"` 配给了 `"scratch"`，凭空造出 `scratch/check_crash.log`
  这个**代码根本不会写**的东西（722 首版正则的原文读数：20 对，其中至少 1 对是假阳性）。

AST 只认 `/` 运算链、且 `/` 两侧都是字符串常量：既不漏分段拼法，也不会把散文里的字符串当路径。
实测同一仓：正则 20 对（含假阳），AST **7 对**，全部真实存在于生产代码。

## 二、三条判据

1. **对的棘轮**：生产代码拼出的 (目录段, 文件名) 必须全部在登记表里，新增／消失都判红；
2. **同名不许挂两处**：同一个文件名同时出现在 `scratch/` 与 `logs/` 这种情形——读点写错就**静默读空**，
   而门只看"文件在不在"。当前实测 **0 对**，登记例外为空；
3. **段集合棘轮**：生产代码只允许用 `cache`／`logs`／`scratch` 三个段；`assets`／`outputs` 在八字侧
   只有文档与测试假名，一旦开始真写要同批登记并写明"写什么、谁读"。

## 三、当前登记（7 对）

| 段／名 | 谁拼的 | 谁读 |
|---|---|---|
| `cache/eval_all.json` | `corpus_reports.py`、`corpus_wiring_report.py` | 同两件（取数缓存） |
| `logs/check_crash.log` | `check.py`（716 批有界追加） | `crash_survival_test.py` |
| `logs/reading_events.jsonl` | `feedback_store.py`、`check_feedback.py` | 同两件 |
| `scratch/_check_run.log` | `check.py`（707 批 `_Tee`） | `run_log_identity_test.py` |
| `scratch/analyze.json` | `check.py` | 同件（`[44]` 之后的消费） |
| `scratch/corpus_reports.txt` | `check.py`、`corpus_reports.py`、`corpus_wiring_report.py` | 报告链 |
| `scratch/golden_ming_before.json` | `golden.py` | 同件（前后对比） |

## 四、判据的边界（不吹）

- 本门只管**由 `/` 运算链拼出来**的路径。名字来自变量（`name`、`f"{x}"`）时 AST 看不到，
  那条路仍由 `write_sites_test.py`（写点总表）与 `bazi_scratch_dependency_test.py`（读点登记）兜；
- 本门不判"文件该不该存在"——运行期件跑过才有，那是 720 的口径；
- 本门也不判"写点是否原子"（712 批已登记 `evaluate.py:675` 非原子，未修）。

负例自证（只改内存）：① 新增未登记的一对；② 同名挂两个目录；③ 段集合多出一个；④ 扫描面清空。
四个负例全红。
