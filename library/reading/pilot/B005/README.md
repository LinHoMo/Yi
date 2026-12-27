# B005 ·《断易天机》占天时晴雨（R2 阅读试点，第五本）

以下记录初标当时的范围与读数。后续校订和独立复核按同目录 asset.json、reviews.json 及阅读流水线重跑结果查阅。

本目录是阅读流水线 `library/reading/` 的**第五本真实精读试点**，在 B001–B004 之后扩展。
它验证两件事：
1. 修复 `prepare.py` 类目行开新章漏清 `para_idx` 的累计计数缺陷后，《断易天机》可得到
   逐章段数自洽的 104 章结构（旧读数误报末章吞 1383/1383 段、置信度 low）；
2. 第五个底本、第五个主题（占天时晴雨）能走通同一套资产与处置账，且空章/背景章有明确处置。

## 底本与定界

- 底本：`library/books/liuyao/duanyi_tianji_dz.dz.txt`
  （sha256 `be73cf0e4e13be2de4e6cd733c3bf02182eef9bacf57d3a1c4c053fdebd8a06d`）。
- 修复前：104 章 / 1383 段，但各章 `paragraph_count` 为累加值（7、32、39、45…），
  末章显示 1383/1383，`structure_confidence=low`（假性低置信度）。
- 修复后实跑：
  `python library/reading/prepare.py library/books/liuyao/duanyi_tianji_dz.dz.txt --book-id B005 --out library/reading/pilot/B005`
  → **104 章 / 1383 段**，正文起 L1005，`structure_confidence=high`，逐章段数与
  `parents.jsonl` 实际归属逐章相等、各章之和等于总段数。`verify.py` 已新增逐章段数一致性门
  （负例⑪：累加计数判红）。
- 5 个空章（J00-C071「占分娩第九」、J00-C079「选举占第十」、J00-C090「总断门第一」、
  J00-C092「占天时第二」、J00-C099「占地理第三」）是类目标题行，处置账标 `empty` 并写明原因。

## 主题与章处置分布

`scope = thematic`，主题为占天时晴雨：

| 章 | 标题 | 处置 | 主张 |
|---|---|---|---|
| J00-C093 | 鬼谷辨爻法 | read_background | 六爻位置晴雨程度表，作背景，不单独立主张（原书自注表列有错位） |
| J00-C094 | 孙膑探玄歌 | read_cited | B005-A01 / A02 |
| J00-C095 | 天玄赋 | read_cited | B005-A03 ~ A07 |
| J00-C096 | 卜筮元龟 | read_cited | B005-A08 |
| J00-C097 | 洞林秘诀 | read_cited | B005-A09 |
| J00-C098 | 海底眼云 | read_cited | B005-A10 ~ A13 |

其余 93 章登记 `not_read` 并写明 thematic 范围外理由；5 个空章标 `empty`、1 个背景章标 `read_background`，均写明原因。
本资产共 **13 条原文主张、15 条逐字引文**；`reader_status=engineering`（生成者模型自测，
初标之后的独立复核结果见同目录 reviews.json），不是现实预测命中率或独立审读证明。

## 校验

- `python library/reading/verify.py --asset library/reading/pilot/B005/asset.json --prepared library/reading/pilot/B005`
- `python devkit/check_reading_pipeline.py --selftest`
