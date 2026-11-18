# 运行期输出区 `outputs/`／`logs/`／`assets/`：三界之外的第四界（688 批）

> 真源：`.gitignore` 第 8–9 行（`outputs/`、`logs/`）＋ 第 63 行（`**/assets/portal_data.json`）＋
> `bazi/dev_tools/check_doc_refs.py` 的 `RUNTIME_DIRS`。机器断言：`bazi/tests/runtime_dirs_test.py`
> （`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。

## 一、第四界与前六批的关系

683–687 五批钉住三类落点：`data/cache/`（可重生）、`scratch/`（工作目录）、`docs/`（留存样例）。
还剩一类：**运行期输出区**——`outputs/`（报告）、`logs/`（事件日志）、`assets/`（门户产物）。
它与前三者的区别是：**由产品路径在运行时创建**，仓库里通常一个文件都没有（实测 `bazi/` 下三者皆不在盘），
但 `.gitignore` 必须预先把它们挡住，否则第一次真跑就会把产物扫进版本库。

## 二、四条判据

| # | 判据 | 实测 |
|---|---|---|
| ① | `.gitignore` 有无锚定的 `outputs/`、`logs/` | 有（第 8、9 行，两科通用） |
| ② | 生产代码里构造这三个目录路径的模块必须登记在 `TOUCH` | **2 个**，全部登记 |
| ③ | 角色含"读"的必须有 `.exists`／`is_file` 兜底或能现场生成 | 读方 1 个（`check_feedback.py`，`_digest` 里带兜底） |
| ④ | **跨门一致**：死链门 `RUNTIME_DIRS` 的每个条目，`.gitignore` 至少要有一条规则覆盖其名字 | 4 个目录全覆盖 |

第④条是本批的重点：死链门把 `outputs/ scratch/ logs/ assets/` 当"运行期目录"，文档里指向它们的路径
**不判死链**。若 `.gitignore` 没有对应规则，就出现"文档可以引用一个永远不会存在、又不会入库的东西"——
两个门各自都对，合起来是漏洞。

## 三、实测到的两个写／读方

| 模块 | 角色 | 说明 |
|---|---|---|
| `dev_tools/feedback_store.py` | 写 | `logs/reading_events.jsonl`（反馈事件流默认落盘路径，可 `--path` 覆盖） |
| `dev_tools/check_feedback.py` | 读 | 同一文件，只读回验，`_digest` 里带 `.exists` 兜底 |

`outputs/` 与 `assets/` 目前**没有任何生产代码构造路径**——它们是"预留口径"：门户产物与报告由
`render`／构建脚本产出（六爻侧有 `build_portal_assets`），八字侧目前只有忽略规则。这一点写清，
免得后来者以为"既然有判据就一定有写方"。

## 四、一条要披露的不对称（登记不改）

`assets/` 的覆盖方式与另三个不同：另三个是**整目录**（`outputs/`／`logs/`／`scratch/`），
`assets/` 只忽略单个文件 `**/assets/portal_data.json`。也就是说 `bazi/assets/` 里若生成别的文件名，
它们**会落盘且可入库**。这与"产物一律 gitignore"的口径有张力，但换成整目录忽略会挡掉"需要入库的静态资源"
（`assets/` 这个名字天然指静态件）。**登记不改**：等真有资源要入库时再定，现在改只是猜。

## 五、判据边界

- 只看 `"outputs"`／`"logs"`／`"assets"` **字面量**；`scratch/` 与 `tests/` 不计（前者归 685 批，后者是负例靶子）。
- 不判目录是否真的被创建（运行期才创建，跑 `--selftest` 时它们本来就不该在盘）。
- 不判 `liuyao/` 侧：跨科写需 owner 点头。

## 六、负例自证（`--selftest`，只改内存）

① 抹掉 `.gitignore` 的 `outputs/` → 点名"第一次运行就会扫进版本库"；② 塞一个未登记却写 `logs/` 的假器 →
点名"须先登记用途"；③ 往 `RUNTIME_DIRS` 里加一个 `.gitignore` 没覆盖的目录（`reports/`）→ 点名
"文档可引用、文件却永不存在"。
