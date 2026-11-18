# `data/rules/` 是只读真源：7 份表必须全部入库（690 批）

> 真源：`bazi/data/rules/*.json` ＋ git 跟踪状态。机器断言：`bazi/tests/rules_readonly_test.py`
> （`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、为什么单独判这个目录

689 批的总表把 26 个写方的桶都归到粗粒度的 `data`，看不出**哪份子目录是真源、哪份是产物**。
`data/rules/` 与 `data/cache/` 性质正相反：**必须入库、必须手改或由同步脚本改、不许被随手覆盖**。
实测 7 份：

| 文件 | 用途 |
|---|---|
| `rule_registry.json` | 规则注册表（门 `[?]` 与 `check_rule_registry.py` 的判据本体） |
| `layer_contract.json` | 四段契约的机器判据（改层界须同批改 CONTRACT.md ＋ 本表 ＋ CHANGELOG） |
| `expected_coverage.json` | 期望覆盖度（`check_expected_coverage.py`） |
| `dayun_quotes.json` | 大运引文表 |
| `case_quote_exempt.json` | 书证豁免清单（`check_case_quotes.py`） |
| `pattern_book_cases.json` | 格局书证见证集（**仅测试读**，4 个测试依赖） |
| `summary_projections.json` | `chart_summary` 九项投影声明（**仅测试读**，2 个测试依赖） |

## 二、本批实抓的一处真缺陷（已修）

`pattern_book_cases.json`（4792 字节）与 `summary_projections.json`（4249 字节）在盘上、
**未被 ignore**、但是 `?? untracked`——而它们被 5 个测试直接读：
`pattern_book_cases_test.py`（`WITNESS`）、`pattern_policy_shadow_test.py`、`yin_cai_tuiwei_test.py`、
`summary_projection_test.py`（`DECL`）、`single_source_regression_lock_test.py`。

后果：**全新克隆上这 5 个测试会 `FileNotFoundError`**——与 683 批在 `data/cache` 上抓的那类"干净树不自足"
同族，只是这次落在**测试夹具**而不是缓存。修法：把两份纳入版本控制索引（`git add`，**未 commit**）。
本仓 `.gitignore` 从未忽略它们，所以不是"被规则挡住"，纯粹是漏登记。

## 三、四条判据

1. `data/rules/*.json` 每份都要被 `git ls-files` 跟踪——被门与测试直接读，不入库即必崩。
2. 每份都不得被 `git check-ignore` 命中——真源被 ignore 等于永远不会入库。
3. **写方里出现 `"rules"` 字面量的模块必须登记**（`RULES_MENTIONED`，写明"真写"还是"只读引用"）。
   实测 3 个，全部是只读引用：`check_doc_refs.py`（读 `data/rules/domain` 找死链白名单）、
   `check_layer_contract.py`（读 `layer_contract.json` 判层界）、`check_rule_registry.py`（读注册表跑夹具）。
   它们各自的写操作都落在自检临时文件上，不写 `data/rules`。
4. 扫描面非零：表数与登记数都要 > 0。

## 四、结论（"谁能写 data/rules"）

**目前没有任何生产代码写 `data/rules/`。** 这 7 份是手写真源：改它们＝改判据本体，须同批改
`CONTRACT.md`／文档／CHANGELOG（§二 层界条、§六.2 改实现回头改登记）。引擎侧的表由
`sync_tiaohou_engine.py`／`sync_nayin_engine.py` **反向**同步（data→代码，写的是 `scripts/` 下的字面量），
方向与本目录无关——这条写清，免得后来者以为"同步脚本会写 rules"。

## 五、判据边界

- 只判 `data/rules/*.json`（不递归 `domain/` 子目录——那里是 `layer_contract.json` 的旧位置，现由插件式读取兼容）。
- 不判 `liuyao/data/rules/`：跨科写需 owner 点头。
- 不判内容正确性（那是 `check_rule_registry.py` 与各科门的事）。

## 六、负例自证（`--selftest`，只改内存）

① 让一份表不在 `ls-files` 里 → 点名"真源不入库"；② 让一份表被 ignore 命中 → 点名"永远不会入库"；
③ 塞一个提 `rules` 又未登记的写方 → 点名"没登记在 `RULES_MENTIONED`"。
