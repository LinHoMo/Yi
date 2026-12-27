# 六爻纳甲（liuyao） 流派 / 异说分类索引

> 本文件由 `devkit/build_school_index.py` 机械生成，勿手改；真源为 `liuyao/data/rules/divergences.json` 与 `liuyao/data/rules/schools.json`。候选线索见 `devkit/school_research.json`。
> 索引只登记结构口径与书证位置；古籍案例对齐分不等于现实预测命中率，医疗、法律、投资与重大决策以专业意见为准。

## 默认口径与计数

- 默认 profile：`liuyao.profile.zengshan_yelhe`
- 注册 profile：5（已实现 2 / 登记待办 3）
- 异说条目：35（engine 已实现 14 / open 未决 21）
- 按 kind 计数：流派之争 `school_dispute` 31，版本异文 `version_variance` 1，底本讹脱 `source_corruption` 0，措辞口径 `wording_variance` 2，未分类待裁 `unclassified` 1

## 一、共享层定义

| kind | 含义 |
|---|---|
| `school_dispute` | 流派之争 |
| `version_variance` | 版本异文 |
| `source_corruption` | 底本讹脱 |
| `wording_variance` | 措辞口径 |
| `unclassified` | 未分类待裁 |

- status：`settled_by_engine` 引擎已落地、`settled_by_source` 书证已裁、`frozen_by_user` 用户冻结、`open` 未决（待书证/实现补齐）。
- profile `status`：`implemented` 已进引擎；`registered` 仅登记备选，未实现。

## 二、流派层 profile

| profile | 名称 | 状态 | 默认 | 决策数 | 覆盖范围 |
|---|---|---|---|---|---|
| liuyao.profile.huangjince | 《黄金策》口径（登记，未实现） | registered | 否 | 1 | 冲散权重 |
| liuyao.profile.huozhulin | 《火珠林》麻衣道者传统一系（登记，未实现） | registered | 否 | 1 | 三合、空亡、财官辅助 |
| liuyao.profile.yimao | 《易冒》专题研究口径 | implemented（专题研究） | 否 | 1 | 题类取用、日月旺衰、动变冲散、条件刻期 |
| liuyao.profile.yiyin | 《易隐》曹九锡口径（登记，未实现） | registered | 否 | 1 | 占坟取用 |
| liuyao.profile.zengshan_yelhe | 本仓现行实现（《增删卜易》野鹤口径为主，多书合成） | implemented | 是 | 5 | 旬空、旺衰冲散、三合三会、月破、用神选取、应期、吉凶计价 |

### 第二口径候选研究

研究线索按底本物理行标记，包含专占、注解或例示。各组须另核适用条件与例外。

| 候选与底本 | 取用 | 旺衰 | 动变 | 应期 | 差异与验证 | 缺口 |
|---|---|---|---|---|---|---|
| `liuyao.profile.huangjince` `library/books/liuyao/huangjince_dz.dz.txt` | 29、2371 | 33、109 | 29、50 | 459、2371 | 空亡与冲散轻重的登记依据是他书转述。本版夹注另述旺空、避空。 | 须区分正文与夹注，晴雨、求财的专占时间条件待跨题核实，尚缺独立执行及验证。 |
| `liuyao.profile.huozhulin` `library/books/liuyao/huozhulin_dz.dz.txt` | 19、27 | 19、27 | 27 | 239、244 | 244 行的遇空取舍限行人归期，推广到一般三合空破缺据。 | 须补通占刻期、财官辅助和乱动取舍的完整条件，逐组落实和独立验证。 |
| `liuyao.profile.yimao` `library/books/liuyao/yimao_dz.dz.txt` | 1290、1425 | 688、692 | 214、400、415、416、418、684 | 700、1314 | 同盘回款测试中主用爻一致，月破、动变、判断和应期有别。动空受冲仍需检查遭破及绝冲。 `liuyao/tests/report_mobile_test.py` 的 `test_receipt_same_chart_separate_profiles_and_restricted_evidence` | B009 限专题。用神多现停判，伏藏法、题类和刻期排序尚缺完整依据及独立验证。 用户冻结 `liuyao.usegod_two_present` |
| `liuyao.profile.yiyin` `library/books/liuyao/yiin_dz.dz.txt` | 1513 | 140、143 | 143、632 | 1556、2051 | 1513 行占坟涉及官鬼与亡人，须区分穴位和亡人两种对象。 | 晴雨和行人的期日取法各有语境，通占依据、取用分歧与独立验证尚缺。 用户冻结 `liuyao.oc005_grave_usegod` |

每组须核对已审书证、执行规则、同盘测试和独立样本。候选须有应一致及实质差异的实例，调参集与保留集分列核分。冻结、未决或实现缺口会阻断排名。直接书证 35 分、主干覆盖 30 分、实质差异 20 分、可执行与独立验证 15 分。每项按有验收凭据的组数除以四计分，同分按口径编号升序排列。

正式候选排序：尚无符合条件的第二口径。

## 三、异说清单（按 kind 分组）

### 流派之争 `school_dispute`（31）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| liuyao.bianyao_usegod | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L3043（兄临世爻日破月破） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.bing_use_god_dual | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L17（占病者如自占病若） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.clash_scatter_weight | 书证已裁 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L852（黄金策以空亡为重） | advanced_analysis、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.direction_usegod_dual | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L436（自占吉凶者以世爻） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.douqin_zisun_track | 未决 | liuyao/data/sources/zengshan_buyi.wikitext.txt#L3616（子孫持世以臨日辰） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.huaxtui_xingren_gui | 书证已裁 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L551（元神休囚动化退神） | advanced_analysis、conclusion、thinking_chain | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.jibing_liujin_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L31（占疾病近病逢冲逢） | conclusion、thinking_chain | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.liuchong_bianhe_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L756（诸合皆以用神旺者） | advanced_analysis、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.liunian_shiguan_dual | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L12（若遇官鬼持世得日） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.month_break_day_stem | 书证已裁 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L708（亥为月破临日建而） | advanced_analysis、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.moving_line_yingqi_priority | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L550（神兆机于动余从来） | conclusion、thinking_chain | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.oc001_bing_usegod | 用户冻结 | liuyao/references/liuyao_open_conflicts_for_decision.md#L35（问吉凶取世爻） | chart_summary、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.oc003_home_usegod | 未决 | liuyao/references/liuyao_open_conflicts_for_decision.md#L53（宅以鬼为祸害） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.oc004_litigation_usegod | 引擎已落地 | liuyao/references/liuyao_open_conflicts_for_decision.md#L61（以官爻为主） | chart_summary | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.oc005_grave_usegod | 用户冻结 | liuyao/references/liuyao_open_conflicts_for_decision.md#L70（鬼为亡人） | chart_summary | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.oc006_weather_usegod | 用户冻结 | liuyao/references/liuyao_open_conflicts_for_decision.md#L77（占晴用子孙爻） | chart_summary、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.sanhe_empty_break | 书证已裁 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L767（三合局中若有一空） | advanced_analysis、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.sanxing_yingqi_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L831（后悟月建在寅日建） | conclusion、thinking_chain | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.shibang_block_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L747（世动破余曰合住必） | advanced_analysis、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.shijian_tiying_verdict_dual | 未决 | liuyao/data/sources/zengshan_buyi.wikitext.txt#L656（父母必不來兄弟必） | conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.shikao_usegod_dual | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L456（占功名者以官鬼爻） | chart_summary、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.tianshi_frost_claims | 书证已裁 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1963（旧注有云冬天以子） | question、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.tiantim_heri_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1953（觉子曰占雨用父爻） | question、conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.tiantim_state_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1953（觉子曰占雨用父爻） | conclusion、xiang | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.usegod_two_present | 用户冻结 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1396（舍其休囚用其旺相） | chart_summary、conclusion、thinking_chain | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.xiangfa_duan_guiqi | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1014（以古法断者作用神） | conclusion、thinking_chain | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.xiaofu_track_liunian | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L2900（财休囚得午火生之） | conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.xiong_yingqi_chong_track | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1198（防日月冲破未土而） | conclusion、thinking_chain | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.xunkong_variants | 书证已裁 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L893（旬空之法诸书论太） | empty_branches、advanced_analysis、conclusion | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.youshen_guan_track | 未决 | liuyao/data/sources/zengshan_buyi.wikitext.txt#L3981（官鬼持世憂也今日） | conclusion | 否 | liuyao.profile.zengshan_yelhe |
| liuyao.yuanshen_rootless | 未决 | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L561（此谓之用神无根元） | advanced_analysis、conclusion | 否 | liuyao.profile.zengshan_yelhe |

### 版本异文 `version_variance`（1）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| liuyao.oc008_cross_dup_shadow | 用户冻结 | liuyao/references/liuyao_open_conflicts_for_decision.md#L23（oc008_core_shadow） | conclusion | 是 | liuyao.profile.zengshan_yelhe |

### 底本讹脱 `source_corruption`（0）

（无）

### 措辞口径 `wording_variance`（2）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| liuyao.oc002_label_granularity | 引擎已落地 | liuyao/references/liuyao_open_conflicts_for_decision.md#L43（标签粒度） | chart_summary | 是 | liuyao.profile.zengshan_yelhe |
| liuyao.oc007_wealth_wording | 引擎已落地 | liuyao/references/liuyao_open_conflicts_for_decision.md#L88（午火鬼化亥水子也） | chart_summary、conclusion | 是 | liuyao.profile.zengshan_yelhe |

### 未分类待裁 `unclassified`（1）

| id | status | 书证 | 受影响字段 | 已实现 | profile |
|---|---|---|---|---|---|
| liuyao.six_break_evidence | 未决 | liuyao/data/sources/jingshi_yizhuan_dz.dz.txt#L43（休王相破资益可定） | advanced_analysis、conclusion | 否 | liuyao.profile.zengshan_yelhe |

## 四、未决清单（status=open）

| id | kind | 书证 | 受影响字段 | profile |
|---|---|---|---|---|
| liuyao.bianyao_usegod | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L3043（兄临世爻日破月破） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.bing_use_god_dual | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L17（占病者如自占病若） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.direction_usegod_dual | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L436（自占吉凶者以世爻） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.douqin_zisun_track | school_dispute | liuyao/data/sources/zengshan_buyi.wikitext.txt#L3616（子孫持世以臨日辰） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.jibing_liujin_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L31（占疾病近病逢冲逢） | conclusion、thinking_chain | liuyao.profile.zengshan_yelhe |
| liuyao.liuchong_bianhe_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L756（诸合皆以用神旺者） | advanced_analysis、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.liunian_shiguan_dual | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L12（若遇官鬼持世得日） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.moving_line_yingqi_priority | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L550（神兆机于动余从来） | conclusion、thinking_chain | liuyao.profile.zengshan_yelhe |
| liuyao.oc003_home_usegod | school_dispute | liuyao/references/liuyao_open_conflicts_for_decision.md#L53（宅以鬼为祸害） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.sanxing_yingqi_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L831（后悟月建在寅日建） | conclusion、thinking_chain | liuyao.profile.zengshan_yelhe |
| liuyao.shibang_block_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L747（世动破余曰合住必） | advanced_analysis、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.shijian_tiying_verdict_dual | school_dispute | liuyao/data/sources/zengshan_buyi.wikitext.txt#L656（父母必不來兄弟必） | conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.shikao_usegod_dual | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L456（占功名者以官鬼爻） | chart_summary、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.six_break_evidence | unclassified | liuyao/data/sources/jingshi_yizhuan_dz.dz.txt#L43（休王相破资益可定） | advanced_analysis、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.tiantim_heri_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1953（觉子曰占雨用父爻） | question、conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.tiantim_state_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1953（觉子曰占雨用父爻） | conclusion、xiang | liuyao.profile.zengshan_yelhe |
| liuyao.xiangfa_duan_guiqi | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1014（以古法断者作用神） | conclusion、thinking_chain | liuyao.profile.zengshan_yelhe |
| liuyao.xiaofu_track_liunian | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L2900（财休囚得午火生之） | conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.xiong_yingqi_chong_track | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L1198（防日月冲破未土而） | conclusion、thinking_chain | liuyao.profile.zengshan_yelhe |
| liuyao.youshen_guan_track | school_dispute | liuyao/data/sources/zengshan_buyi.wikitext.txt#L3981（官鬼持世憂也今日） | conclusion | liuyao.profile.zengshan_yelhe |
| liuyao.yuanshen_rootless | school_dispute | liuyao/data/sources/zengshan_buyi_dz.dz.txt#L561（此谓之用神无根元） | advanced_analysis、conclusion | liuyao.profile.zengshan_yelhe |
