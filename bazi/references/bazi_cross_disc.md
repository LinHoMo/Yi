# 零耦合的运行时可判部分：不跨科写、不跨科 import、跨科读要标（684 批）

> 真源：`AGENTS.md` §二「零耦合」第 1／2 条。机器断言：`bazi/tests/cross_disc_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 第 1 条（无 import）早有 AST 级扫描；**第 2 条（无跨科写）此前只在账台文字里**，本批补上实现。

## 一、被断言的原文（§二）

> 1. **无 import**：两科之间不得有任何 `import` 与 `sys.path` 越界引用（AST 级扫描，账台有断言）；
> 2. **无跨科写**：某一科的脚本**不得往另一科的目录里写任何文件**（含 `scratch/`——被 gitignore 不脏树，
>    但仍是跨科副作用）。跨科**只读**（统计、探针、对拍）允许，但必须在调用处写明「跨科只读」，
>    且产物一律落系统临时目录。

## 二、三条判据

| # | 判据 | 实测 |
|---|---|---|
| ① | 任一科源码里，同一行既出现另一科名又出现写操作标记（`write_text`／`write_bytes`／`json.dump`／`open(`／`mkdir`／`copy`／`move`／`unlink`／`rename`／`rmdir`）→ 红 | **两向各 0** |
| ② | 同一行改 `sys.path` 且含另一科名 → 红（§二 第 1 条的常见绕法：AST 扫描管不到字符串拼的路径） | **两向各 0** |
| ③ | 本科代码构造另一科**路径**（`"<科>/` 或 `"<科>" / "…"`）的文件，必须含「跨科只读」 | bazi 侧 3 个全合规（1 个夹具豁免） |

扫描面：`bazi/**/*.py` **331** 个、`liuyao/**/*.py` **186** 个。

## 三、本批实抓的一处缺标注（已补）

`dev_tools/check_feedback.py` 的 `CORE_COPIES` 里有
`ROOT / "liuyao/core/yishu_core/feedback.py"`——它**真读**六爻孪生内核（算 md5 比两科核心是否一致），
但文件里没有「跨科只读」字样，与 §二 第 2 条「必须在调用处写明」不符。**只加一行注释**，不改行为。

## 四、登记豁免（不弱化判据，只说明）

`dev_tools/check_house_conventions.py` 的 `neg` 列表是**假路径夹具**（`liuyao/scratch/…`、`liuyao/data/…`
喂给命名规约门的负例靶子），不读不写，登记在 `FIXTURES`，理由写在门里。

## 五、披露（登记不改，改动属跨科写，需 owner 点头）

六爻侧同一条规则有 3 个文件构造了 `bazi` 的路径却没有「跨科只读」标注：

- `liuyao/dev_tools/check_raise_regression.py`（`BZ_CHECK`／`BZ_BASE`，`--with-bazi` 才跑）
- `liuyao/dev_tools/readme_reconcile.py`（读 `bazi/README.md` 的数）
- `liuyao/dev_tools/sweep_selftests.py`（`SCAN_DIRS` 含 `bazi/dev_tools`）

`liuyao/dev_tools/readout_ledger.py` 已有标注。**门对六爻侧只统计不判红**（`ENFORCE = "bazi"`）——
写六爻侧文件本身就是跨科写，必须 owner 点头，本批不擅动。

## 六、判据的边界（诚实写清）

本门只认**同行字面量**。路径若先赋给变量、几行后再写，静态看不出来——这类留给人工 review，门不假装覆盖。
另外「跨科写」的判据是「写标记 + 另一科名同行」，因此把两科名都写进同一常量（如
`MIN_FILES={"bazi":23,"liuyao":16}`）不会误判——那是门内两科对照表，不是路径。
