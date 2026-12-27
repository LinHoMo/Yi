# B003 ·《易林补遗》疾病占断（R2 阅读试点，第三本）

以下记录初标当时的范围与读数。后续校订和独立复核按同目录 asset.json、reviews.json 及阅读流水线重跑结果查阅。

本目录是阅读流水线 `library/reading/` 的**第三本真实精读试点**，在 B001《增删卜易》、
B002《卜筮正宗》之后扩展，验证流水线对**第三本六爻类底本、第三个主题**的适用性。

## 底本选择依据

- 候选底本：`library/books/liuyao/` 下未入试点的六爻类件，逐一实跑
  `library/reading/prepare.py` 取定界读数：
  - 《文王金钱课》0 章 / 0 段（无标题形态）；
  - 《火珠林》0 章 / 0 段；
  - 《黄极策》0 章 / 0 段；
  - 《卜筮全书》0 章 / 0 段；
  - 《京氏易传》《周易尚占》0 章 / 0 段；
  - 《断易天机》104 章但**末章吞掉 100% 正文**，结构置信度 `low`（末章 1383/1383 段）；
  - **《易林补遗》143 章 / 1790 段，末章未吞正文，结构置信度 `high`**。
- 故选 **《易林补遗》**（`library/books/liuyao/yilin_buyi_dz.dz.txt`，sha256
  `54b2f91975d2a8f5e23c2b8c6785b9394d2357a04f6039177824b3c24a45f23a`）。
- 与 B001/B002 底本不重复；主题选**疾病占断**，与 B001 六神、B002 用神分类/原忌仇神互补。

## 定界读数

`python library/reading/prepare.py library/books/liuyao/yilin_buyi_dz.dz.txt --book-id B003 --out library/reading/pilot/B003`

- 143 章 / 1790 段；正文起 L336；`structure_confidence = high`，末章未吞正文。
- 说明：《易林总断章第一》位于正文起点（L336）之前，未进入 manifest 章枚举，故不在处置账内。
  该限制为定界器结构驱动的如实读数，**未改任何判据**。

## 主题与章处置分布

`scope = thematic`，目标章为疾病占断八章（章六十六至七十三）：

| 章 | 标题 | 处置 | 主张 |
|---|---|---|---|
| J00-C064 | 何处得病章第六十六 | read_cited | B003-A14/A15/A16 |
| J00-C065 | 痘疹起回章第六十七 | read_cited | B003-A17 |
| J00-C066 | 病源真假章第六十八 | read_cited | B003-A01/A02 |
| J00-C067 | 疾病吉凶章第六十九 | read_cited | B003-A03~A13 |
| J00-C068 | 灾病缠脱章第七十 | read_cited | B003-A18/A19 |
| J00-C069 | 却避灾暑章第七十一 | read_cited | B003-A20 |
| J00-C070 | 求医疗病章第七十二 | read_cited | B003-A21/A22 |
| J00-C071 | 医家治病章第七十三 | read_cited | B003-A23/A24 |

处置账覆盖 manifest 全部 143 章：`read_cited` 8 章、`not_read` 135 章（范围外逐章登记理由）。
引文覆盖仅作诊断：`chapters_cited = 8 / chapters_with_text = 143`，`cited_ratio ≈ 0.0559`。

## 主张与锚点

24 条主张，全部为原文主张；每条 `evidence.quote` 均逐字回验 `parents.jsonl` 对应段落，
行号由程序从 `parents.jsonl` 实读并与 `book_line` 一致（30 处引文独立对原始底本行再次逐字回验，全通过）。
锚点形态 `B003#J00-Cxxx-Pxxxx`。详见 `asset.json`。

## 复现命令

```bash
# 定界
python library/reading/prepare.py library/books/liuyao/yilin_buyi_dz.dz.txt \
  --book-id B003 --out library/reading/pilot/B003

# 四门实测
python library/reading/verify.py --asset library/reading/pilot/B003/asset.json \
  --prepared library/reading/pilot/B003
python devkit/check_reading_pipeline.py
python devkit/check_reading_pipeline.py --selftest
python library/sync_library.py --check
```

## 证据阶梯

`reader_status = engineering`：生成者模型自测，未做隔离模型交叉验证，也未做真人盲评。
门禁通过是工程通过率，不等于语义正确。
