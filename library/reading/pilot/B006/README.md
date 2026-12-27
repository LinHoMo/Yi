# B006 ·《文王金钱课》金钱课断辞（R2 阅读试点，第六本）

以下记录初标当时的范围与读数。后续校订和独立复核按同目录 asset.json、reviews.json 及阅读流水线重跑结果查阅。

本目录是阅读流水线 `library/reading/` 的**第六本真实精读试点**，在 B001–B005 之后扩展。
它验证两件事：
1. `prepare.py` 新增 H 模式（卦名＋四字吉凶象）后，原先 0 章的《文王金钱课》可切出真实卦课条目；
2. 第六个底本、第六个主题（金钱课断辞）能走通同一套资产与处置账。

## 底本与结构解锁

- 底本：`library/books/liuyao/wenwang_jinqianke_dz.dz.txt`
  （sha256 `81a817b94477d3935b4196089e5b347334568ae22715576de56e3d4552307613`，230 行 / 15294 字节）。
- 原跑 `prepare.py` 为 **0 章 / 0 段**：正文卦课标题是「乾为天（困龙得水）」「天山 遁 （浓云蔽日）」
  这类**卦名＋四字吉凶象**，不落在既有 A–F 章标题、也不落在 G 序号小节内。
- 本批新增 `HEXAGRAM_RE`／`_match_hexagram_heading`（H 模式）：**仅在正文区既没有 A–F 章标题、
  也没有 G 序号小节时启用**，因此 B001–B005 的切分保持不变。判据用「四字吉凶象」收尾，
  把「混天甲子（地支从下往上装）」「六亲装卦（从下往上装）」这类前编说明排除。
- 实跑：
  `python library/reading/prepare.py library/books/liuyao/wenwang_jinqianke_dz.dz.txt --book-id B006 --out library/reading/pilot/B006`
  → **26 章 / 156 段**，正文起 **L49**（前编 L1–L48 不入章枚举，与 B003 的正文起点口径一致），
  `structure_confidence=high`。
- 边界如实说明：底本只含 26 个卦课条目，**不是完整六十四卦**；前编序言与装卦法未纳入章枚举。
  本试点不宣称该底本已全量覆盖。

## 主题与章处置分布

`scope = thematic`，目标章为乾为天至火天大有八课（J00-C001 至 J00-C008）：

| 章 | 标题 | 处置 | 主张 |
|---|---|---|---|
| J00-C001 | 乾为天（困龙得水） | read_cited | B006-A01 |
| J00-C002 | 天风垢（地乡遇友） | read_cited | B006-A02 |
| J00-C003 | 天山 遁 （浓云蔽日） | read_cited | B006-A03 |
| J00-C004 | 天地否（虎落陷坑） | read_cited | B006-A04 |
| J00-C005 | 风地观（旱逢河） | read_cited | B006-A05 |
| J00-C006 | 山地剥（鹰雀同林） | read_cited | B006-A06 |
| J00-C007 | 火地晋（锄地得金） | read_cited | B006-A07 |
| J00-C008 | 火天大有（砍树摸雀） | read_cited | B006-A08 |

其余 18 课逐章登记 `not_read` 并写明 thematic 范围外理由。
本资产共 8 条原文主张、17 条逐字引文；`reader_status=engineering`（生成者模型自测，
初标之后的独立复核结果见同目录 reviews.json），不是现实预测命中率或独立审读证明。

## 校验

- `python library/reading/verify.py --asset library/reading/pilot/B006/asset.json --prepared library/reading/pilot/B006`
- `python devkit/check_reading_pipeline.py --selftest`：六本合计随门重跑，定界清单须与登记一致。
