# 文档里的命令行：路径之外还得"跑得起来"（695 批）

> 真源：`references/*.md`、`docs/*.md`、`README.md`、`SKILL.md`、根 `CONTRACT.md`／`AGENTS.md` 里的
> `python <脚本> [旗标]` 命令 ＋ 各脚本 `add_argument()` 注册表 ＋ `bridge_test.py` 名单。
> 机器断言：`bazi/tests/doc_commands_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、为什么路径门不够

死链门只判**路径可达**。它管不到三类错：

1. **旗标不存在**：文档里写了一条带 `--notes` 的命令，而那条命令指向的脚本根本没注册这个旗标 —— 抄命令的人第一次跑就撞；
2. **命令指向没人执行的测试**：文件在盘、路径也对，但不在 `bridge_test.py` 名单里 → 没有任何入口会跑它；
3. **入口自身跑不起来**：`--help` 都报错（缺依赖、import 就炸）。

本批把这三条都做成判据（外加"文档提到的测试必须在 bridge 名单"）。

## 二、实测（695 批）

- 文档命令 **59** 条，涉及 **37** 个脚本；
- 每个 `--flag` 都在脚本的 `add_argument()` 里注册过（0 条未注册）；
- 非 `tests/` 的入口 `--help` 全通（`tests/` 一律不跑：没有 argparse 的测试会被 `--help` 一跑到底）；
- 文档提到的测试**全部**在 `bridge_test.py` 名单里（盘上唯一不在名单的 `.py` 只有 `tests/__init__.py`）。

## 三、本批抓到的真缺陷：`build_t2s_table.py` 的 `--help` 跑不出来

它把 `import zhconv` 写在**模块级**、失败即 `SystemExit`，于是没装 `zhconv` 的机器上
`python dev_tools/build_t2s_table.py --help` 直接 rc=1 —— 而这份命令行在文档里被点名（AGENTS §三 要求
每个 CLI「`--help` 可看」）。它同时**没有 argparse**，传参无处可去。

修法（零行为变更）：① 加 `argparse`（`--out`，默认仍是 `dev_tools/t2s_table.json`，输出行照旧）；
② 把 `zhconv` 的导入收进 `_load_zhconv()`，**只在真跑生成时才需要**——`--help` 因此可在无依赖环境用。
生成结果与旧版字节级相同（同一张表、同一写出路径、同一打印内容）。

## 四、判据边界

- 只解析 `python <路径> [--flag…]` 这一种形态；`pip install`、shell 变量、行内续行（`\`）不在范围内
  （续行里的旗标落在同一行正则之外，宁可漏判也不误判）。
- 只判 `tests/` 之外脚本的 `--help`；测试文件一律不执行（它们多数没有 argparse，`--help` 会真跑测试）。
- 旗标注册表取 `add_argument("--x"` 的字面量：子命令式的 `add_subparsers` 暂不覆盖，若有文档这么写会漏判
  （当前 59 条里没有）。
- 命令数下限 40：低于即红，防正则或文档面失效导致"0 条也算过"。

## 五、负例自证（`--selftest`，只改内存）

① 注入不存在的脚本；② 注入未注册旗标；③ 命令数压到 0；④ 注入盘上存在但不在 bridge 名单的测试（现取 `tests/__init__.py`）。

**负例④踩过一次坑**（记在这里免得复读）：第一版拿 `tests/` 下一个并不存在的测试名当靶子，结果**负例恒绿**——
因为文件不存在，判据①（脚本不存在）先命中并 `continue`，判据④根本没轮到。换成真实存在的
`tests/__init__.py` 才测到④本身；同时发现条件 `"/tests/" in script` 对以 `tests/` 开头的写法**永远为假**，
改成 `re.match(r"bazi/tests/", …)` 后才判得出来。
