# 两科崩栈兜底的现状差异（729 批）

> 机器断言：`bazi/tests/liuyao_guard_parity_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 只读核对：**不改六爻**（跨科改动要 owner 拍板）。前序：`bazi_premain_guard.md`（728 批）。

## 一、为什么量

728 批只在八字侧给导入期崩点加了处方。六爻侧 `liuyao/dev_tools/check.py` 到底什么状况，
此前**没有测量过**——"两科同款门"是印象，不是读数。本批把印象换成数字。

## 二、实测（729，六爻门 1143 行）

| 项 | 八字 `bazi/dev_tools/check.py` | 六爻 `liuyao/dev_tools/check.py` |
|---|---|---|
| `_Tee`（输出旁路落 `scratch/_check_run.log`） | 有 | **无** |
| `_crash_dump`（三处留存 ＋ 缺口病历） | 有 | **无** |
| `_last_section`（末小节） | 有 | **无** |
| 导入期 `yishu_core` import 带处方 | 有（728 批） | **无**（裸 import，第 33／37／42 行） |
| `__main__` 崩栈兜底 | `try/except BaseException → _crash_dump()` | **裸** `raise SystemExit(main())` |

结论一句话：六爻门一旦崩（含导入期与运行期），**控制台一段裸 traceback、盘上零痕迹**。
这不是"已知缺陷"，是"没量过的差异"。

## 三、判据（现状棘轮）

1. 八字侧四件（`class _Tee`／`def _crash_dump`／`def _last_section`／「门禁自身起不来」）必须在——
   防本批文档说"八字有"而实际被撤；
2. 六爻侧**不许**出现 `def _crash_dump`／`def _Tee`／`def _last_section`／「门禁自身起不来」——
   一旦出现，说明现状变了（被补上或别的批次动过），本门判红逼同批改登记；
3. 六爻 `__main__` 仍是裸 `raise SystemExit(main())`；
4. 六爻行数在 1143±20 内（大改会漂出行数区间，同样判红）。

负例自证（只改内存）：① 六爻被补上 `_crash_dump`；② 八字 `_Tee` 被删；③ 六爻文件缺失；
④ 六爻行数漂出区间。四个全红。

## 四、这是"状态登记"，不是"改进"

本门红不代表六爻变好或变坏，只代表**现状与登记不符**。要让六爻也具备崩栈兜底，需要：

- 改 `liuyao/dev_tools/check.py`（六爻侧生产文件），并在 `liuyao/docs/CHANGELOG.md` 登记；
- 同步改本文件的上表与 `bazi/tests/liuyao_guard_parity_test.py` 的 `LIUYAO_ABSENT`；
- 两科崩栈格式若要对齐，`logs/check_crash.log` 的块格式（`# ---` 分隔、`# crash pid=`）要一起定。

这三步都跨科，本批**未做**，已作为未决项登记。

## 五、边界

- 只在 `bazi/tests/` 下读六爻源码，属 AGENTS §二 允许的**跨科只读**（不写、不改、不 import）；
- 行数棘轮是粗栅栏：它拦不住"同长度换实现"，那类改动由 `liuyao/dev_tools/check.py` 自己的门负责。
