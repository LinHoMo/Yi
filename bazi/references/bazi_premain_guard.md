# 兜底入口之前，不许有裸崩点（728 批）

> 机器断言：`bazi/tests/premain_guard_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 前序：`references/bazi_crash_survival.md`（713 批 ①–⑩）、`references/bazi_crash_chain.md`（727 批）。

## 一、题目

707 批把 `try/except BaseException → _crash_dump()` 挂在 `if __name__ == "__main__"` 里。
727 批把链上每一步都补了痕。但这条兜底**只在 `main()` 之后才生效**：

```
第 59–60 行  from yishu_core.gate_kit import …     ← 崩在这里
第 1036 行   if __name__ == "__main__": try: …      ← 兜底挂在这之后
```

`core/` 被清、内核没同步、依赖缺——任何一条都会让 `check.py` 在兜底之前死掉，`_crash_dump`
接不住，`scratch/_check_run.log` 连创建都轮不到。控制台只剩一段没人接的 `ModuleNotFoundError`，
**"门根本没跑起来"这件事一个字节都没落盘**。

## 二、改法

把那两行内核 import 包进 `try/except Exception`，失败时先交一句**能照着做的处方**，再原样抛出：

```
**门禁自身起不来**：`bazi/core/yishu_core/` 不可用（ModuleNotFoundError: …）
  处方：跑 `python kernel/sync_kernel.py --write` 重新分发内核；…
  注意：这次的退出码不代表八字科校验结果——门根本没跑起来。
```

行为面：不吞异常、不改退出码语义（仍是非 0），只在 traceback 前面多三行；成功路径零变化。

**现场取证**（隔离副本，不碰仓库）：把 `check.py` 拷进临时目录、`core/` 留空后跑——
首行即该处方，退出码 1，`scratch/` 未被创建（正是本批要暴露的那件事）。

## 三、判据（AST 级，不执行）

1. 模块体只许：docstring／`import`／`from … import`／常量赋值（右值限纯调用）／`for`（体内限
   `sys.path.insert` 这类只动内存的）／`try`（仅内核 import 那一处）／`__main__` 的 `if`／函数与类定义；
2. 模块级**不许**任何裸表达式语句——`print(...)`／`open(...)` 这类副作用一律不许出现在导入期；
3. 常量右值不许调 I/O（`open`／`read_text`／`write_text`／`mkdir`／`run`／`Popen`／`unlink`／`rename`）；
4. 内核 import 必须在 `Try` 体内，且 handler 同时含「门禁自身起不来」与 `sync_kernel.py --write`；
5. `__main__` 块必须有 `except BaseException` 调 `_crash_dump()` 再 `raise`。

负例自证（只改内存）：① 模块级插 `open(...)`；② 整块带处方的 `try` 拿掉；③ `__main__` 的
try/except 拆掉；④ `except` 不再调 `_crash_dump()`。四个全红。

## 四、自咬

- 负例②最初写成"`    pass` ＋顶格的 import"，产出的源码**本身就是 SyntaxError**，测的是解析器不是判据；
  改成整块替换为等效的裸 import。
- 负例③最初只删 `try:` 那一行，留下悬空的 `except SystemExit:`——同样是 SyntaxError（`ast.py` 第 1045 行
  报错）。改成把整个 `__main__` 块换写成一行调用。
- 正例首跑被判红：`DISC = Path(__file__).resolve().parents[1]` 里的 `.resolve()` 被算作"非纯函数"。
  路径构造是纯的（只读 `__file__`，不碰盘），把 `resolve`／`joinpath`／`with_name` 列入白名单；
  模块级 `for _p in (...): sys.path.insert(...)` 只动内存，按 `PURE_SIDE` 放行。

## 五、边界

- 本门只管 `bazi/dev_tools/check.py` 的**导入期**；`main()` 内部的异常由 713／727 管；
- 它不判"处方文案对不对"，只判"有没有处方、有没有兜底"；
- 六爻侧 `liuyao/dev_tools/check.py` 的同类问题**未在本批处理**（跨科改动，待 owner 拍板）。
