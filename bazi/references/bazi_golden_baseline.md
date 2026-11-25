# 金标基线：`data/golden/digest.json` 是什么、谁在写、为什么漂移要写进 CHANGELOG（674 批）

> 本批**只写文档**：`data/golden/digest.json` 一直入库（随 git 跟踪）、被 `dev_tools/golden.py` 读写，
> 但**没有任何一份文档解释过它是什么**——674 批的对账门就是这么抓到的。金标双指纹是全仓最重要的读数基线
> （tune／holdout 的 100.0% 就是与它比对得出的），它的存放位置与判据不该只活在代码里。

## 一、这份文件是什么

`bazi/data/golden/digest.json`：40 例样例的**全字段快照**，两枚指纹分列：

- **机械层**（`7f00f74111c91424`，2026-11-25 规则链修复批基线）：`conclusion` 的全部字段（经规范化后整份哈希），另含 `conclusion_sha`。
  凡与推演、因子、结构有关的字段变动，都在这一层显形；
- **措辞层**（`36c6207f753d6128`，2026-11-25 规则链修复批基线）：`narrate` 段生成的正文。

> 2026-11-25 规则链修复批重捕：机械层 `9527ee48d6581176` → `7f00f74111c91424`、
> 措辞层 `814390d12a70534c` → `36c6207f753d6128`；三桶归因 A 203／B 0／C 0——
> A-1 B3 dayun 记录新增四键（旧键值逐项未变），A-2 B1 三例立春前流年归属年前移，
> A-3 B2 金标 40 例判定零变化；判读字段（强弱／格局／用神／忌神等）40 例全同。
>
> 2026-11-24 交节口径 day→instant 切换：金标按新口径重落基线，机械层 `e675a905c585dc0e` →
> `9527ee48d6581176`、措辞层 `9f66938f8d610790` → `814390d12a70534c`；四柱／pattern／
> strength／useful_gods 判读层未变，漂移来自起运瞬间口径与 approximate 标记定义；新旧口径
> **不可比**（见 `docs/CHANGELOG.md` 同日条）。

> 781 批漂移归因：BC005 救应路径解结——忌神透且救应透时先判「救应成格」，
> 39 例由「成格」改「救应成格」，7 例在金标 40 例内（`strong_jianlu`、`corpus_MP064/066/098/214`、`corpus_ZC003`）。
> 评分二分类不变（`pattern` 53/53、holdout 298/100.0%、tune 61/100.0% 逐位未动）；
> 机械层由 `6a8d036580f046c9` 变 `e675a905c585dc0e`，措辞层由 `9db7fbd4bf577c1b` 变 `9f66938f8d610790`
> （叙述里的成败标签随 conclusion 变）。属口径修正，不是能力提升。
>
> 780 批漂移归因（历史）：仲裁层按 BC006 改名实——`tiaohou_pattern_conflict` → `tiaohou_fuyi_conflict`、
> `pattern_perspective` → `fuyi_perspective`，并补佐神参比。只改字段名与文案，分数未动；
> 机械层由 `c5368f8a1acfceae` 变 `6a8d036580f046c9`，措辞层 `9db7fbd4bf577c1b` 未变。
>
> 776 批漂移归因：补调候乙类 6 格后，`corpus_MP230`（巳·己）与 `corpus_MP212`（子·戊）
> 由「无明文」变季段总论（MP230 主癸佐丙、MP212 主丙佐甲），两例都新增
> `tiaohou_pattern_conflict` 诊断；机械层由 `6524ef20f499531a` 变 `c5368f8a1acfceae`，
> 措辞层由 `8ea9e1f74011c87c` 变 `9db7fbd4bf577c1b`。评分集 `tiaohou` 仍 51/51、
> holdout 仍 100.0%，属覆盖扩张；两例 `expected.tiaohou` 均仍为空，未回填。
>
> 772 批漂移归因（历史）：补调候甲类 4 格后，`corpus_MP098`（甲申／乙亥／丙戌／庚寅，亥·丙）
> 由「无明文」变「主甲佐戊」，新增 `tiaohou_pattern_conflict` 诊断；机械层因此变
> `6524ef20f499531a`。子丁未补（其月头是从杀特例、通用句属三冬总论），首轮 capture 的
> 措辞值 `0f5564c68cc5047b` 随子丁回退为 `8ea9e1f74011c87c`。772 前值
> `4be89999e7d827bc`／`22fa458b33c1d31a`。

两层分列是为了**归因**：机械层动了＝行为变了；只有措辞层动了＝断语措辞变了。两者同时动，先查机械层。

## 二、谁在写、谁在读

- **写**：`dev_tools/golden.py`（`main()` 落盘 `data/golden/digest.json`，配对 `golden_kit` 的口径）；
- **读**：`dev_tools/check.py` 的 `[4]` 金标准小节——三个 hash seed 各跑一遍行为层，要求
  **机械／措辞两枚指纹全同**，且静态层 31 文件零集合 join（即：不同 seed 不得改变任何输出集合）。

## 三、漂移纪律

1. **零行为变更批次**：两枚指纹必须与基线**字节级完全相同**。同批的 CHANGELOG 里写「指纹不动属预期」；
2. **确有行为变更**（改评分口径、改断语、改字段）：必须①同批重算 digest、②在 CHANGELOG 声明
   **新旧读数不可比**（AGENTS §四.4）、③若动到分维度基线还需同时改 `dev_tools/check.py` 的 `baseline` 表；
3. **不得为了让门变绿而改 digest**：那等于把「现状」冒充「基线」，与 §三.4「禁止用引擎输出反推 expected」同因。

## 四、本批的对账口径（674 批）

`bazi/tests/data_docs_test.py`（`bridge_test.py` 的 `MAIN_STYLE_TESTS` 名单内）判三条：

1. `data/` 下每一份**入库数据表**（排除 `cases/`／`sources/`／`collation/`／`cache/` 四类语料与缓存）
   至少在**一份非历史文档**（`references/*.md`、`README.md`、`SKILL.md`、`docs/` 下非 CHANGELOG／索引的文档）
   里被提到——否则「这份表是什么」只能靠读代码猜；
2. 文档里写出的 `data/<…>.json` 路径**全部在盘**（无死路径）；
3. 计数非零（数据表 ≥ 10）。

历史文档（`docs/CHANGELOG.md` 与历史索引）**不算解释**：它们只是「某批提过这个名字」，不承担「这是什么」。

## 五、实算（16 份）

除本份 `digest.json` 外，其余 15 份在文档里的提及数：`verdicts.json` 16、`layer_contract.json` 10、
`rule_registry.json` 9、`ditian_sui.json` 6、`pattern_book_cases.json` 6、`nayin_quxiang.json` 5、
`summary_projections.json` 5、`tiaohou_quotes.json` 5、`case_quote_exempt.json` 4、`liushen_image.json` 3、
`narrative_templates.json` 2、`dayun_quotes.json` 2、`expected_coverage.json` 2、
`shi_shen_actions.json` 1（仅 `api_spec.md` 的字段清单）、`xiang_layer.json` 1（同上）。
后两份「只有字段清单提到」属**弱解释**，够用但薄——本批不补，登记在此备查。
