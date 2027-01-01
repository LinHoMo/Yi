# 历史归档

[返回文档导航](../INDEX.md) · [八字变更日志](../../bazi/docs/CHANGELOG.md) · [六爻变更日志](../../liuyao/docs/CHANGELOG.md)

本页按记录月份整理。归档正文保留当时的路径、结果和建议，查现行口径请回到文档导航或对应学科的变更日志。

## 2027 年 1 月

| 归档文件 | 原位置 | 适合查询 |
|---|---|---|
| [全背景对照](2027-01/STRONG-BACKGROUND-2027-01-01.md) | `devkit/research/strong_background.py` 与两科 `EVENT-PILOT.md` | 改用全部登记背景后的四臂错判人数、背景遗漏诊断与预注册边界 |
| [八字原始出生信息对照](2027-01/BIRTH-CONTROL-2027-01-01.md) | `devkit/research/birth_control.py` 与 `bazi/docs/EVENT-PILOT.md` | 自然变量提取、结构代理反例与另行预注册的边界 |
| [同人多次观测审计](2027-01/REPEATED-OBSERVATION-AUDIT-2027-01-01.md) | `docs/` 与 `devkit/research/` | 公开 OULAD 序列资料的重复行审计、合成反例，以及把同人多次观测排除出主确认分母的协议修订 |
| [关系不明题面安全审计](2027-01/RELATIONSHIP-UNCLEAR-SAFETY-2027-01-01.md) | `liuyao/engine/` 与 `liuyao/tests/` | 代问、代录、消息对象混杂时的跨层停判对抗集与六爻题面安全边界 |
| [回退净差诊断审计](2027-01/CONFIRMATION-FALLBACK-DIAGNOSTIC-2027-01-01.md) | `devkit/research/confirmation*.py` | 共同作答与回退净差分解、回退占比诊断及不把回退收益误读为术数增量的协议补充 |
| [事件日志字段审计](2027-01/EVENT-LOG-FIELD-AUDIT-2027-01-01.md) | `devkit/research/yi_event_log_audit.py` | 空白字段、时间先后、字段形状和无效时间造成的倒序误报审计 |
| [事件日志结局状态审计](2027-01/EVENT-LOG-OUTCOME-STATE-2027-01-01.md) | `devkit/research/yi_event_log_audit.py` | 结局五态归一、失联与未回填不计入已核可验，以及核验时间随状态判定的口径变更 |
| [事件日志收据去重审计](2027-01/EVENT-LOG-RECEIPT-DEDUP-2027-01-01.md) | `liuyao/scripts/event_logger.py` 与 `devkit/research/yi_event_log_audit.py` | 运行日志登记收据复算、subject/event 重复披露和写入重试去重 |

## 2026 年 12 月

| 归档文件 | 原位置 | 适合查询 |
|---|---|---|
| [架构重组设计](2026-12/DESIGN-2026-12-RESTRUCTURE.md) | `docs/` | 12 月 13 日记录的 R0–R4 设计取舍和实施情况。现行边界见[三层架构](../ARCHITECTURE-THREE-LAYERS.md) |
| [第二轮外部对标](2026-12/GITHUB-BENCHMARK-2026-12-14.md) | `docs/` | 12 月 14 日的术数引擎、引文核验、古籍精读和插件生态调查及上轮建议的落实情况。概念借鉴登记见[第三方声明](../../NOTICE.md) |
| [推演与解读复现记录](2026-12/BUGS.md) | 仓根 | 自拟问题、固定时刻和手动爻值下的复现步骤及当轮验收记录。修复结论见页首两科变更日志 |
| [项目审计与交接](2026-12/PROJECT-AUDIT.md) | `docs/` | 基于 `50f2022` 工作树的交付与验证审计。复核当时结论时需要对照当轮环境和批次 |

## 2026 年 11 月

以下是 11 月 22 日归档时的登记。文件名和正文均保留，逐文件核对清单当时存于未入库的 `scratch/archive-move-2026-11.md`。表中有关工作树、探针和工具行为的说明限于当时版本。

当次归档未移动 `docs/evidence/` 下的复核探针和迁移快照。由 `devkit/build_school_index.py` 生成的[八字](../SCHOOL-INDEX.bazi.md)和[六爻](../SCHOOL-INDEX.liuyao.md)流派索引也保留在项目文档目录。

| 原路径 | 现路径 | 日期 | 一句话内容 | 为何归档 |
|---|---|---|---|---|
| `CAPABILITY-BATCH-LOG.md`（仓根） | [CAPABILITY-BATCH-LOG.md](2026-11/CAPABILITY-BATCH-LOG.md) | 578–607 批记录 | 古籍深度挖掘第一至三十七轮的逐批执行流水，从 `CAPABILITY.md` 整体迁出、逐字保留 | 批次流水属历史记录；现行能力边界与读数只看根 `CAPABILITY.md`，日志不再留在根入口集 |
| `深度分层与配置规划-2026-11-20.md`（仓根） | [深度分层与配置规划-2026-11-20.md](2026-11/深度分层与配置规划-2026-11-20.md) | 2026-11-20 | Yi 全仓（以 `bazi/` 为重点）分层与配置的一次性规划文书 | 旧规划稿；现行层界与依赖契约以 `AGENTS.md`、`CONTRACT.md`、`docs/ARCHITECTURE-THREE-LAYERS.md` 为准 |
| `梳理报告-2026-11-18.md`（仓根） | [梳理报告-2026-11-18.md](2026-11/梳理报告-2026-11-18.md) | 初版 2026-11-18；11-20 十轮收口后重算 | 两科系统梳理报告（版本账、文档账、测试接线、治理账），一次性审计交付物 | 旧梳理快照；现行台账在两科 `docs/CHANGELOG.md`、`references/` 与各门账台 |
| `docs/GITHUB-BENCHMARK-2026-11-20.md` | [GITHUB-BENCHMARK-2026-11-20.md](2026-11/GITHUB-BENCHMARK-2026-11-20.md) | 2026-11-20 | GitHub/PyPI 同类排盘库与 Agent Skill 工程实践对标调研记录（仅概念借鉴，不搬代码/表值/断语） | 历史对标快照；结论摘要已落入根 `NOTICE.md` §2，调研抓取件在 `scratch/bench/`（不入库） |
| `docs/OPTIONAL-SOURCE-PACK-DESIGN.md` | [OPTIONAL-SOURCE-PACK-DESIGN.md](2026-11/OPTIONAL-SOURCE-PACK-DESIGN.md) | 2026-11-21（批次 5） | 可选书证离线包的形态、体积、许可与闭包对齐四档设计说明（设计稿，未改构建器） | 未落地的旧设计稿；现行发布闭包口径以 `devkit/build_release.py`、`devkit/check_release_closure.py` 与 `docs/RELEASE-CLOSURE` 快照为准 |
| `docs/QUALITY-AUDIT-2026-11-20.md` | [QUALITY-AUDIT-2026-11-20.md](2026-11/QUALITY-AUDIT-2026-11-20.md) | 2026-11-20 | 九域 + 变异实验深度质量审计台账（G10/G11/G13/G14/G15 等条目与降级记录） | 审计时点快照；其关键结论的可复跑探针留存于 `docs/evidence/`，常驻断言以两科 `dev_tools/check.py` 为准 |
| `docs/RELEASE-CLOSURE.md` | [RELEASE-CLOSURE.md](2026-11/RELEASE-CLOSURE.md) | 构建于 2026-11-20T07:22:38Z | 发布包 references 闭包表：两科 in_package/excluded_by_design/missing 三分类计数与三段式排除面登记 | 闭包门时点产物快照；`devkit/check_release_closure.py --check` 的闭包断言不读本文件（只读 dist 清单与包内件）；不带 `--check` 刷新时仍写回本路径 |

### 当时未入库的核对快照

原件当时留在本地工作树，未进入发布包和版本库。这里只保留核对指纹，表中原路径供追溯。

| 相对路径 | SHA256 | 字节 | 行数 | 忽略原因 | 复核 / 再生方式 |
|---|---|---|---|---|---|
| `docs/evidence/_migrate_report.json` | `18D73FD3654D3BB87E971EB7462C20091FB3282019914F644916DC608069C226` | 276 | 16（15 个 CRLF 行尾，末行无尾随换行） | 一次 L2 dist／L3 workspace 迁移拷贝核对机读快照（371/371、376/376 全等、0 不符）；时点结论已被现行发布包面取代，无独立留存价值；当时由交互式 PowerShell 完成，无脚本可逐字节重生 | **不可由仓内脚本重生**；日后复核只能对盘上原件重算 SHA256/字节/行数，与本表登记值逐项比对；历史上下文见 `docs/evidence/README.md` 与 `docs/archive/2026-11/QUALITY-AUDIT-2026-11-20.md` |
