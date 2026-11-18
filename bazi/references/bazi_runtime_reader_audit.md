# 运行期文件有没有人读（723 批）

> 真源：722 批登记的 7 对运行期路径 ＋ 各自的读点。
> 机器断言：`bazi/tests/runtime_reader_audit_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只解析 AST 与文本，不执行、不写六爻目录。

## 一、为什么问"谁在读"

722 钉住了"代码拼出哪些运行期路径"。下一步是：**拼出来的那些，谁在读？**

只写不读的文件不会喊：每次跑都被写一遍、没人消费，写坏了也不会有任何门看见。实测抓到一件——
`scratch/golden_ming_before.json`：`golden.py` 把快照交给 `out=OUT` 写盘，**全仓无任何读点**
（只在注释与登记表里被提到）。它不是缺陷，但必须现形并写明为什么留着，否则下次有人会以为它在被校验。

## 二、两个探测口（缺一个就漏）

1. **变量追踪**：`P = DISC / "logs" / "x.log"` 之后 `P.read_text()` —— 读的那行**不含文件名**，
   只按文件名扫行会得出"零读点"的假结论（723 首版就是这么把 7 对全判成没读）；
2. **直读**：`(DISC / "scratch" / "analyze.json").read_text()` —— 这一行同时含文件名与读法，
   但**没有赋值可追**，只靠变量追踪会漏掉 `scratch/analyze.json`。

两个口并用，才得到 723 的实测：7 对有读点、1 件只写。

## 三、登记（7 对读点 ＋ 1 件只写）

| 路径 | 读方 |
|---|---|
| `cache/eval_all.json` | `corpus_reports.py`、`corpus_wiring_report.py` |
| `logs/check_crash.log` | `check.py`（自己读回）、`crash_survival_test.py` |
| `logs/reading_events.jsonl` | `check_feedback.py`、`feedback_store.py` |
| `scratch/_check_crash.txt` | `crash_survival_test.py`、`run_log_identity_test.py` |
| `scratch/_check_run.log` | `run_log_identity_test.py` |
| `scratch/analyze.json` | `check.py`（`[1]` 冒烟后的消费） |
| `scratch/corpus_reports.txt` | `check.py`、`corpus_wiring_report.py` |
| `scratch/golden_ming_before.json` | **无**（只写｜理由：603 批落盘的口径快照，供人比对，非门的一部分） |

## 四、判据

1. 每对要么有读点（登记文件逐项仍在读），要么在 `WRITE_ONLY` 里且**写明理由**；
2. 读点清单是棘轮：掉一个判红，多一个也判红（新读方要同批登记）；
3. 只写登记若后来长出读点，同样判红（账要跟着改）；
4. 扫描面非零。

负例自证（只改内存）：① 只写件未登记；② 读点消失；③ 只写登记无理由；④ 扫描面清空。四个全红。

## 五、边界（不吹）

- 本门判的是"**代码里有读点**"，不判"读到的内容对不对"（那是各门自己的断言）；
- 名字经变量二次中转（`q = P`）时两口径都可能漏；这类路径仍需 `write_sites_test.py` 兜；
- 只写件是**登记**不是清除——`golden_ming_before.json` 留着有它的用处，本门只要求"说清楚"。
