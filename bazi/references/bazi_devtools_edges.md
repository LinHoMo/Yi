# dev_tools 依赖台账：门与门必须互不相干（673 批）

> 真源：`bazi/dev_tools/*.py`（59 个模块）。机器断言：`bazi/tests/devtools_edges_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 本批只记账，不重构、不搬 helper。

## 一、两种耦合，性质完全不同

`bazi/dev_tools/` 绝大多数是**互不依赖的门**，由 `check.py` 统一调度；少数是数据流水线上的兄弟
（mine 挖 → build 建 → verify 复核）。前者一旦互相 import，单独跑一个门会把另一个门拉起来，改一处的后果
看不见——**本仓不许**；后者是同一条链上的顺序，属**允许且应当有向**。

本门把整张图钉住：允许的 13 条边逐条登记（附流水线归属），多一条即红；`check_*` 之间必须零边；整图必须无环。

## 二、实算

59 个模块、**13 条**内部依赖边、**`check_*` 之间 0 条**、**无环**：

| 源 → 目标 | 流水线归属 |
|---|---|
| `mine_dts_candidates → build_dts_cases` | 滴天髓候选：挖 → 建 |
| `mine_shenfeng_candidates → mine_dts_candidates` | 神峰候选：挖 → 滴天髓候选池 |
| `build_dts_manual_candidates → mine_dts_candidates` | 手工候选：建 → 复用挖掘器 |
| `verify_dts_candidates → build_dts_cases`／`→ mine_dts_candidates` | 滴天髓候选：复核 → 建／挖 |
| `verify_dts_manual_candidates → build_dts_manual_candidates`／`→ mine_dts_candidates` | 手工候选：复核 → 建／挖 |
| `verify_shenfeng_candidates → mine_dts_candidates`／`→ mine_shenfeng_candidates` | 神峰候选：复核 → 挖 |
| `check_case_dupes → build_tiaohou_cases` | 调候案例：去重门借建器取案例集 |
| `eval_unique_keys → build_tiaohou_cases` | 调候案例：唯一键审计 → 建 |
| `diff_tiaohou_vs_head → sync_tiaohou_engine` | 调候同步：逐格对拍 → 同步器 |
| `book_coverage → check_case_quotes` | 书证账台 ← 引文门 helper（**反向借用**，见 §三） |

## 三、一处披露（只登记，不改）

`book_coverage.py`（台账脚本）反向 import 了门 `check_case_quotes.py` 的引文比对 helper。方向是
「账台借门的内部函数」：门一旦改内部签名，账台会静默崩，而账台在 `ci.yml` 里有独立步骤。正确收敛方式是把
该 helper 提成共用件（`devkit/shared/` 或本地共用模块），但那要同时改门与账台、并让 `book_coverage` 的输出
逐格不变——属行为变更，留待拍板（已列入未决清单）。

另外两条也值得说清：`check_case_dupes`（门）与 `eval_unique_keys`（审计器）都 import `build_tiaohou_cases`
的建器函数，属于「借数据构造器取案例集合」——**只借构造、不借判定**，与门之间互不耦合并不矛盾。

## 四、判据六条

1. `check_*.py` 之间**零** import 边；
2. 边集合**恰等于**登记的 13 条（多一条＝新增耦合未登记；少一条＝登记成了假事实）；
3. 每条边的两端文件都在盘；
4. 整图**无环**（有环＝流水线方向错了）；
5. 模块数非零（≥ 40）；
6. 打印时逐条给出流水线归属，便于人工复核。

## 五、负例自证（`--selftest`，只改内存）

① 加一条「门 → 门」边 → 点名「门与门之间互相 import」；② 加一条未登记边 → 点名「新增未登记的依赖边」；
③ 造一条反向边成环 → 同时点名「未登记」与「成环」。

## 六、零行为变更

不搬文件、不改 import、不动数据。tune 100.0%（n=61）／holdout 100.0%（n=279）与金标双指纹不动属预期。
