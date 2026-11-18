# 治理表与现场对账＋跨科写的反向（697 批）

> 真源：`bazi/docs/GOVERNANCE-MAP.json`（59 行）＋ `bazi/dev_tools/*.py`（59 个）＋
> `dev_tools/check.py` 的引用 ＋ `liuyao/**/*.py` 里"写治理表"的落点。
> 机器断言：`bazi/tests/governance_map_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、这张表是什么

`docs/GOVERNANCE-MAP.json` 是 `docs/` 里唯一的机器件，记录每个 dev_tools 脚本的治理档位
（`blocking`／`nightly`／`ondemand`／`build`／`tool`）、有无守卫、**是否被 check.py 执行**（`run_by_check_py`）、
以及 docstring 首句。它由**六爻侧**的 `liuyao/dev_tools/governance_map.py` 生成。

## 二、五条判据与实测

| 判据 | 实测（697 批） |
|---|---|
| ① 表行 ↔ 盘上脚本双向一致 | 59 ＝ 59，无幽灵行、无漏行 |
| ② `run_by_check_py` ↔ check.py 是否引用 `dev_tools/<名>` | 59/59 逐条相等 |
| ③ `unclassified`／`curated_but_missing` 为空 | 均空 |
| ④ `blocking_not_referenced` 空；软清单 `referenced_not_blocking` 每条成立、条数＝登记 4 | 硬 0、软 4 |
| ⑤ 反向跨科写方必须登记 | **1 处**：`liuyao/dev_tools/governance_map.py` |

**第②条为什么值得单独做**：`run_by_check_py` 是这张表里唯一的"行为事实"字段。表说"被执行"而代码没引用＝
假闸门；表说"没执行"而代码真引用了＝表滞后（519 批就出过：接线改了、产物没重生成，六个脚本的标记仍是 `false`，
522 批才补）。机械对账把这类滞后压在一批之内。

**软清单为什么钉条数**：`引用 ⇏ blocking` 是**合法形态**（被 `required` 存在性清单提及但未执行，
如 `diff_tiaohou_vs_head.py`）。既然是合法的，它就最容易悄悄变长——每加一条都"看起来合理"。
钉住条数（现 4）后，任何一条进出都必须同批改登记值并写进 CHANGELOG。

## 三、新发现：跨科写的**反向**（六爻 → 八字）从没被扫过

684 批的跨科写门是 `ENFORCE = "bazi"`——它扫的是"八字脚本往六爻目录写"。**反向这一向没有门。**

697 批往下扫，抓到一处真实的跨科写：

```
liuyao/dev_tools/governance_map.py:290
    dst = ROOT / disc / "docs" / "GOVERNANCE-MAP.json"     # disc 取 ("liuyao", "bazi")
    write_stable(dst, out["disciplines"][disc])
```

它按字面违反 AGENTS §二「某一科的脚本不得往另一科的目录里写任何文件」。但这条**按行字面量扫不到**——
路径由 `disc` 变量拼（689 批已经在别处踩过同一坑：86 行写操作里 81 行的路径是变量拼的）。

**本批怎么处置**：只登记、不擅改（改 AGENTS 或改生成器都是 owner 的裁决面）。门把它钉成 `CROSS_WRITES`
（1 条），并写明理由：治理表是**跨科汇总件**——它必须扫两科才能出这张表，两科各落一份是它的定义。
换句话说这不是"某个科的脚本顺手写了邻居"，而是"汇总件天然跨科"。要让这条与 §二 不打架，只有两条路：
(a) 给 §二 加一条"汇总件除外"的口径；(b) 把生成器拆成两科各写自己那份。两条都动结构，等 owner 点头。

## 四、判据边界

- 第⑤条只认"路径字面量 ＋ 4 行内出现写调用"的形态。只有读方会被排除（`readout_ledger.py` 读两科的治理表
  做一致性断言，697 批自咬过一次：第一版把读方也当写方）。
- 只扫"写治理表"这一族；六爻侧其他跨科构造（684 批已披露的三处路径构造）不并入本门。
- 表本身是产物：本批不改它一个字节（改它要走生成器重跑，否则下次重生成即漂移）。

## 五、负例自证（`--selftest`，只改内存）

① 注入幽灵行；② 翻一行的 `run_by_check_py`；③ 注入未登记的反向写方；④ 软清单登记值改小。
