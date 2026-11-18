# 六爻侧自证的实测记录（702 批）

> 真源：`liuyao/dev_tools/*.py` 的 `--selftest` 分支（实战一次全跑，此后静态登记）。
> 机器断言：`bazi/tests/liuyao_selftest_red_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内），只核登记不实跑。
> 【跨科只读】只读源码文本，不执行、不写六爻目录。

## 一、怎么测的

`scratch/_probe702.py`：快照 `liuyao/**`（排除 `data/cache`、`data/feedback`）→ 逐个跑
`python -X utf8 liuyao/dev_tools/<x>.py --selftest`（每份限时 240s）→ 再快照取差集。
共 **69 份**（"字面量含 `--selftest`"的口径），合计 **239 秒**，非零 **6 份**，慢于 30s 的 1 份
（`sweep_selftests.py` 184.9s——它本身就在跑全部门）。

## 二、第一层：口径错了 2 份（这是本批真正的收获）

69 份里有 **2 份自己并不接受这个旗标**，只是把 `--selftest` 转给别的脚本：

- `liuyao/dev_tools/check.py`：`--selftest` 实跑时 **rc=2**，报 `unrecognized arguments: --selftest`;
- `liuyao/dev_tools/static_enhancement_guard.py`：同型（转调）。

八字侧完全对称，也是 2 份：`bazi/dev_tools/check.py`（门的总调度，只收 `--raise`／`--fast`）、
`bazi/dev_tools/check_feedback.py`（转调 `feedback_store.py` 的自证）。

所以"带 `--selftest`"必须按**自己注册了没有**来判，不能按字面量出现：

| 侧 | 字面量 | 真注册 |
|---|---|---|
| 八字 `dev_tools` | 35 | **33** |
| 六爻 `dev_tools` | 69 | **67** |

701 批的 35／69 因此虚高。702 批把 700／701 两道门的口径一起改成"真注册"，并把 4 份"只调用不收旗标"
的文件登记成 `CALLERS_ONLY`（附理由；若哪天它真注册了，门会红并要求同批上调下限）。

## 三、第二层：真红 5 份（登记，不修）

| 文件 | 报的什么 | 判断 |
|---|---|---|
| `governance_map.py` | `× selftest：注入损坏` | 注入损坏后**没判红** —— 自证不成立 |
| `open_bushi_yingqi_candidates.py` | `篡改判卷行 → 指纹漂移被抓` | 文案说"被抓"，rc 却是 1 —— 负例没被抓 |
| `verify_bushi_yingqi_candidates.py` | `健康副本放行` | 负例没被抓 |
| `readout_ledger.py` | `QUICK_SKIP 指向不存在的项：['liuyao.wiki top1/top3(31.8/61.4)']` | 台账条目引用了**已不存在**的读数项（810 批改口径后过期） |
| `sweep_selftests.py` | `恢复后仍有 FAIL/NOTIMPL：[…governance_map.py…]` | **级联**：它把上面几条汇总成 FAIL |

前 3 条是"负例没抓到东西"（自证实际在空转），第 4 条是登记过期，第 5 条是级联汇总。
**六爻侧的改动需 owner 点头**，所以本批只登记：`LIUYAO_RED` 5 条 + `RED_N = 5`，门核三件事——
红项仍在盘、仍真注册、条数等于登记值。修好一条就同批下调，新增一条就同批补登记。

## 四、一份必须说明的旁证：我跑的时候六爻树也在动

前后快照差集：**新增 0、删除 0、改动 4**。4 份里 2 份是**同字节重写**（`liuyao/dev_tools/check.py`、
`governance_map.py`，mtime 变、内容哈希不变），另 2 份是**内容真变了**：

- `liuyao/docs/CHANGELOG.md`（+17 行，是六爻**第八百一十二批**的完整条目）
- `liuyao/references/liuyao_closed_levers.md`（+1 行，同批表格行）

那两处不是本门造成的（自证不会写 CHANGELOG），是**同一时段有人在六爻侧做 812 批**。此事必须写在账上
而不是悄悄归因给探针——否则"谁改的"就永远说不清。副作用的结论只有一句：
**自证跑完没有新建/删除任何文件**；改动能不能归给自证，要看内容（上面两份明显不能）。

## 五、为什么这道门不实跑

69 份要 4 分钟，还要驱动一个"自己就在跑全部门"的 `sweep_selftests`（184.9s）。放进默认门会让每次全跑
变成 7 分钟量级，而且每跑一次就在对方目录里制造一次 mtime 抖动。所以默认门只做**登记在位核对**，
实跑留在取证时手动做（本批就是这么做的）。

## 六、负例自证（`--selftest`，只改内存）

① 红项条数与登记值不符；② 幽灵红项（不在盘）；③ 扫描面为 0；④ 把一份"字面量有、真注册无"的文件
（`liuyao/dev_tools/check.py`）登记成红。
