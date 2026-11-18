# 崩栈链上每一步都必须留痕（727 批）

> 机器断言：`bazi/tests/crash_chain_steps_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 前序：`references/bazi_crash_survival.md`（713 批，判据 ①–⑩）。

## 一、题目

707–719 把三处留存（`scratch/`、系统临时目录、`logs/`）和缺口病历 `# 留存缺口：<处>=<异常类型>`
建起来了。727 复查 `_crash_dump()` 全文，发现**链头还是三处静默**：

| 位置 | 原来 | 后果 |
|---|---|---|
| 整函数外层 `except OSError: pass` | 链头一崩就吞掉 | "崩栈一个字都没写出来"无人知情 |
| 缺口病历的**投递**（往已写成的副本末尾补缺口行） | `except OSError: pass` | 缺口行没投递出去，永远看不见 |
| `_last_section()` 的 guard | 只吞 `OSError` | 别的异常（如 `UnicodeDecodeError`）把崩栈本身顶掉 |

三处共性是"失败时不留痕"——而这条链的全部意义就是**失败要留痕**。

## 二、改法（零行为变更）

只把"吞掉"换成"记一句"，成功路径一行未动：

1. 链头 `except OSError as _e:` → `print(f"崩栈链断：{type(_e).__name__}", file=sys.stderr)`；
2. 投递 `except OSError as _e:` → `gaps.append("carrier=…")` ＋ stderr
   `崩栈缺口未投递：<路径>（<类型>）`；
3. `_last_section()` 的 guard：`except OSError` → `except Exception`。

正常崩栈产出（三份副本、`logs/` 留档块、缺口行）与 713 判据 ①–⑩ 完全一致：
`crash_survival_test.py` 复跑仍绿。

## 三、判据（源码级，不执行 `_crash_dump`）

本门不真跑崩栈（否则每次自证都要在仓里写一份崩栈现场），只读 `check.py` 源码：

1. 三处写点（`scratch/`、`temp=`、`logs=`）各自有 `gaps.append(f"<处>=…")`；
2. 链头的外层 `except` 后续**代码行**里有「崩栈链断」，且不是 `pass`；
3. 投递处带 `carrier=`；
4. `_last_section()` 的 guard 是 `except Exception`；
5. 整函数里 `except OSError: pass` 的残留数＝0。

负例自证（只改内存）：① 外层改回 `pass`；② 删掉 `logs=` 缺口记录；③ guard 改回 `OSError`；
④ 投递处改回 `pass`。四个全红。

## 四、自咬

判"链头有没有交 stderr"时，注释里那句"``except OSError: pass`` 会让…"把 `pass` 混进了判断窗口，
正例被判红。改成**只看代码行**（跳过 `#` 开头的行）后才对。

## 五、边界

- 本门判"有没有留痕"，不判留痕**内容**是否准确（那是 713 判据 ①–⑩ 的活）；
- `carrier=` 缺口只在投递失败时出现，不写进任何文件、只在 stderr，所以 713 的
  `GAP` 正则（只认 `scratch`／`temp`／`logs`）保持原样，不扩面；
- 715 遗留未撤：镜像落系统临时目录，系统清理后会失效（`logs/` 留档已缓解）。
