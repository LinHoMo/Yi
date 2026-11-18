# 文档收口：口径、错记与位置指针（751 批）

> 机器断言：`bazi/tests/doc_pointer_currency_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）。
> 审计面：`bazi/references/*.md` 全部、`bazi/README.md`、`bazi/SKILL.md`、`docs/CHANGELOG.md` 与索引。
> 取数命令（不抄快照）：`python bazi/dev_tools/book_coverage.py --reconcile`、
> `python bazi/dev_tools/check.py`（打印 `[44]` 行）、`python bazi/dev_tools/check_doc_refs.py`。

## 一、先把两个「份数」分清（本次审计的根因）

本库有两组数，长期被混用：

| 口径 | 现测 | 取数方式 |
|---|---|---|
| 在盘底本（`.txt` 合计） | **24** | `data/sources/*.txt` |
| 其中 dz 底本 | **18** | `data/sources/*.dz.txt` |
| 其中 wikitext 底本 | **6** | `data/sources/*.wikitext.txt` |

`book_coverage.py --reconcile` 报的「24 份底本」是**第一行**；凡写「`*.dz.txt`（24 份）」的地方都是把
**在盘合计**贴到了 **dz 子集**上——这是本次抓到的**同一类错记共 4 处**。

## 二、改了什么（逐条可追）

| # | 位置 | 原记 | 实测 | 处置 |
|---|---|---|---|---|
| 1 | `bazi_case_book_field.md` 首段 | 「24 份 dz ＋各自 wikitext」 | 18 dz ＋ 6 wiki ＝ 24 | 改成分列 |
| 2 | `bazi_table_anchor.md` 首段 | 「24 份 dz 底本」 | 同上 | 改成分列 |
| 3 | `bazi_location_semantics.md` 首段 | 「`*.dz.txt`（24 份底本）」 | 18 | 改为 18 ＋ 说明另有 6 |
| 4 | `bazi_case_location_anchor.md` 首段 | 「4 份语料，共 648 例」「`*.dz.txt`（24 份）」 | 语料 17 份／648 例；dz 18 | 两处都改 |
| 5 | `bazi_bingyao.md` 总表 | 「5 个名字／另五个串」 | **六串**（与本文 §四 的六串同物） | 5→6，消内部矛盾 |
| 6 | `bazi_bingyao.md` §六 | 「五个病名」 | 六个 | 5→6 |
| 7 | `bazi_banhe_gonghe.md` §六 | 「全库 18 份底本」 | dz 18（该扫描只扫 dz） | 写明是 `data/sources/*.dz.txt` |
| 8 | `bazi_bridge_verdicts.md` §一 | 「把 154 件真跑…绿 **156**／红 0」 | 154 件时绿也是 154 | 改为 **147/7 → 151/3 → 154/0** 的演进链 |
| 9 | `bazi_bridge_verdicts.md` 首段与 §二标题 | 「会真跑 164 件」「164 行＝名单 164 件」 | 随名单增长 | 改为「件数以 `MAIN_STYLE_TESTS` 为准」 |
| 10 | `bazi_coverage_floor.md` §二 | 示例报错里的「下限 118／110」 | 现行下限已前进 | 加注「当时取证值」，并指向 `FLOOR_*` 与 `[44]` |
| 11 | 全库 **131 处** | 「`bridge_test.py` 第 N 项」 | 名单每插一件就漂，实测 **78 处已漂** | 全部替换为「`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内」 |
| 12 | `bazi_bridge_inventory.md` 首段 | 「最后一项，第 95 项」 | 它早已不是最后一项 | 改成名单内 |

第 11 条是本次最大的一类：**项号是位置，不是身份**。`banhe_test` 记「第 27 项」，实际已是第 29 项；
`case_book_pointer_test` 记「第 85 项」，实际第 87 项。（**131／78 是 751 批替换前的实测读数**；替换已落盘，复跑不可能再数出这两个数——要复查只能看 `git diff`。）位置指针一旦落盘就必然过期，且没有任何门会报——
所以本批把这一类**整体废掉**，改指名单（名单里件名即键，插多少件都不漂）。

## 三、判为「没错、不要改」的（逐条给理由）

| 位置 | 原记 | 为何不改 |
|---|---|---|
| `bazi_gate_visibility.md` | 「24 份底本里 5 份 provenance 指向 wikitext」 | 实测正是 24 份在盘、**5 份**指 wikitext（含《滴天髓》《滴天髓闡微》《穷通宝鉴》《神峰通考》《渊海子平》） |
| `bazi_lingdian_buyi.md` | 「8 份底本指针被引 0 行」 | 已是**历史定位**，且同段写明「份数一律以 `book_coverage.py --reconcile` 现场为准」 |
| `bazi_shensha_qili.md` | 「从 3 份底本现场读 9 个行号」 | 该门固定用《命理探源》《三命通会》《五行精纪》**三本**，是件内常量，不是语料总数 |
| `bazi_case_month_anchor.md` | 「共 52 例（月式 46＋季式 6）」 | 这是**本族子集**（论干×月／季写法），不是全库例数 |
| `bazi_doc_commands.md` | 「命令数下限 40」 | `doc_commands_test.py` 的 `MIN_COMMANDS` 仍为 40，门与文档一致 |
| `bazi_selftest_liuyao_run.md` | 「六爻第八百一十二批」 | 那是**六爻侧**批号，与八字索引不同源，不是未来时假事实 |
| `book_coverage.md` | 「底本 24 份」 | 该文件由 `--write` 现场生成，随跑随新，天然同步 |
| `bazi_congge_huage.md` / `bazi_ziping_zhenquan.md` / `bazi_verdicts_ledger.md` | 「24 份在盘底本」 | 与第一行口径相同，**正确** |

## 四、本批不改的（守 §四.3 与「不代 commit」）

- 不改任何判据、分数、案例、期望；本批只动文档措辞与指针形制；
- `data/sources` 未增删，`data/cases` 未动（`648 例` 与现场相等）；
- 工作树仍未提交（提交边界归 owner）。

## 五、新门管什么

`doc_pointer_currency_test.py` 三条：

1. **硬编号即红**：文档里再出现位置指针（「第 <数字> 项」式）就判红——位置会漂，件名不会；
2. **件名必须真在册**：文档引用的每个 `bazi/tests/*.py` 必须在盘、且确实在 `MAIN_STYLE_TESTS`；
   在盘不在册 = 文档声称"有门"，桥测却跑不到（假事实）；
3. **`dev_tools` 引用必须在盘**（`__` 前缀负例词表除外）。

四负例全红（硬编号／幽灵件／在盘不在册／dev_tool 不存在）。

## 六、边界

- 只核「指针是否指得对、编号是否钉住会漂的位置」，**不判文档的命理内容**（那归各自门与书证门）；
- 不把「现在时计数」继续钉进文档：本篇给的是**取数命令**，跑一次就是当时真值；
- 六爻侧未动。
