# `data/cache/` 的口径：清掉即重生（683 批）

> 真源：`.gitignore` 的 `**/data/cache/` ＋ `bazi/eval/evaluate.py` 的 `OUT_DIR` ＋ `bazi/dev_tools/*` 的读取点。
> 机器断言：`bazi/tests/cache_artifacts_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、这条口径是什么

337 批起，评测／构建的**生成物**统一落 `bazi/data/cache/`，整目录 gitignore。口径一句话：**清掉即现场重生**。
它有两个能机械判的后果：

1. **目录真被忽略**：`.gitignore` 里必须有 `**/data/cache/`——否则 20MB 级的评测明细会入库；
2. **读它的代码必须容忍缺失**：凡源码里构造 `data/cache` 下**文件**的模块，同文件必须出现 `.exists(` 判断。
   「清掉即重生」不是口号：没有守卫的读取方在全新克隆上会抛 `FileNotFoundError`，而 `.exists` 正是那条分界线。

另两条：`evaluate.py` 的 `OUT_DIR` 必须指向 `data/cache`（唯一写出口径）；目录里现存文件名必须都是
`eval_<split>.json`（split 取自 `--split` 的 choices：tune／holdout／all／external_holdout）。

## 二、实抓一例（本批的唯一代码改动）

`dev_tools/corpus_wiring_report.py` 的 `reachable()` 直接
`json.loads((ROOT / "data" / "cache" / "eval_all.json").read_text(...))`——**没有守卫**。而它的同族
`dev_tools/corpus_reports.py` 早就有 `ensure_eval_all()`（缺件现场 `--split all --save` 生成、失败即
`SystemExit`，注释里明写「干净树自足」）。两个器读同一个文件，一个自足、一个会抛 `FileNotFoundError`。

本批按既有范式补齐：缺件时现场生成，生成失败即 `SystemExit`，**不静默退回空集合**——若退回空集合，
「可达键集合」恒为空，A 类（键不可达）会被全部误判成盘外，报告变成一份好看的假结论。

改后 `--selftest` 与实跑都过：`D 未归类 0`，可达键「调候 116/120 格、纳音 60/60 支」。

## 三、判据的边界（一条刻意的排除）

`evaluate.py` 只**写**（`OUT_DIR = DISC / "data" / "cache"`，行内没有文件名），所以它不算「读取方」，由
`OUT_DIR` 那条判据管。判定「读取方」的规则是：同一行里既有 `"cache"` 又有 `.json` 或 `eval_`。实测命中 3 个
（`check.py`／`corpus_reports.py`／`corpus_wiring_report.py`），三者都带 `.exists` 守卫。

## 四、负例自证（`--selftest`，只改内存）

① 抹掉 `.gitignore` 的 `**/data/cache/` → 点名「生成物会入库」；② 往目录里塞一个**非评测明细**的 JSON 文件 → 点名「不是评测
明细的命名」；③ 塞一个读 cache 却没有 `.exists` 的假模块 → 点名「缺守卫」。

## 五、行为变更的边界

本批改的是 `corpus_wiring_report.py` 的**缺件路径**（原先抛异常，现改为现场生成或明确 FAIL），不改它的归类
判据、不改任何评分口径、不动数据。tune 100.0%（n=61）／holdout 100.0%（n=279）与金标双指纹不动属预期。
