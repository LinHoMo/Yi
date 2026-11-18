# 惰性遍历 + 裸读 = 整门偶发崩（739 批）

> 机器断言：`bazi/tests/transient_read_guard_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 现场：736、738 两批首跑各撞一次；本批不再把它当噪声。

## 一、事实（先摆证，再改）

736 首跑、738 首跑，整门都在 `check_cli_encoding` 的 `--help` 探针处报：

```
× CLI 编码退化：tests/flag_registration_test.py → stderr 有异常回显：FileNotFoundError: ...
```

对照实验（全部做过）：

| 做法 | 结果 |
|---|---|
| 单独跑 `flag_registration_test.py` 5 次（Yi 根／`bazi` 根／系统临时目录 cwd，含 `PYTHONIOENCODING=cp936 --help`、含 `PYTHONUTF8=1`） | 全绿 |
| 单跑 `check_cli_encoding.py` 连跑 3 次（PATH 补 git） | 全绿 |
| 整门复跑 736／737／738 各一次 | 全绿 |
| 整门首跑 736／738 | **各红一次** |

**结论：这是"只在整门里、偶发"的缺陷，不是噪声，也不是 PATH 缺 git（那是另一条已登记的老问题）。**

## 二、根因

`flag_registration_test.py::scan_code()` 用 `ROOT.rglob("*.py")` **惰性**遍历仓库，随后**裸读**：

```python
for p in sorted(ROOT.rglob("*.py")):
    ...
    src = p.read_text(encoding="utf-8", errors="replace")   # ← 没有兜底
```

列出来与真读之间，文件可能已被别处自检的夹具删掉（`_selftest_*` 一键建一键删）。721 只在
`registers()` 里加过 `OSError` 兜底，**仓库级全扫这一处一直是裸的**。

## 三、处置

- `scan_code()` 的读取包 `try/except OSError`：消失的件记进 `VANISHED`（仓库相对路径）；
- `VANISHED` 非空时**逐份点名并计数**打 NOTE——**跳过必须留痕**，否则"修崩"就变成"修成静默"；
- `registers()` 的兜底保留（721）。

## 四、判据

1. `scan_code()` 里 `read_text` 在带 `OSError` 处理器的 `try` 体内（AST 判定，非文本）；
2. `registers()` 同样；
3. `VANISHED` 存在，且以 `if VANISHED:` 作为打印条件；
4. **功能实证**：把 `Path.read_text` 换成"读 `bridge_test.py` 就抛 `OSError`"的桩，调真 `scan_code()`
   必须不崩且记进 `VANISHED`——这条是真跑，不是读源码。

负例自证：① 抽掉 `scan_code` 的 try（AST 立刻报）；② 抽掉 `registers` 的 try；③ 把
`if VANISHED:` 换成 `if False:`；④ 桩抛 `ValueError`（不是 `OSError`）时**必须照旧崩**——
证明兜底只兜"文件消失"，不吞别的缺陷。四个全红。

## 五、自咬

负例③第一版只把 `if VANISHED:` 换成 `if False:`，而判据是"源码里有没有『读取时已消失』这句文案"，
文案还在 → 判不红；改成同时认 `if VANISHED:` 这个**条件表达式**才测到。与 727／732／737 同族：
**判"有没有做"要认结构，不能认文案。**

## 六、边界

- 只修"读取消失"这一类；**别的 OSError 也一并跳过**（`PermissionError` 等）——这是刻意的取舍：
  仓库级全扫里读不到一份 `.py` 不该让整门崩，但会打 NOTE 点名，人工可核；
- 不覆盖 `check_cli_encoding.py`（那是 `devkit/shared` 生成物，改它要走 devkit 同步流程）；
- 六爻侧 `tests/` 里同类"惰性遍历 + 裸读"未核（跨科，待 owner）。
