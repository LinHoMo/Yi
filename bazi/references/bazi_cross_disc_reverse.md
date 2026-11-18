# 跨科面的反向：六爻侧 13 份候选逐份裁定（698 批）

> 真源：`liuyao/**/*.py`（排除 `scratch/`）的源码文本＋`git` 无关的静态裁定。
> 机器断言：`bazi/tests/cross_disc_reverse_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】本门只读六爻侧源码文本，不执行、不写其目录。

## 一、为什么需要这张表

684 批的跨科写门是 `ENFORCE = "bazi"`——只判"八字写六爻"。**反向这一向没有门。** 697 批顺着治理表的
生成者抓到反向第一处真写（`liuyao/dev_tools/governance_map.py` 落 `bazi/docs/GOVERNANCE-MAP.json`）。
本批把反向面补齐，做法是**登记表**而不是"再造一个启发式"——理由见 §二。

## 二、为什么同行字面量口径只能当辅助

两向实测：**同行"含另一科名 + 写调用"的行，都是 0**。这不是"没有跨科写"的证明，而是"路径大多由变量拼"的
必然结果（689 批在别处踩过同一坑：86 行写操作里 81 行的路径是变量拼的）。所以：

- **同行口径**（判据③）只用来挡"最笨的那种跨科写"，它的价值在于**便宜且可证**，不在于覆盖面；
- **文件级口径**（判据①②）才是主判：某文件里出现另一科字面量、且该文件有写调用 → 它是"候选"，必须逐份裁定。

## 三、13 份候选的裁定（写 1／执行 2／读 5／无 5）

| 文件 | 裁定 | 凭什么是这一类 |
|---|---|---|
| `batchnum_audit.py` | 读 | `for d in ("liuyao","bazi")` 遍历两科核对批次号，产物落自身 |
| `build_use_god_rules.py` | 无 | 只在注释里提学科根 |
| `check_cli_encoding.py` | 无 | 只在 docstring 报两科入口计数 |
| `check_doc_refs.py` | 读 | 正则含 `bazi|liuyao` 用于解析同仓兄弟学科路径 |
| `check_layer_contract.py` | 读 | `DISC_BY_LABEL` 两科标签映射，读两科 JSON |
| `check_raise_regression.py` | **执行** | `--with-bazi` 会执行八字 `check.py`（684 批已披露未标注） |
| `check_source_provenance.py` | 读 | `MIN_FILES` 等两科计数门限 |
| `check_source_readings.py` | 无 | 只在 docstring 说明八字对等器口径差异 |
| `check_split_ledger.py` | 无 | 只在注释里指八字 `[22]` 是对应面 |
| `governance_map.py` | **写** | 治理表是跨科汇总件，给两科各落一份 `docs/GOVERNANCE-MAP.json`（697 批登记） |
| `readout_ledger.py` | 读 | 读两科数据与治理表做一致性断言，只写自己的账 |
| `sweep_selftests.py` | **执行** | `SCAN_DIRS` 含 `bazi/dev_tools`，会跑八字侧自检脚本（684 批已披露） |
| `version_collate.py` | 无 | 只在 docstring 指八字的 `cross_version_collate.py` |

## 四、四类裁定的分界（这是本表的判定语言）

- **无**：只是注释／docstring／正则／计数里出现另一科的字样，不读不写不执行；
- **读**：读另一科的数据或治理表（允许，但按 §二 须在调用处可辨；本表就是那份"可辨"）；
- **执行**：跑另一科的脚本。**不算跨科写**（产物若落盘，落在它自己那科的目录里），但会带出副作用，
  所以必须登记在账上——两条（`check_raise_regression.py`、`sweep_selftests.py`）都是 684 批的遗留披露；
- **写**：往另一科目录落文件。**只有 1 条**，且是"汇总件天然跨科"的那种，处置权在 owner（697 批已写明）。

## 五、判据边界

- 只扫六爻侧（反向）。正向仍由 684 批的门管，两者互补、不互相替代。
- 候选判定是**文件级**（含"另一科字面量 + 有写调用"），所以会把"读了另一科又写自己文件"的也收进来——
  这正是需要裁定的那一类；宁多勿漏，裁定成本是每份一句话。
- `写` 类必须与 `governance_map_test.py` 的 `CROSS_WRITES` **互相对得上**（判据②）：两处登记各说各话即红。
- 不判 684 批已披露的"路径构造"是否加标注（那是六爻侧代码改动，需 owner 点头）。

## 六、负例自证（`--selftest`，只改内存）

① 塞一个未登记候选；② 把 `readout_ledger.py` 判成 `写` 但不入 `CROSS_WRITES`；③ 登记表塞幽灵文件；
④ 注入一条同行写。
