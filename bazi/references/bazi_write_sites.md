# 全仓写入点总表：谁往哪儿写（689 批）

> 真源：`bazi/**/*.py` 里的写操作（`write_text`／`write_bytes`／`json.dump`／`mkdir`／`open(...'w')`／
> `shutil.copy`／`csv.writer`）＋ 各文件内的桶字面量。机器断言：`bazi/tests/write_sites_test.py`
> （`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、为什么要有这张表

683–688 六批把五类落点**按目录**钉成了门：`data/cache/`（可重生）、`scratch/`（工作目录）、`docs/`（留存样例）、
运行期输出区（`outputs/`／`logs/`／`assets/`）、跨科读写。但**按写方**的索引一直空着：哪些模块会写盘、写到哪个桶，
此前没人列过。这张表补的就是这个视角，它同时是后面"数据修正型"批次的落点地图。

## 二、实测（689 批）

**42 个写方、86 行写操作**，桶字面量分布：

| 桶 | 写方数 | 代表 |
|---|---|---|
| `data`（含 `data/cases`、`data/sources`、`data/rules`） | 26 | `build_*` 系列、`sync_tiaohou_engine.py`、`check_dayun_cases.py` |
| `collation`（对拍产物） | 3 | `cross_version_collate.py`／`diff_siku_sanming.py`／`scan_siku_gaps.py` |
| `scratch`（工作目录） | 4 | `check.py`／`corpus_reports.py`／`verdict_audit.py`／`book_coverage.py` |
| `cache`（评测明细） | 3 | `eval/evaluate.py`／`corpus_reports.py`／`check.py` |
| `logs`（事件流） | 1 | `feedback_store.py` |
| `references`（留存的台账／读法） | 4 | `book_coverage.py`／`check_doc_refs.py`／`check_source_provenance.py`／`check_source_readings.py` |
| `docs`（流程记录） | 1 | `check_doc_refs.py` |
| 无桶字面量（目标由调用方给定） | 7 | `scripts/chart.py`／`analyze.py`／`render.py`／`core/report/html.py` 等 |

（一个文件可能命中多个桶，故列和大于 42。）

## 三、四条判据

1. **写方集合双向一致**：盘上有写操作却没登记 → 红（新器偷偷写盘没人知道）；登记了却没有写操作 → 红（幽灵行）。
2. **桶集合必须与登记一致**：某份文件从此也开始出现 `"docs"` 字面量就红——逼人复核"它是不是开始写留存区了"。
3. **留存区（`docs`／`references`）写方必须显式登记**：实测 4 个，新出现的即红。留存区是仓库里"要长期保留"的东西，
   往里写的入口越少越好。
4. **扫描面非零**：写方数与写操作行数都要 > 0——防"扫了 0 个文件也算绿"。

## 四、这张表**不**声称什么（重要）

登记的是**文件级字面量**，不是"这份文件语义上写到哪儿"。`scripts/chart.py` 的桶是空的，因为它把 `-o` 的目标
交给调用方；`analyze.py` 同理。**归属仍靠人**，表保证的是"变了必须有人看见"，不是"语义已判定"。
按 §六.6 的口径，本表是**快照**——它会被判据②在每次变化时强制复核，所以它不会烂成"没人对的旧表"。

## 五、判据边界

- 只扫 `bazi/**/*.py`，排除 `tests/`（负例靶子会写这些名字）与 `scratch/`（一次性脚本，归 685 批）。
- 不判 `liuyao/` 侧：跨科写需 owner 点头。
- 不覆盖"运行时才创建"的目录（`outputs/`／`assets/` 在 688 批里另有判据）。

## 六、负例自证（`--selftest`，只改内存）

① 塞一个写 `data/` 的未登记假器 → 点名"新写方必须登记"；② 塞一条盘上不存在的登记行 → 点名"幽灵行"；
③ 给已登记文件偷偷加 `"docs"` 桶 → 点名"留存区写方必须显式登记"。
