# B008 ·《渊海子平》五行制化／日主／月令／大运／弃命从杀（R2 阅读试点，第八本·第二本八字底本）

以下记录初标当时的范围与读数。后续校订和独立复核按同目录 asset.json、reviews.json 及阅读流水线重跑结果查阅。

本目录是阅读流水线 `library/reading/` 的**第八本真实精读试点**，也是**第二本八字类底本试点**。
它在 B007《滴天髓阐微》之后，验证 `prepare.py` 新增的 **I 模式《》章标题**：

- 底本：`library/books/bazi/yuanhai_ziping_dz.dz.txt`
  （sha256 `247dcf36bb948714abe3bf8a014267dddc6970bef0c35a47cb7f2becdab82af4`，2551 行 / 179388 字节）。
- 旧定界：0 章 / 0 段、`structure_confidence=low`（标题使用《》圈起章名，不在 A–H 已知模式内）。
- I 模式后：**77 章 / 2366 段**，正文起 **L27**（首个《》章标题），`structure_confidence=high`，
  无一章 0 段；77 章逐章登记处置，`parents.jsonl` 与 `manifest.parents_sha256` 字节复算一致。
- I 模式锚是「整行《》圈起的 2–30 字章名，可带全角空格与紧随的 ≤12 字短说明」；
  排除 `《诗诀》★…`、`《甲》★…` 这类「短标题＋★＋歌诀正文」行，避免把诗诀正文误切为章。
  实际切出的章名含《论　五　行　生　剋　制　化》各有所喜所害例、《干　支　体　象》天　干、
  《宝法》第　一／第　二 等；诗诀行均留在所属章正文内。
- 边界如实说明：本批只确认定界结构与选章可复现，不宣称已精读全书；72 章为 thematic 范围外。

## 主题与章处置分布

`scope = thematic`，目标章五章：

| 章 | 标题 | 处置 | 主张 |
|---|---|---|---|
| J00-C003 | 论五行生剋制化各有所喜所害例 | read_cited | B008-A01 / A02 |
| J00-C004 | 论日为主 | read_cited | B008-A03 / A04 |
| J00-C005 | 论月令 | read_cited | B008-A05 / A06 |
| J00-C008 | 论大运 | read_cited | B008-A07 / A08 / A09 |
| J00-C071 | 弃命从杀论 | read_cited | B008-A10 |

其余 72 章逐章登记 `not_read` 并写明 thematic 范围外理由。本资产共 **10 条原文主张、13 条逐字引文**；
`reader_status=engineering`（生成者模型自测，初标之后的独立复核结果见同目录 reviews.json），
不是现实预测命中率或独立审读证明。

## 校验

- `python library/reading/verify.py --asset library/reading/pilot/B008/asset.json --prepared library/reading/pilot/B008`
- `python library/reading/prepare.py --selftest`：G/H/I 共 16 条标题判据正负例（诗诀行、单字《甲》行不收）。
- `python devkit/check_reading_pipeline.py`：八本试点合计随门重跑，B001–B007 定界逐字段不变，新 B008 可重算。
