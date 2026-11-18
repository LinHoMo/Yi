# 惰性遍历裸读：先数清，再分流（740 批）

> 机器断言：`bazi/tests/lazy_read_inventory_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 前序：`bazi_transient_read.md`（739 修了 `flag_registration_test.py` 那一处）。

## 一、题目

739 修完一处；但"`rglob`/`glob` 惰性遍历后裸 `read_text`"这个写法散在全仓，**谁也不知道还有几处**。
不数清就补单点，等于按见过的洞补漏。

## 二、实测（八字侧，AST 扫描，跳过 `scratch/`）

修掉 739 那处后：**14 处**未兜底裸读，**0 处**扫会建删的目录。

| 文件::函数 | 扫的是什么 |
|---|---|
| `dev_tools/check_source_readings.py::_source_titles` | `references/sources/*.provenance.json` |
| `dev_tools/check_verdict_text.py::verify` | 同上 |
| `tests/cache_artifacts_test.py::readers` | `SCAN_DIRS`（scripts／eval／dev_tools／core） |
| `tests/case_book_pointer_test.py::book_files` | `references/sources/*.provenance.json` |
| `tests/case_corpus_line_anchor_test.py::_books` | 同上 |
| `tests/case_table_anchor_test.py::book_to_wikitext` | 同上 |
| `tests/congge_huage_test.py::check_unused` | `scripts/`／`core/` 的 `.py` |
| `tests/dizhi_guanxi_test.py::main` | `core/`／`scripts/` 的 `.py` |
| `tests/dts_shigan_single_copy_test.py::check_readers` | `core/`／`scripts/` 的 `.py` |
| `tests/pattern_cb_test.py::check_consumers` | `scripts/`／`core/` 的 `.py` |
| `tests/scratch_ledger_test.py::modules` | `SCAN_DIRS` 的 `.py` |
| `tests/shangguan_ji_source_test.py::check_dead_const` | `scripts/` 的 `.py` |
| `tests/verdicts_ledger_test.py::quote_in_any_book` | `references/sources/*.txt` |
| `tests/yangren_ji_source_test.py::check_shangguan_layer` | `scripts/` 的 `.py` |

全部扫的是**资料目录**：书源元数据、书源正文、生产源码。自检夹具只往 `tests/` 与 `scratch/`
建删临时件，从不往这些地方动手——所以这些裸读**不会**撞上 739 那个窗口。

## 三、处置

**分流判据**，不是"全加兜底"，也不是"看着没事就算了"：

- 扫 **`tests/`／学科根／仓库根**（会被夹具建删的范围）→ **必须** `OSError` 兜底并留痕；
- 扫**资料目录** → 允许裸读，但**逐条登记理由**。未登记一律判红：**「没登记」不等于「安全」**。

同时把本批实测到的两处真风险补上了：

1. `runtime_dirs_test.py::modules` 扫 `DISC.rglob("*.py")`（含 `tests/`）——改成"先按路径筛、再读"，
   读取包 `try/OSError`、记 `VANISHED`、末尾打 NOTE；
2. `selftest_two_disc_test.py::survey` 扫的是 `tests/` 目录本身——同样加兜底与 `VANISHED`。

## 四、顺带抓到一座红了 13 批的门

`runtime_dirs_test.py` 补兜底后**立刻判红**：`dev_tools/check.py` 构造了 `logs/check_crash.log`
却没登记在 `TOUCH`。追下去：727 批给 `check.py` 加了崩栈第三处留存，**`TOUCH` 没跟上**。
它红了 13 批没人知道，因为它挂在 **bridge 名单**（靠 pytest 跑），而本机无 pytest、`check.py`
自己又不跑它——**`bridge_track_test` 只核"名单在盘"，不核"这扇门自己绿不绿"**。

处置：把 `dev_tools/check.py` 补进 `TOUCH`（角色"写"，注明 727 批加的 `logs/check_crash.log`、
上限 64KB、块边界 `# ---`）。补登记后该门转绿（`3 个生产模块构造其路径且全部登记`）。

这是本批第二个结论：**"在盘"与"能绿"是两件事**，而当时只有前者有机器判据。

## 五、判据与自咬

负例自证（只改内存）：① 塞一处扫 `tests/` 却裸读的假点；② 塞一处扫 `scripts/` 却未登记的假点；
③ 登记表放一个盘上不存在的点（幽灵登记）；④ **已兜底的写法不得误判**（739 修的 `scan_code`、
740 修的两处 `modules` 都不得出现在未兜底名单里）。

自咬：负例①第一版把假点的遍历写成 `TESTS.rglob(...)`（大写），而判据认的是小写 `tests` 子串——
假点根本没被认成"风险点"，于是判不红。改成 `tests.rglob(...)` 才测到。**假数据要照着真写法造。**

## 六、边界

- 只扫**八字侧**（`bazi/`）；六爻侧同类写法**未扫**（跨科，待 owner）；
- 只认 `ast.For` 里的 `rglob/glob/iterdir` 后紧跟 `read_text/read_bytes`；列表推导式
  （`[p.read_text() for p in x.glob(...)]`）在本批的扫描里**不覆盖**——这是判据的已知盲区，
  已记在这里，不留"看起来扫完了"的假象；
- 登记表按 `(文件, 函数)` 记，不按行号——行号会被后续批次的插入改动（`runtime_dirs_test` 的
  `TOUCH` 就踩过这种漂移的邻类问题）。
