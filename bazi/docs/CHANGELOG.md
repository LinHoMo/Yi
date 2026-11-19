## 2026-11-19 · 第七百七十一批（BC016 方案 A 落地：伤官格官杀透、比劫合杀 → 救应成格）

**一、改点**

`bazi/scripts/bazi_factors/congrge.py` 的 `judge_pattern_cheng_bai`，在「伤官格官杀透＋印透 → 成格」
特例之后，加一支：

> `伤官格 ∧ 官杀透 ∧ 比劫透 ∧ 比劫干与官杀干五合` → **救应成格**，basis 落「比劫干合官杀」。

**二、书证与边界**

- 书证：SFC102《神峰通考》源L591「透出阳刃，合去壬杀，正谓刃杀相帮，威权万里」
  （标题见 dz L589／语料 L1172；引文见 dz L591／语料 L1176）。
- 判语仍走 `_CB["jiu_cheng"]`（《子平真诠评注》源L142「败中有成，全凭救应」）；本支只补结构理由。
- 只认「官杀透＋比劫透＋干合」；不按身弱另加条件（书未言弱）；不复活死常量
  `SHANGGUAN_CHENG_WITH_GUANSHA`。
- **不是**把伤官格救应改成财：`jiu` 表仍是印，本支只是一条窄的结构救应。

**三、实证**

- SFC102 壬寅／丁未／丙寅／壬辰：伤官格，原「破格」→「救应成格」。
- 对照盘 壬寅／己未／丙寅／戊子（伤官格、官杀透、无比劫）：仍「破格」。
- 现有 53 例 pattern **无一改档**；holdout 100.0%、tune 100.0% 不变。
  **读数不动属预期**（SFC102 未入评分集，AGENTS §四.7），不是「修对了」的证据。
- 金标 fixture **MP076**（壬寅／丁未／丙申／壬辰，伤官格、丁壬合）由「破格」转「救应成格」，
  是**有意行为变更**；`golden.py verify` 逐条比对仅此 1 条，已按 `capture` 重落基线并写明理由。

**四、登记面**

- `bazi/tests/bc016_evidence_test.py` 增正例＋对照盘（同文件，不新增测试件数）。
- `bazi/tests/congge_huage_test.py`：`congrge.py` 源L 锚 13→**14**（本支新增一条带书证的行）。
- `bazi/references/bazi_bc016_evidence.md` §五 A 标「已落地」、§七 落地记录；
  `bazi_bc011_shortlist.md` §四、`bazi_open_conflicts_for_decision.md` BC016 行同步。
- `bazi_shangguan_ji_source.md` §六／§十、`bazi_pattern_jiu_layer.md` §三补注：旧结论仍成立，
  但「伤官格判定只由 jiu 表决定」已不再成立。

**五、未做**

- B（015＋046/048 条件忌）与 C（只登记）仍待 owner 裁；本批不预选。
- 第①条「非金水」、第②③条「生财带煞／佩印伤轻」仍无条件项位置，继续登记。

## 2026-11-19 · 第七百七十批（BC016 取证：9 例收窄为 4 核心＋2 交叉＋3 边界；不改引擎）

**一、问题**

769 批把 BC016 立成「9 例书判贵命／引擎破格」，但那是标题吉凶词机筛的粗分：
9 例里既有真救应缺口，也有「书只说富、未说格成」，还有「格名先错」。不逐条回原文，
就无法判断该不该改规则。

**二、逐条取证（只读，不改 expected／不新增案例）**

- 9 例全部回 `shenfeng_tongkao_dz.dz.txt` 与 `shen-feng-tong-kao.wikitext.txt` 原文，
  逐例登记四柱、书判逐字、引擎格与 basis、根因类、处置，写成
  `references/bazi_bc016_evidence.md`。
- 重分结果：**BC016 核心 4**（SFC015／046／048／102）、**BC010 交叉 2**
  （SFC012 去食存杀取格、SFC081 戊日未月劫财被命名月刃）、**BC015 边界 3**
  （SFC014／016／151 只判富命／富家掌财，未判格成）。
- 4 例核心归为两族：① 条件性忌神——印格制杀太过财透生杀（015）、建禄身旺财旺印不忌
  （046／048）；② 救应缺口——伤官格官杀透、比劫合杀（102，「正谓刃杀相帮」）。

**三、方案（待 owner 裁，未裁前不动引擎）**

- **A（推荐先走）**：只做 SFC102 单条「伤官格官杀透、比劫合杀为救应」；书证直接、
  分支窄；内存影子实测对现有 53 例零精确改动（唯一 ZC025 是 BC012 二分类兼容）。
- **B**：再做 015＋046/048 的条件忌；现有评分集无同类案例，改了读数不动，须先补案例。
- **C**：只登记不改。三选一由 owner 定；本批不预选。

**四、登记面**

- 新增 `bazi/tests/bc016_evidence_test.py`（9 例类标、4／2／3 计数、未入评分集、
  边界声明；`--selftest` 抽 ID 与混入评分集两处负例）。
- `FLOOR_TESTS` 161→**162**；`check.py --full` help 同步；`check_floors.snapshot.json`
  batch **770**、FLOOR_TESTS 162；`bazi/tests/selftest_face_test.py` 79→**80**、
  `selftest_two_disc_test.py` bazi 79→**80**；`bridge_test.py` 名单新增本测试。
- `bazi_doc_index.md` 格与格局 35→**36**；README 新增本文件行；`references` 175→**176**。
- `bazi_bc011_shortlist.md` §四加 770 重分说明、§五改为「4 核心＋2 交叉＋3 边界」；
  `bazi_open_conflicts_for_decision.md` 的 BC016 行从「9 例候选、3 例强」改为已取证与三方案。

**五、读数**

- **未改引擎、未改任何 expected、未改分数**：holdout 仍 n=298、100.0%，pattern 53/53。
- 本批只把「9 例」收窄为「4 例真候选」，属**裁定面收口**，不是能力提升（§四.4）。

## 2026-11-19 · 第七百六十九批（BC011 扩面：神峰 157 例机筛，5 例入册；pattern 48→53）

**一、问题**

BC011 的评测面仍窄：`pattern` 只在 48 例上有书证期望。前几批是「逐本找带盘例」，本批改为
**先机筛再入册**——把 `shenfeng_candidates.json` 的 157 例一次跑完引擎，按「书判方向 vs 引擎成败」
分档，避免继续凭印象挑例。

**二、机筛（只读，不改期望）**

- 157 例经 `chart_from_pillars → analyze.conclusion.pattern_cheng_bai`：**A 44（方向一致）／
  B 31（冲突）／C 82（无判语）**；四柱重复 0。
- 方向由标题／引文的吉凶词表机械判定（凶：贫/夭/孤/寡/凶/败/无成/疾/死/贱/困/刑/克/损；
  吉：富/贵/寿/吉/荣/秀），**不按引擎输出反推 expected**（§三.4）。
- 全表与判据写进新文档 `references/bazi_bc011_shortlist.md`（总账＋入册表＋39 例储备＋31 例冲突）。

**三、入册 5 例（holdout）**

| 案例 | 候选 | 四柱 | 书判（逐字） | 引擎 | 语料行／dz 行 |
|---|---|---|---|---|---|
| SF001 | SFC001 | 甲午／丁丑／壬辰／乙巳 | 八公富命生生活巳格 | 吉·成格 | 126／66 |
| SF002 | SFC007 | 甲辰／甲戌／癸未／壬戌 | 孤夭女土重木轻格 | 凶·破格 | 162／84 |
| SF003 | SFC011 | 丙戌／戊戌／辛未／壬辰 | 贵命土厚埋金格 | 吉·成格 | 316／161 |
| SF004 | SFC032 | 庚寅／甲申／戊辰／丁巳 | 夫金有余财不足之格 | 凶·破格 | 454／230 |
| SF005 | SFC067 | 甲午／丙寅／乙丑／癸未 | 政贵命木火通明之格 | 吉·救应成格 | 814／410 |

选例标准：标题含格名＋明确吉凶词＋方向与引擎一致。A 档其余 39 例只作储备，不自动入册
（`富/贵` 是层次词，严格说只能作旁证，边界见 `bazi_cheng_bai_level_boundary.md`）。

**四、登记面**

- `BASELINE_N` holdout 293→**298**；`DIM_HITS` pillars 227→**232**、pattern 48→**53**；
  `FULL_CASES` 292→**297**；`DIM_APPLICABLE` pillars 232／pattern 53；
  `check_floors.snapshot.json` batch 769。
- `expected_coverage.json`：case_count 354→**359**、pillars 228→**233**、pattern 48→**53**。
- README（n=298、297/298、pattern 53/53、pillars 232/298、cong 19/20）；`EVAL-PLAN`（359/298、
  297/298、`[22]` 483/483）；`bazi_doc_index.md` 新增 shortlist，格与格局 34→**35**。
- `bazi_open_conflicts_for_decision.md`：BC011 更新到本批；新增 **BC016**（9 例「书判吉／引擎破格」
  候选，点名 SFC012 去食存杀、SFC015 制杀太过、SFC102 火有余水不足），待 owner 读原文裁定。

**五、文档读数复算（全部随 5 例重算，未改口径）**

- `bazi_cheng_bai_basis.md`：53 条理由，书证 **9**／结构标签 **33**／非书源逐字 **11**。
- `bazi_cheng_bai_parity.md`：53 例逐例一致，成格 **39**／救应成格 **5**／破格 **9**。
- `bazi_citation_scope.md`：引注 **9** 条，A0／B2／C7，真指此盘仍 0。
- `bazi_pattern_name_scope.md`：成败案例 53，引文命中 0／note 9／全书 12／格名去重 9（新增食神格）。
- `bazi_jian_ge_inventory.md`：有柱 233、兼格 54；`bazi_jian_ge_source.md`：有柱 249、兼格 56。

**六、测试**

逐条跑全测，**18 个测试因登记数漂移变红**（无一条引擎或期望错），逐条把常量/文档改到实测值：
case_anchor 662→667／corpus_line 38→43；case_carry 662→667／478→483；kaodian 478→483／
pillars 244／pattern 53／holdout 298／神峰书名分布 2→7；hui_zhi 70→75；jian_ge_dingge 70/16→75/17；
jian_ge_source 244/55→249/56；citation 0,2,6→0,2,7；pattern_name_scope 集合＋食神格、4→9、11→12；
pattern_expect_fillable 56→61；pattern_policy_shadow P2 13→14／P3 15→16；tou_gan 70→75、
(21,13,36,14)→(24,13,38,15)；weight_carrying 227/48→232/53；dim_applicable 缓存重生成；
references_index 补 shortlist。末态 **161/161 全绿**。
另修一处门内竞态：`_Tee` 的运行头原先要等第一次输出才 flush，`[46]` 并发跑 `run_log_identity_test`
时偶发读到「已截断、头在缓冲区」的空日志（本批实撞一次）；改为 `__init__` 写完即 flush。

**七、读数与边界**

- holdout **n=298、100.0%**；pillars **232/232**、pattern **53/53**、cong_ge 19/20、tiaohou 51/51、
  shensha 5/5、满分例数 **297/298**（唯一未满分仍 ZC014）。
- 本批是**扩样**，不得读作能力提升：新增 5 例均为满分例，分母与均分同时变动（§四.4）。
- 六爻未动。代价：`FLOOR_REFS` 仍 173（实存 175，未抬，留 2 份头寸）。

## 2026-11-19 · 第七百六十八批：全测面收口——161 个测试此前无人跑，24 个已静默变红

**一、问题（机器可判，已复现）**

`bazi/dev_tools/check.py` 只点名 `smoke_test.py`／`regression_test.py` 两个测试，
`FLOOR_TESTS = 161` 只数文件个数、不看它们是否通过。765 批扩例（+2 案例、pattern 46→48、
pillars 225→227、holdout 291→293）后逐条跑全量，实测 **24 个红**，而全门仍绿——
「有 161 个测试」被当成了「161 个都过」，正是 §四.8 说的「0 结果／假绿」。

**二、修复（全部为登记数漂移，无一条是引擎或期望错）**

- 案例定位：ZC028／ZC029 的 `location` 由 dz 行号改为 **`语料行 465`／`621`**
  （wikitext 行号，dz 行号会撞 `case_corpus_line_anchor_test`）。
- 登记面：`BASELINE_N` holdout 291→**293**；`DIM_HITS` pattern 46→**48**、pillars 225→**227**、
  cong_ge 19；`DIM_APPLICABLE` pillars 227／pattern 48／cong_ge 20；`FULL_CASES` 290→**292**；
  `FLOOR_REFS` 172→**173**；`expected_coverage.json` 352→354、pillars 226→228、pattern 46→48；
  `check_dayun_cases.py` 的 `YUN_NEAR_MISS` 增 ZC028。
- 文档读数：README（pattern 48/48、锚族 38、评分表 293、新增 `bazi_bai_ge_scan` 行）、
  `bazi_doc_index.md`（新增 `bazi_bai_ge_scan`，簇计数「门禁与账」56／「格与格局」34）、
  `bazi_cheng_bai_basis.md`（8/31/9/48）、`bazi_cheng_bai_parity.md`（48 例＋765 批复算段）、
  `bazi_citation_scope.md`（0/2/6（8））、`bazi_jian_ge_inventory.md`（228/53）、
  `bazi_jian_ge_source.md`（244/55）、`bazi_pattern_name_scope.md`（全文 36→48）。
- 测试常量：case_anchor_census 660→662／corpus_line 36→38；case_carry 660→662／476→478；
  kaodian 476→478／pillars 239／pattern 48／holdout 293；hui_zhi 68→70；jian_ge_dingge 68/15→70/16；
  jian_ge_source EXPECT_PILLAR 242→244／EXPECT_JIAN 54→55；citation 0,1,4→**0,2,6**；
  tou_gan 70／(21,13,36,14)；pattern_policy_shadow (4,13,15,13)；pattern_expect_fillable 56；
  weight_carrying 227/48；yin_cai 名单＋ZC028、both 15。

**三、新增机器门：`[46]` 全测面**

- `dev_tools/run_all_tests.py`：`Path(__file__).parents[2]` 定位学科根、扫 `bazi/tests/*_test.py`，
  少于 100 个即判扫描面异常；`ThreadPoolExecutor(max_workers=16)`、单测 120s 超时；
  任一红退码 1。`--selftest` 在临时目录造一个 `raise SystemExit(1)` 的假测试，确认会被抓。
- `check.py` 新增 `--full`：默认门跳过 `[46]`（本地快跑），**CI 与发版必须 `--full`**；
  跳过时显式打印「跳过」，不假装通过。CI 的八字门已改为 `check.py --full`。
- 治理表 `GOVERNANCE-MAP.json` 增 `run_all_tests.py`（blocking／run_by_check_py）；`WRITERS` 登记其写站为 `()`。

**四、读数**

全测 **161/161 全绿**（并发 16，约 60–100s）；`check.py --full` EXIT=0；默认门仍 EXIT=0。
零案例增删（本批只是把 765 的账补齐）、零期望改动、零引擎改动；tune 61 100.0%、holdout 293 100.0%。

## 2026-11-19 · 第七百六十七批（BC015 裁定①：成格≠命贫，立层次边界门 [45]）

**一、裁定（用户选 ①）**

《神峰通考》两造（源L816 癸亥三连＋戊午「贫管货药」→引擎月刃格·成格；源L1819 辛未／辛丑／
庚戌／庚辰「功名无成，终自鳏独」→引擎正印格·成格）**不作破格、不入评分集、引擎不改**：
成败只判「格局结构能否成立」，富贵贫贱属层次维且无客观标的，EVAL-PLAN §2.2 早已排除计分。
把「贫」塞进 `pattern_cheng_bai` 等于用无金标准的口径改结构判据，会破 CONTRACT 的分层界。

**二、落地物**

- 新文档 `references/bazi_cheng_bai_level_boundary.md`：两造逐字书证＋引擎档位、可分离的三条理由、
  将来若做层次维的三条前置（可判标的／独立 gold 集／与成败分开计分）。
- 新门 `[45]`（`dev_tools/check_level_boundary.py`），守三条：
  ① 任何案例 `expected` 不得出现层次类键（level／fate_level／wealth／status／grade／class／
  富贵／层次／贫富／贵贱）；② 神峰两造不得按 `pillars` 进入 `bazi_classical_cases.json`；
  ③ 评分集破格期望 ≥2（现 7 例），防「破格」档退化。
- 负例自证 3 条（§四.8）：塞 `expected.level`／把 SP1 盘塞进评分集／清空破格期望，全部被抓。
- BC015 行改「已裁（767 批，裁定①）」，方案② 记「不再走」及理由。

**三、影响面**

零案例、零期望、零引擎改动、零分数改动：tune 61 100.0%、holdout **293** 100.0%，
破格期望仍 7 例（入册 765 前 5 例＋ZC028／ZC029）。全门 EXIT=0（17 门，新增 [45]）。

## 2026-11-19 · 第七百六十六批（入口文档读数同步：765 扩样后的分母回填）

**一、问题**

765 批把 holdout 291→293、入册 476→478、`pillars` 适用 225→227、`pattern` 46→48 之后，
`bazi/README.md` 与 `bazi/docs/EVAL-PLAN.md` 的现行读数仍是旧值（§六.3：文档说的和代码做的不一致
本身就是缺陷）。门禁的 [44] 只判文件面，不判句中数字，故必须人读回填。

**二、改动**

- README：holdout 291→293（命令注释与评分表 n 列）、`pillars` 225/291→227/293、满分例数
  290/291→292/293、覆盖句「476 例／476 唯一考点」→478/478、锚族表 `语料行` 36→38。
- EVAL-PLAN：`bazi_classical_cases.json` 352→354、holdout n 291→293、满分下限 290→292、
  全库 476/476→478/478、split 普查 holdout 291→293、§口径变更段的批次链补 765。

**三、口径**

纯文档回填，**零代码、零数据、零分数改动**；全门 EXIT=0。历史批次读数一律不改，
只改「现在时」的入口文档（AGENTS §六.6）。

## 2026-11-19 · 第七百六十五批（换书找带盘败例：渊海子平 2 例入册，成败维首现真破格）

**一、扫描（只读，18 份底本）**

- 《滴天髓阐微》19 处带盘、带判语 2 处，均为「战局」举例（`甲寅、庚申、乙卯、辛酉`／
  `丙寅、壬申、丁卯、癸酉`，句末「之类…其势速凶」），不是对某一命造成败的裁决，不取。
- 《三命通会》两份底本（含四库本）**0 处**可切四柱：底本无标点、干支连写，机械切盘不可行。
- 《神峰通考》13 处带判语，其中 `癸亥、癸亥、癸亥、戊午，贫管货药`（源L816）、
  `辛未，辛丑，庚戌，庚辰…功名无成，终自鳏独`（源L1819）是明确带盘败判，但**引擎判成格**
  （月刃格／正印格），按「不得由引擎反推 expected、也不得为书例改私有规则」不入册，立 BC015。
- 《渊海子平》7 处带判语，两例引擎同判**破格**，入册。

**二、入册（ZC028／ZC029）**

- ZC028：`庚申，乙酉，丙申，丙申`（源L249，论偏财）——「日弱…财旺生鬼，败剋其身…所以贫也」；
  引擎 **正财格·破格**，书判「贫」同档。
- ZC029：`甲午，丙寅，庚子，丙子`（源L331，论七杀）——「身弱杀旺，又无制伏，宜乎带病贫薄」；
  引擎 **偏财格·破格**，书判「贫薄」同档。
- 两例 `expected` 只写 `pattern_cheng_bai: 破格`＋`pillars`，并带 `provenance`（file／line／
  quote-in-line）；`source_quote` 为底本逐字（含【】与全角标点），脚本已 assert 子串。
- 意义：**成败维此前 46 例全是成格，本批起有 2 例真破格**；这是「论正官无败格例」之后
  第一次在带盘命例上把「破格」评出来。

**三、登记面（同批 16 处）**

- `BASELINE_N` holdout 291→**293**；`DIM_HITS` holdout pattern 46→48、pillars 225→**227**、
  `FULL_CASES` 290→**292**；`DIM_APPLICABLE` holdout pattern 46→48、pillars 225→227。
- `expected_coverage.json`：case_count 352→354、pillars min 226→228、pattern min 46→48。
- `check_dayun_cases.py` 的 `YUN_NEAR_MISS` 增 ZC028（「运行西方金乡」为方位泛言，无干支无岁数）。
- 文档：`bazi_case_anchor_census.md` 增 765 增量节（语料行族 36→38，不再回填快照总数）、
  `bazi_baseline_numbers.md` 增 765 复算节。

**四、读数与口径（AGENTS §四.4）**

tune **61** 100.0%；holdout **293** 100.0%（pattern 48/48、pillars 227/227）。分母由 291→293，
**新旧读数不可比**；本批不改任何已有例子，不调阈值、不改判据。
全门 EXIT=0（16 门）。

## 2026-11-18 · 第七百六十四批（BC014 结案；全书带盘败格例扫描：0 例）

**一、BC014 结案（有旁证，不改底本）**

- 底本第31章「若壬戌、丁未、戊甲、乙卯…所以不上七品」中的「戊甲」非合法日柱。
- 网络通行本三处（新浪新闻、微博两帖、拾星集）均作「**戊申**、乙卯」——底本系讫字。
- 处置：按 AGENTS §三.4「书载值为基准、不覆写」，**不改底本、不入册**；若将来入册，
  须先在案例 schema 增「版本校勘」字段（引文作戊甲、四柱用戊申），属 schema 变更，另批再议。
- 该例判语是「杂气正官，透干会支，最为贵格…仍以孤官无辅论，所以不上七品」——
  **仍是成格（贵小）**，不是破格，补不了败格缺口。

**二、全书带盘败格例扫描（只读，不改数据）**

- 方法：底本逐行正则抽「四干支」连写（89 处），盘后 90 字内匹配 15 个判语词。
- 读数：带判语词 **17 处**；逐条读后 **16 处是条件句或贵例**（「若…则贫贱」「若…则破局」
  判的是假设盘；所举盘本身皆贵），**1 处**「不上七品」例仍是成格。
- 结论：**《子平真诠》没有「带盘且明判破格」的命例**——败格判据都以规则句／条件句出现，
  不附命造。故「论正官无败格例」是底本结构，不是取例懒；要补只能换书。
- 产物：`bazi/references/bazi_bai_ge_scan.md`（方法、词表、17 处读法、结论），下一批换书扫描可复用。

**三、影响面**

本批**零数据改动、零分数改动**（案例仍 660／入册 476／holdout 291，tune 61 100.0%、
holdout 291 100.0%）；只动两份文档与 BC 表状态。全门 EXIT=0。

## 2026-11-18 · 第七百六十三批（BC012 裁定：评分二分类；论阳刃 5 例入册）

**一、BC012 裁定（写进口径，不是临时补丁）**

- 选 ①：**评分按二分类**（成／败）。书只判「格成／格败」，引擎的「救应成格」是成格子类，
  评分与逐例对读按兼容处理（`成格` 接受 `救应成格`），**引擎三档输出不变、旧 8 例不改档**。
- 落点：`bazi/eval/evaluate.py` 的成败项（`pattern_cheng_bai` 4 分）＋
  `bazi/tests/cheng_bai_parity_test.py` 的逐例一致判定；两处同口径。
- 不选 ② 的理由：②要把「佩印／取清／去忌存喜」都判成救应，引擎当前只在「印护」一处触发，
  等于为 8 例改档并连带 4 个门；那是拿期望迁就引擎，违 §三.4。

**二、论阳刃 5 例入册（第43章，逐字引文）**

- ZC023 己酉／丙子／壬寅／丙午，「官透有力，旺财生之，丞相命也」→ 引擎成格。
- ZC024 辛酉／甲午／丙申／壬辰，「透煞根浅，财印助之，亦丞相命也」→ 成格。
- ZC025 甲午／癸酉／庚寅／戊寅（穆同知），「癸水伤寅午之官，而戊以合之，所谓印护也」→
  引擎**救应成格**；按裁定①兼容为成格一致（758 批探针的唯一「不中」由此结清）。
- ZC026 甲寅／庚午／戊申／甲寅（贾平章），「煞两透而根太重，食以制之，所谓裁损也」→ 成格。
- ZC027 丙戌／丁酉／庚申／壬午，「壬合丁官，煞纯而不杂……所谓取清也」→ 成格。
- `expected`＝`pattern_cheng_bai: 成格`＋`pillars`；5/5 与引擎一致。

**三、顺带补覆盖**

`case_carry_audit` 的「0 覆盖」词表里，「有力」首次入册（ZC023 引文），移出该表；
其余「无力／格之最高／用之杂者／兼格」仍 0 覆盖。

**四、登记面（按 761／762 模板复算）**

660／476、pillars **237**、pattern **46**、holdout **291**、chapter **48**、
tou_gan **68**（20/13/35/14）、hui_zhi **68/9/4**、jian_ge **68/15/1**、
pattern_expect **68/54**（只论成败 16／不谈格 38）、印财同透 **14**（加 ZC024／ZC025）、
weight **225/46**、jian_ge_source **242**、inventory **226**、
`BASELINE_N` **291**、`DIM_HITS`／`DIM_APPLICABLE`／`FULL_CASES` **225/46/290**、
`expected_coverage` 352／226／46。

**五、读数**

- tune n=61 100.0%；holdout **n=291 100.0%**（最低 98.1，仍是 ZC014），满分 **290/291**。
- 案例 655→660、入册 471→476、holdout 286→291；5 例均满分，属 §四.4 口径变更，新旧不可比，
  **不得读作能力提升**。
- 全门 `python bazi/dev_tools/check.py` EXIT=0；`cheng_bai_parity_test` 逐例对读 46/46。

**六、没做的**

- BC014（「戊甲」异文）仍待核；论正官缺败格例的结构性缺口未解（书里败例多不带盘）。
- 论阳刃 5 例之外的候选（756 附四已列尽）不再扩；下一步转入「败格例从哪本来」的取例研究。

## 2026-11-18 · 第七百六十二批（论正官 5 例入册：书判成格、引擎成格 5/5）

**一、入了什么（《子平真诠评注》第31章 论正官，逐字引文）**

- ZC018 薛相公：甲申／壬申／乙巳／戊寅，「壬印戊财，以乙隔之，水与土不相碍，故为大贵」。
- ZC019 金状元：乙卯／丁亥／丁未／庚戌，「并用财印，无伤官而不杂煞，所谓去其忌而存其喜者也」。
- ZC020 宣参国：己卯／辛未／壬寅／辛亥，「未中己官透干用清，支会木局，两辛解之，是遇伤而佩印也」。
- ZC021 李参政：庚寅／乙酉／甲子／戊辰，「合煞留官，是杂煞而取清也」。
- ZC022 范太傅：丁丑／壬寅／己巳／丙寅，「支具巳丑，会金伤官，丙丁解之」。
- `expected`＝`pattern_cheng_bai: 成格`＋`pillars`；5 例书判皆成格，引擎（760 批后）亦皆成格，
  5/5 一致，无一条需要改引擎。

**二、为什么不是 6 例**

756 附四的第六例底本作「壬戌、丁未、戊甲、乙卯」——**「戊甲」不是合法日柱**（戊土无甲干相配），
书内错字；照录则五虎遁／五鼠遁门必红，故不入册，记在此处待人工核底本异文（BC014 候选）。

**三、同批登记面（按 761 模板逐门复算）**

- `case_carry_audit` 655／471；`kaodian_ledger` pillars 232、pattern_cheng_bai 41、holdout 286；
  `case_anchor_census` 655／chapter 43；`case_chapter_anchor` 43；`tou_gan_dingge` 63 例（20/13/30/14）；
  `hui_zhi_gaige` 63／8／4（分歧加 ZC019／ZC020）；`jian_ge_dingge` 63／15／1；
  `pattern_expect_fillable` 63／其余 49（只论成败 11／不谈格 38）；
  `yin_cai_tuiwei` 同透 12（加 ZC018／ZC019／ZC022）；
  `weight_carrying_surface` pillars 220／pattern 41；`jian_ge_source` 237／54／26／2；
  `jian_ge_inventory` 有柱 221；`denominator_sync`／`entry_docs`：`BASELINE_N` holdout 286、
  README／EVAL-PLAN 同步；`check.py` 的 `DIM_HITS`／`DIM_APPLICABLE`／`FULL_CASES`＝220/41、285。
- `expected_coverage.json` case_count 347、pillars 221、pattern_cheng_bai 41。

**四、读数（§四.4 口径变更）**

- tune n=61 100.0%；holdout **n=286 100.0%**（最低 98.1，仍是 ZC014），满分 **285/286**；
  `cong_ge` 19/20 不变（本批不带从格）。
- 案例 650→655、入册 466→471、holdout 281→286；5 例均满分，均分不动属预期，**不得读作能力提升**。
- 全门 `python bazi/dev_tools/check.py` EXIT=0。

**五、没做的**

- 论阳刃 5 例（含穆同知 YR03）仍未入册：引擎判「救应成格」而书判语是「印护」，要先裁 BC012
  的三档口径（成格／救应成格／破格）才能定 expected，不能按书里没写的「成格」硬填。
- 第六例的「戊甲」异文待核（BC014）。

## 2026-11-18 · 第七百六十一批（论杂格两例入册：扩面首次落地，15 处登记面同批改）

**一、入了什么（书证逐字，不改字）**

- **ZC016 王十万**：庚申／乙酉／丙申／乙丑（论杂格·弃命保财）。底本「有弃命保财者，四柱皆财
  而身无气，舍而从之，格成大贵……如庚申、乙酉、丙申、乙丑，王十万命造也。」
- **ZC017 李侍郎**：乙酉／乙酉／乙酉／甲申（论杂格·弃命从煞）。底本「有弃命从煞者，四柱皆煞，
  而日主无根，舍而从之……如乙酉、乙酉、乙酉、甲申，李侍郎命是也。」
- 两例均落 `location`「第47章 论杂格」（756 批章目录），`expected` 只写 `cong_ge: true`＋
  `from_kind`＋`pillars`——**书只写「舍而从之」，未判真/假**，故刻意不填 `from_type`；
  这是 750 批「真假＝章位标签」口径的延续，不是漏填。

**二、同批改的 15 处登记面（759 批测出的单价，逐项兑现）**

- `case_carry_audit`：TOTAL 650／ENROLLED 466；`kaodian_ledger`：入册 466、pillars 227、
  cong_ge 40、from_kind 40、holdout 281；`case_anchor_census`：总数 650、chapter 族 38；
  `case_chapter_anchor`：WANT_N 38；`tou_gan_dingge`：58 例／无透 28；`hui_zhi_gaige`：58／6／2；
  `jian_ge_dingge`：58／13／0；`pattern_expect_fillable`：其余 44；`yin_cai_tuiwei`：同透 9（加 ZC016）；
  `weight_carrying_surface`：pillars 215／cong_ge 20；`from_type_separability`：15 例口径不变（自动绿）；
  `jian_ge_source`：全口径有柱 232；`jian_ge_inventory`：有柱 216／引文含兼 4；
  `denominator_sync`＋`entry_docs`：`BASELINE_N` holdout 279→281、README／EVAL-PLAN 同步。
- `check.py` 另改 `DIM_HITS`（215／19）、`DIM_APPLICABLE`（215／20）、`FULL_CASES`（280）；
  `data/rules/expected_coverage.json` 的 case_count／各字段下限抬到现场值（342／216…）。
- `cong_ge_gap`：总例 21、KIND 从官杀 9／从财 6、NO_TYPE 6（QL 4＋论杂格 2）、holdout 19/20。

**三、书内冲突登记（不覆写书值）**

`check_pillar_laws` 新增 ZC016：书载日柱 丙申 而时柱 乙丑，五鼠遁丙辛日起戊子、丑时当己丑——
**书的三柱自身不合遁法**，按 §三.4「书载值当基准」照录，只登记冲突（现 4 例登记、NOTE 可见）。

**四、读数（§四.1／§四.4／§四.7）**

- tune n=61 100.0%；holdout **n=281 100.0%**（最低 98.1，仍是 ZC014），满分 **280/281**；
  `cong_ge` 19/20＝95.0%（ZC014 的唯一缺口不变）。
- **口径变更，新旧不可比**：案例 648→650、入册 464→466、holdout 279→281。两例均为满分，
  故均分读数不动属预期，不得读作能力提升。
- 全门 `python bazi/dev_tools/check.py` 通过（EXIT=0）；`cong_ge_gap_test` 四个负例仍全红。

**五、没做的**

BC012（成败三档口径）仍待裁；论正官／论阳刃剩余候选未入册；论文档里 750/749 批的历史读数
一律保留原值，只追加「761 批复算」小节。

## 2026-11-18 · 第七百六十批（BC013 修复：三比劫透干而个个无根，仍入从格）

**一、根因（实测，不是猜）**

给 `congrge._from_judge` 加临时探针后读到李侍郎（乙酉／乙酉／乙酉／甲申）的入参：
`from_weight=4.25`、失令、无根、无印、`support_strong=False`，**唯一卡点是
`dry_bijie_count=3`**（年乙／月乙／时甲 三个比劫透干）——门条件要求 `< 3`。这是硬阈值，
不是判据。

**二、改成什么（通用规则，非私有分支）**

- 新增 `dry_bijie_rooted`：三个透干比劫里，任一的坐支本气/中气为日主同类五行，即算「有根」
  （合化与紧贴冲拔的支不算，与 `_root_pillars` 同口径）。
- 门条件由 `dry_bijie_count < 3` 改为
  `(dry_bijie_count < 3 or not dry_bijie_rooted)`。
- 书证：《子平真诠·论偏官》「有弃命从煞者…如乙酉、乙酉、乙酉、甲申，李侍郎命是也」——
  书中排除从煞只举「有伤食则煞受制」「有印则印以化煞」，**未以比劫透干排除**；
  《滴天髓·假从》任注「局中虽有劫印，亦自顾不暇」——无根之比劫不算自立生扶。

**三、验收（§四.1／§四.5／§四.7）**

- 逐格对拍：从格 20 盘（19 例在册 ＋ 李侍郎）——19 例 `from_kind/from_type` **全部不变**；
  李侍郎 `None → 从官杀·真从`。无「变空」、无「改值」。
- 两集分别出分：tune n=61 100.0%（基线 ≥100）、holdout n=279 100.0%（基线 ≥100）；
  external_holdout 的 cong_ge 适用数 0（该集合不受影响）。读数不动属预期（§四.7）。
- 回归锚：`bazi/tests/cong_ge_gap_test.py::check_bc013`（不新增案例、不动登记面）；
  该门 `--selftest` 四个负例仍全红。

**四、没做的事**

李侍郎**未进案例库**：案例数一改要动 15 处登记（759 批实测），等 T17 收口后随扩面批次一起入。
BC013 在待裁表里改记「已修（760 批）」。

## 2026-11-18 · 第七百五十九批（从格两例探针；加 1 例撞 15 个门；T17 登记面收口）

**一、从格探针（只读）**

- `庚申、乙酉、丙申、乙丑`（王十万，论杂格）：书「弃命保财」，引擎 **从财·真从**，一致。
- `乙酉、乙酉、乙酉、甲申`（李侍郎，论杂格）：书「弃命从煞…格成大贵」，引擎
  `from_kind=None`（只判偏官格）→ **引擎缺口**，记 BC013。书只排除「伤食制煞」「印化煞」，
  未排除比劫透干；修须走 §四.1 双集出分，不许写私有分支。

**二、把王十万真写进库（ZC016）→ 15 个门判红**

`kaodian_ledger`／`tou_gan_dingge`／`hui_zhi_gaige`／`jian_ge_dingge`／`pattern_expect_fillable`／
`yin_cai_tuiwei`／`weight_carrying_surface`／`from_type_separability`／`case_chapter_anchor`／
`case_anchor_census`／`entry_docs`／`denominator_sync`／`jian_ge_inventory`／`jian_ge_source`／
`cong_ge_gap`。实验**整体回退**，本轮数据面零改动。

**三、反证出一条更硬的口径问题**

`cong_ge_gap_test` 的报红原话：「ZC016 的 `from_type=真从` 与其章位『第47章 论杂格』不符——
真假开始由结构判读而非章位派生，口径须重写」。说明**既有 19 例的 `from_type` 是按章位推的**，
不是结构判出来的——与 §三.4 同源，只是以前没人说破。

**四、结论：扩面让位于 T17**

在「案例数／维度分母／章节锚／from_type 分布」这些逐处手抄的登记收进单一真源之前，加例
只会把手抄改成 15 次手工对账。T17（案例登记单一真源）写进 To do list，作为扩面的前置。

**门**：数据面零改动；`bazi check.py` RC=0；`pytest` 209 全绿；本批只改 references 与报告。

## 2026-11-18 · 第七百五十八批（BC012 成败三档口径审计：8 例「成格」带救应语；同型异标一对；本轮不扩例）

**一、起因**

757 批报价说「扩面须成对取例」，本批先验证这句话。`论阳刃`（序位 43）探针 5 例：
4 例与书判一致，**穆同知（甲午／癸酉／庚寅／戊寅）引擎判「救应成格」、书判「印护」**——
不是引擎错，是档位归属之争。顺藤查全库，发现口径根本没成文。

**二、量化（36 例逐例扫 `source_quote`）**

- 「成格」却带救应语（`成中有败|败中有成|救应|佩印|印护|取清|合…去/存`）：**8 例**
  （ZP003／ZP004／ZP007／ZP010／ZP018／ZP024／ZP025／ZP028）。
- 「救应成格」却无救应语：**0 例**——即不是救应标多了，是**成格标宽了**。
- 同型异标一对：ZP024 与 ZP034 同为「合煞存财→贵格」，一标成格、一标救应成格。

**三、结论**

- 36/36 的「一致」含口径含混，**不能据此说三档已判准**；BC012 记入待裁表。
- 本轮**不扩例**：口径未定就扩，新例只会复制含混。BC011 的报价因此改写为「先定 BC012」。
- 书里的败例**几乎都不带盘**（论财／论印的败语都是规则句），「成对取例」在本书上不成立，
  这是底本结构，不是取例偷懒。

**四、交付**

`bazi/references/bazi_open_conflicts_for_decision.md`：新增 BC012 行＋附五（阳刃探针表、
8 例清单、同型异标、两条处置路线与代价）。数据面零改动。

**门**：`bazi check.py` RC=0；`pytest` 209 全绿；本批只改 references 一份。

## 2026-11-18 · 第七百五十七批（BC011 报价：5 例探针全中，入库却撞 8 个登记门；实验整体回退）

**一、探针怎么做的**

用 `$env:TEMP` 下的临时案例文件（5 例、只带 `pattern_cheng_bai`＋`pillars`），跑
`bazi/eval/evaluate.py --cases … --stage all`：**5/5 全中**，pattern 维 100%，与书判「成格」一致。
即「这 5 例入库不会破基线」这一点已被实测，不是推测。

**二、真的入库之后撞到了什么**

把 5 例写进 `bazi_classical_cases.json`（id `ZP037`–`ZP041`，holdout），三处同步改了登记
（`case_carry_audit_test` 的 `TOTAL 648→653`／`ENROLLED 464→469`、parity 文档 36→41 等），
结果**8 个门判红**：`case_anchor_census_test`／`entry_docs_test`／`denominator_sync_test`／
`dim_applicable_floor_test`／`jian_ge_inventory_test`／`cheng_bai_basis_label_test`／
`pattern_name_scope_test`／`jian_ge_source_test`。**案例数与维度分母是逐处硬登记**，
不是算出来的。

**三、结论与处置**

- 实验**整体回退**（`git checkout` 三件），本轮净数据变更为 0；只把报价写进
  `bazi_open_conflicts_for_decision.md` 附四：**扩一批＝同时改 8 处以上登记**。
- 第 6 例（`壬戌、丁未、戊甲、乙卯`）不入：底本「戊甲」非法柱，疑「戊申」，**不猜字**。
- 方法论自约：这 5 例全是成格，扩进来只加分母不加判别力（破格仍 5 例）。真要扩，须成对取
  「同章成例＋败例」，否则 100% 越来越像自证。

**门**：数据面净零改动；`bazi check.py` 与 `pytest` 维持上一批绿；本批只改 references 一份。
