# 发布包 references 闭包表（RELEASE-CLOSURE）

> 本文件由 `devkit/check_release_closure.py` 从 L2 发布面生成物刷新，**是产物**，不要手改；真源在 L1 仓内。

- 构建 revision：`9213ccf573b3b6bf6ee235259a60a8c11bb7a2b3`
- 构建时间（UTC）：2026-11-24T13:14:51Z
- 生成命令：`python devkit/check_release_closure.py`
- 断言用法：`python devkit/check_release_closure.py --check`（清单/包内不符 rc≠0）
- 负例自证：`python devkit/check_release_closure.py --selftest`

## 一、两科闭合计数

| 科目 | 包内文档 | 引用总数 | 闭合分类 |
|---|---:|---:|---|
| bazi | 23 | 1316 | in_package 55 / excluded_by_design 48 / missing 0（prose 披露 5） |
| liuyao | 15 | 546 | in_package 31 / excluded_by_design 28 / missing 0（prose 披露 1） |

## 二、excluded_by_design 三段式登记（路径 → 理由 → 影响）

包内不可回链的路径按**登记排除面** collapsed 列账（同一目录/前缀下被引用的具体文件继承该面理由，不逐件展开）；影响统一为：**包内不可回链，需回 L1 真源**（跨科条目回 L1 真源或对方技能包）。

| 科目 | 登记排除面 | 登记理由 | 影响 | 覆盖引用数 |
|---|---|---|---|---:|
| bazi | `AGENTS.md` | L1 贡献者规程（铁律/目录契约），开发面文件，不随用户发布包 | 包内不可回链，需回 L1 真源 | 1 |
| bazi | `CONTRACT.md` | 四段契约判据本体（chart→analyze→narrate→render 层界），开发面文件，不随包 | 包内不可回链，需回 L1 真源 | 1 |
| bazi | `bazi/data/cases/` | 古籍案例库：评测/验盘专用，与预测过程物理隔离（AGENTS §一.2），不随用户发布包 | 包内不可回链，需回 L1 真源 | 4 |
| bazi | `bazi/data/sources/` | 古籍底本原始件（体积大、书证回验用），运行链不直接读取；按依赖闭包默认排除 | 包内不可回链，需回 L1 真源 | 13 |
| bazi | `bazi/dev_tools/` | 质量门与开发工具，不进用户发布包 | 包内不可回链，需回 L1 真源 | 9 |
| bazi | `bazi/tests/` | 测试与回归夹具，不进发布包 | 包内不可回链，需回 L1 真源 | 12 |
| bazi | `docs/` | 根级治理台账/变更记录/架构说明（C6 历史层），不参与运行链，不随包 | 包内不可回链，需回 L1 真源 | 4 |
| bazi | `kernel/` | 内核单一真源（包内 core/yishu_core/ 是其生成产物），开发面，不随包 | 包内不可回链，需回 L1 真源 | 1 |
| bazi | `workspace/` | L3 运行区（本包的安装目标与本机运行态），不在 L2 包内 | 包内不可回链，需回 L1 真源 | 3 |
| liuyao | `AGENTS.md` | L1 贡献者规程（铁律/目录契约），开发面文件，不随用户发布包 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `CONTRACT.md` | 四段契约判据本体（chart→analyze→narrate→render 层界），开发面文件，不随包 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `bazi/references/` | references 发布白名单未列名：工程台账/书源回验/门禁自证件，不随用户发布包；包内不可回链，需回 L1 真源 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `bazi/tests/` | 测试与回归夹具，不进发布包 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `docs/` | 根级治理台账/变更记录/架构说明（C6 历史层），不参与运行链，不随包 | 包内不可回链，需回 L1 真源 | 3 |
| liuyao | `kernel/` | 内核单一真源（包内 core/yishu_core/ 是其生成产物），开发面，不随包 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `liuyao/data/cases/` | 古籍案例库：评测/验盘专用，与预测过程物理隔离（AGENTS §一.2），不随用户发布包 | 包内不可回链，需回 L1 真源 | 2 |
| liuyao | `liuyao/data/sources/` | 古籍底本原始件（体积大、书证回验用），运行链不直接读取；按依赖闭包默认排除 | 包内不可回链，需回 L1 真源 | 5 |
| liuyao | `liuyao/dev_tools/` | 质量门与开发工具，不进用户发布包 | 包内不可回链，需回 L1 真源 | 3 |
| liuyao | `liuyao/docs/` | 治理台账与变更记录（C6 历史层），不参与运行链，不进发布包 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `liuyao/logs/` | 运行期日志，不进发布包 | 包内不可回链，需回 L1 真源 | 1 |
| liuyao | `liuyao/scratch/` | 一次性工作目录（gitignore），不进发布包 | 包内不可回链，需回 L1 真源 | 2 |
| liuyao | `liuyao/tests/` | 测试与回归夹具，不进发布包 | 包内不可回链，需回 L1 真源 | 3 |
| liuyao | `outputs/` | L3 运行期产物目录（报告/输出），不随包 | 包内不可回链，需回 L1 真源 | 2 |
| liuyao | `workspace/` | L3 运行区（本包的安装目标与本机运行态），不在 L2 包内 | 包内不可回链，需回 L1 真源 | 1 |

## 三、missing（必须为 0）

两科 missing 均为 0：包内文档引用的仓内路径要么在包内可回链，要么落在已登记的设计排除面。

## 四、篡改对拍结果

√ `manifest.files` 与两个 zip 内容件 arc 集合、sha256、bytes、文件数逐项相符。

## 五、已知设计排除面说明（801 批待裁项，不在本包内回链）

- `data/sources/`：古籍底本原始件（体积大、供书证回验，运行链不直接读取），按依赖闭包默认排除；**包内书证引文无法在包内回链原文**，需回 L1 真源核对。这是 801 批明确登记的待裁项，不把 sources 打进发布包。
- `data/cases/`、`data/feedback/`：案例库与真实反馈，与预测过程物理隔离，不随包。
- `tests/`、`dev_tools/`、`eval/`、`docs/`、`scratch/`、`logs/`、`data/cache/`：测试夹具、质量门、评测层、治理台账、工作目录、日志与可重生生成物，不随用户发布包。

## 六、prose 披露桶（不参与闭包断言）

病史/事故/自测散文、负例夹具与通配占位提及只列账不判红；口径同死链门（宁可少判，不做逼人删注释的假红门）。

- **bazi**：5 条散文提及（示例：`bazi/dev_tools/book_strength_probe.py`）
- **liuyao**：1 条散文提及
