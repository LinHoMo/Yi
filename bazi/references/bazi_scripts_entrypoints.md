# scripts 模块入边台账：谁真的在用这八个模块（672 批；789 批同步）

> 真源：`bazi/scripts/*.py`。机器断言：`bazi/tests/scripts_entrypoints_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 本批只记账，**不删模块、不改 import**。各模块入边数以 `python bazi/tests/scripts_entrypoints_test.py` 实跑输出为准，下表为本次同步快照。

## 一、为什么要按「入边」记账

`bazi/scripts/` 是扁平模块层：`chart → analyze → narrate → render` 四段，加上 `bazi_factors/` 拆包与两个辅助。
改名、拆包、薄壳留下之后，「这个文件还在不在流水线里」就只能靠记忆回答。入边分三种，本批分开计：

- **import 入边**：`import <名>`／`from <名> import …`／`from scripts.<名> import …`（AST 取，`scripts.` 前缀与裸名都认）；
- **路径串入边**：生产文件里出现 `scripts/<名>.py`（在册入口、CLI 直呼）；
- `scratch/` 的一次性探针**一律不计**（同 671 口径：否则探针会把「没人用」永远遮住）。

## 二、实算（八模块）

| 模块 | 生产入边 | 测试入边 | 说明 |
|---|---|---|---|
| `chart` | 13 | 46 | 最大入口，dev_tools 与测试都直接 import |
| `analyze` | 11 | 41 | 第二入口，含 `layer_contract.json` 契约联动 |
| `narrate` | 5 | 13 | 正文段，`golden.py` 也在其中 |
| `render` | 1 | 13 | 生产侧只有 `check.py` 的在册入口清单（路径串）；真实 import 只在 `tests/smoke_test.py` |
| `xiang` | 2 | 3 | 只被 `check_xiang.py`／`xiang_coverage.py` 读 |
| `pattern` | **0** | **0 import**（3 处只是被当文件名扫） | `bazi_factors` 拆包后的 re-export 壳 |
| `input_normalize` | 同层兄弟消费 | 来自 `tests/input_contract_test.py` | 789 批新增的兄弟辅助库；生产消费方是同层 `scripts/` 的 `chart.py`／`analyze.py`，本门扫描跳过 `scripts/` 自身，门外不可见（登记为 `SIBLING_HELPERS`，不是零 import 壳） |
| `__init__` | — | — | 包标记，豁免 |

生产 import 边合计 **24 条**（实跑值；模块 ≥ 5、生产边 ≥ 20 为门内非零判据）。

## 三、唯一真发现（只登记，不删）

`scripts/pattern.py` 自己写着「保留为 re-export 壳，`import pattern` 继续可用」——但**仓内已无任何代码 import 它**；
测试里出现的三处都是把 `"scripts/pattern.py"` 当**文件名**扫（用于检查「某常量是否被消费」这类台账），
并不是调用。也就是说：**它保护的兼容对象已经不在仓库里**（可能在仓外的旧调用方）。

本批的处理口径：写成常量 `NO_IMPORT_SHELLS = {"pattern"}` 并附理由；**不删**——删掉一个对外承诺过
「`import pattern` 继续可用」的模块属行为变更，得由 owner 拍板。新增同类壳（多出一个零 import 模块）即红。

`render` 属于另一种情况：生产侧只有「在册入口清单」这一条路径串，真正的 import 在 smoke 测试里。它不是壳，
是**薄段**——四段契约里 render 的输出由 narrate 正文＋因子表拼成，smoke 是它的正式消费者。为防它哪天连
路径串也掉了（那就真的只剩测试），判据 4 要求**每个模块的生产侧覆盖非空**。

`input_normalize` 是第三种：**兄弟辅助库**（登记为 `SIBLING_HELPERS`）。它被同层 `scripts/` 的
`chart.py`／`analyze.py` import，但本门扫描跳过 `scripts/` 自身，这条生产边在门外不可见；它有测试入边，
不是零 import 壳。新增同类辅助库要同批登记进 `SIBLING_HELPERS` 并写理由。

## 四、判据五条

1. 每个模块（`__init__` 除外）至少有一条 import 入边（生产或测试）；
2. 例外只允许登记的 re-export 壳（当前 `{pattern}`）；
3. 例外集合必须恰等于登记值（多一个即红）；
4. 每个模块的生产侧覆盖（import 或路径串）不得为空——否则它只活在测试里，须先登记再降级；
   登记过的 `SIBLING_HELPERS`（同层兄弟辅助库）除外；
5. 计数非零（模块 ≥ 5、生产 import 边 ≥ 20）。

## 五、负例自证（`--selftest`，只改内存）

① 清空壳登记 → 点名「没有任何 import 入边」；② 塞一个不存在的模块名 → 点名「盘上没有」；
③ 抹掉 `render` 的生产路径串 → 点名「只活在测试里」。

## 六、零行为变更

不删模块、不改 import、不动数据。tune 100.0%（n=61）／holdout 100.0%（n=279）与金标双指纹不动属预期。
