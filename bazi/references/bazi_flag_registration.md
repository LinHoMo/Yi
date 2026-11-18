# 旗标注册面：谁在给"不注册"的脚本传旗标（703 批）

> 真源：全仓 `.py` 的 AST 调用节点 + `.github/workflows/ci.yml` 的 `python` 行。
> 机器断言：`bazi/tests/flag_registration_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内；703 建门，704 改口径）。
> 【跨科只读】读 `liuyao/**/*.py`、`devkit/`、`kernel/` 的源码文本做 AST 判定，不执行、不写。

## 一、为什么要问这个

702 批把"带 `--selftest`"从字面量口径改成真注册口径，发现 4 份脚本**自己不注册**该旗标、只把它
转给别的脚本（`bazi/dev_tools/check.py`、`bazi/dev_tools/check_feedback.py`、
`liuyao/dev_tools/check.py`、`liuyao/dev_tools/static_enhancement_guard.py`）。

顺着就是一个真问题：**有没有人反过来给它们传 `--selftest`？** 传了会怎样——`argparse` 报
`unrecognized arguments` 并以 **rc=2** 退出。放在门里，那个门会把"脚本根本没跑自证"当成失败或噪声；
放在 CI 里，整条流水线就在那一行断。它比死链隐蔽：**看起来在跑自证，其实脚本连旗标都不认。**

## 二、实测读数（703 批 → 704 批改口径后）

703 批只看"**同一个参数容器**里既有 `.py` 又有 `--selftest`"这一种形状。704 批量出它漏掉多少：

| 扫描面 | 703 口径 | **704 口径** |
|---|---|---|
| 带 `--selftest` 的代码调用 | 18 处 | **61 处**（＋动态登记 2 处） |
| 其中 `ci.yml` 的 `python … --selftest` 行 | 4 行 | 4 行 |
| 指向"不注册该旗标"的脚本 | 0 处 | **0 处** |

**同一个"0"**，但分母从 18 变成 61——703 只看得见三成的调用。改口径后仍是 0，这个 0 才算数。

三种此前**全被静默跳过**的形状：

| 形状 | 实例 | 为什么旧判据看不见 |
|---|---|---|
| 循环里的变量当脚本名 | `bazi/dev_tools/check.py:549` `run([script, "--selftest"])` | 参数里没有 `.py` |
| 运行时登记表当脚本名 | `liuyao/dev_tools/sweep_selftests.py:91` `[…, rel, "--selftest"]` | `rel` 来自 `declared_files()` |
| 路径由表达式拼出 | `bazi/dev_tools/check_feedback.py:53` `str(DISC / "dev_tools/feedback_store.py")` | 字面量裹在 `str(...)` 里 |

这三条都在 704 变成了**看得见且判得对**：前两条按循环源／动态登记核对，第三条改成"参数里任意深度的
字符串常量"都能取到。改口径后门自己又咬了两处：

- **路径基准错**：`dev_tools/__no_such__.py` 是相对**学科根**的（两科都有 `dev_tools/`），旧 `resolve()` 只认仓库根
  → 一口气报出 11 条"解析不到唯一文件"（`check_doc_refs.py`、`check_rule_registry.py` …）。改为
  "调用方所在学科根 → 仓库根 → 唯一同名文件"三级查找。
- **动态目标必须有账**：`sweep_selftests.py:91` 与 `selftest_face_test.py:106` 的目标确实静态解析不到，
  于是立 `DYNAMIC` 登记表（2 条，逐条写理由），并加一条审——登记的行若在盘上找不到这条调用，判红
  （负例⑦"幽灵动态登记"）。

> 顺便记下：703 那版"0 处"是**真的没有违规**，只是**看得太少**。两者都是"绿"，但绿的分量差三倍。

## 三、判据（三道门都靠 `resolve()`）

1. 一个 Call 的**参数容器**里若既出现一个 `.py` 又出现 `--selftest`，被调脚本必须**自己注册**该旗标；
2. `ci.yml` 的每条 `python … --selftest` 同样要过判据 1；
3. 扫描面非零（`.py` 与 `ci.yml` 都要扫到东西）。

判据只看**代码**，不看注释与 docstring——注释里写"`check.py` 只以 `--selftest` 调本门"是合法的，
那说的是 check.py **给**本门传旗标，方向正好相反。

## 四、两处自咬（都记下来）

① **第一版把散文判成调用**：按"整段源码含 `--selftest` 字面量"抓 Call 节点，`readout_ledger.py` 里一段
跨多行的 `add("governance(93/59…", "…ab_golden.py…")` 散文恰好含 `--selftest` 字样 → 误报
"给 `ab_golden.py` 传旗标"。改正：只看**参数容器内的字符串**（`ast.List` 元素或单串命令）。
② **同名脚本解析失败**：只按文件名找，两科各有一份 `check.py` → 两个候选 → 返回 `None` → **静默漏判**
（负例①因此判不红）。改正：`resolve()` 先认仓库相对路径，再退回"唯一同名文件"。

## 五、负例自证（`--selftest`，只改内存）

① 注入一条 `run(["bazi/dev_tools/check.py", "--selftest"])` 的假调用；② 注入一条 ci.yml 假 `python` 行；
③ 扫描面清空；④ 把全部脚本反判成"未注册"；⑤ 循环源里塞一份不注册的脚本；⑥ 一条"无法归因"的调用；
⑦ 幽灵动态登记（登记的行在盘上不存在）。
