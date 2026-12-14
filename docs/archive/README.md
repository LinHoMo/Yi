# docs/archive/ — 历史快照归档（2026-11）

> **本目录为历史快照，不作为当前事实。** 下列文件是 2026-11-18 至 2026-11-21 期间的
> 旧规划、旧梳理、旧质量审计、外部对标、未落地设计稿、发布闭包时点快照与批次流水；
> 其中数字、结论、清单均为对应时点的工作树状态，可能已被后续批次修订或取代。
> 现行口径以根 `AGENTS.md`、`CONTRACT.md`、`CAPABILITY.md`、`docs/ARCHITECTURE-THREE-LAYERS.md`、
> `docs/SOURCE-LICENSES.md` 与两科 `docs/CHANGELOG.md` 为准。
>
> 归档动作于 2026-11-22 完成：纯可逆文件移动，未 commit；文件名未改、正文未改写；
> 逐文件字节/SHA256 前后对照见 `scratch/archive-move-2026-11.md`（gitignore 工作目录）。
> 归档文件互相之间的引用保持原样（同目录内指针），不代表这些旧路径在现行树仍可达。

## 归档清单

| 原路径 | 现路径 | 日期 | 一句话内容 | 为何归档 |
|---|---|---|---|---|
| `CAPABILITY-BATCH-LOG.md`（仓根） | `docs/archive/2026-11/CAPABILITY-BATCH-LOG.md` | 578–607 批记录 | 古籍深度挖掘第一至三十七轮的逐批执行流水，从 `CAPABILITY.md` 整体迁出、逐字保留 | 批次流水属历史记录；现行能力边界与读数只看根 `CAPABILITY.md`，日志不再留在根入口集 |
| `深度分层与配置规划-2026-11-20.md`（仓根） | `docs/archive/2026-11/深度分层与配置规划-2026-11-20.md` | 2026-11-20 | Yi 全仓（以 `bazi/` 为重点）分层与配置的一次性规划文书 | 旧规划稿；现行层界与依赖契约以 `AGENTS.md`、`CONTRACT.md`、`docs/ARCHITECTURE-THREE-LAYERS.md` 为准 |
| `梳理报告-2026-11-18.md`（仓根） | `docs/archive/2026-11/梳理报告-2026-11-18.md` | 初版 2026-11-18；11-20 十轮收口后重算 | 两科系统梳理报告（版本账、文档账、测试接线、治理账），一次性审计交付物 | 旧梳理快照；现行台账在两科 `docs/CHANGELOG.md`、`references/` 与各门账台 |
| `docs/GITHUB-BENCHMARK-2026-11-20.md` | `docs/archive/2026-11/GITHUB-BENCHMARK-2026-11-20.md` | 2026-11-20 | GitHub/PyPI 同类排盘库与 Agent Skill 工程实践对标调研记录（仅概念借鉴，不搬代码/表值/断语） | 历史对标快照；结论摘要已落入根 `NOTICE.md` §2，调研抓取件在 `scratch/bench/`（不入库） |
| `docs/GITHUB-BENCHMARK-2026-12-14.md`（活跃件） | ——（仍在根 `docs/`，未归档） | 2026-12-14 | 第二轮对标：术数引擎新批次（12 仓）、引用核验/古籍精读类（8 仓）、公开发布树与插件生态对账、上轮 P0–P2 落地对账（仅概念借鉴，不搬代码/表值/断语） | 活跃报告；上轮报告自本报告起不再承接新登记，概念借鉴登记以根 `NOTICE.md` §2 为单一登记面 |
| `docs/OPTIONAL-SOURCE-PACK-DESIGN.md` | `docs/archive/2026-11/OPTIONAL-SOURCE-PACK-DESIGN.md` | 2026-11-21（批次 5） | 可选书证离线包的形态、体积、许可与闭包对齐四档设计说明（设计稿，未改构建器） | 未落地的旧设计稿；现行发布闭包口径以 `devkit/build_release.py`、`devkit/check_release_closure.py` 与 `docs/RELEASE-CLOSURE` 快照为准 |
| `docs/QUALITY-AUDIT-2026-11-20.md` | `docs/archive/2026-11/QUALITY-AUDIT-2026-11-20.md` | 2026-11-20 | 九域 + 变异实验深度质量审计台账（G10/G11/G13/G14/G15 等条目与降级记录） | 审计时点快照；其关键结论的可复跑探针留存于 `docs/evidence/`，常驻断言以两科 `dev_tools/check.py` 为准 |
| `docs/RELEASE-CLOSURE.md` | `docs/archive/2026-11/RELEASE-CLOSURE.md` | 构建于 2026-11-20T07:22:38Z | 发布包 references 闭包表：两科 in_package/excluded_by_design/missing 三分类计数与三段式排除面登记 | 闭包门时点产物快照；`devkit/check_release_closure.py --check` 的闭包断言不读本文件（只读 dist 清单与包内件）；不带 `--check` 刷新时仍写回本路径 |

## 未入库的一次性核对快照登记

下列件不进发布包、不进 git 跟踪面；原件仍留工作树原地（未移动、未删除），仅由 `.gitignore`
排除并在此登记指纹，供日后逐字节复核。

| 相对路径 | SHA256 | 字节 | 行数 | 忽略原因 | 复核 / 再生方式 |
|---|---|---|---|---|---|
| `docs/evidence/_migrate_report.json` | `18D73FD3654D3BB87E971EB7462C20091FB3282019914F644916DC608069C226` | 276 | 16（15 个 CRLF 行尾，末行无尾随换行） | 一次 L2 dist／L3 workspace 迁移拷贝核对机读快照（371/371、376/376 全等、0 不符）；时点结论已被现行发布包面取代，无独立留存价值；当时由交互式 PowerShell 完成，无脚本可逐字节重生 | **不可由仓内脚本重生**；日后复核只能对盘上原件重算 SHA256/字节/行数，与本表登记值逐项比对；历史上下文见 `docs/evidence/README.md` 与 `docs/archive/2026-11/QUALITY-AUDIT-2026-11-20.md` |

## 留档边界

- `docs/evidence/` 不在本目录：8 个探针脚本可独立复跑；`_migrate_report.json` 是无脚本可重生的
  迁移比对机读快照，已按上表登记指纹并 gitignore，原件留原地不入库。
- `docs/SCHOOL-INDEX.bazi.md`、`docs/SCHOOL-INDEX.liuyao.md` 是 `devkit/build_school_index.py`
  的生成产物，属活跃件，未归档。
- 本目录不新增第二套说明书；除本 README 外，索引信息以 `scratch/archive-move-2026-11.md` 的
  移动清单为准。
