# 生成物落进真源目录：`data/cases/bazi_cases.json`（699 批）

> 真源：`bazi/dev_tools/regression.py`（`payload()` / `write_cases()` 单一写点）＋盘上该文件。
> 机器断言：`bazi/tests/regression_case_json_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、怎么发现的（快照取证，不是猜）

698 批把六爻侧 13 份候选裁定完，"执行"这一类（`check_raise_regression.py --with-bazi`、
`sweep_selftests.py`）的**副作用**还没量过。699 批拿前后快照去量：快照 `bazi/**`
（排除 `data/cache`，670 份文件），跑完那两条命令再快照一次，差集如下：

| 项 | 读数 |
|---|---|
| 新增 | **0 份** |
| 删除 | 0 份 |
| 改动 | **4 份，且 4 份的 sha256 全都没变**（只有 mtime 变） |

四份分别是 `bazi/data/cases/bazi_cases.json` 与 `bazi/scratch/` 下的 `scratch/chart.json`／`scratch/analyze.json`／
`scratch/corpus_reports.txt`。后三份是 `check.py` 的冒烟夹具（685 批已登记其落点在 `scratch/`，本批不新账）；
**第一份是受 git 管的案例目录里的文件**——这是本批抓到的真缺陷。

分命令复测把责任钉死：`sweep_selftests --selftest` 跑完四份**全不动**；`--with-bazi` 跑完四份**全变**。
也就是说，是"六爻驱动八字 `check.py` → `check.py` 又调 `dev_tools/regression.py`"这条链造成的。

## 二、为什么它能藏这么久（三个叠加）

1. `regression.py` 把内置常量 `REGRESSION` 当**输出**写进 `data/cases/`——生成物落进了真源目录；
2. 写入内容完全确定，所以**字节永远相同**，`git status` 一直干净，没有任何门看得见；
3. 只有 mtime 会变——本批正是靠 mtime 才能把它抓出来（内容哈希法会漏掉它）。

## 三、顺手发现的第二个问题：两条写点写两套 `_meta`

`regression.py` 有两条写同一份文件的路：`run()`（不带参数，`check.py` 走的这条）与 `--json`
（"只写用例文件"）。两者的 `_meta` 文案**不一样**（长版带"用途／禁止当预测率"，短版只一句说明）。
后果是同一文件两种内容轮流翻转：谁后跑谁定，且任何幂等守卫都会因为文案不同而**每次重写**。

## 四、修法（零行为变更）

- 写点收进单一函数 `write_cases()`：**内容相同则不落盘**，返回是否真写了；
- 生成内容收进 `payload()`：`--json` 与 `run()` **共用同一套文案**（消掉翻转）；
- `run()` 与 `--json` 都改调 `write_cases()`，其余（判红、打印、退出码）一字未动。

正常路径下（盘上内容＝生成内容）**不写**，所以"文件内容"零变化；新增回归例时内容变，照旧写，
开发流程不受影响。

## 五、判据（机器断言）

| # | 判据 | 现在 |
|---|---|---|
| ① | 盘上 `regression` 段与模块常量**结构相等**（不比字节、不比 `_meta` 文案） | 5 例＝5 例 |
| ② | `CASES.write_text` 只许在 `write_cases()` 体内，且该函数有"读现值 + 相等则跳过" | 成立 |
| ③ | 全仓只有这一个写方 | 1 个 |
| ④ | 读方登记在册（`tests/shangguan_ji_source_test.py`，613 批伤官格「1 例／非金水」登记靠它核对） | 在盘 |
| ⑤ | 幂等实测：调一次 `write_cases()`，mtime 不许动 | mtime 未动 |

判据①用**结构相等**而不是字节相等，是刻意：`_meta` 文案属说明性内容，改文案不该判红；
但 `regression` 段是真数据，一旦与常量不符，说明有人在手改生成物（本仓口径：案例只允许改 metadata，
而 metadata 不在这段里）。

## 六、仍然留给 owner 的两条（本批不擅改）

1. **这份文件该不该留在 `data/cases/`**：它是六爻/八字"机械回归用例"的生成物，却被一个真源目录
   收着、还被一个测试当数据源读。更干净的做法是搬进 `scratch/`（并把读方改成"缺件则跳过 + 提示跑
   `check.py`"），但那会动测试的取数路径，属结构变更。
2. **`data/cases/` 里是否还有别的生成物**：本批只审 `bazi_cases.json` 这一份（因为它有写方）。
   `check` 系列门里其它写 `data/` 的落点已在 690／691 批登记过，口径一致：`data/rules` 与 `data/cases`
   都应当只读。

## 七、负例自证（`--selftest`，只改内存）

① 变异 `REGRESSION`（改一个 id）；② 用正则把"读现值 + 相等则跳过"整段拆掉，只留裸写；
③ 注入一个假写方；④ 登记一个不在盘的读方。
