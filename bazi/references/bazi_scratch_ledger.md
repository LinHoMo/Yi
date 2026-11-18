# `scratch/` 的读写台账：谁往这儿写、谁读、能不能删（685 批）

> 真源：`.gitignore` 第 10 行 `scratch/` ＋ `bazi/dev_tools/*.py` 里的 `"scratch"` 路径构造。
> 机器断言：`bazi/tests/scratch_ledger_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、这个目录是什么

AGENTS §三 表：一次性脚本放各科 `scratch/`，**整目录不入库**（`.gitignore` 的 `scratch/` 无斜杠锚定，
同时覆盖仓库根与两科内）。683／684 两批把 `data/cache` 与跨科读写钉成了断言，本批补同一个"生成物目录"
的邻居——区别在于：`scratch/` 不只是"一次性脚本的家"，**生产代码**（`dev_tools/`）常年拿它当工作目录，
写冒烟夹具、写快照、读并集报告。这些是门内设施，所以要有台账。

## 二、四条判据

| # | 判据 | 实测 |
|---|---|---|
| ① | `.gitignore` 必须有**无锚定**的 `scratch/` | 有（第 10 行） |
| ② | 生产代码里构造 `scratch` 路径的模块必须登记在门的 `TOUCH`（附角色：写／读／规则） | **6 个，全部登记** |
| ③ | 角色含"读"的必须同文件有 `.exists(`／`is_file(` 兜底，**或**能现场生成（`mkdir`／`write_text`） | 读方 3 个，全部满足 |
| ④ | `scratch/` 下脚本**不得被生产代码 import** | **136 个脚本、零入边** |

## 三、六方台账（写／读分工）

| 模块 | 角色 | 说明 |
|---|---|---|
| `dev_tools/check.py` | 写＋读 | 冒烟夹具 `scratch/chart.json`→`scratch/analyze.json`；读多盘并集 `scratch/corpus_reports.txt`（有 `.exists` 兜底） |
| `dev_tools/corpus_reports.py` | 写 | 多盘并集报告（默认输出，可 `--out` 覆盖） |
| `dev_tools/corpus_wiring_report.py` | 读 | 读并集报告（有 `.exists` 兜底） |
| `dev_tools/golden.py` | 写 | 措辞快照 `scratch/golden_ming_before.json`（历史遗留名，内容是 analyze 文本快照） |
| `dev_tools/verdict_audit.py` | 写＋读 | 逐盘裁决审计夹具，`SCRATCH.mkdir(exist_ok=True)` 后自产自读 |
| `dev_tools/check_doc_refs.py`／`check_house_conventions.py`／`book_coverage.py` | 规则词 | 只把 `scratch/` 当"运行期目录豁免"或"跳过目录"，不读写 |

（前 5 个是真正碰文件的；后 3 个是判据词表，登记在 `TOUCH` 里以免将来被误判成写方。）

## 四、判据③为什么允许"现场生成"替代兜底

`verdict_audit.py` 的表现是"先 `mkdir` 再写再读自己的产物"——同进程自产自消，读的一定存在，
不需要 `.exists`。硬要求兜底会把这类正确写法判红。所以判据写成"兜底**或**现场生成"，
仍然拦住"读别人写的、坏了就抛栈"那一类（683 批在 `data/cache` 上抓的正是后者）。

## 五、判据边界（诚实写清）

- 只认 `"scratch"` **字面量**；用变量拼出来的路径（如 `OUT = ROOT / "scratch"` 之后再 `OUT / x`）
  算命中，因为字面量在文件里出现过；但字符串拼接成 `"scr" + "atch"` 的形态扫不到。
- 判据④按"scratch 脚本的 stem 是否出现在 `import` 行"判，只看 `scripts/`／`eval/`／`dev_tools/`／
  `core/`；测试文件不算生产依赖（`bazi/tests/` 本身也可能是手工夹具）。

## 六、披露（登记不改）

`check.py` 的冒烟夹具落在**学科 `scratch/`**（`scratch/chart.json`、`scratch/analyze.json`），
而不是系统临时目录。AGENTS §一沿革条把"自检夹具只走临时目录"当作 §四.8 的操作化口径，
指向的是各门 `--selftest` 的实现（那里确实走 `tempfile`）；主门这一段是**真流水线冒烟**
（chart→analyze→narrate 必须落盘才读得回），产物在 gitignore 里、清掉即重生。**两处措辞有张力，
本批登记不改**——改成临时目录会牵动主门三条冒烟与 `[8]` 语料接线的产物路径，属行为变更，
留待 owner 决定（与 684 批披露的六爻三处缺标注同一处理方式）。

## 七、负例自证（`--selftest`，只改内存）

① 抹掉 `.gitignore` 的 `scratch/` → 点名"会入库"；② 塞一个未登记却写 scratch 的假器 → 点名"须先登记用途"；
③ 塞一个读了 scratch 却既无兜底也不能现场生成的假器 → 点名"目录随时可删"。
