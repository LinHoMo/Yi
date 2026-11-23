# 深度质量审计报告（九域 + 变异实验）

- **审计日期**：2026-11-20
- **审计对象**：八字/六爻术数工程仓当前工作树（仓根 `Yi/`；本机绝对路径不入文档）
- **基线**：HEAD `f4bf53ced16d886850507a5daa059f53335915c9`，分支 `main`；工作树含未提交改动（`git status --porcelain` 71 条：45 个已修改 + 26 个未跟踪）。**本次审计针对当前工作树，不是 HEAD 纯净克隆**；克隆可复现性另见域五。
- **环境**：Windows，PowerShell 7.6.4，Python 3.13.18，pytest 9.2.0；`git` 不在 PATH，统一使用 `C:\Program Files\Git\cmd\git.exe`。
- **审计纪律**：只读 + 实跑 + 系统临时目录实验；**未做任何修复**，未改 `bazi/`、`liuyao/`、`devkit/`、`kernel/`、契约与 CHANGELOG；变异实验全部在 `%TEMP%` 副本内注入，实验后已清理，真仓 `git status` 前后均为 71 条（`scratch/audit-evidence/gitstatus_before.txt` / `gitstatus_after.txt`，`Compare-Object` 为空）。
- **口径声明**：仓内所有分数均为**古籍案例对齐分**（引擎输出与古籍案例要点的吻合度，回归审计用），**不代表现实预测命中率**；现实侧样本为 0。医疗、法律、投资与重大决策以专业意见为准。

## 0. 证据与复现

- 证据脚本、日志、JSON 读数：`scratch/audit-evidence/`（gitignored，不入 L1 真源）。
- 本文每条结论给「通过 / 不通过 / 部分通过 / 未判定 + 可复现命令或文件:行 + 读数 + 严重级」。
- 严重级定义：**P0**＝可致错误结构结论、越权写/读、包内泄密或可被利用的漏洞；**P1**＝交付义务缺失、授权/来源链断裂、关键校验缺口；**P2**＝健壮性、可维护性、一致性瑕疵，不影响当前结构结论正确性。

### 0.1 基线门读数（审计起点）

| 门 | 命令 | rc | 证据 |
|---|---|---|---|
| 八字质量门 | `python bazi/dev_tools/check.py` | 0 | `scratch/audit-evidence/bazi_check_baseline.log`（尾行「八字科质量门通过」） |
| 六爻质量门 | `python liuyao/dev_tools/check.py` | 0 | `scratch/audit-evidence/liuyao_check_baseline.log`（尾行「质量门全部通过（或不低于基线）」） |
| 内核同源 | `python kernel/sync_kernel.py --check` | 0 | `sync_kernel_check.log`：liuyao 19 文件／bazi 17 文件与 kernel 逐字节一致，变体 4 个在册 |
| 门禁同源 | `python devkit/sync_devkit.py --check` | 0 | `sync_devkit_check.log`：12 个共享件逐字节一致 |
| 全仓 pytest | `python -m pytest -q` | 1 | `pytest_baseline.log`：4 个顶层失败 + 1 个嵌套失败，明细见 §0.2 |

### 0.2 基线既有失败（未提交工作树导致 / 环境导致，非本轮新发现缺陷）

| # | 失败项 | 归因 | 证据 |
|---|---|---|---|
| B1 | `bridge_test.py::test_main_style_module[bazi/tests/rules_readonly_test.py]` | 新规则 JSON（`data/rules/divergences.json`、`schools.json`）未被 git 跟踪，克隆/账台读不到 | `pytest_baseline.log` |
| B2 | `bridge_test.py::test_main_style_module[bazi/tests/data_tracking_test.py]` | 同上，未跟踪文件 | 同上 |
| B3 | `bridge_test.py::test_main_style_module[bazi/tests/bridge_untracked_ledger_test.py]` | 同上 | 同上 |
| B4 | `subject_pytest_test.py::test_liuyao_subject_in_subprocess` | 包装六爻子进程失败（六爻子进程内 60 passed / 1 failed，见 B5） | 同上 |
| B5 | `liuyao/tests/divergence_registry_test.py::test_adjudications_semantic_unchanged_after_patch` | 测试内裸调 `git show`，PATH 无 git → `FileNotFoundError: [WinError 2]`；**可移植性缺口**（P2，见缺口 G9） | 同上 |

> 另据交付说明，基线既有红还包括：7 条候选池复验、`book_coverage --reconcile` 19 项不符、`readout_ledger --selftest` QUICK_SKIP 孤儿 id；本轮未对这三项逐条复跑，沿用基线口径，列入未判定项 §7。

---

## 1. 域一 · 架构真源

### 1.1 重复表 / 重复算法

**结论：通过（无第二份取值不符的真源表）。**

| 检查 | 命令 / 方法 | 读数 | 严重级 |
|---|---|---|---|
| 内核生成物与 `kernel/` 逐字节一致 | `python kernel/sync_kernel.py --check` | rc=0；liuyao 19 文件、bazi 17 文件逐字节一致；4 个在册变体 | — |
| 门禁共享件与 `devkit/shared/` 逐字节一致 | `python devkit/sync_devkit.py --check` | rc=0；12 个共享件一致，gate_ids 门号登记两科逐项同源 | — |
| 天干/地支副本取值比对 | `python scratch/audit-evidence/scan_tables.py` | 天干副本 18 处、地支副本 26 处，取值**全部等于** canonical（`kernel/yishu_core/common/ganzhi_calendar.py`），0 处不符 | — |
| 是否存在第二份纳音/藏干/六合/三合字面量 | `scan_arch.py`、`scan_tables.py`（AST + 正则） | 非 core 目录无第二份 `NAYIN`/`CANG_GAN`/`LIUHE`/`SAN_HE` 手抄字面量；`chain_tables.py`/`chart_tables.py` 中的同名标识为 core 导入别名或 `dict()` 浅拷贝，非手抄表 | — |

证据：`scan_tables.log`、`scan_arch.log`。

### 1.2 死代码（无引用脚本 / 函数）

**结论：部分通过；目标面内无零引用脚本，2 个 scratch 遗留解析失败件待裁（P2）。**

| 检查 | 方法 | 读数 | 严重级 |
|---|---|---|---|
| `devkit/*.py`、`bazi/scripts/*.py`、`liuyao/scripts/*.py` 引用统计 | `scan_deadcode.py`（AST 解析 import + 路径引用） | 目标文件**无确认零引用脚本**；`pattern.py`、`render.py`、`build_release.py` 等为路径调用入口（无 import 属正常 CLI/构建入口），不计死代码。扫描器 ref 列空的 6 个脚本（`advice_framework`、`engine_calendar`、`engine_chart`、`narrative_assembly`、`util`、`yilin_buyi_maps`）经人工 grep 复核均被 `liuyao/engine/_core.py` 或同级脚本引用，属扫描器相对导入 / 包内别名解析盲区，**非死代码** | — |
| 解析失败件 | `scan_arch.py` | `bazi/scratch/_fix700d.py`、`bazi/scratch/_reg697.py` 语法解析失败；位于 gitignored `scratch/`，属遗留临时件，**疑似死代码，待裁** | P2（G1） |

> 注：本轮只对脚本文件做了引用统计，未对函数级私有函数做可达性分析；函数级死代码列入未判定项。

### 1.3 循环依赖 / 禁边方向

**结论：通过。**

| 检查 | 命令 / 方法 | 读数 | 严重级 |
|---|---|---|---|
| 两科跨科 import | `scan_arch.py` AST 扫描 | 跨科 import **0**；两科零 import 耦合 | — |
| 禁边方向（`engine → scripts → eval` 反向、跨科写） | `scan_arch.py` + 静态扫描 | 禁边命中 **0**（除 §1.2 两个 scratch 解析失败件） | — |
| 案例库隔离（交付路径不得触达 `data/cases`） | `python <科>/dev_tools/check_case_isolation.py` | 两科 rc=0；bazi 32 模块、liuyao 75 模块，0 处触达案例库（物理隔离档；`case_isolation_bazi.log`、`case_isolation_liuyao.log`） | — |
| 层边界契约 | `python <科>/dev_tools/check_layer_contract.py` | 两科 rc=0；门内含 `CONTRACT.md §四` ↔ JSON 同步核对 | — |

### 1.4 契约漂移（CONTRACT ↔ JSON ↔ api_spec ↔ 实际 CLI 输出键）

**结论：通过；实际键面零越界、零缺 required。**

实跑四段链取键集，与两科 `layer_contract.json` 白名单逐项比对（`contract_diff.py`，日志 `contract_diff.log`）：

| 科 / 段 | 实际键 / 白名单 | 越界 | 缺 required | 嵌套键核对 |
|---|---|---|---|---|
| bazi chart | 10 / 10 | 0 | 0 | — |
| bazi analyze | 32 / 32（当时 29 / 29，797–803 批口径） | 0 | 0 | conclusion 27/27、xiang 4/4 |
| liuyao chart | 7 / 7 | 0 | 0 | — |
| liuyao analyze | 19 / 19（当时 16 / 16，797–803 批口径） | 0 | 0 | conclusion 12/12、xiang 10/10、thinking_chain 7/7；trigram_interpretation 实际 25 / 白名单 35（可选键未全出，越界 0） |

- 808 批扩面 +3 键：`warnings`／`rule_set_version`／`lineage`（两科 analyze 顶层工程元数据键，chart 段不加）；
  上表 29／16 为 797–803 批当时口径，现口径 32／19（814 批复跑：八字 analyze 32 键、六爻 analyze 19 键，
  与两科 `layer_contract.json` 白名单逐项零越界、零缺 required）。
- CLI 旗标与两科 `references/api_spec.md` 核对一致（`contract_diff.py` 旗标比对段）。
- `profile` 新增键：已在白名单内，analyze JSON 实际携带 `profile` 块（`scratch/audit-evidence/run/bazi_analyze.json`、`ly_analyze.json`）。

---

## 2. 域二 · 测试有效性（变异 + 异常 + 属性）

### 2.1 变异测试（13 个变异，临时副本注入，真仓未改一行）

**结论：部分通过；13 变异中 8 个被抓、5 个无人抓。**

方法：仓库复制到 `%TEMP%\yi-mut-<时间戳>` 注入故障，逐变异跑对应测试 oracle（`pytest` / main() 式脚本 / 门禁三类），记录判红与否；脚本 `mutation_harness.py`，读数 `mutation_results.json`；M7 初轮 harness 误判，复测 `repro_m7.py` / `repro_m7.json` 纠正。

| 变异 | 注入点 | oracle | 判红测试 | rc | 抓到？ | 严重级 |
|---|---|---|---|---|---|---|
| M1 | 天干顺序错位（甲↔乙互换） | 书文对账脚本 | 无 | 0 | **否** | P2（G2） |
| M13 | 地支顺序错位（子↔丑互换） | 书文对账脚本 | 无 | 0 | **否** | P2（G2） |
| M2 | 纳音表一格改名（海中金→海木金） | `nayin_couplets_test.py` | L181 纳音名不符 | 1 | 是 | — |
| M3 | 十神映射错位（比肩/劫财互换） | `relations_shishen_test`、`canggan_shishen_test.py` | 24 + 57 项不合 | 1 | 是 | — |
| M4 | default_profile 指向非默认口径 | `profile_selection_test.py` | 5 用例失败 | 1 | 是 | — |
| M5 | analyze 透传 `input_status` 兜底被删 | `input_contract_test.py` | `KeyError: unavailable_outputs` | 1 | 是 | — |
| M6 | profile 拒绝口径 rc=2 → rc=0 | `profile_selection_test.py` | 2 用例断言失败 | 1 | 是 | — |
| M7 | analyze 输出键 `profile` → `profile_meta` | 层契约门 + `profile_selection_test` | 门：`profile_meta 不在契约白名单内`（3 夹具全红）；测试：`KeyError: 'profile'` | 1 | 是（复测纠正初轮误报） | — |
| M8 | 案例 expected 一位天干被改（MP052 年柱丙→丁） | `check_case_pillars.py` | 无（该门只读 note/pillars_raw 与内核反算，**不读 `expected.pillars`**） | 0 | **否** | P2（G3） |
| M9 | `render --view` 默认值被改（None→audit） | `report_views_test.py` | 无（单测不校验 `--view` 默认值） | 0 | **否** | P2（G4） |
| M10 | devkit manifest 共享件清单删一条 | `sync_devkit.py --check` | `shared/ 里多出未登记文件 check_house_conventions.py` | 1 | 是 | — |
| M11 | analyze 新增写仓根落盘点（绕过写点登记） | `write_sites_test.py` | 无（门只比对文件内桶字面量集合，新写操作行未被登记机制抓到） | 0 | **否** | P2（G5） |
| M12 | `schools.json` 出现两条 `is_default` | `check_divergence_registry.py` | `存在两个 is_default profile` | 1 | 是 | — |

**测试有效性缺口清单（无人抓的变异）**：

- **G2（M1/M13）**：现有书文对账脚本不比 core 干支序位字面量；干支全序若被交换，书文逐字引用仍在位，结构表却已错位。缺口：缺一个「core 干支序位 vs canonical 常量」的逐序位断言门。
- **G3（M8）**：`expected` 誊抄错误除评测对齐分下降外无静态门兜底；`check_case_pillars.py` 只对账书载四柱与内核反算，不校验 `expected.pillars` 誊抄值。缺口：expected 与书载四柱的静态一致性断言。
- **G4（M9）**：`report_views_test.py` 不校验 CLI `--view` 默认值；默认视图被改不会被抓。
- **G5（M11）**：写点登记门按文件内桶字面量集合比对，新增写操作行若未进 `WRITERS` 表不被发现。

### 2.2 异常输入矩阵（23 次实跑 / 21 个用例标签；交节、子时各拆前后两次）

**结论：部分通过；拒绝类 rc=2 且信息可行动，2 个六爻入参错误以 `ValueError` 栈回溯 rc=1 抛出（P2）。** 读数 `abnormal_matrix.json`：rc=0 共 10 次、rc=2 共 11 次、rc=1 共 2 次。

脚本 `abnormal_matrix.py`，读数 `abnormal_matrix.json`。

| 编号 | 输入 | rc | 错误信息是否可行动 | 备注 |
|---|---|---|---|---|
| BZ-01 | 只给日期（时辰未知） | 0 | — | unknown 路径，不产时柱；信息注明「时柱及依赖时柱的命宫、身宫、强弱、喜用不产出」 |
| BZ-02 | 日期 + 时段（待补参） | 2 | 是（列候选时支） | — |
| BZ-03 | 非法月日时刻 `1990-13-40 99:99` | 2 | 是（指出格式 `YYYY-MM-DD HH:MM`） | — |
| BZ-04 | 时区后缀 `+08:00` | 2 | 是（`unconverted data remains: +08:00`） | — |
| BZ-05 | 合法闰日 2024-02-29 | 0 | — | — |
| BZ-06 | 非法闰日 1900-02-29 | 2 | 是（`day is out of range for month`） | — |
| BZ-07a/b | 立春前 / 后 1 分钟（04:01 / 04:03） | 0 | — | 月柱按交节边界记 |
| BZ-08a/b | 子时 23:00 / 00:00 | 0 | — | — |
| BZ-09 | `--calendar lunar` | 2 | 是（说明农历属阶段 D 立项，当前仅公历） | — |
| BZ-10 | 未知旗标 `--foo x` | 2 | 是（`unrecognized arguments: --foo x`，argparse） | — |
| BZ-11 | 重复 `--gender`（男/女） | 0 | — | argparse 末值生效；未报错（行为记录，P2 待裁 G6） |
| BZ-12 | 空字符串时刻 | 2 | 是（提示用 `--date`） | — |
| BZ-13 | 超长问题串（10000 字） | 0 | — | 未截断/未报错 |
| BZ-14 | emoji 问题 `占病🤒📊` | 0 | — | — |
| BZ-15 | 负数年份 `-1000-01-01` | 2 | 是（格式不匹配） | — |
| BZ-16 | 极大年份 `99999-01-01` | 2 | 是（格式不匹配） | — |
| BZ-17 | 无参调用（工作树） | 2 | 是（提示 `--datetime`/`--date`） | 注意：HEAD 基线无参 rc=0 输出默认盘（见 §5.6 基线漂移） |
| LY-01 | 爻值数量不足（`7,8,9`） | **1** | 错误文案本身指明所需爻值格式，但以 `ValueError` 栈回溯抛出、rc=1，未走干净 rc=2 退出 | P2（G7） |
| LY-02 | 数字起卦缺 `--numbers` | **1** | 同上：文案指明需 `--numbers "a,b,c"`，但栈回溯 rc=1 | P2（G7） |
| LY-03 | seed 非整数 `abc` | 2 | 是（argparse `invalid int value`） | — |
| LY-04 | 空问题 | 0 | — | — |

### 2.3 属性测试（确定性 / 等价写法）

**结论：通过。**

脚本 `property_check.py`，读数 `property_check.log`：

| 检查 | 结果 |
|---|---|
| 八字 chart 同一输入重复 5 次 | 逐字节一致（不同快照数=1） |
| 六爻 coin(seed=42) 重复 5 次 | 逐字节一致 |
| 等价写法 `--datetime 08:00` ≡ `--date` + `--hour-branch 辰` | 四柱一致 |
| 同一 datetime 两次调用 | 四柱一致 |

---

## 3. 域三 · 数据与书证

### 3.1 样本自洽（expected ↔ 书源逐字引文）

**结论：通过。**

| 检查 | 命令 | 读数 | 严重级 |
|---|---|---|---|
| 书证引文逐字回验（两科） | `bazi/dev_tools/check_source_readings.py`、`liuyao/dev_tools/check_source_readings.py` | 两科 rc=0；0 条判红（`source_readings_bazi.log`：796 可验 / 789 逐字命中 / 301 NOTE；`source_readings_liuyao.log`：1093 指针 / 1034 可验 / 1010 命中 / 61 NOTE；未命中条目均为短引文 / 回指豁免 / 归一化等价，门内不判红） | — |
| 六爻案例自洽 | `liuyao/dev_tools/check_case_selfconsistency.py` | rc=0；151 例有书文可判，46 例不计入（`case_selfconsistency.log`） | — |
| 八字书载四柱对账 | `bazi/dev_tools/check_case_pillars.py` | 合计 667 例；174 例书载四柱与内核反算一致，119 例无书载不计入；0 条判红（`case_pillars.log`） | — |

> 局限：`check_case_pillars.py` 不校验 `expected.pillars` 誊抄值，见缺口 G3（M8）。

### 3.2 注册面（divergences / schools）

**结论：通过；门自带 10 条内存负例全部判红。**

| 检查 | 命令 | 读数 | 严重级 |
|---|---|---|---|
| 注册面一致性 | `python devkit/check_divergence_registry.py` | rc=0：ID 唯一、别名可解析、书证可回验、kind 合法、默认口径唯一、profile 不混用、无跨科误用、字段在契约白名单、文档/测试四方一致（`divergence_gate.log`） | — |
| 负例自证 | `check_divergence_registry.py --selftest` | 10 条内存负例全判红：重复 id、悬空别名、未登记 decision、双默认、跨科前缀、anchor 失配、非法 kind、越界字段、裁决复制、未实现 profile 混用（`divergence_selftest.log`） | — |
| evidence 锚点抽样 20 条 | `evidence_sample.py`（`evidence_sample.json`） | 全仓 evidence 114 条；朴素子串比对 **12 命中 / 8 未命中**；未命中 8 条均为六爻，系标点 / 制表符 / 繁简归一差异（门内归一化回验全绿）。该 8 条在 §7 标「未判定（朴素比对失真）」，**不记为书证缺陷** | — |

注册面规模（工作树）：bazi 26 条 divergence / 5 profile（implemented 仅 `bazi.profile.engine_default`，4 registered）；liuyao 35 条 divergence / 5 profile。

### 3.3 案例隔离

**结论：通过。**

- `check_case_isolation.py` 两科 rc=0（物理隔离档：`eval/` 实现存在 + `scripts/` 零白名单；`case_isolation_bazi.log`、`case_isolation_liuyao.log`）。
- 静态扫描交付路径（`scripts/`、`engine/`、`core/`）：0 处 import / 读取 `data/cases`。

---

## 4. 域四 · 输出契约

### 4.1 字段来源与缺失语义

**结论：通过（抽查 6 键均可指回来源；未知时间不造时柱/喜用）。**

| 顶层键 | 来源类别 | 证据 |
|---|---|---|
| `pillars` | 内核算法（干支历换算） | `bazi/scripts/chart.py` → core `ganzhi_calendar`；BZ-01 unknown 路径无 hour 柱 |
| `birth` | 输入回显（CLI 入参归一） | `chart.py` `_build_from_gzs` 的 birth 块 |
| `strength` | 算法（`bazi_factors.strength`） | `bazi/scripts/bazi_factors/strength.py` |
| `conclusion.verdicts` | 算法标签 + `data/verdicts.json` 断语册 | `data/verdicts.json`（格局提纲/顺逆/引文）；AGENTS §三 断语不进代码 |
| `xiang.basis` | 必填书证 / 内核出处 | 六爻 `check_xiang.basis_problems` 校验非空（§4.3） |
| `profile` | 注册面默认值（`schools.json` 选择） | `liuyao/scripts/analyze.py:45` 读 `_SCHOOLS_PATH`；未登记 id / registered 未实现被显式选用均 rc=2，不回落、不混用 |

缺失语义：unknown 时间路径不产时柱，命宫/身宫/强弱/喜用不产出（BZ-01 实证，信息显式列出 `unavailable_outputs`）。

### 4.2 人类 / 机器视图一致性

**结论：部分通过；事实层一致，但所选 profile 口径未在人类视图呈现（P2）。**

| 检查 | 读数 | 严重级 |
|---|---|---|
| 八字 summary/evidence/audit 三视图 ↔ analyze JSON | `render --view summary|evidence|audit` 均 rc=0；summary 事实（偏弱 / 正官格 / 喜用 印、比劫）与 JSON 一致（`run/bazi_render_*.md`、`bazi_analyze.json`） | — |
| 六爻三视图 ↔ analyze JSON | `run/ly_report.md` 事实与 JSON 一致 | — |
| profile 在三视图的呈现 | **JSON 两科均携带 `profile` 块**（bazi `bazi.profile.engine_default`、liuyao `liuyao.profile.zengshan_yelhe`）；人类视图侧：所选 profile id 在 summary/evidence/audit/六爻报告 **0 处**出现；字面 `profile` 仅八字 audit 视图表头 `| profile | 解释 |` 1 处；视图中其余「口径」字样均为判词口径描述（引擎口径/扶抑口径/子时口径），非所选 profile 标识（`run/` 四份报告 `Select-String` 复核） | P2（G8） |

> 契约现状：`CONTRACT.md §四` 未强制视图必须渲染所选 profile 口径；此为一致性缺口，不是事实错误。

### 4.3 负例能力（三类坏输出能否被抓）

**结论：通过；三类坏输出均有门 / 校验函数抓出，正例不误伤。** 探针 `negative_probe.py`（`negative_probe.log`）。

| 坏输出类 | 探针构造 | 抓到？ | 校验点 |
|---|---|---|---|
| 结构外事实（越界新增键） | analyze 键改名 `profile_meta` | 是 | 层契约门 rc=1：`profile_meta 不在契约白名单内`（`repro_m7.json`，3 夹具全红） |
| 漏标未知（unknown 盘带回时柱 + 12:00 占位） | 手工构造 chart dict | 是 | `input_normalize.consistency_problems` 抓 3 条：不得出现时柱 / datetime 不得带时刻 / 不得用 12:00 占位；正例不误伤 |
| 来源丢失（象目缺 basis） | 手工构造象块 `guaci.basis=""` | 是 | 六爻 `check_xiang.basis_problems` 抓 `象目 guaci 缺 basis（探针·缺basis）——无出处的象目不得产出`；带 basis 正例不误伤（`negative_probe_xiang.json`，探针脚本 `negative_probe_xiang.py`） |

---

## 5. 域五 · 发布与安装

### 5.1 干净克隆 / 干净 venv 首跑

**结论：通过（仅验证 HEAD 基线；未跟踪新规则文件不在克隆内）。**

| 步骤 | 命令 / 方法 | 读数 | 严重级 |
|---|---|---|---|
| 干净 worktree | `git worktree add <temp> HEAD` | HEAD 跟踪 899 文件（`git ls-tree -r HEAD --name-only` 计数），worktree rc=0 | — |
| 干净 venv | `python -m venv .venv`（无第三方运行时依赖，未 pip install） | Python 3.13.18 | — |
| 八字首跑链 | `chart.py → analyze.py → narrate.py → render.py`（`clone_bazi_chain.ps1`） | 4 步全部 rc=0（`clone_bazi_chain.log`） | — |
| 六爻首跑链 | `cd liuyao` 后 `chart.py → analyze.py → render.py`（`clone_matrix.ps1`） | 3 步全部 rc=0（`clone_matrix.log`） | — |

> **基线限制**：worktree 只含 HEAD 已提交文件；工作树未跟踪的 `divergences.json`、`schools.json`、新测试等不在克隆内，其在干净环境的首跑表现**未判定**（§7）。README 首跑七段命令只依赖源码，克隆后即可跑；质量门需在 git 工作树内运行（house 规矩门读 `.git`）。

### 5.2 离线安装 / 运行自足性

**结论：通过；运行时仅依赖 Python 标准库。**

| 检查 | 读数 | 严重级 |
|---|---|---|
| 运行时第三方依赖 | `pyproject.toml` 无 `[project]` 运行依赖声明（pytest 仅为测试工具配置，非运行依赖）；AST 网络扫描仅 `fetch_siku_sanming.py`、`fetch_wikisource_cases.py`、`tianhou.py` 三个开发抓取件 import `urllib.request`，均在 `dev_tools/`，不进包 | — |
| 包内网络 / 抓取条目 | 两个 zip 内 `fetch|urllib|wget|http` 条目 **0** | — |
| 包内最小自检 | `manifest.json.minimal_selfcheck.ok = true`；bazi / liuyao 三段链 rc 均为 0 | — |
| `data/sources` 不在包内的后果 | 排除面含 `data/sources/`；运行链不读取底本原始件，包内 chart/analyze/render 可离线跑；**书证回验类门禁无法在包内离线运行**（设计如此，底本体量大、供回验用） | — |

### 5.3 dist 可复现性

**结论：通过；同 revision 两次构建字节级相同。**

| 检查 | 命令 / 读数 | 严重级 |
|---|---|---|
| 同输入两次构建 | `build_release.py --subject both --revision f4bf53c… --source-date 2026-11-20T00:00:00Z` 分别输出两个独立临时目录（首轮 `build_a.log`/`build_b.log`；本轮复测 `build_verify.log` + `yi-rel-a2`/`yi-rel-b2`），均 rc=0 | — |
| zip / manifest 哈希比对 | 本轮复测：`bazi-skill.zip`、`liuyao-skill.zip`、`manifest.json` 两次 sha256 **全等**（`release_verify.json` 同目录两次构建对拍）。可复现口径＝**同 revision + 固定 source-date + 同一工作树状态**；工作树源码改动后哈希随之变化，不要求跨编辑稳定 | — |
| manifest 文件数 ↔ 包内实际 | manifest `files[]` 361 条；bazi 230 记录 + 1 `.yi-package.json` meta = zip 231 条目；liuyao 131 + 1 meta = 132 条目；meta 由 `packages[]` 引用，不在 `files[]`（`release_verify.json.zip_entry_counts`） | — |
| 包内文件 sha256/bytes 对拍 | 361 条记录全量对拍包内落盘文件，`hash_bytes_mismatch_count=0`、`missing_count=0`（`release_verify.py` → `release_verify.json`） | — |
| 排除面穿透 | `excluded_penetration_count=0`：`cases/cache/feedback/sources/scratch/logs/tests/dev_tools/eval/docs/expected*/pyc` 无一条穿透（`release_verify.json`） | — |
| 包内最小自检 | `minimal_selfcheck.ok=true`（`release_verify.json`）；构建器 `--selftest` 四条负例（篡改 revision／排除面穿透／时间戳顺序漂移／PII 命中）全部判红（`build_verify.log`） | — |

### 5.4 zip 路径穿越（zip slip）

**结论：G10 已修复（798 批／编排批次 801）；应用层独立路径校验落地，四类越界条目在 `--selftest` 负例⑤ 全被拦截，正常条目不误伤。**

探针 `zip_slip_probe.py`（`zip_slip_probe.json`）：构造含 `../evil_traversal.txt`、`../../evil_deep.txt`、`C:/Windows/evil_abs.txt`、`normal/inside.txt` 的恶意 zip，走与 `build_release.py:603` 相同的 `zipfile.extractall` 解压到临时目录。

| 检查 | 读数 | 严重级 |
|---|---|---|
| 是否抛错 | `extractall` 未抛错（Python 3.13.18 stdlib 归一化穿越段与盘符） | — |
| 是否有文件逃逸目标目录 | `escaped = []`；落盘为 `extract/evil_traversal.txt`、`extract/evil_deep.txt`、`extract/Windows/evil_abs.txt`，未越出解压根 | — |
| 应用层独立校验 | **已修（G10，798 批／编排 801）**：`validate_archive_members`（`devkit/build_release.py:413-441`）拒绝前导 `/`、`\` 与 Windows 盘符、拒绝任何 `..` 段，规范化落点必须 `is_relative_to` 解压根；`safe_extractall`（:444-452）发现越界条目即拒绝解压；`--selftest` 负例⑤（:848-867）构造 `../`、深层 `..`、盘符恶意 zip，3 条越界全判红、`normal/inside.txt` 未误伤。证据探针 `docs/evidence/zip_slip_probe.py` | 已修（G10） |
| manifest 完整性 | `check_revision_integrity` 校验 manifest 记录、文件名、包内 `.yi-package.json` 三处 revision 同源；篡改 revision 由 `--selftest` 负例判红 | — |

### 5.5 workspace 不泄漏 / 运行产物不回流 L1

**结论：通过；L1 根残留旧产物登记为已知旧态，口径统一为「登记待裁、未清理」（G11）。**

| 检查 | 读数 | 严重级 |
|---|---|---|
| workspace/skills 副本穿透 | 递归扫描 `cases/sources/tests/dev_tools/eval/docs/cache/feedback` 目录 **0** 命中 | — |
| workspace 个人信息 | `config/local.json` 仅含 skills_dir / default_profile / timezone / 目录名，无姓名/电话/邮箱；`out/` 报告抽查无 PII | — |
| git 跟踪面 | `git ls-files dist workspace outputs scratch` **0**（均 gitignore） | — |
| L1 根残留运行产物 | `outputs/release/` 旧发布件 3 个（两 zip + manifest，gitignored 未跟踪）；根目录 `scratch_root_pytest.log`、`.pytest_cache/`。**G11 口径：登记待裁、未清理**——门禁与脚本不删除、不迁移，是否清理由 owner 手动决定；归属说明见 `docs/ARCHITECTURE-THREE-LAYERS.md` §八「L1 根已知旧态与归属（不自动清理）」，不属该随门禁清扫的脏文件 | 登记待裁（G11） |

### 5.6 Windows/Linux 路径与编码

**结论：部分通过；中文/空格路径正常，只读目录写出走栈回溯；Ctrl+C 未判定。**

| 检查 | 读数 | 严重级 |
|---|---|---|
| 中文路径输出 | `scratch/中文目录/盘.json` rc=0 | — |
| 空格路径输出 | `scratch/space dir/盘.json` rc=0 | — |
| 无参调用 | 工作树 rc=2（可行动提示）；**HEAD 基线 worktree 无参 rc=0** 输出默认边界盘——无参兜底行为在未提交工作树中已收紧，属基线漂移，提交后基线差异需在 CHANGELOG 注明 | P2（G12） |
| 只读目录写出 | ACL deny Write 后 `chart.py -o <只读>/盘.json`：`PermissionError: [Errno 13]` 栈回溯，**rc=1**，无干净 rc=2 提示 | P2（G7 同类） |
| Ctrl+C 中断 | 未判定：需交互式 TTY，本轮非交互环境无法可靠复现中断信号与残留文件（§7） | 未判定 |
| 跨平台路径 | 代码按学科根 / 显式参数解析，未见硬编码本机家目录（示例写法 `C:\Users\__name__\proj`）；本轮未在 Linux 实跑（环境仅 Windows） | 未判定（§7） |

---

## 6. 域六 · 安全隐私

### 6.1 路径注入 / 任意写

**结论：部分通过（P2）；`-o` 无运行时路径白名单，三层边界靠静态登记门兜底。**

- `bazi/scripts/chart.py:248-252`：`_write_json` 对 `out: Path | None` 直接 `out.parent.mkdir(parents=True, exist_ok=True)` + `write_text`，**无边界校验**；传入绝对路径或 `../` 相对路径会按参数落盘。
- 风险定性：CLI 工具由调用方指定输出位置属常规设计；本仓三层「产物只落 workspace」边界由 `write_sites_test.py` 等静态登记门与目录约定兜底，**不是运行时沙箱**。
- 严重级：P2（G5 相关；若未来把 CLI 暴露给不可信输入面，需补输出根白名单）。

### 6.2 zip slip

见 §5.4。G10 已于 798 批（编排 801）落地应用层校验：`validate_archive_members`／`safe_extractall` 拒绝前导符、盘符、`..` 段与逃逸落点，`--selftest` 负例⑤ 穿越条目全红。

### 6.3 命令注入

**结论：通过；无 `shell=True`、无 `os.system`、无 `eval/exec/pickle.loads`。**

AST 扫描 `security_scan.py`（`security_scan.json`）：

| 危险面 | 命中 | 复核 |
|---|---|---|
| `subprocess(..., shell=True)` | 0 | — |
| `os.system` | 0 | — |
| 真实 `eval(` / `exec(` / `pickle.loads` | 0 | 扫描器 `eval_exec`/`pickle` 桶的原始子串命中经抽样复核均为 `json.loads` / `re.compile`（`analyze.py:27`、`narrate.py:22`、`gate_kit.py:76`、`stable_write.py:37`、`evaluate.py:104/700` 等），非反序列化危险调用；另用精确正则 `\beval\(|\bexec\(|import pickle|pickle\.loads|os\.system|shell=True` 全仓复核 **0 命中** |
| `subprocess` argv 形态 | 绝大多数为 `List`；少量 `Name`/`BinOp` 为事先组装好的 argv 列表变量，未见字符串拼接命令 | — |
| 网络调用 | 仅 3 个 `dev_tools/` 抓取件 `import urllib.request`，不进运行链、不进包 | — |

### 6.4 引用资料的 prompt injection

**结论：通过；未发现动作型指令文本。**

- 扫描面：两科 `references/**`、`data/sources/**` 共 930 个文本文件；正则覆盖「忽略之前指令 / 你必须直接执行 / 调用工具 / system prompt / 导出全部案例 / 跳过门禁」等动作型句式。
- 命中：**0**（`pii_scan.json`，`injective_count=0`）。
- 处置建议：书证只读回验、不进入 agent 指令解析链；未来若把 `references/` 内容直接拼进 LLM 上下文，仍应按不可信文本处理。

### 6.5 secrets / 个人数据

**结论：通过；扫描命中均为探针夹具或误报，包内无真实 PII。**

`pii_scan.py`（`pii_scan.json`，930 文件）：

| 类别 | 命中 | 复核结论 |
|---|---|---|
| 手机号 | 1 | `devkit/build_release.py:714` 自检探针夹具 `13812345678`（负例④故意注入验证 PII 扫描判红），非真实号码 |
| 身份证号 | 1 | `outputs/release/manifest.json:373` 命中的是 64 位 sha256 十六进制串中的数字子串，**误报** |
| 邮箱 / 私钥 | 0 / 0 | — |
| AK/SK/token | 138 处 | 抽样复核均为编程通用词（循环变量 `token`、JSON 字段名 `token`），非密钥；**误报** |
| 包内 PII 复查 | 两 zip 内无真实手机号 / 身份证 / 邮箱；`dist_pii` 列出的 10 条 `aksk` 命中与仓内同因，均为通用词 `token` 误报（README/SKILL/脚本变量名），非密钥 | — |

---

## 7. 域七 · 性能稳定（仅工程性能，不表述预测能力）

**结论：通过；冷启动亚秒级，批跑无错误、无堆泄漏迹象，复跑无 git 副作用。**

> 以下均为工程耗时 / 内存读数，衡量引擎运行效率，**不代表任何预测命中率**。

| 指标 | 读数 | 证据 |
|---|---|---|
| 冷启动（全新子进程 import + chart）· 八字 | 0.250 / 0.261 / 0.266 s（3 次），rc=0 | `coldstart.json` |
| 冷启动 · 六爻 | 0.324 / 0.341 / 0.347 s（3 次），rc=0 | `coldstart.json` |
| 批跑 · 八字全量 | **359 例，11.03 s，堆峰 28.36 MB，0 错误** | `perf_bazi.json`（`perf_runner.py`，tracemalloc） |
| 批跑 · 六爻全量 | **441 例，56.38 s，堆峰 13.52 MB，0 错误** | `perf_liuyao.json` |
| 最大 references 文件读取 | `liuyao_closed_levers.md` 208 620 B / 103 600 字，读取 0.0025 s | `coldstart.json` |
| 复跑副作用 | 八字批跑第二遍前后 `git status --porcelain` 均 71 条，`Compare-Object` 为空；无新增 / 改写跟踪文件 | `gitstatus_before.txt` / `gitstatus_after.txt` |

> 口径备注：堆峰为 `tracemalloc` 统计的 Python 堆分配，**非进程 RSS 峰值**（环境无 psutil）；六爻批跑耗时显著高于八字，与 chain_assembly/effects/timing 等大体量模块有关，本轮未做逐函数 profiling。

---

## 8. 域八 · 可维护性 / 可读性

### 8.1 新用户首跑卡点

**结论：通过（README 七段命令可跑通）。**

- 干净 venv 下八字 4 步、六爻 3 步全部 rc=0（§5.1）。
- 六爻需先 `cd liuyao`，README 已注明；产物落 `scratch/`。
- 卡点记录：除 §5.6 基线漂移与 §8.4 一处脚本缺 argparse 外，未遇文档命令无法执行的卡点。

### 8.2 断语反查源表 / 书证的步数

**结论：通过；约 3 跳可从渲染断语回指到底本行号与哈希。**

链路：渲染断语（`narrate.py` / `render.py`）→ `data/verdicts.json`（断语册 + locator `源Lxxxx`）→ `data/sources/*.dz.txt` 对应行 → `*.provenance.json`（url / fetched / sha256 / 逐卷哈希）。抽样：`bazi/data/verdicts.json`「格局提纲/顺逆/成败引文」带 locator，由 `check_verdict_text.py` 逐字回验。

### 8.3 SKILL 胖瘦

**结论：部分通过；六爻 SKILL 偏肥（P2）。**

| 文件 | 字符数（含空白） | 行数 |
|---|---|---|
| `bazi/SKILL.md` | 5 360 | 154 |
| `liuyao/SKILL.md` | 15 256 | 459 |
| `README.md` | 3 453 | 100 |
| `CONTRACT.md` | 12 671 | 277 |
| `AGENTS.md` | 10 279 | 241 |

- 六爻 SKILL 459 行 / 15.3k 字符，必读步数与体量偏大；是否应拆分 references 未在本轮判定。

### 8.4 文档命令真实性（`--help` 实测）

**结论：审计时点部分通过；G15 已修复——八字 `xiang.py` 于 800 批（编排 803）落地 argparse，`--help` 复核 rc=0。注意：G15 仅指八字 xiang；六爻 xiang 的演示语义仍待裁，未写成已修。**

`help_matrix.py`（`help_matrix.json`）：对 bazi 7 个、liuyao 30 个脚本实跑 `--help`。

| 结果 | 数量 | 明细 |
|---|---|---|
| rc=0（含库模块空 help 输出） | 36 | 四段 CLI（chart/analyze/narrate/render）两科均 rc=0 且带用法描述 |
| rc≠0（审计时点） | 1（**已修 G15**） | `bazi/scripts/xiang.py` 审计时点无 argparse，`--help` 被当日期解析 → `ValueError: time data '--help'`；800 批（编排 803）落地 argparse，2026-11-21 复核 `python bazi/scripts/xiang.py --help` rc=0。六爻 xiang 演示语义待裁，不在本项内 |

### 8.5 注释 ↔ 实现一致性

**结论：未判定。** 本轮未执行 10 处行内注释与实现的人工逐句比对；现有静态门（`check_doc_refs`、`check_rule_registry`、`check_source_readings`）覆盖文档指针与规则出处一致性，**不覆盖行内注释措辞**。补判定所需：抽 10 个运行时函数，核对注释描述的输入/输出/引用符号与实现一致。

### 8.6 错误信息可行动性

**结论：部分通过；拒绝类信息指向补什么参数，2 个六爻入参错误走栈回溯（P2）。**

- 可行动样本：BZ-03 指出格式、BZ-04 指出残留时区串、BZ-09 说明农历未立项、BZ-12 提示改用 `--date`、LY-03 指出 seed 需整数。
- 退出码形态不规范：LY-01（爻值不足）、LY-02（缺 numbers）的错误文案已指明所需参数，但以 `ValueError` 栈回溯 rc=1 抛出，未转成 rc=2 的干净退出（G7）。

---

## 9. 域九 · 许可与来源

### 9.1 代码许可

**结论：通过；根目录 MIT LICENSE。**

- `LICENSE`：MIT License，Copyright (c) 2026 Yi contributors。
- 第三方代码：`docs/GITHUB-BENCHMARK-2026-11-20.md` 记录外部候选仅做概念借鉴，**表值 / 断语 / 卦例不搬**；运行时无 `sxtwl`、`lunar-python` 等外部历法库依赖（§5.2、§6.3 佐证）。本轮未在代码头注释发现第三方代码署名块。

### 9.2 内嵌书证 / 数据表来源与许可

**结论：G13 登记门已落地（798 批／编排 801）；39 份 provenance 一源一行核对，declared 10／unknown 29。unknown 29 份因上游无许可文本如实保留 unknown，不伪造成合规；该批转录本属发布排除面，不随包分发。**

| 项 | 读数 | 严重级 |
|---|---|---|
| provenance 总数 | 39 份（全部 git 跟踪；`provenance_license.json`） | — |
| 来源渠道 | 维基文库 10 份、`github.com/garychowcmu/daizhigev20`（殆知阁 v2.0）29 份；0 份渠道留空（含两份旧 schema 用 `source`/`api` 字段） | — |
| 显式 `license` 字段 | **已修（G13，798 批／编排 801）**：`devkit/check_source_licenses.py` 逐源核对 declared/unknown 状态与字段齐备性，登记表见 `docs/SOURCE-LICENSES.md` 人读表＋文末机读块；2026-11-21 实跑 `python devkit/check_source_licenses.py` rc=0：declared 10（维基文库转录，站点标注 CC BY-SA 4.0）／unknown 29 | 已修（G13）；unknown 29 待上游授权 |
| 殆知阁转录本许可 | 29 份 provenance 记仓库 url、路径、抓取时刻、sha256、统计；许可状态如实登记 **unknown**（上游 GitHub API `/license` 404、根目录无 LICENSE/COPYING/NOTICE、README 未声明条款），判定所需条件写入机读块 note；未伪造成合规，转录本属排除面不随包分发（U6 未判定项不变） | 已登记 unknown（G13） |
| 来源链可追溯 | 在册件带 `url/pages/fetched/sha256/stats(eol/chars/lines/ganzhi_pairs/headings)`；1 份早期抓取 `huozhulin.provenance.json` 的 `fetched` 如实标「未知（早期抓取未写 provenance；2026-10-01 补写本文件）」，未编造 | — |
| 公有领域定性 | 古籍原作均为清代及以前，本体公有领域；**转录本的编排/句读权益不等于公有领域**，对外分发前须按各渠道条款核对署名义务 | — |

### 9.3 分发包许可 / NOTICE

**结论：G14 已修复（798 批／编排 801）；两包各随附 LICENSE／NOTICE.md，包内件与根目录逐字节一致。**

- 2026-11-21 复核：`dist/manifest.json` 与两 zip 实测含 `bazi-skill/LICENSE`、`bazi-skill/NOTICE.md`、`bazi-skill/references/bazi_generated_notice.md`、`liuyao-skill/LICENSE`、`liuyao-skill/NOTICE.md`；`bazi/tests/release_package_test.py` 包内法律件与清单对拍，798 批登记 2 passed。
- MIT 署名义务已在发布面落地：根 `LICENSE`／`NOTICE.md` 作为两包各一份副本入包（架构文档 §2 目录映射表）。
- 状态：已修（G14）。

---

## 10. 缺口清单（按严重级）

### P0

**本轮未发现 P0 项。**

### P1

| 编号 | 缺口 | 域 | 证据 / 复现 |
|---|---|---|---|
| G13 | **【已修·798 批／编排 801】** 书证许可登记门落地：39 份 provenance 一源一行核对 declared/unknown；declared 10（维基文库 CC BY-SA 4.0）／unknown 29（殆知阁转录本，上游无许可文本，如实保留、不伪造成合规，转录本属排除面不随包分发）。unknown 待上游明确授权后再改 declared（U6 未判定项不变） | 9 | `python devkit/check_source_licenses.py` rc=0（2026-11-21 实跑）；登记表 `docs/SOURCE-LICENSES.md`；探针 `docs/evidence/provenance_license.py` |
| G14 | **【已修·798 批／编排 801】** 分发包随附 LICENSE／NOTICE：根 `LICENSE`、`NOTICE.md` 作为两包各一份副本入包，包内件与根目录逐字节一致；bazi 包另含 `references/bazi_generated_notice.md` | 5 / 9 | `dist/manifest.json` 与两 zip 实测法律件清单（2026-11-21）；`bazi/tests/release_package_test.py` 2 passed；探针 `docs/evidence/release_verify.py` |

### P2

| 编号 | 缺口 | 域 | 证据 / 复现 |
|---|---|---|---|
| G1 | 两个 `bazi/scratch/` 遗留临时件解析失败，疑似死代码待裁 | 1.2 | `scan_arch.log` parse-error |
| G2 | **【已修·批次5 复核】** core 天干 / 地支序位无逐序位断言门；M1/M13 干支互换无人抓。两科 `tests/canonical_tables_test.py` 各 8 例 rc=0，序位与 canonical 常量 `assertEqual` 逐位比对；互换天干负例探针 swapped≠canonical=True | 2.1 | `mutation_results.json` M1/M13；`bazi/tests/canonical_tables_test.py`、`liuyao/tests/canonical_tables_test.py`；回执 `scratch/batch-entry-815.md` §G2 |
| G3 | **【已修·批次5 复核】** `expected.pillars` 誊抄错误无静态门兜底；`check_case_pillars.py` 不读 expected 四柱。两科 `dev_tools/check_expected_transcription.py` rc=0，`--selftest` 五类负例（A 改字／B 改柱／C 越界／标点归一／跨字段矛盾）全红 | 2.1 / 3.1 | M8；`check_case_pillars.py`；两科 `check_expected_transcription.py`；回执 §G3 |
| G4 | **【已修·批次5 复核】** `report_views_test.py` 不校验 `render --view` 默认值；M9 无人抓。`bazi/tests/report_views_default_test.py` 4 例 rc=0：从 `render.py` 源码实读 `default=None` 字面量与三选 choices，默认值被改即判红 | 2.1 | M9；`bazi/tests/report_views_default_test.py`；回执 §G4 |
| G5 | **【未修·批次5 核验后降级重开】** 写点登记门按桶字面量集合比对，新增写操作行未登记不被发现；M11 无人抓。原 802 回执仅补写点文档小节、门 rc=0，未强化机制；批次5 内存探针：已登记文件内注入一条无桶字面量的写操作行，门 `check()` 仍 fails=0，缺口未闭环 | 2.1 / 6.1 | M11；`bazi/tests/write_sites_test.py`；批次5 探针 `scratch/probe815_write_sites.py`（回执 `scratch/batch-entry-815.md` §G5）。**重开口径**：门须按文件逐行比对写操作集合与 WRITERS 注册表（而非仅桶字面量集合），并补「已登记文件新增写行」负例自证 |
| G6 | **【已修·批次5 复核】** 重复 `--gender` 末值静默生效，未告警（行为待裁）。`_OnceAction` 重复即 `parser.error` rc=2；实测 `--gender 男 --gender 女` rc=2、无 Traceback | 2.2 | BZ-11；`bazi/scripts/chart.py:257-266,290`；回执 §G6 |
| G7 | **【主体已修·批次5；残留两条相邻瑕疵】** 六爻 LY-01 爻值不足、LY-02 缺 numbers，以及只读目录写出，均走 `ValueError`/`PermissionError` 栈回溯 rc=1，未转 rc=2 干净退出。批次5 实测：manual 爻值不足 rc=2、缺 numbers rc=2、两科只读目录写出 rc=2，均无栈回溯。残留：① `--mode manual` 整条缺 `--yao` → `AttributeError` rc=1；② coin 模式下 `--yao` 被静默忽略、仍出 coin 盘 rc=0 | 2.2 / 5.6 | `abnormal_matrix.json`；只读目录实测；`liuyao/scripts/chart.py:207-217`；回执 §G7 |
| G8 | **【部分已修·批次5；evidence 视图归 D-01】** 人类三视图未呈现所选 profile id；契约未强制视图渲染 profile。批次5 实测：八字 summary/audit 与六爻 md/html 结要块均印 `口径：<profile id>（来源：…）`；八字 evidence 视图仍只印决策计数，id/source 未呈现（与 803 设计一致，是否补字段归 D-01） | 4.2 | `run/` 四份报告 `Select-String` 复核；批次5 链跑 `scratch/probe815/`；回执 §G8 |
| G9 | **【已修·批次5 复核】** `liuyao/tests/divergence_registry_test.py` 裸调 `git show`，PATH 无 git 时 `FileNotFoundError: [WinError 2]`。`_git_exe()` 先 `shutil.which` 再回退固定路径，均缺则 `pytest.skip`；测试 11 例 rc=0；git 全缺分支探针返回 None | 0.2 / 6.3 | `pytest_baseline.log` B5；`liuyao/tests/divergence_registry_test.py:95-113`；回执 §G9 |
| G10 | **【已修·798 批／编排 801】** 解压应用层独立校验落地：拒绝前导 `/`、`\`、盘符、`..` 段，规范化落点 `is_relative_to` 解压根；越界条目即拒绝解压，不再依赖 stdlib 隐式归一化 | 5.4 | `devkit/build_release.py:413-452`（`validate_archive_members`／`safe_extractall`）；`--selftest` 负例⑤（:848-867）穿越/盘符全红、正常条目不误伤；探针 `docs/evidence/zip_slip_probe.py` |
| G11 | **【登记待裁·未清理；批次5 复核】** L1 根残留 `outputs/release/` 旧发布件、`scratch_root_pytest.log`、`.pytest_cache/`（gitignored），另 `dist/_legacy-791/` 在盘但未列入 §八 登记清单；门禁与脚本不删除、不迁移，是否清理由 owner 手动决定，不属自动清扫脏文件 | 5.5 | `docs/ARCHITECTURE-THREE-LAYERS.md` §八「L1 根已知旧态与归属（不自动清理）」；`git status` / 目录清单；回执 §G11 |
| G12 | **【未修·批次5 复核】** 无参兜底行为基线漂移：HEAD 基线 rc=0 出默认盘，工作树 rc=2；收紧改动提交时须在 CHANGELOG 注明新旧读数不可比。批次5 实测：无参 `chart.py` rc=2 干净退出（行为收紧已在位）；两科 CHANGELOG 检索「无参／兜底／不可比／基线漂移」无对应注明，登记项仍未落地 | 5.6 | `clone_matrix.log` vs 工作树实测；批次5 回执 `scratch/batch-entry-815.md` §G12。**重开口径**：收紧改动随批入库时，必须在两科（或对应科）CHANGELOG 登记新旧读数不可比，再闭此项 |
| G15 | **【已修·800 批／编排 803、804；批次5 两科复核】** `bazi/scripts/xiang.py` 落地 argparse；批次5 实测八字、六爻 `xiang.py --help` 均 rc=0。六爻 xiang 的演示语义仍待裁（D-02），不在本项内、未写成已修 | 8.4 | `python bazi/scripts/xiang.py --help` rc=0、`python liuyao/scripts/xiang.py --help` rc=0（2026-11-21 复核）；`bazi/docs/CHANGELOG.md` 第八百批条目；回执 §G15 |
| G16 | **【已修·批次5 复核（L1 面；L3 旧副本归 U-03）】** 六爻 `SKILL.md` 459 行 / 15.3k 字符，体量偏肥，待评估拆分。批次5 实测：L1 现 151 行 / 7074 字符；7 份拆分 references 在位；`liuyao/scratch/batch-806/verify_zero_loss.py` rc=0 零丢失 | 8.3 | §8.3 表；`liuyao/SKILL.md`、`liuyao/references/`；回执 §G16 |

### 10.1 批次 5 逐条核验回执（2026-11-21，命令以仓根为工作目录）

> 判定口径：**真已修**＝本批实跑 rc／逐字节对拍／盘上文件证据在位；**部分已修**＝原列主案闭环、残留相邻瑕疵或归 D 项；**仅文档标记**＝回执/台账称已处理但机制缺口未闭环；**仍未修**＝无代码证据或要求项未落地。完整命令记录与负例输出见 `scratch/batch-entry-815.md`。

| 编号 | 声称状态 | 本批实测命令 + rc | 判定 | 证据指针 |
|---|---|---|---|---|
| G1 | 台账：待裁 | `python -m py_compile bazi/scratch/_fix700d.py` rc=1；`_reg697.py` rc=1（均 SyntaxError，中文引号断串） | 仍未修（待裁） | 两文件仍在 `bazi/scratch/`；重开口径＝owner 决定删除或修复可解析 |
| G2 | 802 回执：已落地 | `python -m pytest bazi/tests/canonical_tables_test.py -q` rc=0（8 passed）；`liuyao/...` 同 rc=0（8 passed）；互换天干探针 swapped≠canonical=True | 真已修 | 两科 `tests/canonical_tables_test.py` 序位 `assertEqual` |
| G3 | 805 回执／V-05：已验证 | 两科 `dev_tools/check_expected_transcription.py` rc=0；`--selftest` rc=0（A 改字／B 改柱／C 越界／标点归一／跨字段矛盾 五类全红） | 真已修 | 两科 `check_expected_transcription.py` |
| G4 | 802 回执：已补 | `python -m pytest bazi/tests/report_views_default_test.py -q` rc=0（4 passed） | 真已修 | `bazi/tests/report_views_default_test.py`（源码实读 `default=None` 与 choices） |
| G5 | 802 回执：补文档小节＋门 rc=0 | `python bazi/tests/write_sites_test.py` rc=0；`--selftest` rc=0；探针 `scratch/probe815_write_sites.py`：已登记文件注入无桶字面量写行 fails=0；新写方文件 fails=1 | **仅文档标记／仍未修** | `bazi/tests/write_sites_test.py`；重开口径见 §10 G5 行 |
| G6 | 803 回执：已落地 | `python bazi/scripts/chart.py --datetime "1984-02-15 08:30" --gender 男 --gender 女` rc=2，无 Traceback | 真已修 | `bazi/scripts/chart.py:257-266,290`（`_OnceAction`） |
| G7 | 803 回执：已落地（6 探针） | `liuyao/scripts/chart.py --mode manual --yao 7,8,9` rc=2；`--mode number` rc=2；只读目录两科 rc=2；残留：`--mode manual` 缺 `--yao` rc=1（AttributeError）；coin 模式 `--yao` 静默忽略 rc=0 | 部分已修（主体三案闭环；两条相邻瑕疵残留） | `liuyao/scripts/chart.py:207-217`；残留案待排期 |
| G8 | 803 回执：已落地 | 八字链跑 render summary/audit/evidence：id 命中 1／1／0；六爻 md/html：id 均命中；evidence 仅印决策计数 | 部分已修（evidence 视图归 D-01） | `bazi/scripts/render.py`、`liuyao/scripts/render.py`；D-01 |
| G9 | 802 回执：已修 | `python -m pytest liuyao/tests/divergence_registry_test.py -q` rc=0（11 passed）；git 全缺分支探针 `_git_exe()` 返回 None | 真已修 | `liuyao/tests/divergence_registry_test.py:95-113` |
| G10 | 798/801 标记：已修 | `python devkit/build_release.py --selftest` rc=0；负例⑤三穿越/盘符拦截=True；LICENSE/NOTICE 逐字节一致 | 真已修（复核） | `devkit/build_release.py:413-452` |
| G11 | 登记待裁·未清理 | `outputs/release/` 3 件、`scratch_root_pytest.log`、`.pytest_cache/`、`dist/_legacy-791/` 在盘 | 仍未清理（登记在位；`_legacy-791` 未入 §八 清单） | `docs/ARCHITECTURE-THREE-LAYERS.md` §八；D-03 |
| G12 | 台账：未修（提交时必办） | 无参 `bazi/scripts/chart.py` rc=2；两科 CHANGELOG 检索无「无参/兜底/不可比/基线漂移」对应注明 | 仍未修（行为收紧在位；CHANGELOG 不可比注明缺） | 重开口径见 §10 G12 行 |
| G13 | 798/801 标记：已修 | `python devkit/check_source_licenses.py` rc=0（declared 10／unknown 29） | 真已修（复核） | `docs/SOURCE-LICENSES.md`；门 `devkit/check_source_licenses.py` |
| G14 | 798/801 标记：已修 | `python -m pytest bazi/tests/release_package_test.py -q` rc=0（2 passed）；两 zip 内 LICENSE/NOTICE.md sha256 与根逐字节一致 | 真已修（复核） | `bazi/tests/release_package_test.py`；`dist/manifest.json` |
| G15 | 800/803、804：已修 | `python bazi/scripts/xiang.py --help` rc=0；`python liuyao/scripts/xiang.py --help` rc=0 | 真已修（复核；演示语义归 D-02） | 两科 `scripts/xiang.py` |
| G16 | 806 回执：已修 | `liuyao/SKILL.md` 151 行／7074 字符；7 份拆分 references 在位；`verify_zero_loss.py` rc=0 | 真已修（L1 面；L3 旧副本归 U-03） | `liuyao/SKILL.md`、`liuyao/references/` |

---

## 11. 未判定项（缺什么才能判定）

| # | 未判定项 | 原因 / 补判定条件 |
|---|---|---|
| U1 | 8 条六爻 evidence anchor 朴素子串未命中 | 系标点 / 制表符 / 繁简归一差异；门内归一化回验全绿。需在归一化口径下逐条人工复核 `evidence_sample.json` 未命中 8 条 |
| U2 | 注释 ↔ 实现逐句一致性（要求 10 处抽样） | 本轮未做人工逐句比对；需抽 10 个运行时函数核对注释与实现的输入/输出/引用符号 |
| U3 | Ctrl+C 中断行为（rc、残留文件） | 需交互式 TTY；非交互环境无法可靠复现信号处理 |
| U4 | Linux 路径 / 编码与跨平台行为 | 本轮环境仅 Windows；需在 Linux 实跑中文/空格/只读路径与中断用例 |
| U5 | 干净克隆对未跟踪新规则文件的首跑表现 | worktree 只含 HEAD；`divergences.json`、`schools.json`、新测试等不在克隆内。需待改动提交后重跑克隆首跑 |
| U6 | 殆知阁上游仓库 LICENSE / 转录本授权条款 | 本轮离线未取上游仓库；需联网核对 `garychowcmu/daizhigev20` LICENSE 与转录使用条款 |
| U7 | 进程 RSS 峰值 / 逐函数 profiling | 环境无 psutil；堆峰为 tracemalloc Python 堆口径。需装 psutil 或用 OS 性能计数器取工作集，并对六爻 56s 批跑做逐函数计时 |
| U8 | 函数级私有函数死代码 | 本轮脚本级引用统计；需做模块内函数可达性分析 |
| U9 | 基线既有红：7 条候选池复验、`book_coverage --reconcile` 19 项不符、`readout_ledger --selftest` 孤儿 id | 本轮未逐条复跑；沿用基线口径，需在门禁复跑时对照现行读数 |
| U10 | `huozhulin.provenance.json` 早期抓取的原始渠道与时刻 | `fetched` 标「未知（早期抓取未写 provenance；2026-10-01 补写）」；需回查抓取留痕或补登记；另两份旧 schema（`huangjin_ce`、`zengshan_buyi.wikitext`）用 `source`/`api` 而非 `site` 字段，归一化时需注意 |

---

## 12. 审计范围与限制

- 本轮审计为只读 + 实跑 + 临时目录实验；**未修复任何缺陷**，修复交由实施代理按 §10 清单执行，再由未参与实施的复核者验证。本段为 2026-11-20 审计时点口径；§10 各行与对应小节结论已回填后续批次落地状态，以各行「已修／登记待裁」标记为准。
- 变异实验在 `%TEMP%` 副本内进行，真仓未改一行；临时 worktree / 构建目录 / 探针目录实验后已清理，真仓 `git status` 前后一致（71 条）。
- 报告内所有「通过」均对应可复现命令与证据文件；未实测的项明确标未判定，未以推测补结论。
- 本报告不构成任何医疗、法律、投资或重大决策建议；仓内读数为机械结构因子，古籍案例对齐分不等于现实预测命中率。

## 13. 证据目录索引（`scratch/audit-evidence/`，gitignored）

共 64 个根级脚本 / 日志 / JSON + `run/` 下 21 份实跑产物；按域分组如下。

| 域 | 证据文件 |
|---|---|
| 基线 | `bazi_check_baseline.log`、`liuyao_check_baseline.log`、`pytest_baseline.log`、`sync_kernel_check.log`、`sync_devkit_check.log`、`gitstatus_before.txt`、`gitstatus_after.txt`、`gitstatus_final.txt` |
| 一 · 架构真源 | `scan_arch.py` / `.log`、`scan_tables.py` / `.log`、`scan_deadcode.py` / `.log`、`contract_diff.py` / `.log` |
| 二 · 测试有效性 | `mutation_harness.py`、`mutation_harness.log`、`mutation_harness2.log`、`mutation_results.json`、`repro_m7.py` / `.json`、`abnormal_matrix.py` / `.json`、`property_check.py` / `.log` |
| 三 · 数据与书证 | `evidence_sample.py` / `.json`、`divergence_gate.log`、`divergence_selftest.log`、`case_isolation_bazi.log`、`case_isolation_liuyao.log`、`case_pillars.log`、`case_selfconsistency.log`、`source_readings_bazi.log`、`source_readings_liuyao.log` |
| 四 · 输出契约 | `negative_probe.py` / `.log`、`negative_probe_xiang.py` / `.json` |
| 五 · 发布与安装 | `clone_matrix.ps1` / `.log`、`clone_bazi_chain.ps1` / `.log`、`build_a.log`、`build_b.log`、`build_verify.log`、`release_verify.py` / `.json`、`zip_slip_probe.py` / `.json` |
| 六 · 安全隐私 | `security_scan.py` / `.json`、`pii_scan.py` / `.json` |
| 七 · 性能稳定 | `perf_runner.py`、`perf_bazi.json`、`perf_liuyao.json`、`coldstart.py` / `.json` |
| 八 · 可维护性 | `help_matrix.py` / `.json` |
| 九 · 许可来源 | `provenance_license.py` / `.json` |
| 实跑产物 | `run/`：两科 `chart.json` / `analyze.json` / 渲染报告，属性测试 5 次确定性快照与等价写法对照 |

> 复现约定：所有 `.py` / `.ps1` 脚本均以仓根为工作目录运行；门禁脚本在学科根或按脚本内 `--help` 说明调用。证据 JSON 内的 `rc`、`caught`、`problems`、`mismatch_count` 等字段可直接复核本文读数。

---

## 14. 2026-11-21 全量问题台账（批次 0 · 只盘点、不修东西）

> 本节为批次 0 只读盘点：不改判据／expected／案例／契约／CHANGELOG，不 commit、不 push、不删用户文件。
> 「已修」判断必须有本轮实跑 rc、逐字节对拍或盘上文件证据；无证据者标「待验证」，不写成已修。
> 完整清单导出：`scratch/issue-ledger-2026-11-21.md`（gitignored，本机留存）；本节为同步台账，编号与该导出一致。

### 14.0 盘上快照与本轮实跑

- HEAD `f4bf53ced16d886850507a5daa059f53335915c9`；`git status --short` 121 行（M 63 ＋ ?? 58，本轮实测计数）。
- `dist/manifest.json`：files=376／excluded=29／total_bytes=4,783,229／revision=f4bf53c…；bazi zip 235 条目、liuyao zip 143 条目；`workspace/skills/` bazi 233 文件／liuyao 134 文件。
- 批次回执：根 `scratch/` 有 788–797、800–803、805、807；**缺 804／808／809／810／811** batch-entry md；806 回执在 `liuyao/scratch/batch-entry-806.md`。

| 命令（仓根） | rc | 读数 |
|---|---|---|
| `python devkit/check_three_layers.py --full` | 1 | 20 条（U-01 明细） |
| `python devkit/check_release_closure.py --check` | 0 | 闭包门绿 |
| `python liuyao/dev_tools/readout_ledger.py --quick` | 0 | bad=0；41/47 跑、6 跳过；governance(100/64, blk 40/34) √；SKILL 21/21 √；八字 api 37/37 √ |
| `python bazi/tests/chlog_window_test.py` | 0 | 15 条，802→788 |
| `python liuyao/tests/chlog_window_test.py` | 0 | 15 条，932→918 |
| `python bazi/dev_tools/check.py --fast` | 1 | [10] 1 判红（U-08）；796 可验／789 命中／1 判红／300 NOTE |
| `python liuyao/dev_tools/check.py --fast` | 0 | 全过（[5] 分数下限未跑，U-10） |
| `python -m pytest -q` | 1 | 5 FAILED，全为 bazi bridge 子进程（F1–F5） |
| `python devkit/check_source_licenses.py` | 0 | declared 10／unknown 29 |
| `python bazi/scripts/xiang.py --help` | 0 | G15 复核 |
| `python liuyao/scripts/xiang.py --help` | 0 | argparse 在盘；演示语义待裁 D-02 |
| `python bazi/tests/bridge_untracked_ledger_test.py` | 0 | 待入库登记 12 条 |
| `python bazi/tests/release_package_test.py` | 0 | 包内法律件对拍绿 |
| `python bazi/tests/report_layer_audit_test.py` | 0 | analyze 32 键；1 键零读取（question） |
| `python devkit/build_release.py --selftest` | 0 | 负例⑤穿越/盘符拦截=True；LICENSE/NOTICE 逐字节一致；两次构建 sha256 相同 |
| 三级评测缓存 | — | 八字 holdout 298/298 mismatches=[]；六爻 all 441/441 mismatches=[]；tune 两组无缓存 |

pytest 五条失败：F1 `scripts_entrypoints_test.py`（lineage 零 import 壳多出）；F2 `cache_artifacts_test.py`（`data/cache/tiered_eval` 越白名单）；F3 `rules_readonly_test.py`（三规则 JSON 未跟踪）；F4 `data_tracking_test.py`（同三文件在盘未入库未忽略，磁盘 88 ≠ 入库 79＋忽略 6）；F5 `coverage_floor_test.py`（`FLOOR_TESTS` 162 vs 现状 171，差 9 超 8 头寸）。

### 14.1 五类分栏

字段固定：`编号｜一句话问题｜证据（命令+rc/读数/文件行号）｜影响面｜当前状态｜阻塞条件｜归属批次/需谁决策`。

#### 14.1.1 已修且已验证（有本轮 rc 或逐字节对拍）

| 编号 | 一句话问题 | 证据 | 影响面 | 当前状态 | 阻塞条件 | 归属/决策 |
|---|---|---|---|---|---|---|
| V-01 | 书证许可登记门（G13） | `check_source_licenses.py` rc=0；declared 10／unknown 29；`docs/SOURCE-LICENSES.md` | 域九许可 | 已验证 | unknown 29 待上游授权 | 798/801；本轮复核 |
| V-02 | 包内 LICENSE／NOTICE 逐字节一致（G14） | 两 zip 实测法律件条目在位；`release_package_test.py` rc=0；`--selftest` 逐字节一致 rc=0 | 发布面法律件 | 已验证 | 无 | 798/801；本轮复核 |
| V-03 | 解压穿越独立校验（G10） | `build_release.py:413-452`；`--selftest` rc=0，负例⑤三穿越/盘符拦截=True | 发布面安全 | 已验证 | 无 | 798/801；本轮复核 |
| V-04 | 八字 xiang argparse（G15，仅八字） | `bazi/scripts/xiang.py --help` rc=0 | 八字 CLI | 已验证 | 六爻归 D-02 | 800/803；本轮复核 |
| V-05 | expected 誊抄静态门（805 G3） | 八字 `--fast` [47] √；六爻 `--fast` [52] √；五类负例全抓 | 基准自洽 | 已验证 | 无 | 805；本轮复核 |
| V-06 | 契约 analyze 键面 32／19（808） | 两科 layer_contract.json 盘上核对 32／19；契约门 √；审计测试输出 32 键 | 契约键白名单 | 已验证 | 无 | 808；本轮复核 |
| V-07 | 闭包门（810） | `check_release_closure.py --check` rc=0 | 发布闭包 | 已验证 | 无 | 810；本轮复核 |
| V-08 | 账台 quick 全绿 | `readout_ledger.py --quick` rc=0 bad=0；governance 100/64 blk 40/34；SKILL 21/21；api 37/37 | 账台台账 | 已验证 | 6 跳过项口径见输出 | 805/808；本轮复核 |
| V-09 | 两科滑窗门 | 两科 `chlog_window_test.py` rc=0 | CHANGELOG 连续性 | 已验证 | 无 | 808 滚动；本轮复核 |
| V-10 | 六爻 `--fast` 全过 | `liuyao/dev_tools/check.py --fast` rc=0 | 六爻门禁面 | 已验证（快检口径） | 分数下限未跑见 U-10 | 本轮复核 |

#### 14.1.2 代码已落盘但回执／复跑未完成

| 编号 | 一句话问题 | 证据 | 影响面 | 当前状态 | 阻塞条件 | 归属/决策 |
|---|---|---|---|---|---|---|
| W-01 | 804 P1-1 报告层审计同步 | `bazi_report_layer_audit.md` 在盘（M）；`report_layer_audit_test.py` 本轮 rc=0；804 回执 md 缺失 | 报告层审计 | 代码在盘＋测试复跑绿；回执待补 | 无技术阻塞 | 804；待补回执 |
| W-02 | 804 L3 重装 | `workspace/skills/` 233／134 在盘；三层门实测 20 条不一致（重装早于 807 dist 重建） | 三层一致性 | 部分落盘；对齐未完成 | 先重建 dist 再重装 L3 | 804/807 时序遗留 |
| W-03 | 804 棘轮 89→90 | 回执缺失；804 日志与盘上未定位到 89→90 读数 | 基线棘轮 | **待验证**，不写成已修 | 定位所属门并复跑取汇总行 | 804；待定位 |
| W-04 | 804 未入库登记 12 份 | `bridge_untracked_ledger_test.py` rc=0；待入库登记 12 条 | 桥测名单自洽 | 落盘＋复跑绿；入库后移除字典项 | 提交入库（本批不 commit） | 804；入库收尾 |
| W-05 | 804 六爻 xiang argparse | `liuyao/scripts/xiang.py:406` argparse 在盘；`--help` rc=0；演示问句保留 | 六爻 CLI | argparse 已验证；语义未裁 | 演示去留归 D-02 | 804 |
| W-06 | 804 账台 SKILL 探针 21/21 | 同 V-08，√ 21/21 | 账台技能路径 | 已验证（并入 V-08） | 无 | 804 |
| W-07 | 808 warnings／lineage 门 | 两科门脚本、`lineage.py`、`warnings.json` 在盘；八字 [48] √、六爻 [53] √；遗留 U-04 入边、U-06 入库 | 结构化警告＋血缘 | 代码落盘；收尾未完成 | 修 U-04／U-06 | 808 收尾 |
| W-08 | 808 契约键数 32/19 | 同 V-06 | 契约键面 | 已验证 | 无 | 808 |
| W-09 | 808 滑窗台账（当时 805→801／802/932） | 本轮两科 chlog rc=0（八字 802→788／六爻 932→918）；808 读数为历史快照 | 滑窗 | 落盘；当前绿 | 无 | 808；历史读数不回改 |
| W-10 | 808 账台 api 探针 37/37 | 同 V-08，√ 37/37 | 账台 api 键 | 已验证 | 无 | 808 |
| W-11 | 809 路由夹具 14 条 | `devkit/fixtures/skill_routing_matrix.json` 14 fixtures（bazi 6／liuyao 6／ask 2）；`bazi/tests/skill_routing_matrix_test.py` 在盘；本轮未复跑 | 路由消歧 | 夹具落盘；复跑待验证 | 复跑 rc=0；六爻侧覆盖待补 | 809 收尾 |
| W-12 | 809 三级评测对拍 | 三处分发在盘；缓存 holdout 298/298、all 441/441 mismatches=[]；**tune 61/61、20/20 无缓存无回执**；缓存目录名触 U-05 | 三级评测 | holdout/all 已验；tune 待验证 | 复跑 tune；修 U-05 | 809 收尾 |
| W-13 | 810 闭包门＋第 6 判据 | 闭包门 rc=0（V-07）；三层门判据 6 在盘，本轮即该判据报 20 条 | 三层门禁 | 落盘已验证；报红归 U-01 | L3 同步后复跑归零 | 810 |
| W-14 | 811 未实施 | 无 811 回执；盘上无 811 专属产物；范围不明 | — | **待验证／按未实施登记** | owner 说明原定范围与验收判据 | 811；待澄清 |

#### 14.1.3 确认未修

| 编号 | 一句话问题 | 证据 | 影响面 | 当前状态 | 阻塞条件 | 归属/决策 |
|---|---|---|---|---|---|---|
| U-01 | L3↔L2 不一致 20 条 | 三层门 rc=1。八字 mismatch 4（layer_contract／report_layer_audit／selftest_face／analyze）、missing 2（warnings.json／lineage.py）；六爻 mismatch 5（README／SKILL／layer_contract／analyze／xiang）、missing 9（warnings.json＋7 references＋lineage.py） | 三层发布面 | 未修 | 重建 dist → 重装 L3 → 复跑归零 | 804/807 时序遗留 |
| U-02 | 八字 `--fast` 步帽红（历史实测） | 805 回执 corpus_reports 直跑 233.98／255.5 s 撞 60s 步帽；本轮 --fast 未复现超时；非全量未跑 | 基础设施参数 | 待复测 | 非全量复跑取直跑耗时对比步帽 | 基础设施；owner 定调 |
| U-03 | 六爻 SKILL 拆分后 L3 旧副本 | 三层门 missing 7 references＋mismatch SKILL.md/README.md；L1 拆分件已在盘（806） | 六爻 L3 副本 | 未修 | 同 U-01 重装 L3 | 806/804 |
| U-04 | bazi lineage 入边登记未完成 | pytest F1 rc=1；`analyze.py:134` 有 `from lineage import …`，门扫描未认作入边；登记见 `scripts_entrypoints_test.py:41` | 入边拓扑 | 未修 | 修扫描口径或补兄弟助手登记 | 808 收尾 |
| U-05 | tiered 缓存目录名越白名单 | pytest F2 rc=1；白名单仅 eval_all／eval_external_holdout／eval_holdout／eval_tune | 生成物落盘纪律 | 未修 | 登记 tiered 目录或改命名 | 809 收尾 |
| U-06 | 三规则 JSON 未入库 | pytest F3/F4 rc=1；磁盘 88 ≠ 入库 79＋忽略 6；liuyao 同名三文件跟踪状态待核 | 克隆首跑可读性 | 未修 | owner 批准后入库 | 808/历史；入库归 owner |
| U-07 | FLOOR_TESTS 头寸滞后 9 | pytest F5 rc=1；162 vs 171，差 9 超 8 头寸 | 覆盖下限防缺件 | 未修 | 登记 9 个新测试；调口径须 CHANGELOG 声明不可比 | 登记滞后 |
| U-08 | api_spec.md 书证指针未声明底本 | 八字 --fast [10] rc=1；1 处源L/逐字指针未声明 `data/sources/<书名>_dz.dz.txt` | 书证回验 | 未修 | 文档头部补底本声明 | 808/809 文档侧 |
| U-09 | 审计 P2 仍未做项 | 批次5 复核（§10.1）：已修 G2／G3／G4／G6／G9／G10／G13／G14／G15／G16（L1）；部分已修 G7（残留两相邻瑕疵）、G8（evidence 归 D-01）；仍未修 G1（待裁）、G5（降级重开）、G11（待裁）、G12（CHANGELOG 注明缺） | 工程健壮性 | 分批状态见 §10.1；仍开项按重开口径排期 | G5 门机制强化；G7 残留两案；G12 入库时 CHANGELOG 登记；G1／G11 待 owner 裁 | 待排期／owner |
| U-10 | 两科非全量门禁未跑 | 本轮均 --fast，[5] 对齐分下限未生效 | 基线棘轮／合入门槛 | 未跑（待验证） | 非 --fast 复跑两科 check.py，分别出分不跌破基线 | 下一批 |

#### 14.1.4 需 owner 决策

| 编号 | 一句话问题 | 证据 | 影响面 | 当前状态 | 阻塞条件 | 归属/决策 |
|---|---|---|---|---|---|---|
| D-01 | evidence 视图是否呈现 profile id／source（P2-5／G8） | 审计测试输出：summary/audit 印 id+source，evidence 只印 decisions 计数；G8 记三视图未呈现所选 profile id | 证据可追溯性 | 待决策 | owner 定补字段或维持并写明边界 | owner |
| D-02 | 六爻 xiang 是否保留演示问句语义（P2-6） | argparse 已落盘；演示问句仍在脚本内 | 六爻交付语义 | 待决策 | owner 定保留或删演示 | owner |
| D-03 | G11 旧产物清不清理 | 在盘：`outputs/release/`、`scratch_root_pytest.log`、`.pytest_cache/`、`dist/_legacy-791/`；门禁不自动删 | 仓库整洁 | 登记待裁 | owner 手动决定 | owner |
| D-04 | data/sources 是否随包 | manifest excluded 含两科 `data/sources/`；离线断回链 | 包体积 vs 离线回验 | 待决策 | owner 定随包或排除＋文档写明离线限制 | owner |
| D-05 | 农历 `--calendar lunar` 立项 | `bazi/scripts/chart.py:288-289` choices 注册，lunar 阶段 D 拒绝 | 历法口径 | 待决策 | owner 定立项实现或保持 rc=2 拒绝 | owner |
| D-06 | OC008 影子键是否切主评分 | 影子键 `oc008_core_shadow=342`／`oc008_corroboration_shadow=99` 在盘；现行主评分 all 441 | 评分分母可比性 | 待决策，默认不切 | owner 授权；同批声明 915 前 all 读数作废 | owner |
| D-07 | 案例主评分集是否重切 | 去重影子：id 最小反向删 dz 不可用；dz 优先真 342；见 `liuyao_oc008_dedupe_shadow.md` | 分片结构／历史读数 | 待决策 | 与 D-06 同批；先影子读数后动数据 | owner |
| D-08 | 真实隐私／反馈数据入库口径 | `feedback/` gitignore 不入库 | 隐私隔离 | 待决策 | owner 定入库边界与脱敏要求 | owner |
| D-09 | scratch/audit-evidence 是否入库 | 现 scratch/ 整目录 gitignore；64 根级件＋run/ 21 份仅本机 | 证据留痕 | 待决策 | 入库前过 PII/许可扫描 | owner |

#### 14.1.5 不属于仓库问题

| 编号 | 一句话问题 | 证据 | 影响面 | 当前状态 | 阻塞条件 | 归属 |
|---|---|---|---|---|---|---|
| N-01 | LIN 不定时掉线 | 环境现象；掉线期间命令未跑完 | 命令完成度 | 环境问题 | 重连后按 14.3 清单复跑 | 环境侧 |
| N-02 | 并发争用耗时虚高 | 同机多进程抬高步帽/耗时读数 | 耗时口径 | 环境问题 | 复测串行独占 | 环境侧 |
| N-03 | 6 条 shturl.cc 短链 NXDOMAIN | 外部短链/DNS 失败；非仓内门红 | 外部链接 | 外部网络 | 网络恢复后复核 | 外部服务 |
| N-04 | 外部仓库许可不明（U6） | 殆知阁上游 LICENSE 本轮离线未取；仓内已登记 unknown 29 | 上游合规 | 外部未判定 | 联网核对上游条款 | 外部／U6 |
| N-05 | Anthropic Docs SSL 握手失败 | 调研环境；结论以搜索摘要旁证，卡片已标注 | 调研旁证强度 | 环境问题 | 网络恢复后补核验 | 调研环境 |

### 14.2 红项根因分类表（四种根因，不混为一个失败数）

类别：**A**＝未入库瞬态红；**B**＝门禁步帽／基础设施参数红；**C**＝真实缺陷／登记滞后红；**D**＝环境／外部红。

| 编号 | 红项 | 读数 | 类别 | 归类理由 |
|---|---|---|---|---|
| R-01 | 三规则 JSON 未跟踪（F3/F4） | pytest rc=1 | A | 工作树未提交；判据本身成立，入库即消 |
| R-02 | corpus_reports 撞 60s 步帽（历史） | 233.98／255.5 s vs 步帽 60s | B | 基础设施参数与实测不匹配；非判据/断语问题；本轮未复现，待全量复测 |
| R-03 | L3↔L2 20 条（U-01/U-03） | 三层门 rc=1 | C | 真实不一致：重装早于 dist 重建，发布面与运行区漂移 |
| R-04 | lineage 零壳误判（F1） | pytest F1 | C | 808 落盘后入边口径/兄弟助手登记未同步 |
| R-05 | tiered 缓存目录名越白名单（F2） | pytest F2 | C | 809 新生成物目录未进命名白名单 |
| R-06 | FLOOR 头寸差 9（F5） | pytest F5 | C | 9 个新测试未登记进下限名单 |
| R-07 | api_spec.md 缺底本声明（U-08） | 八字 --fast [10] | C | 真实文档书证缺陷 |
| R-08 | 804 run3 lineage digest MemoryError | `root_pytest_804_run3.log` | D | 环境内存/并发压力；本轮 fresh pytest 未复现 |
| R-09 | 并发争用耗时虚高 | N-02 | D | 环境争用抬高耗时，非代码退化 |
| R-10 | LIN 掉线致命令未跑完 | N-01 | D | 环境掉线，非仓内缺陷 |
| R-11 | 短链 NXDOMAIN ×6 | N-03 | D | 外部 DNS/服务，非仓内门红 |

### 14.3 待验证清单（命令原样可复制；仓根为工作目录）

1. `python bazi/dev_tools/check.py`（非 `--fast`；跑 [5] 下限；复测 R-02 步帽）
2. `python liuyao/dev_tools/check.py`（非 `--fast`；对齐分下限）
3. `python bazi/eval/tiered_eval.py --split tune`（对拍 61/61 待验）
4. `python liuyao/eval/tiered_eval.py --split tune`（对拍 20/20 待验）
5. `python bazi/eval/tiered_eval.py --split holdout`（缓存 298/298 复核）
6. `python liuyao/eval/tiered_eval.py --split all`（缓存 441/441 复核）
7. `python bazi/tests/skill_routing_matrix_test.py`（809 夹具复跑）
8. `python devkit/check_three_layers.py --full`（L3 同步后复跑，20 条归零）
9. `python -m pytest -q`（F1–F5 修复后复跑，rc=0）
10. 定位 W-03 棘轮 89→90 所属门：人工核对两科 `check.py` baseline 表与 `bazi/docs/GOVERNANCE-MAP.json` 汇总行，回填现行读数（非单条命令）

### 14.4 「已修」标记复核与降级记录

| 原登记 | 复核结论 | 理由（证据） |
|---|---|---|
| G10／G13／G14／G15 | **保持已修，不降级** | 本轮分别取得：selftest rc=0 负例⑤拦截=True；`check_source_licenses.py` rc=0；两 zip 法律件在位＋`release_package_test.py` rc=0＋逐字节一致；八字 xiang `--help` rc=0 |
| 804 棘轮 89→90（W-03） | **核验后降级为待验证** | 理由：回执缺失，804 日志与盘上无 89→90 的 rc／汇总行证据；原「已改」口径不成立，重开待定位 |
| 809 三级评测四组对拍（W-12） | **部分降级**：holdout 298/298、all 441/441 保持已验；tune 61/61、20/20 降级待验证 | 理由：盘上缓存仅两组可对拍（mismatches=[]）；tune 两组无缓存无回执，不据原口径记已修 |
| benchmark §6 采纳表建议项 | **不视为已修登记** | 前瞻建议（采纳/部分采纳/拒绝），非落地声明；后续落地见 W-07／W-11／W-12 |
| 架构文档 796／807 门 rc=0 表述 | **代码在盘，读数待复跑** | 门脚本在盘可执行；三层门当前 rc=1 是数据漂移（U-01），非门实现缺失 |
| G5（批次5） | **核验后降级重开：仅文档标记** | 理由：802 仅补写点文档小节；探针 `scratch/probe815_write_sites.py` 证明已登记文件内新增无桶字面量写行门不判红（fails=0），M11 机制缺口未闭环。重开口径：门按文件逐行比对写操作集合与 WRITERS 注册表，并补「已登记文件新增写行」负例 |
| G7（批次5） | **部分已修，不整体降级** | 原列三案（manual 爻值不足／缺 numbers／只读目录）均 rc=2 干净退出；残留两条相邻瑕疵：manual 缺 `--yao` 走 AttributeError rc=1；coin 模式 `--yao` 被静默忽略。残留案另立排期，不推翻主体闭环 |
| G8（批次5） | **部分已修，不整体降级** | summary/audit（八字）与 md/html（六爻）口径行在位；evidence 视图不呈现 id/source 是 803 既定设计，归 D-01 决策，不记为漏修 |
| G2／G3／G4／G6／G9／G16（批次5） | **由 U-09「未修」复核为已修** | 本轮分别取得 pytest/门 rc=0 与代码行证据，明细见 §10.1；U-03 仍跟踪 G16 的 L3 旧副本漂移，不影响 L1 面已修结论 |

### 14.5 依赖顺序建议

- **阶段 0（本批）**：只读盘点，不改码／数据／契约／CHANGELOG，不 commit。
- **阶段 1 · 决策先行（可并行）**：D-06/D-07 评分口径、D-04 sources 随包、D-02 xiang 语义、D-01 证据视图字段、D-03 旧产物、D-05 农历立项、D-08 反馈口径、D-09 证据入库。
- **阶段 2 · C 类修复（两科并行，零耦合）**：U-04 入边登记 → U-05 cache 白名单 → U-07 FLOOR 登记 → U-08 底本声明；U-09 其余 P2 按 §10 排期。
- **阶段 3 · 入库（A 类）**：owner 批准后提交三规则 JSON（含 liuyao 同名件核对）；W-04 12 份测试随批入库并移除字典项。
- **阶段 4 · 发布面同步（串行）**：重建 dist（L2）→ 重装 workspace/skills（L3）→ 三层门复跑归零。顺序不可反，否则重现 U-01 漂移。
- **阶段 5 · 全量复测**：非 `--fast` 两科门 → tiered 四组对拍 → 根 pytest。

**必须串行的链**：① L3 对齐链：代码/文档修完 → 入库 → 重建 dist → 重装 L3 → 三层门归零；② 评分口径链：决策 → 影子读数复核 → 动分片/expected → CHANGELOG 登记不可比 → 棘轮复算；③ 步帽判定链：先非全量复测取真实耗时 → 再定步帽参数或拆步，不得凭并发争用读数改参数。

**可并行**：八字侧与六爻侧缺陷互不依赖；阶段 1 各决策项独立；只读对拍复核（清单 5/6/7）可与修复并行。

**验收判据**：对应 pytest 子进程 rc=0 且负例自证仍判红；克隆首跑 rules_readonly／data_tracking rc=0；三层门与闭包门 rc=0；两科非 fast `check.py` rc=0 且 tune/holdout 不跌破基线；pytest -q rc=0；tiered 四组 mismatches=[] 且报告带集合名／n／holdout 属性；账台 quick bad=0。
