# data/rules 消费台账：谁在读这七张规则表（671 批）

> 真源：`bazi/data/rules/*.json`。机器断言：`bazi/tests/rules_consumption_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 判据只认**文件名出现在某个 `.py` 里**（本目录没有任何按 glob 整目录加载的代码，所以按名判定有效）。

## 一、为什么需要这张账

目录名叫 `data/rules/`，读者会默认「每张都被引擎读」。实际不是：有的被生产路径（`scripts/`／`dev_tools/`）
读，有的**只在测试里读**——后者不是运行时规则表，而是**契约夹具**。两者混在一个目录、又不写清，最容易
判错的一件事就是「改这张表会不会动报告」。

## 二、实算台账（七张）

| 规则表 | 生产消费者 | 测试消费者 |
|---|---|---|
| `rule_registry.json` | `dev_tools/check.py`、`check_dim_lock.py`、`check_doc_refs.py`、`check_rule_registry.py` | 5 个测试（三合神煞／干支神煞／气力／文昌出处／阳刃气力） |
| `layer_contract.json` | `dev_tools/check.py`、`check_layer_contract.py`、`scripts/analyze.py` | 5 个测试（考点实现图／命身宫单一源／报告层／单一源锁／smoke） |
| `dayun_quotes.json` | `dev_tools/check_doc_refs.py`、`check_rule_registry.py` | — |
| `case_quote_exempt.json` | `dev_tools/check_case_quotes.py` | `sha_ren_test.py` |
| `expected_coverage.json` | `dev_tools/check_expected_coverage.py` | — |
| `pattern_book_cases.json` | **无**（纯夹具） | `pattern_book_cases_test.py`、`pattern_policy_shadow_test.py`、`yin_cai_tuiwei_test.py` |
| `summary_projections.json` | **无**（纯夹具） | `summary_projection_test.py`、`single_source_regression_lock_test.py` |

生产引用合计 **11 处**，纯夹具 **2 张**。**无幽灵路径**：代码里写出的 `data/rules/<名>.json` 全部在盘。

## 三、判据五条

1. 每张表至少有一个 `.py` 读它；`scratch/` 的一次性探针**不计**（否则随手写的探针会把「无人读」永远遮住）；
2. 生产消费者为零的表**恰为登记的这两件**（`TEST_ONLY_RULES`）——新增一件即红，提示有表悄悄变成纯夹具，
   要么接线、要么改登记；
3. 代码里出现的 `data/rules/<名>.json` 路径全部在盘；
4. 每张表都是合法 json、且顶层不是空 dict／空 list；
5. 计数非零（规则表 ≥ 5）。

## 四、一处口径说明：为什么不算「僵尸表」

`pattern_book_cases.json` 与 `summary_projections.json` 只被测试读，但**不是僵尸**：它们承载的是
「书证候选 / 投影契约」这类**断言用的真值**，测试就是它们的正式消费者。真正要防的是第三种状态——
**连测试都不读**（判据 1）。所以本门把两者分开判：无人读＝红；只被测试读＝必须在登记里点名。

## 五、负例自证（`--selftest`，只改内存）

① 抹掉某表的全部消费者 → 点名「僵尸规则表」；② 把一件生产消费表的生产引用清零 → 点名「生产消费为零的表变了」；
③ 塞一个不存在的规则路径 → 点名「盘上不存在」。

## 六、零行为变更

不碰规则表、不接线、不改代码。tune 100.0%（n=61）／holdout 100.0%（n=279）与金标双指纹不动属预期。
