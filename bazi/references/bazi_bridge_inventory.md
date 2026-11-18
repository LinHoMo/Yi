# 测试清单 ↔ tests 目录实存：一一对应（666 批）

> 清单真源：仓库根 `bridge_test.py` 的 `MAIN_STYLE_TESTS`（conftest 的 `collect_ignore` 也从它派生）。
> 机器断言：`bazi/tests/bridge_inventory_test.py`（在 `bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 本批**只核对与登记**，不动任何测试的断言内容。

## 一、为什么会有「跑了却等于没跑」

两科 `tests/` 混用两种风格：原生 pytest（顶层 `def test_`）由 pytest 直接收集；main 式（`def main()` ＋
`if __name__ == "__main__"`）被 conftest 的 `collect_ignore` 排除，再由 `bridge_test.py` 以子进程桥接。
危险在第三种：**名字带 `_test` 后缀、但没有 `def test_`、也没登记清单**的文件——pytest 会按文件名
把它 import 进来，收集到 **0 个用例**，于是「跑了，什么也没验」，而所有读数都是绿的。

## 二、本轮实抓（两处，均在六爻侧）

| 文件 | 症状 | 处置 |
|---|---|---|
| `liuyao/tests/use_god_dedup_test.py` | 668 批（六爻序号）建的「取用匹配文本去重」齿：`if __name__ == "__main__":` 式、**没有 `def main()`**，从未登记 | 登记进 `MAIN_STYLE_TESTS`；实跑 `Passed: 6/6` |
| `liuyao/tests/yingqi_switch_test.py` | main 式但从未登记，同样只有人手跑才会执行 | 登记进 `MAIN_STYLE_TESTS`；实跑 `Passed: 6/6` |

两例都**本身是好的**（断言成立、跑起来全过），问题只在「没人收集它」。这比失败更隐蔽：CI 绿、分数不动、
而这两条齿长期在库里空转。

## 三、判据（纯函数，便于负例只改内存）

1. 登记项**无重复**、路径一律 `<科>/tests/<文件>.py`、每个都在盘存在（不得幽灵登记）；
2. 每个 `<科>/tests/*.py`（`__init__.py` 除外）**恰好**属一类：已登记 / 原生 pytest / 被同目录其他测试
   `import` 的辅助模块——三类都不是即判红（说明它既不会进 CI，也不会被谁用到）；
3. 计数非零（清单 < 80 项或实存 < 80 个即红），防「扫了 0 个文件」式假绿。

## 四、实测

登记 **95** 项全部在盘、无重复；两科 tests 实存 **98** 个文件（已登记 95｜原生 pytest 3｜辅助模块 0）。
conftest 的 `collect_ignore` 随之从 92 项扩到 95 项——新登记的那三项从此真进 CI。

## 五、负例自证（`--selftest`，只改内存）

① 登记一条不存在的路径 → 「幽灵登记」；
② 从清单删掉一条真实文件（`bazi/tests/banhe_test.py`）→ 该文件「既没登记、也不是原生、也没被 import」；
③ 同一项写两遍 → 「清单里有重复登记」。

## 六、零行为变更

不改任何测试的断言与数据；两处新登记的文件本身跑得过（各 6/6）。tune 100.0%（n=61）／holdout 100.0%（n=279）
与金标双指纹不动属预期。**注意**：本批对六爻侧只是登记（跨科只读扫描 ＋ 清单加项），不改其任何测试逻辑。
