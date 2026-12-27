# B007 ·《滴天髓阐微》体用精神月令中和（R2 阅读试点，第七本·第一本八字底本）

以下记录初标当时的范围与读数。后续校订和独立复核按同目录 asset.json、reviews.json 及阅读流水线重跑结果查阅。

本目录是阅读流水线 `library/reading/` 的**第七本真实精读试点**，也是**第一本八字类底本试点**，
在 B001–B006（均为六爻类）之后扩展。它验证两件事：
1. `prepare.py` 修 G 模式目录跳过后，《滴天髓阐微》可切出**真实 62 章**（目录不再被误切为 0 段空章）；
2. 第一个八字类底本、第六个主题（体用/精神/月令/生时/中和）能走通同一套资产与处置账。

## 底本与结构解锁

- 底本：`library/books/bazi/ditian_sui_chanwei_dz.dz.txt`
  （sha256 `5af7b5d1ecd6118b055dab9361040a6d22f53ec7878ccf92e4c969b39f7e76c9`，7608 行 / 399446 字节）。
- 修复前：`prepare.py` 以「一、天道」这类**序号小节（G 模式）**切《滴天髓阐微》，但正文前有 62 行目录，
  旧回退把目录整体切成 0 段空章，实跑 124 章 / 5688 段、结构置信度仍误报 high。
- 修复后：正文起点按「下一非空行是长散文」的 G 标题定位到 **L69**，目录不入章枚举，
  → **62 章 / 5687 段**，`structure_confidence=high`，无 0 段空章，逐章段数与 `parents.jsonl` 一致。
- 边界如实说明：本批只确认定界结构与选章可复现，不宣称已精读全书；57 章为 thematic 范围外。

## 主题与章处置分布

`scope = thematic`，目标章为体用、精神、月令、生时、中和五章：

| 章 | 标题 | 处置 | 主张 |
|---|---|---|---|
| J00-C013 | 十三、体用 | read_cited | B007-A01 ~ A04 |
| J00-C014 | 十四、精神 | read_cited | B007-A05 / A06 |
| J00-C015 | 十五、月令 | read_cited | B007-A07 / A08 |
| J00-C016 | 十六、生时 | read_cited | B007-A09 |
| J00-C018 | 十八、中和 | read_cited | B007-A10 |

其余 57 章逐章登记 `not_read` 并写明 thematic 范围外理由。
本资产共 **10 条原文主张、13 条逐字引文**；`reader_status=engineering`（生成者模型自测，
初标之后的独立复核结果见同目录 reviews.json），不是现实预测命中率或独立审读证明。

## 校验

- `python library/reading/verify.py --asset library/reading/pilot/B007/asset.json --prepared library/reading/pilot/B007`
- `python devkit/check_reading_pipeline.py --selftest`：七本合计随门重跑，定界清单须与登记一致。
