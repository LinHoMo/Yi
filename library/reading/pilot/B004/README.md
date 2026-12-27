# B004 ·《卜筮全书》用神机要（R2 阅读试点，第四本）

以下记录初标当时的范围与读数。后续校订和独立复核按同目录 asset.json、reviews.json 及阅读流水线重跑结果查阅。

本目录是阅读流水线 `library/reading/` 的**第四本真实精读试点**，在 B001《增删卜易》、
B002《卜筮正宗》、B003《易林补遗》之后扩展。它验证两件事：
1. 定界器新增「序号＋顿号」小节锚 fallback 后，原先 0 章的《卜筮全书》可切出真实章节；
2. 第四个底本、第四个主题（用神机要）能走通同一套资产与处置账。

## 底本选择与结构解锁

- 候选底本中《卜筮全书》`library/books/liuyao/bushi_quanshu_dz.dz.txt`
  原跑 `prepare.py` 为 **0 章 / 0 段**（`structure_confidence=low`）：正文起 L694 后
  章节标题形态是「一、纳甲法：」「二十八、神杀断例」这类**中文序号＋顿号**小节，
  不落在既有 A–F 标题模式内。
- 本批在 `prepare.py` 新增 `NUM_SECTION_RE`／`_match_numbered_section`：
  仅当正文区**完全没有** A–F 形态章标题时启用 fallback，因此 B001–B003 的切分保持不变。
  标题及冒号后说明排除句读标点，避免把「一、动爻可以生克动爻；」这类带序号的正文句误切为章。
- 实跑：
  `python library/reading/prepare.py library/books/liuyao/bushi_quanshu_dz.dz.txt --book-id B004 --out library/reading/pilot/B004`
  → **102 章 / 6971 段**，正文起 L694，`structure_confidence=high`（末章未吞正文），
  底本 sha256 `ef0c0a169477ad33d2bc2f96b9ba38e0109616476aef07145d591200cfcec2cb`。
- 结构边界如实说明：卷一「二、逐卦爻辞」（J02-C002）仍为 1947 段大章（约 27.9%），
  未纳入本试点主题，不宣称已精读。
  另外，独立审计发现 `prepare.py` 的 D 模式「后随散文」过滤条件 `chap[2] >= 3`
  曾误伤 G 模式（索引 8），把下一行是「1、父母：」「（一）」等短行的 16 个真小节标题
  丢掉（旧读数 86 章 / 6987 段）；改为只用于 D/E/F（索引 3–7）后恢复为 102 章 / 6971 段。
  置信度 `high` 是现行定界器的结构判据（末章未吞正文），不等于「每章都切得理想」。

## 主题与章处置分布

`scope = thematic`，目标章为用神机要八章（J02-C003 至 J02-C010）：

| 章 | 标题 | 处置 | 主张 |
|---|---|---|---|
| J02-C003 | 一、无鬼无气 | read_cited | B004-A01 / A02 |
| J02-C004 | 二、绝处逢生 | read_cited | B004-A03 / A04 |
| J02-C005 | 三、合处逢冲 | read_cited | B004-A05 / A06 |
| J02-C006 | 四、随官入墓 | read_cited | B004-A07 / A08 |
| J02-C007 | 五、逢冲暗动 | read_cited | B004-A09 |
| J02-C008 | 六、助鬼伤身 | read_cited | B004-A10 |
| J02-C009 | 七、六亲取用 | read_cited | B004-A13 |
| J02-C010 | 八、断易总论 | read_cited | B004-A11 / A12 |

其余 94 章逐章登记 `not_read` 并写明 thematic 范围外理由。
本资产共 13 条原文主张、22 条逐字引文；`reader_status=engineering`（生成者模型自测，
初标之后的独立复核结果见同目录 reviews.json），不是现实预测命中率或独立审读证明。

## 校验

- `python library/reading/verify.py --asset library/reading/pilot/B004/asset.json --prepared library/reading/pilot/B004`
- `python devkit/check_reading_pipeline.py --selftest`：五本合计随门重跑，定界清单须与登记一致。
