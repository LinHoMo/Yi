# 超时口径（706 批）

> 真源：`bazi/dev_tools/check.py` 的 `run()` 包装器 ＋ `bazi/core/yishu_core/gate_kit.py:run_step()`。
> 机器断言：`bazi/tests/timeout_margin_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 【跨科只读】只读源码文本。

## 一、余量：今天够用

706 批逐条单跑 `bazi/dev_tools/check.py` 里 **34 个**字面量步骤（cwd=学科根、不设超时）：

| 步骤 | 实测 |
|---|---|
| `dev_tools/check_cli_encoding.py --selftest` | **12.38s（60s 的 21%）** |
| `dev_tools/check_regex_lists.py --selftest` | 3.24s |
| `dev_tools/check_source_readings.py --selftest` | 1.26s |
| 34 步合计 | **27.1s** |

余量充足——但"充足"是**实测**出来的，不是设了 60 就安全。门要求任何一步不得超过超时的 **50%**
（30s），涨上去就得同批抬超时，不许悄悄贴顶。

> 注：整门跑约 150 秒，其中大头是**在进程内**做的评测（不是子进程步骤），34 个字面量步骤只占 27 秒。

## 二、真缺陷（已复现）：超时不是"失败"，是"整个门崩"

`core/yishu_core/gate_kit.py:36-39`：

```
proc = subprocess.run(argv, cwd=str(cwd), …, timeout=timeout, env=utf8_subprocess_env())
return proc.returncode, (proc.stdout or "") + (proc.stderr or "")
```

**没有 `except subprocess.TimeoutExpired`**。复现（706 探针，临时目录、睡 5 秒的脚本）：

| 调用 | 结果 |
|---|---|
| `run_step(["slow.py"], cwd=tmp, python=True, timeout=2)` | **抛 `TimeoutExpired`** |
| `run_step(["slow.py"], cwd=tmp, python=True, timeout=None)` | 正常返回 `rc=0`、`out='done'` |

后果：任何一步超时，`code, out = run([...])` 这行**永远不会返回**，异常一路冒到 `main()`，
`check.py` 以 **traceback 崩掉**。报出来的不是"第 N 步超时 60s"，而是"这个门自己炸了"——
而 `check.py` 崩掉时**所有小节的结论都丢了**，读的人只看到最后一个 traceback。

## 三、为什么只登记不修

`gate_kit.py` 是**生成产物**：由 `kernel/` 写出、`[35]` 门做字节比对（`AGENTS.md` §二）。
改它必须改 `kernel/` 再 `sync_kernel.py --write`，**两科核心一起动**，且 `devkit/MANIFEST.json`
里的登记要同批对齐——**需 owner 点头**。所以本批只取证＋登记，修法写在这里备查：

> 在 `run_step()` 里捕 `TimeoutExpired`，返回 `(-9, f"TIMEOUT after {timeout}s")`，
> 让调用方的 `if code != 0` 分支接住它，把"超时"变成一条**说得清**的失败。

## 四、触发线

门里有一条**反向**判据：一旦 `gate_kit.run_step` 里出现 `except …TimeoutExpired`，本门判红，
要求同批撤掉这条登记、并把这里改成正向断言。这样"修好了却没人改账"也会被抓——本仓反复清除的
正是"登记从待办变成假事实"这一类（`AGENTS.md` §六.2）。

## 五、负例自证（`--selftest`，只改内存）

① 实测表塞一个超 50% 的耗时；② 包装器没有 `timeout=`；③ 扫描面无步骤；
④ 触发线翻转（假装已修）；⑤ 实测表幽灵项（脚本不在盘）。

## 六、707 批：崩溃不再是黑屏（已落地）

706 批登记的"超时会让整门 traceback 崩"没办法就地修（`gate_kit` 是生成产物），但它暴露的具体伤害
可以马上处理：**一崩，前面所有小节的 √ 与读数一起消失**，读的人只看到最后一个 traceback，只能全文重跑。

707 批在 `bazi/dev_tools/check.py` 里加两处旁路（判据一个没动）：

- `_Tee`：`main()` 一开始把 `sys.stdout` 接到 `scratch/_check_run.log`，逐行 flush——正常跑完是一份
  完整日志，崩在半路也留得下"前面哪几节已经过了"；
- `_crash_dump()`：入口 `__main__` 处捕 `BaseException`（**不吞**，落盘后照样 `raise`），把 traceback
  写 `scratch/_check_crash.txt`。

两处都落 `scratch/`（`write_sites_test` 已登记 `check.py` 的落点含 `scratch`，89 行写操作逐项相符）。
实测：`--fast` 跑一遍 → `_check_run.log` 75,693 字节、含 `[7]`／`[44]`／通过行；人为抛一层异常调
`_crash_dump()` → `scratch/_check_crash.txt` 末行 `RuntimeError: …`。

门里补判据⑥（`_Tee` ＋ `sys.stdout = _Tee(` ＋ `_crash_dump()` 三件都在）与负例⑥（旁路被拆）。

## 七、708 批：崩栈不许跨次（已落地）

707 把崩栈落进 `scratch/`，但它是"崩了才写"：**这次跑通、上次崩过**，旧文件会一直躺着，读的人一看
就以为"又崩了"——陈旧崩栈就是假事实。708 在 `main()` 开跑处加一步复位：

```
_stale_crash = DISC / "scratch/_check_crash.txt"
try:
    if _stale_crash.exists():
        _stale_crash.unlink()
except OSError:
    pass
```

**实测**：植入一份"STALE 崩栈"→ 跑 `--fast` → 门绿 → 文件**已不存在**。
路径写成 `scratch/_check_crash.txt`（含 `scratch/` 前缀）是刻意的：死链门只对 `scratch/` 这类运行目录
豁免，写裸文件名会被当成"盘上不存在的文件"判红（708 首跑就踩了这条，注释里的裸名也一起被点名）。

门里补判据⑦（`_stale_crash.unlink()` 必须在）与负例⑦（不复位即红）。

## 八、709 批：崩栈自己说断在哪（已落地）

707 把 stdout 与崩栈拆成了两份文件，读的人得自己**对齐时序**才能判断"崩在第几小节"。709 让
`_crash_dump()` 顺手把旁路日志里最后一个 `[N] …` 抄进崩栈文件头：

```
末小节：[44] 覆盖水位（references/tests）

Traceback (most recent call last):
  …
```

`_last_section()` 的逻辑是"从日志末尾往前，取第一条 `[` 开头且第二字符是数字的行"，取不到就写
「（尚未进入任何小节）」——崩在第一节之前也算说得清。

**实测**：把日志内容写成 `[1]`／`[7]`／`[44]` 三节 → `_last_section()` 返回 `[44] …`；
随后抛一层异常调 `_crash_dump()` → 崩栈头两行正是 `['末小节：[44] …', '']`。

门里补判据⑧（`末小节：` 与 `_last_section()` 都在）与负例⑧（崩栈不写末小节即红）。

