# 六爻 references 主题索引

> **本文件是什么**：`liuyao/references/*.md` 按主题归簇，每簇标一个**权威件**——
> 先读权威件，再从属件按需查细节。与八字侧 `bazi/references/bazi_doc_index.md` 同范式
> （753 批链式登记），补上六爻此前缺失的索引面。
>
> **机器断言**：`liuyao/tests/doc_topic_index_test.py`——每份文档**恰好出现一次**，
> 漏登记、重复登记、权威不在簇内、从属数写错，四种都判红。
> 件数一律以 `python liuyao/tests/references_index_test.py` 的现场读数为准，本表不抄数。
>
> **为什么需要它**（2026-12-14 实测）：六爻 24 份 references 里，README 只列 15 份、
> SKILL 只列 16 份，**6 份两边都没登记**（baseline_amendments／closed_levers／
> oc008_dedupe_shadow／open_conflicts_for_decision／readout_alignment／
> yuanshen_jishen_khyu）——写了等于没写，任何人翻索引都找不到。
> 这正是八字 670 批修掉的那类静默失效，六爻侧此前没跟上。


## 起卦与装卦

**权威**：`najia_rules`　｜　从属 1 份

`najia_rules`，`cli_usage`

纳甲装卦完整规则（八宫次序、纳支口诀、世应定位、六亲六神推演、旬空、十二长生）；
`cli_usage` 是四段命令入口与一键闭环。

## 断卦方法论

**权威**：`interpretation_guide`　｜　从属 3 份

`interpretation_guide`，`interpretation_patterns`，`pattern_reference`，`classical_synthesis`

用神取法、旺衰体系、动变规则、应期推断；十二大经典格局速查；四大经典综合
（火珠林·黄金策·卜筮正宗·增删卜易）。

## 用神口径与异说

**权威**：`liuyao_use_god_two_present`　｜　从属 2 份

`liuyao_use_god_two_present`，`liuyao_yuanshen_jishen_khyu`，`liuyao_school_profiles`

用神两现取舍、元神／忌神四款表逐款对账（《增删卜易》「能生用神者有五」／
「不能生用神者有六」）、流派注册面与异说台账。

## 应期

**权威**：`liuyao_yingqi_rules`　｜　从属 0 份

`liuyao_yingqi_rules`

应期规则：支层取用、冲合填实、值日值月、旬空出空等窗口判据。

## 书证与底本

**权威**：`source_ledger`　｜　从属 1 份

`source_ledger`，`liuyao_oc008_dedupe_shadow`

在库书源实测状态（可得性／哈希／行数）；OC008 去重影子的三套政策与真实分母。

## 评测与读数

**权威**：`liuyao_readout_alignment`　｜　从属 2 份

`liuyao_readout_alignment`，`liuyao_baseline_amendments`，`liuyao_closed_levers`

读数校准清单（偏差条目、改动面、风险、读数影响）；基准修正案（**待裁**状态，
须用户拍板）；已封死的改进面负结果台账（防止后续批次重复踩坑）。

## 待裁与决策

**权威**：`liuyao_open_conflicts_for_decision`　｜　从属 0 份

`liuyao_open_conflicts_for_decision`

只列**必须由人拍板**的口径冲突；引擎不替你裁决，也不靠读数反推。

## 边界与责任

**权威**：`responsibility_boundary`　｜　从属 3 份

`responsibility_boundary`，`practice_lessons`，`odd_questions`，`case_isolation`

代码与 LLM 的分工正面清单；实践箴言六条＋注意事项六条；奇问杂占读法
（该不该用卦回答）；案例库隔离协议。

## 交付与报告

**权威**：`report_template`　｜　从属 1 份

`report_template`，`delivery_checklist`

报告模板与六项交付验收清单。

## 案例库（黑箱，隔离）

**权威**：`case_library`　｜　从属 0 份

`case_library`

六爻经典案例库，**仅测试脚本／用户明确要求事后校验／用户主动询问「有无类似案例」
三种场景访问**（铁律二）；解读交付前禁止打开、提及、类比。

## 接口

**权威**：`api_spec`　｜　从属 0 份

`api_spec`

chart／analyze／narrate／render 四段契约的对外键面。